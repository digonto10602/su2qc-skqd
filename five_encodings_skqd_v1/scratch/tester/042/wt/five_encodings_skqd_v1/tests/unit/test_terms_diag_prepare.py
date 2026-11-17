"""Step 3.2: IR translation, diagonal terms and reference preparation (twelve, spinnet)."""
import numpy as np
import pytest
from qiskit.quantum_info import Operator, Statevector

import fenc  # noqa: F401
import fenc.ks as ks
from fenc import counts
from fenc.terms import build_prepare, build_term
from fenc.terms import ir_qiskit
from fenc.terms.twelve import _prune, _vertex_prep_gates

ALLOWED = {"x", "z", "h", "s", "sdg", "rz", "ry", "p", "cp", "cx"}


def _rand_unitary(rng):
    q, _ = np.linalg.qr(rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2)))
    return q * np.exp(1j * rng.uniform(0, 6.3))


def test_zyz_reconstructs_random_and_special_unitaries():
    rng = np.random.default_rng(1)
    mats = [_rand_unitary(rng) for _ in range(40)] + [np.eye(2), np.array([[0, 1], [1, 0]]), np.diag([1, -1]),
                                                      np.array([[0, -1j], [1j, 0]]), np.diag([1j, 1])]
    for U in mats:
        qc = ir_qiskit.to_qiskit([("unitary", [0], U)], 1)
        assert set(qc.count_ops()) <= ALLOWED
        assert np.abs(Operator(qc).data - U).max() <= 1e-13


def test_to_qiskit_gate_rewrites_are_exact():
    from qiskit import QuantumCircuit
    cases = [("y", [0], None), ("rx", [0], 0.7), ("rzz", [0, 1], 0.9), ("gphase", [], 0.3), ("cp", [0, 1], 1.1),
             ("p", [1], 0.4), ("ry", [0], -2.0), ("rz", [1], 0.2), ("h", [0], None), ("z", [1], None)]
    for name, qs, par in cases:
        got = Operator(ir_qiskit.to_qiskit([(name, qs, par)], 2)).data
        ref = QuantumCircuit(2)
        {"y": lambda: ref.y(0), "rx": lambda: ref.rx(par, 0), "rzz": lambda: ref.rzz(par, 0, 1), "gphase": lambda: setattr(ref, "global_phase", par),
         "cp": lambda: ref.cp(par, 0, 1), "p": lambda: ref.p(par, 1), "ry": lambda: ref.ry(par, 0), "rz": lambda: ref.rz(par, 1),
         "h": lambda: ref.h(0), "z": lambda: ref.z(1)}[name]()
        assert np.abs(got - Operator(ref).data).max() <= 1e-13, name
    with pytest.raises(ValueError):
        ir_qiskit.to_qiskit([("unitary", [0, 1], np.eye(4))], 2)
    with pytest.raises(ValueError):
        ir_qiskit.to_qiskit([("mcu", [0, 1], None)], 2)
    with pytest.raises(ValueError):
        ir_qiskit.to_qiskit([("zzz", [0], None)], 1)


def test_spinnet_diag_equals_package_diag_gates():
    from skqd.circuits_ir import CircuitFactory
    from skqd.circuits_qiskit import ir_to_qiskit
    for Lx, g2 in ((2, 4.0), (3, 2.0)):
        m = ks._mass(g2, None)
        theta = 0.37
        tc = build_term("spinnet", Lx, "diag", 0, theta, g2)
        codec = fenc.codecs.get_codec("spinnet", Lx)
        gates = CircuitFactory(ks.model(Lx), g2, m, codec=codec.dedup).diag_gates(theta)
        rng = np.random.default_rng(Lx)
        psi = rng.normal(size=2 ** codec.n_qubits) + 1j * rng.normal(size=2 ** codec.n_qubits)
        psi /= np.linalg.norm(psi)
        ref = Statevector(psi).evolve(ir_to_qiskit(gates, codec.n_qubits, measure=False)).data
        got = Statevector(psi).evolve(tc.circuit).data
        assert np.abs(got - ref).max() <= 1e-12
        assert tc.qubits == list(range(codec.n_qubits)) and tc.n_anc == 0 and set(tc.circuit.count_ops()) <= ALLOWED
        assert counts.logical(tc.circuit)["cx"] > 0


