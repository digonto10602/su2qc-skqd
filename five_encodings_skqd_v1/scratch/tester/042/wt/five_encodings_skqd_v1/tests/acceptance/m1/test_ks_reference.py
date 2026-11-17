"""M1 -- Kogut-Susskind references through the package (read-only), plan prompts/002 section 5 (M1).

Interface under test (module `fenc.ks`, plan section 4.1):
    model(Lx) -> skqd.exact.Model
    reference(Lx, g2, twoB, m=None) -> dict(dim, energies[6], E0, emax, W, dt)
    group_names(Lx) -> ["diag", "hop0", ..., "plaq0", ...]
    groups(Lx, g2, m=None) -> list of scipy.sparse matrices in that order
    step(Lx, g2, psi, theta, m=None) -> prod_gamma exp(-i theta H_gamma) psi   (first group acts first)
    coarse_states(Lx, g2, twoB, m=None, kmax=4) -> (refs, {(ref, k): vector})
    full_space_check(Lx=2) -> dict(dim_kernel, sector_dims, max_term_deviation, max_gauss)
Tolerances: plan section 7 (T1-T3).
"""
import numpy as np
import pytest
import scipy.linalg as sla
import scipy.sparse as sp

from conftest import LATTICES, POINTS, TOL_EXACT, fenc, skqd_model, stored_references

SECTOR_DIMS = {2: {0: 38, 2: 20}, 3: {0: 677, 2: 426}, 4: {0: 12843, 2: 8934}}    # manual Table 2 = data/references.json


def _key(Lx, g2, twoB):
    return f"2x{Lx}|g2={g2}|2B={twoB}"


STORED = [(Lx, g2, twoB) for Lx in LATTICES for g2, _ in POINTS for twoB in (0, 2)
          if _key(Lx, g2, twoB) in stored_references()["references"]]


def test_M1_R0_stored_cells_present():
    """The six (lattice, sector) cells at g^2 = 4 and the two 2x3 cells at g^2 = 2 exist in data/references.json."""
    assert len(STORED) == 8
    for Lx in LATTICES:
        for twoB in (0, 2):
            assert (Lx, 4.0, twoB) in STORED


@pytest.mark.parametrize("Lx,g2,twoB", STORED)
def test_M1_R1_dims_and_energies_equal_references(Lx, g2, twoB):
    ref = stored_references()["references"][_key(Lx, g2, twoB)]
    assert abs(ref["m"] - dict(POINTS)[g2]) < 1e-15
    got = fenc("ks").reference(Lx, g2, twoB)
    assert got["dim"] == ref["dim"] == SECTOR_DIMS[Lx][twoB]
    assert np.max(np.abs(np.asarray(got["energies"][:6]) - np.asarray(ref["energies"][:6]))) <= TOL_EXACT
    assert abs(got["E0"] - ref["energies"][0]) <= TOL_EXACT
    assert abs(got["W"] - ref["W"]) <= 1e-8 and abs(got["dt"] - ref["dt"]) <= 1e-9
    assert abs(got["dt"] - np.pi / got["W"]) <= 1e-14


def test_M1_R2_second_coupling_point():
    """g^2 = 2 on the parameter line m = 3 g^2/16 = 0.375: the stored 2x2 truncation value and the stored 2x4 baryon mass."""
    st = stored_references()
    ks = fenc("ks")
    assert abs(ks.reference(2, 2.0, 0)["E0"] - st["truncation_2x2"]["2.0"]["E0_half"]) <= TOL_EXACT
    mb = ks.reference(4, 2.0, 2)["E0"] - ks.reference(4, 2.0, 0)["E0"]
    assert abs(mb - st["derived"]["2x4|g2=2.0"]["MB"]) <= 2 * TOL_EXACT
    mb4 = ks.reference(4, 4.0, 2)["E0"] - ks.reference(4, 4.0, 0)["E0"]
    assert abs(mb4 - st["derived"]["2x4|g2=4.0"]["MB"]) <= 2 * TOL_EXACT


