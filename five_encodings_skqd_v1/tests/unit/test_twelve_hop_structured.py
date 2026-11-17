"""Step 3.6b: structured twelve hopping core (singlet frame + indicator-controlled pair rotations)."""
import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Statevector
from scipy.linalg import expm

import fenc  # noqa: F401
from fenc import counts
from fenc.terms import twelve as t12
from fenc.terms import twelve_hop_structured as S
from fenc.terms.ir_qiskit import to_qiskit

ALLOWED = {"x", "z", "h", "s", "sdg", "rz", "ry", "p", "cp", "cx", "cz", "rccx", "ccx", "cry", "crz", "crx"}


def _on_codes(qc):
    """80 x 80 matrix of the circuit between valid local codes, plus the largest leakage / dirty-ancilla weight."""
    states, _ = S._local_problem()
    n = qc.num_qubits
    M = np.zeros((80, 80), dtype=complex)
    leak = 0.0
    for j, s in enumerate(states):
        sv = Statevector.from_int(int(s), 2 ** n).evolve(qc).data
        M[:, j] = sv[states]
        leak = max(leak, 1.0 - float(np.sum(np.abs(M[:, j]) ** 2)))
    return M, leak


def _target(eta, theta):
    _, T = S._local_problem()
    K = -0.5 * eta * T
    K = K + K.conj().T
    return expm(-1j * theta * K)


@pytest.mark.parametrize("eta", (1j, 1.0, -1.0))
@pytest.mark.parametrize("theta", (0.245, 1.3, -0.7))
def test_core_exact_on_the_80_codes_and_clean(eta, theta):
    qc = S.hop_core(eta, theta)
    assert qc.num_qubits >= 7 and set(qc.count_ops()) <= ALLOWED
    M, leak = _on_codes(qc)
    W = _target(eta, theta)
    ph = np.trace(W.conj().T @ M) / 80
    assert abs(abs(ph) - 1) < 1e-10 and np.abs(M - ph * W).max() <= 1e-10
    assert leak <= 1e-10                                   # no amplitude on invalid local codes or dirty ancillas


def test_core_identity_at_zero_angle_and_angle_dependence():
    M0, _ = _on_codes(S.hop_core(1j, 0.0))
    assert np.abs(M0 - np.eye(80) * (np.trace(M0) / 80)).max() < 1e-10
    M1, _ = _on_codes(S.hop_core(1j, 0.4))
    assert np.abs(M1 - M0).max() > 1e-2


def test_singlet_frame_decouples_k_into_pairs_and_one_chain():
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    states, T = S._local_problem()
    K = -0.5j * T
    K = K + K.conj().T
    stages = S._frame_stages(states)
    F = S._frame_matrix(states, stages)
    assert np.abs(F @ F.conj().T - np.eye(80)).max() < 1e-12
    Kp = F @ K @ F.conj().T
    A = np.abs(Kp) > 1e-9
    np.fill_diagonal(A, False)
    n, lab = cg.connected_components(sp.csr_matrix(A), directed=False)
    sizes = np.bincount(lab)
    assert {int(k): int((sizes == k).sum()) for k in np.unique(sizes)} == {1: 53, 2: 12, 3: 1}
    assert sorted({round(float(abs(Kp[i, j])), 6) for i in range(80) for j in range(80) if A[i, j]}) == [0.5, round(2 ** -0.5, 6)]


def test_cheaper_than_block_synthesis_and_fewer_rotations():
    theta = 0.245
    new = counts.logical(S.hop_core(1j, theta))
    old = counts.logical(to_qiskit(t12._hop_local_gates(1j, theta), 7))
    assert new["cx"] < old["cx"] and new["n_rot"] < old["n_rot"]


def test_controlled_unitary_gadget():
    rng = np.random.default_rng(3)
    for _ in range(6):
        q, _ = np.linalg.qr(rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2)))
        V = q * np.exp(1j * rng.uniform(0, 6))
        qc = QuantumCircuit(2)
        S._apply_controlled(qc, V, 0, 1)                   # control wire 0 (bit 0), target wire 1 (bit 1)
        U = Operator(qc).data
        ref = np.eye(4, dtype=complex)
        for t_in in (0, 1):                                # control = 1: basis index = 1 + 2 t
            for t_out in (0, 1):
                ref[1 + 2 * t_out, 1 + 2 * t_in] = V[t_out, t_in]
        assert np.abs(U - ref).max() < 1e-12


def test_cover_returns_cubes_that_separate_active_from_inactive():
    bits = list(range(6))
    plus = [0b000011, 0b000111, 0b100011]
    minus = [0b000000, 0b111111, 0b010101]
    cubes = S._cover(plus, minus, bits)
    for s in plus:
        assert sum(S._in_cube(s, c) for c in cubes) == 1
    for s in minus:
        assert not any(S._in_cube(s, c) for c in cubes)
