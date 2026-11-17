"""Step 3.1: fenc.sim.apply against Statevector/Operator on random circuits; fenc.counts against the vendored metrics."""
import json

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.circuit.library import MCXGate
from qiskit.quantum_info import Operator

import fenc  # noqa: F401
from fenc import counts, paths, sim
from fenc.terms import TermCircuit

ONE = ["h", "s", "sdg", "t", "tdg", "x", "z"]
ONE_PAR = ["rz", "p", "ry"]
TWO = ["cx", "cz", "swap", "ch"]
TWO_PAR = ["cp", "cry", "crz", "crx"]
THREE = ["ccx", "rccx", "ccz"]


def random_circuit(rng, n_wires, n_gates):
    qc = QuantumCircuit(n_wires)
    for _ in range(n_gates):
        r = rng.integers(0, 6)
        if r == 0:
            getattr(qc, ONE[rng.integers(len(ONE))])(int(rng.integers(n_wires)))
        elif r == 1:
            getattr(qc, ONE_PAR[rng.integers(len(ONE_PAR))])(float(rng.uniform(-3, 3)), int(rng.integers(n_wires)))
        elif r == 2 and n_wires >= 2:
            a, b = (int(x) for x in rng.choice(n_wires, 2, replace=False))
            getattr(qc, TWO[rng.integers(len(TWO))])(a, b)
        elif r == 3 and n_wires >= 2:
            a, b = (int(x) for x in rng.choice(n_wires, 2, replace=False))
            getattr(qc, TWO_PAR[rng.integers(len(TWO_PAR))])(float(rng.uniform(-3, 3)), a, b)
        elif r == 4 and n_wires >= 3:
            a, b, c = (int(x) for x in rng.choice(n_wires, 3, replace=False))
            getattr(qc, THREE[rng.integers(len(THREE))])(a, b, c)
        elif r == 5 and n_wires >= 3:
            a, b, c = (int(x) for x in rng.choice(n_wires, 3, replace=False))
            qc.append(MCXGate(2), [a, b, c])
    qc.global_phase = float(rng.uniform(-1, 1))
    return qc


def reference(qc, k, qubits, n_global, keys, cols, amps, n_cols):
    """Dense reference: local operator U (data wires low bits, ancilla wires above) projected on ancillas = |0>."""
    U = Operator(qc).data                                  # little-endian: wire i = bit i
    W = U[: 1 << k, : 1 << k]
    dirty = np.sqrt(np.sum(np.abs(U[1 << k:, : 1 << k]) ** 2, axis=0))   # per local input
    out = np.zeros((n_cols, 1 << n_global), dtype=complex)
    slack = np.zeros(n_cols)
    mask = sum(1 << q for q in qubits)
    for key, c, a in zip(keys.tolist(), cols.tolist(), amps):
        loc = sum(((key >> q) & 1) << i for i, q in enumerate(qubits))
        env = key & ~mask
        for loc2 in range(1 << k):
            key2 = env | sum(((loc2 >> i) & 1) << q for i, q in enumerate(qubits))
            out[c, key2] += W[loc2, loc] * a
    return out, dirty


