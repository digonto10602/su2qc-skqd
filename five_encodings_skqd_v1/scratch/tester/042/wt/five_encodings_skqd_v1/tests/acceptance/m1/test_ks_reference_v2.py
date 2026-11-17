"""M1 additions of plan prompts/003 (section 6, change C2; audit 001 note N4): physics legs for the parts of M1 that
`test_ks_reference.py` only checks against the same package call that `fenc.ks` makes.

  R3  the stored first gaps Delta_0 = E_1 - E_0 (B = 0) of data/references.json["derived"] at 2x3 and 2x4, g^2 = 4 and 2
      -- the only stored check of the second level at 2x4, g^2 = 2;
  G2  the term groups assembled HERE from the package's raw term matrices (m M + g^2/2 E, hop_l, -W_P/(2 g^2)), not by
      skqd.krylov.term_groups / Terms.groups: normalisation, signs and order of the groups;
  K2  the coarse family against dense exponentials of those independently assembled groups (2x2).
Interface: `fenc.ks` (plan 002 section 4.1, unchanged).  Tolerances: plan 002 section 7 (T1, T3), restated in plan 003.
"""
import numpy as np
import pytest
import scipy.linalg as sla
import scipy.sparse as sp

from conftest import LATTICES, POINTS, TOL_EXACT, fenc, skqd_model, stored_references, term_list, term_operator


@pytest.mark.parametrize("Lx,g2", [(3, 4.0), (3, 2.0), (4, 4.0), (4, 2.0)])
def test_M1_R3_stored_first_gap(Lx, g2):
    """Delta_0 = E_1 - E_0 in the B = 0 sector equals the stored derived["2x<L>|g2=<g2>"]["D0"] (written by gate E3)."""
    want = stored_references()["derived"][f"2x{Lx}|g2={g2}"]["D0"]
    ref = fenc("ks").reference(Lx, g2, 0)
    assert abs((ref["energies"][1] - ref["energies"][0]) - want) <= 2 * TOL_EXACT
    assert abs(ref["energies"][0] - ref["E0"]) <= 1e-15


@pytest.mark.parametrize("Lx", LATTICES)
def test_M1_G2_groups_from_the_raw_term_matrices(Lx):
    """fenc.ks.groups(Lx, g2)[i] equals the i-th term operator assembled independently:
    diag = m M + (g^2/2) E;  hop_l = the hopping matrix of link l;  plaq_P = -(W_P + W_P^dag) / (2 g^2)."""
    ks = fenc("ks")
    names = ks.group_names(Lx)
    tl = term_list(Lx)
    assert names == ["diag" if k == "diag" else f"{k}{i}" for k, i in tl]
    for g2, m in POINTS:
        mine = ks.groups(Lx, g2)
        assert len(mine) == len(tl)
        for G, (kind, index) in zip(mine, tl):
            d = sp.csr_matrix(G) - sp.csr_matrix(term_operator(Lx, kind, index, g2, m))
            assert (abs(d).max() if d.nnz else 0.0) <= 1e-14, (Lx, g2, kind, index)


def test_M1_K2_coarse_states_against_dense_exponentials():
    """2x2, both parameter points, both sectors, every reference, k = 1..4:
    state (r, k) = prod_gamma expm(-i k dt H_gamma) e_r  with dense exponentials of the independently assembled groups
    (first group first) and dt = pi / W from an independent dense spectrum of their sum."""
    from skqd.krylov import references
    Lx = 2
    ks = fenc("ks"); M = skqd_model(Lx)
    for g2, m in POINTS:
        ops = [sp.csr_matrix(term_operator(Lx, kind, index, g2, m)).toarray() for kind, index in term_list(Lx)]
        H = sum(ops)
        for twoB in (0, 2):
            idx = np.asarray(M.basis.sector(twoB))
            w = np.linalg.eigvalsh(H[np.ix_(idx, idx)])
            dt = np.pi / (w[-1] - w[0])
            refs, states = ks.coarse_states(Lx, g2, twoB)
            assert [int(r) for r in refs] == [int(r) for r in references(M.basis, twoB)]
            assert abs(float(ks.reference(Lx, g2, twoB)["dt"]) - dt) <= 1e-12
            for r in refs:
                for k in (1, 2, 3, 4):
                    v = np.zeros(M.basis.dim, dtype=complex); v[int(r)] = 1.0
                    for O in ops:
                        v = sla.expm(-1j * k * dt * O) @ v
                    assert np.linalg.norm(np.asarray(states[(r, k)]) - v) <= 1e-11, (g2, twoB, int(r), k)