@pytest.mark.parametrize("Lx", LATTICES)
def test_M1_G1_groups_are_the_package_term_groups(Lx):
    """Same objects as skqd.krylov.term_groups: order diag, hop_0.., plaq_0..; their sum is H; H is Hermitian and
    conserves baryon number."""
    from skqd.krylov import term_groups
    ks = fenc("ks"); M = skqd_model(Lx)
    names = ks.group_names(Lx)
    assert names == ["diag"] + [f"hop{l}" for l in range(M.lat.n_links)] + [f"plaq{p}" for p in range(len(M.lat.plaquettes))]
    assert M.lat.n_links == 3 * Lx - 2 and len(M.lat.plaquettes) == Lx - 1 and M.lat.n_sites == 2 * Lx
    for g2, m in POINTS:
        mine = ks.groups(Lx, g2)
        pkg = term_groups(M.terms, g2, m)
        assert len(mine) == len(pkg) == len(names)
        for a, b in zip(mine, pkg):
            d = sp.csr_matrix(a) - b
            assert (abs(d).max() if d.nnz else 0.0) <= 1e-14
        H = sum(sp.csr_matrix(a) for a in mine)
        d = H - M.H(g2, m)
        assert (abs(d).max() if d.nnz else 0.0) <= 1e-12
        d = H - H.conj().T
        assert (abs(d).max() if d.nnz else 0.0) <= 1e-13
        Hc = H.tocoo()
        assert np.all(M.basis.twoB[Hc.row] == M.basis.twoB[Hc.col])


@pytest.mark.parametrize("Lx", (2, 3))
def test_M1_S1_step_equals_dense_product_formula(Lx):
    """fenc.ks.step against an independent dense evaluation: prod_gamma expm(-i theta H_gamma) on the B = 0 and B = 1
    blocks (dense scipy.linalg.expm), first group acting first, at theta = dt and 3 dt."""
    ks = fenc("ks"); M = skqd_model(Lx)
    g2, m = POINTS[0]
    rng = np.random.default_rng(20261116)
    for twoB in (0, 2):
        idx = M.basis.sector(twoB)
        dt = float(ks.reference(Lx, g2, twoB)["dt"])
        v = rng.standard_normal(len(idx)) + 1j * rng.standard_normal(len(idx))
        v /= np.linalg.norm(v)
        psi = np.zeros(M.basis.dim, dtype=complex); psi[idx] = v
        for theta in (dt, 3 * dt):
            ref = v.copy()
            for G in ks.groups(Lx, g2):
                ref = sla.expm(-1j * theta * sp.csr_matrix(G)[idx][:, idx].toarray()) @ ref
            out = np.asarray(ks.step(Lx, g2, psi, theta))
            assert np.linalg.norm(out[idx] - ref) <= 1e-11
            assert abs(np.linalg.norm(out) - 1.0) <= 1e-12
            rest = np.ones(M.basis.dim, dtype=bool); rest[idx] = False
            assert np.linalg.norm(out[rest]) <= 1e-13


@pytest.mark.parametrize("Lx", LATTICES)
def test_M1_K1_coarse_states_are_the_package_family(Lx):
    """Multi-reference coarse single-step family (manual Step 4.3 b): references of skqd.krylov.references, k = 1..4,
    state (ref, k) = step(e_ref, k dt); 20/8 circuits at 2x2, 32/12 at 2x3, 44/16 at 2x4 for B = 0 / B = 1."""
    from skqd.krylov import apply_groups, basis_vector, references, term_groups
    ks = fenc("ks"); M = skqd_model(Lx)
    g2, m = POINTS[0]
    n_expected = {0: 4 * (1 + M.lat.n_links), 2: 4 * Lx}
    for twoB in (0, 2):
        refs, states = ks.coarse_states(Lx, g2, twoB)
        assert list(refs) == list(references(M.basis, twoB))
        assert len(states) == n_expected[twoB] and set(states) == {(r, k) for r in refs for k in (1, 2, 3, 4)}
        dt = float(ks.reference(Lx, g2, twoB)["dt"])
        groups = term_groups(M.terms, g2, m)
        for (r, k) in [(refs[0], 1), (refs[-1], 4)]:
            want = apply_groups(groups, basis_vector(M.basis.dim, int(r)), k * dt)
            assert np.linalg.norm(np.asarray(states[(r, k)]) - want) <= 1e-12


@pytest.mark.slow
def test_M1_F1_full_space_route_at_2x2():
    """(slow: about 7 minutes with the package's FullSpace routines.)  Second, independent route (skqd.fullspace.FullSpace, the un-gauge-fixed 5^4 * 4^4 space): the Gauss-law kernel has
    dimension 82 with the sector split 2/20/38/20/2, the dressed states are annihilated by every Gauss generator, and
    they reproduce the term matrices -- the statement the 12-qubit encoding rests on."""
    out = fenc("ks").full_space_check(2)
    assert out["dim_kernel"] == 82
    assert {int(k): int(v) for k, v in out["sector_dims"].items()} == {-4: 2, -2: 20, 0: 38, 2: 20, 4: 2}
    assert out["max_gauss"] <= 1e-12
    assert out["max_term_deviation"] <= 1e-12