@pytest.mark.parametrize("seed", range(60))
def test_apply_equals_dense_operator(seed):
    rng = np.random.default_rng(1000 + seed)
    k = int(rng.integers(2, 6))
    n_anc = int(rng.integers(0, 10 - k + 1)) if k < 10 else 0
    n_anc = min(n_anc, 10 - k)
    n_spect = int(rng.integers(0, 4))
    n_global = k + n_spect
    qubits = [int(q) for q in rng.permutation(n_global)[:k]]
    qc = random_circuit(rng, k + n_anc, int(rng.integers(5, 40)))
    tc = TermCircuit(circuit=qc, qubits=qubits, n_anc=n_anc)
    n_cols = int(rng.integers(1, 4))
    keys, cols, amps = [], [], []
    for c in range(n_cols):
        sel = rng.choice(1 << n_global, size=int(rng.integers(1, min(8, 1 << n_global) + 1)), replace=False)
        for kk in sel:
            keys.append(int(kk)); cols.append(c); amps.append(complex(rng.normal(), rng.normal()))
    keys, cols, amps = np.array(keys, dtype=np.int64), np.array(cols, dtype=np.int64), np.array(amps)
    K, C, A, slack = sim.apply(tc, keys, cols, amps, n_cols)
    got = np.zeros((n_cols, 1 << n_global), dtype=complex)
    np.add.at(got, (C, K), A)
    want, dirty = reference(qc, k, qubits, n_global, keys, cols, amps, n_cols)
    assert np.abs(got - want).max() <= 1e-12
    # dirty-ancilla norm of each column, computed from the dense operator, equals the reported slack (no pruning here)
    mask = sum(1 << q for q in qubits)
    U = Operator(qc).data
    exp_slack = np.zeros(n_cols)
    cols_state = {}
    for key, c, a in zip(keys.tolist(), cols.tolist(), amps):
        loc = sum(((key >> q) & 1) << i for i, q in enumerate(qubits))
        env = key & ~mask
        cols_state.setdefault((c, env), np.zeros(1 << (k + n_anc), dtype=complex))
        cols_state[(c, env)][loc] += a
    for (c, env), v in cols_state.items():
        out = U @ v
        exp_slack[c] += np.sum(np.abs(out[1 << k:]) ** 2)
    # slack = exact dirty norm of the column (+ certified pruning error, zero at these sizes)
    assert np.abs(slack - np.sqrt(exp_slack)).max() <= 1e-10


def test_clean_ancilla_compute_uncompute_has_zero_slack():
    qc = QuantumCircuit(5)
    qc.ccx(0, 1, 3); qc.ccx(3, 2, 4); qc.cz(4, 0); qc.rz(0.7, 2); qc.ccx(3, 2, 4); qc.ccx(0, 1, 3)   # ancillas 3, 4 clean
    tc = TermCircuit(circuit=qc, qubits=[1, 4, 0], n_anc=2)
    keys = np.arange(8, dtype=np.int64) << 0
    K, C, A, slack = sim.apply(tc, keys, np.zeros(8, dtype=np.int64), np.ones(8, dtype=complex) / np.sqrt(8), 1)
    assert slack[0] <= 1e-14 and abs(np.sum(np.abs(A) ** 2) - 1.0) <= 1e-12


def test_dirty_ancilla_is_reported():
    qc = QuantumCircuit(2)
    qc.cx(0, 1)                                              # wire 1 is an ancilla left dirty when wire 0 = 1
    tc = TermCircuit(circuit=qc, qubits=[0], n_anc=1)
    K, C, A, slack = sim.apply(tc, np.array([1], dtype=np.int64), np.array([0]), np.array([1.0 + 0j]), 1)
    assert len(K) == 0 and abs(slack[0] - 1.0) < 1e-12


def test_input_validation_and_empty():
    qc = QuantumCircuit(2); qc.h(0)
    with pytest.raises(ValueError):
        sim.apply(TermCircuit(qc, [0, 0], 0), np.array([0]), np.array([0]), np.array([1.0 + 0j]), 1)
    with pytest.raises(ValueError):
        sim.apply(TermCircuit(qc, [0], 1), np.array([0, 1]), np.array([0]), np.array([1.0 + 0j]), 1)
    K, C, A, s = sim.apply(TermCircuit(qc, [0], 1), np.array([], dtype=np.int64), np.array([], dtype=np.int64), np.array([]), 2)
    assert len(K) == 0 and s.shape == (2,)
    wide = QuantumCircuit(4); wide.append(MCXGate(3), [0, 1, 2, 3])
    with pytest.raises(ValueError):
        sim.apply(TermCircuit(wide, [0, 1, 2, 3], 0), np.array([0]), np.array([0]), np.array([1.0 + 0j]), 1)
    big = QuantumCircuit(63)
    with pytest.raises(ValueError):
        sim.apply(TermCircuit(big, [0], 62), np.array([0]), np.array([0]), np.array([1.0 + 0j]), 1)


