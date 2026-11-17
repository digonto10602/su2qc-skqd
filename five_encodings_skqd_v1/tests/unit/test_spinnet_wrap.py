"""Step 3.5 (part): fenc.terms.spinnet_wrap.  V_P^dag U_B^{su2qc}(-theta/2g^2) V_P = exp(-i theta H_plaq_P) on every state
(2x2, 2x3) / a seeded sample (2x4) of the DedupCodec register; solved gauge; stop-condition errors."""
import numpy as np
import pytest
import scipy.sparse.linalg as spl
from qiskit import QuantumCircuit

import fenc  # noqa: F401
import fenc.ks as ks
from fenc import counts, sim
from fenc.codecs import get_codec
from fenc.terms import spinnet_wrap as W

G2 = 4.0
CASES = [(Lx, P) for Lx in (2, 3, 4) for P in range(Lx - 1)]
IDS = [f"2x{Lx}-plaq{P}" for Lx, P in CASES]
SAMPLE_2x4 = 300
SEED = 20261116


def _error(Lx, P, theta, g2, columns):
    """max over columns of || out - e^{i phi} exp(-i theta H) e_b || + leak + slack (one global phase)."""
    codec = get_codec("spinnet", Lx)
    M = ks.model(Lx)
    O = (-M.terms.plaq[P] / (2.0 * g2)).tocsc()
    cols = np.asarray(columns)
    E = np.zeros((M.basis.dim, len(cols)), dtype=complex)
    E[cols, np.arange(len(cols))] = 1.0
    ref = spl.expm_multiply(-1j * theta * O, E)
    tc = W.build_wrapped(Lx, P, theta, g2)
    keys = codec._codes[cols]
    K, C, A, slack = sim.apply(tc, keys, np.arange(len(cols)), np.ones(len(cols), dtype=complex), len(cols))
    pos = np.minimum(np.searchsorted(codec._sorted, K), len(codec._sorted) - 1)
    ok = codec._sorted[pos] == K
    out = np.zeros_like(ref)
    np.add.at(out, (codec._order[pos[ok]], C[ok]), A[ok])
    leak = np.sqrt(np.bincount(C[~ok], weights=np.abs(A[~ok]) ** 2, minlength=len(cols)))
    ov = np.vdot(ref, out)
    phi = ov / abs(ov)
    d = np.linalg.norm(out - phi * ref, axis=0) + leak + slack
    return float(d.max()), float(leak.max()), tc


@pytest.mark.parametrize("Lx,P", CASES, ids=IDS)
def test_wrapped_plaquette_equals_the_package_term(Lx, P):
    M = ks.model(Lx)
    dt = float(ks.reference(Lx, G2, 0)["dt"])
    if Lx == 4:
        cols = np.sort(np.random.default_rng(SEED).choice(M.basis.dim, SAMPLE_2x4, replace=False))
    else:
        cols = np.arange(M.basis.dim)
    err, leak, tc = _error(Lx, P, dt, G2, cols)
    assert err <= 1e-10 and leak <= 1e-10, f"2x{Lx} plaq {P}: {err:.2e}"
    assert tc.circuit.num_qubits == len(tc.qubits) + tc.n_anc <= 62
    assert max(tc.qubits) < get_codec("spinnet", Lx).n_qubits


def test_second_angle_and_coupling():
    Lx, P, g2 = 3, 1, 2.0
    M = ks.model(Lx)
    theta = 2.5 * float(ks.reference(Lx, g2, 0)["dt"])
    err, _, _ = _error(Lx, P, theta, g2, np.arange(M.basis.dim)[::3])
    assert err <= 1e-10


def test_wrong_angle_sign_is_detected():
    Lx, P = 2, 0
    M = ks.model(Lx)
    dt = float(ks.reference(Lx, G2, 0)["dt"])
    codec = get_codec("spinnet", Lx)
    tc = W.build_wrapped(Lx, P, -dt, G2)
    O = (-M.terms.plaq[P] / (2.0 * G2)).tocsc()
    cols = np.arange(M.basis.dim)
    E = np.eye(M.basis.dim, dtype=complex)
    ref = spl.expm_multiply(-1j * dt * O, E)
    K, C, A, _ = sim.apply(tc, codec._codes, cols, np.ones(len(cols), dtype=complex), len(cols))
    pos = np.minimum(np.searchsorted(codec._sorted, K), len(codec._sorted) - 1)
    out = np.zeros_like(ref)
    np.add.at(out, (codec._order[pos], C), A)
    ov = np.vdot(ref, out)
    assert np.linalg.norm(out - ov / abs(ov) * ref, axis=0).max() > 1e-2


