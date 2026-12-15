"""Workstream H, step H1 tests (PLAN-H-vqe.md sections 1-3): V1 (adjoint gradient), V2 (term exponentials and the
package-order layer), start states, and the probe comparison at 2x3 (the 2x4 comparison is
scripts/h_probe_check.py 4, a few minutes).  Seeds are fixed; no expected energy is typed in.

Run: bash noisy_encodings_skqd_v1/tests_h/run_tests.sh
"""
import os
import sys

import numpy as np
import pytest
import scipy.sparse as sp
import scipy.sparse.linalg as spl

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, os.path.join(STUDY, "scripts"))
import h_ansatz as HA                                            # noqa: E402
from skqd.krylov import apply_groups, dirac_sea                   # noqa: E402

TEST_SEED = 20261202
V1_TOL = 1e-7          # plan V1
V2_TOL = 1e-10         # plan V2
FD_STEP = 1e-5
CASES = [(3, 0), (3, 2), (4, 0), (4, 2)]
MEASURED = {}          # written to results/h/h1_tests.json at the end of the module (numbers for the report)


@pytest.fixture(scope="module", autouse=True)
def _record():
    import time
    t0 = time.time()
    yield
    HA.dump({"what": "H1 unit tests: measured maxima (tolerances V1 1e-7, V2 1e-10)", "measured": MEASURED,
             "test_seed": TEST_SEED, "fd_step": FD_STEP, "wall_s": time.time() - t0,
             "provenance": HA.provenance()}, os.path.join(STUDY, "results", "h", "h1_tests.json"))


@pytest.fixture(scope="module")
def sectors():
    return {(Lx, twoB): HA.Sector(Lx, twoB) for Lx, twoB in CASES}