def test_spectators_are_untouched_and_coalesce():
    qc = QuantumCircuit(1); qc.h(0)
    tc = TermCircuit(qc, [2], 0)
    keys = np.array([0b1000, 0b1100, 0b1000], dtype=np.int64)          # qubit 3 spectator = 1; qubit 2 data
    K, C, A, s = sim.apply(tc, keys, np.array([0, 0, 1]), np.array([1, 1, 1], dtype=complex), 2)
    assert set(K.tolist()) == {0b1000, 0b1100}
    got = {(int(c), int(k)): a for k, c, a in zip(K, C, A)}
    r = 1 / np.sqrt(2)
    assert abs(got[(0, 0b1000)] - (r + r)) < 1e-12
    assert abs(got[(0, 0b1100)] - (r - r)) < 1e-12 and abs(got[(1, 0b1000)] - r) < 1e-12 and abs(got[(1, 0b1100)] - r) < 1e-12


# ------------------------------------------------------------------------------------------------ counts
def _twelve_ub():
    from su2plaq.circuits import twelve as c12
    return c12.build_UB(0.61)


def test_logical_equals_vendored_and_the_vendored_result_file():
    from su2plaq.metrics.logical import logical_metrics
    qc = _twelve_ub()
    got, ref = counts.logical(qc), logical_metrics(qc)
    for k in ("cx", "n_rot", "t_fixed", "depth", "qubits"):
        assert got[k] == ref[k]
    d = json.load(open(paths.VENDOR / "results" / "twelve" / "UB.json"))["metrics"]["logical"]
    assert (got["cx"], got["n_rot"], got["t_fixed"], got["depth"], got["qubits"]) == (d["cx"], d["n_rot"], d["t_fixed"], d["depth"], d["qubits"])
    assert got["qubits"] - 12 == d["ancilla"] == 22
    # a macro-gate circuit: the lowered CX count differs from the raw one
    qc2 = QuantumCircuit(3); qc2.ccx(0, 1, 2); qc2.rccx(0, 1, 2)
    assert counts.logical(qc2)["cx"] == 9 and qc2.count_ops().get("cx", 0) == 0


def test_t_count_equals_vendored_table_and_vendored_file():
    from su2plaq.metrics.cliffordt import t_table
    qc = _twelve_ub()
    row = [r for r in t_table(qc, eps_list=(1e-6,), qiskit=False) if r["eps"] == 1e-6][0]
    assert counts.t_count(qc, 1e-6) == row["t_total"]
    stored = [r for r in json.load(open(paths.VENDOR / "results" / "twelve" / "UB.json"))["metrics"]["t_table"] if r["eps"] == 1e-6][0]
    assert counts.t_count(qc, 1e-6) == stored["t_total"]
    c = QuantumCircuit(1); c.t(0); c.rz(np.pi / 2, 0)              # no non-Clifford+T rotation: T_fixed only
    assert counts.t_count(c, 1e-6) == 1


def test_cz_all_to_all_is_deterministic_and_matches_transpile():
    from qiskit import transpile
    qc = random_circuit(np.random.default_rng(5), 5, 30)
    for seed in (7, 8, 9):
        a, b = counts.cz_all_to_all(qc, seed), counts.cz_all_to_all(qc, seed)
        assert a == b
        tq = transpile(qc, basis_gates=["rz", "sx", "x", "cz"], optimization_level=3, seed_transpiler=seed)
        assert a["cz"] == tq.count_ops().get("cz", 0) and a["depth"] == tq.depth()
        assert a["depth_2q"] == tq.depth(lambda inst: inst.operation.num_qubits == 2)
        assert set(a["ops"]) <= {"rz", "sx", "x", "cz"}