# ------------------------------------------------------------------------------------------------ solved data
def test_solve_data_and_cx_counts():
    cx = {}
    for Lx, P in CASES:
        w = W.solve(Lx, P)
        n_int = len(w["interior"])
        assert set(w) >= {"r", "const", "links", "corners", "interior"}
        assert all(np.abs(w["r"][s].T @ w["r"][s] - np.eye(2)).max() < 1e-12 for s in w["interior"])
        assert all(0 <= q < ks.model(Lx).lat.n_links for q in w["links"]) and w["const"] in (0, 1)
        tc = W.build_wrapped(Lx, P, 0.3, G2)
        cx.setdefault(n_int, set()).add(counts.logical(tc.circuit)["cx"])
        assert tc.meta["interior_corners"] == n_int
    # the prototype (research 001 section b.3): 58 / 128 / 198 CX for 0 / 2 / 4 three-valent corners (a ceiling, not a target)
    assert max(cx[0]) <= 58 and max(cx[2]) <= 128 and max(cx[4]) <= 198


def test_solve_returns_copies():
    a = W.solve(3, 0)
    a["r"][a["interior"][0]][0, 0] = 99.0
    a["links"].append(77)
    b = W.solve(3, 0)
    assert abs(b["r"][b["interior"][0]][0, 0]) < 2 and 77 not in b["links"]


def test_recoupling_is_a_sixty_degree_rotation_or_reflection():
    # the prototype's measured r_s: [[1/2, -+sqrt(3)/2], [+-sqrt(3)/2, 1/2]] up to column signs
    w = W.solve(3, 0)
    for s in w["interior"]:
        r = w["r"][s]
        assert sorted(np.round(np.abs(r).ravel(), 10).tolist()) in ([0.0, 0.0, 1.0, 1.0], sorted([0.5, 0.5, round(3 ** 0.5 / 2, 10), round(3 ** 0.5 / 2, 10)]))


def test_gf2_solve():
    rows = [0b011, 0b110, 0b101]
    assert W.gf2_solve(rows, [1, 0, 1]) is not None
    assert W.gf2_solve([0b01, 0b01], [0, 1]) is None                  # inconsistent
    sol = W.gf2_solve([0b111, 0b011], [1, 0])
    assert all(((sum(sol.get(q, 0) for q in range(3) if (r >> q) & 1)) & 1) == b for r, b in ((0b111, 1), (0b011, 0)))


def test_controlled_orth_matches_matrix():
    from qiskit.quantum_info import Operator
    rng = np.random.default_rng(2)
    for det in (1, -1):
        t = rng.uniform(-3, 3)
        U = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) @ np.diag([1.0, float(det)])
        qc = QuantumCircuit(2)
        W.controlled_orth(qc, U, 0, 1)
        Op = Operator(qc).data
        want = np.eye(4, dtype=complex)
        want[np.ix_([1, 3], [1, 3])] = U                                  # control = wire 0 (bit 0), target wire 1 (bit 1)
        assert np.abs(Op - want).max() < 1e-12
    with pytest.raises(ValueError):
        W.controlled_orth(QuantumCircuit(2), np.array([[1.0, 1.0], [0.0, 1.0]]), 0, 1)


def test_solve_failure_is_loud(monkeypatch):
    """A wrong coupling magnitude raises RuntimeError (stop condition), never a silent fallback."""
    import scipy.sparse as sp
    W._solve.cache_clear()
    M = ks.model(2)
    real = M.terms.plaq[0]
    monkeypatch.setattr(M.terms, "plaq", [real * 1.1])
    try:
        with pytest.raises(RuntimeError):
            W.solve(2, 0)
    finally:
        W._solve.cache_clear()