def test_twelve_diag_is_single_qubit_phases_with_the_package_signs():
    Lx, g2, theta = 2, 4.0, 0.41
    m = ks._mass(g2, None)
    tc = build_term("twelve", Lx, "diag", 0, theta, g2)
    codec = fenc.codecs.get_codec("twelve", Lx)
    assert set(tc.circuit.count_ops()) == {"p"} and counts.logical(tc.circuit)["cx"] == 0 and tc.n_anc == 0
    assert len(tc.qubits) == 2 * codec.n_sites + codec.n_links and len(set(tc.qubits)) == len(tc.qubits)
    # phase of an encoded basis state = exp(-i theta E_diag) up to ONE global phase (tested on the whole sector)
    M = ks.model(Lx)
    d = (m * M.terms.mass + 0.5 * g2 * M.terms.electric).diagonal()
    U = Operator(tc.circuit).data.diagonal()
    ph = []
    for k in range(M.basis.dim):
        keys, _ = codec.encode(k)
        for key in keys.tolist():                              # every component (colour choices differ) has the same phase
            loc = sum(((key >> q) & 1) << i for i, q in enumerate(tc.qubits))
            ph.append(U[loc] / np.exp(-1j * theta * d[k]))
    ph = np.array(ph)
    assert np.abs(ph - ph[0]).max() <= 1e-12


def test_twelve_diag_sign_depends_on_parity():
    tc = build_term("twelve", 2, "diag", 0, 1.0, 4.0)
    ang = [float(i.operation.params[0]) for i in tc.circuit.data]
    m = 0.75
    assert sorted(set(np.round(ang, 12))) == sorted({round(-m, 12), round(m, 12), round(-3 * 4.0 / 8, 12)})


@pytest.mark.parametrize("m", (1, 2, 3, 4, 5))
def test_vertex_state_preparation_random_real_vectors(m):
    rng = np.random.default_rng(m)
    from qiskit import QuantumCircuit
    for trial in range(6):
        v = rng.normal(size=1 << m)
        if trial % 2:                                          # sparse vectors
            v[rng.random(1 << m) < 0.6] = 0.0
            if not v.any():
                v[0] = 1.0
        v /= np.linalg.norm(v)
        qc = ir_qiskit.to_qiskit(_vertex_prep_gates(v, m), m)
        sv = Statevector(qc).data
        assert np.abs(sv - v).max() <= 1e-12


def test_prune_drops_independent_controls_and_keeps_dependent_ones():
    t = np.array([0.3, 0.3, 0.3, 0.3])                         # no dependence
    tt, keep = _prune(t, 2)
    assert keep == [] and tt.shape == (1,) and abs(tt[0] - 0.3) < 1e-15
    t = np.array([0.1, 0.1, 0.9, 0.9])                         # depends on control 1 only
    tt, keep = _prune(t, 2)
    assert keep == [1] and np.allclose(tt, [0.1, 0.9])
    t = np.array([0.1, np.nan, np.nan, 0.5])                   # NaN entries unconstrained: no pair is both valid
    tt, keep = _prune(t, 2)
    assert keep == [] or len(keep) < 2


def test_preparation_circuits_allowed_gates_and_cx_counts():
    from skqd.krylov import references
    rows = {}
    for name in ("twelve", "spinnet"):
        for Lx in (2, 3, 4):
            M = ks.model(Lx)
            for twoB in (0, 2):
                cx = []
                for r in references(M.basis, twoB):
                    tc = build_prepare(name, Lx, int(r))
                    assert set(tc.circuit.count_ops()) <= ALLOWED | {"ry"}
                    assert len(tc.qubits) + tc.n_anc == tc.circuit.num_qubits <= 62 and len(set(tc.qubits)) == len(tc.qubits)
                    cx.append(counts.logical(tc.circuit)["cx"])
                rows[(name, Lx, twoB)] = (min(cx), max(cx))
    assert all(rows[("spinnet", Lx, t)] == (0, 0) for Lx in (2, 3, 4) for t in (0, 2))