def _starts(sec):
    """Every start kind the plan uses in this sector."""
    if sec.twoB == 0:
        return [sec.basis_start(dirac_sea(sec.basis))]
    n = sum(1 for o in sec.b1_pairs() if len(o) == 2)
    pats = [(1,), (-1,)] if n == 1 else [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    return [sec.sym_start(p) for p in pats] + [sec.basis_start(sec.refs[0])]


# ------------------------------------------------------------------------------------------------ structure
@pytest.mark.parametrize("case", CASES)
def test_terms_keep_sector_and_projectors_exact(sectors, case):
    sec = sectors[case]
    assert sec.leak_out_of_sector == 0.0
    MEASURED[f"projector_residual_2x{case[0]}_2B{case[1]}"] = sec.projector_residual()
    assert sec.projector_residual() <= 1e-12
    Hsum = sum(sp.csr_matrix(g.diag).T.multiply(sp.identity(sec.dim)) if g.kind == "diag" else
               sum(lam * sec_P for lam, sec_P in zip(g.lams, _unstack(g, sec.dim))) for g in sec.gates.values())
    assert abs(sp.csr_matrix(Hsum) - sec.H).max() <= 1e-12
    for g in sec.gates.values():
        if g.kind != "diag":
            assert g.info["cluster_spread"] <= 1e-12


def _unstack(g, n):
    return [g.S[k * n:(k + 1) * n] for k in range(g.k)]


@pytest.mark.parametrize("case", CASES)
def test_V2_term_exponentials_vs_expm_multiply(sectors, case):
    """Plan V2, first part: projector form vs scipy expm_multiply, 3 random vectors and 3 angles per term."""
    sec = sectors[case]
    rng = np.random.default_rng(TEST_SEED + 10 * case[0] + case[1])
    worst = 0.0
    for name in sec.names:
        g = sec.gates[name]
        G = (sp.diags(g.diag).tocsr() if g.kind == "diag" else
             sum(lam * P for lam, P in zip(g.lams, _unstack(g, sec.dim)))).astype(complex)
        Gref = sec.full_groups[name][sec.idx][:, sec.idx].tocsr()          # the package's own block
        assert abs(sp.csr_matrix(G) - Gref).max() <= 1e-12
        B = rng.normal(size=(sec.dim, 3)) + 1j * rng.normal(size=(sec.dim, 3))
        B /= np.linalg.norm(B, axis=0)
        for th in rng.uniform(-1.5, 1.5, 3):
            ref = spl.expm_multiply(-1j * th * Gref, B)
            worst = max(worst, float(np.abs(g.apply(th, B) - ref).max()))
    MEASURED[f"V2_terms_2x{case[0]}_2B{case[1]}"] = worst
    assert worst <= V2_TOL, worst


@pytest.mark.parametrize("case", CASES)
def test_V2_package_layer_vs_apply_groups(sectors, case):
    """Plan V2, second part: one layer in package order with every angle = dt (the sector's SKQD step pi/W)
    against skqd.krylov.apply_groups on the FULL-space groups (vector embedded in the full basis)."""
    sec = sectors[case]
    dt = HA.model(sec.Lx).reference(sec.g2, sec.twoB, m=sec.m).dt
    rng = np.random.default_rng(TEST_SEED + 100 + 10 * case[0] + case[1])
    v = rng.normal(size=sec.dim) + 1j * rng.normal(size=sec.dim)
    v /= np.linalg.norm(v)
    ans = HA.Ansatz(sec, "PKG", "perterm", 1, HA.StartBasis(0, sec.idx[0]))
    th = np.full(ans.n_angles, dt)
    psi = v.copy()
    for g, t in zip(ans.gates, th[ans.pm]):
        psi = g.apply(t, psi)
    full = np.zeros(sec.basis.dim, complex)
    full[sec.idx] = v
    ref_full = apply_groups([sec.full_groups[n] for n in sec.names], full, dt)
    out_mask = np.ones(sec.basis.dim, bool)
    out_mask[sec.idx] = False
    MEASURED[f"V2_layer_leak_2x{case[0]}_2B{case[1]}"] = float(np.abs(ref_full[out_mask]).max())
    MEASURED[f"V2_layer_2x{case[0]}_2B{case[1]}"] = float(np.abs(ref_full[sec.idx] - psi).max())
    MEASURED[f"V2_layer_dt_2x{case[0]}_2B{case[1]}"] = dt
    assert np.abs(ref_full[out_mask]).max() <= V2_TOL
    assert np.abs(ref_full[sec.idx] - psi).max() <= V2_TOL


# ------------------------------------------------------------------------------------------------ V1 gradient
COMBOS = [("HPD", "tied"), ("HPD", "perterm"), ("HD", "tied"), ("PKG", "tied"), ("HD", "perterm")]


@pytest.mark.parametrize("case", CASES)
def test_V1_adjoint_gradient_vs_central_differences(sectors, case):
    """Plan V1: 5 random angle vectors per lattice and sector, every component, step 1e-5, max abs diff <= 1e-7.
    The 5 vectors cycle through the (order, mode) combinations and the start kinds of the sector, L = 2."""
    sec = sectors[case]
    rng = np.random.default_rng(TEST_SEED + 200 + 10 * case[0] + case[1])
    starts = _starts(sec)
    worst = 0.0
    for i in range(5):
        order, mode = COMBOS[i]
        ans = HA.Ansatz(sec, order, mode, 2, starts[i % len(starts)])
        x = rng.uniform(-0.5, 0.5, ans.n_params)
        if ans.start.n_extra:
            x[-1] = rng.uniform(-1.0, 1.0)
        E, g = ans.energy_grad(x)
        assert abs(E - ans.energy(x)) <= 1e-12
        fd = np.empty(ans.n_params)
        for q in range(ans.n_params):
            e = np.zeros(ans.n_params)
            e[q] = FD_STEP
            fd[q] = (ans.energy(x + e) - ans.energy(x - e)) / (2 * FD_STEP)
        worst = max(worst, float(np.abs(fd - g).max()))
    MEASURED[f"V1_2x{case[0]}_2B{case[1]}"] = worst
    assert worst <= V1_TOL, worst


# ------------------------------------------------------------------------------------------------ states
@pytest.mark.parametrize("case", CASES)
def test_states_normalised_in_sector_and_variational(sectors, case):
    sec = sectors[case]
    rng = np.random.default_rng(TEST_SEED + 300 + 10 * case[0] + case[1])
    for st in _starts(sec):
        ans = HA.Ansatz(sec, "HPD", "tied", 3, st)
        x = rng.uniform(-2, 2, ans.n_params)
        psi = ans.state(x)
        assert abs(np.linalg.norm(psi) - 1.0) <= 1e-12
        assert ans.energy(x) >= sec.E[0] - 1e-9


@pytest.mark.parametrize("Lx", [3, 4])
def test_B1_start_orbits_follow_lattice_symmetry(sectors, Lx):
    sec = sectors[(Lx, 2)]
    smap = sec.symmetry_site_map()
    orbits = sec.b1_pairs()
    assert sorted(r for o in orbits for r in o) == sorted(sec.refs)
    for o in orbits:
        sites = [sec.diquark_site(r) for r in o]
        assert sorted(smap[s] for s in sites) == sorted(sites)
    # the symmetry is a symmetry of H in the sector: the symmetric start energies of +-s are a real comparison only
    # if the two signed combinations are orthogonal
    pats = [(1,), (-1,)] if Lx == 3 else [(1, 1), (-1, -1)]
    a, b = (sec.sym_start(p).u1 for p in pats)
    assert abs(np.dot(a, b)) <= 1e-15
    for st in _starts(sec):
        v, d = st.vec(np.array([0.37]) if st.n_extra else np.zeros(0), sec.dim)
        assert abs(np.linalg.norm(v) - 1.0) <= 1e-15
        if d is not None:
            assert abs(np.vdot(v, d)) <= 1e-15


def test_seed_formula_and_warm_start_layout(sectors):
    sec = sectors[(3, 2)]
    st = sec.sym_start((1,))
    ans = HA.Ansatz(sec, "HPD", "tied", 2, st)
    assert HA.seed_for(3, 2, "HPD", "tied", 2, 5) == 20261202 + 300000 + 20000 + 0 + 200 + 5
    prev = np.arange(4, dtype=float)                      # L=1 tied: 3 angles + start angle
    pts = HA.initial_points(ans, 3, 2, [0, 8], prev_best=prev)
    (s0, k0, _, x0), (s8, k8, _, x8) = pts
    assert (s0, k0, s8, k8) == (0, "random", 8, "warm")
    assert x0[-1] == st.default_extra()[0] and np.all(np.abs(x0[:-1]) <= 0.5)
    assert np.array_equal(x8[:3], prev[:3]) and x8[-1] == prev[-1] and np.all(np.abs(x8[3:6]) <= 0.05)


def test_probe_comparison_2x3():
    """H1 done-check at 2x3 (tied HPD, L <= 3): best energy not above the probe's by more than 1e-6."""
    import h_probe_check as PC
    rows = PC.check(3, log=lambda *a: None)
    assert rows and all(r["pass"] for r in rows), [(r["L"], r["engine_minus_probe"]) for r in rows]
