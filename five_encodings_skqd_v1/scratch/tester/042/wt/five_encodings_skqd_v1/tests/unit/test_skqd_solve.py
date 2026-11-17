"""Plan 003 step 5.3: fenc.skqd_run.subspace / solve (dense route)."""
import numpy as np
import pytest

import fenc.ks as ks
from fenc import skqd_run
from fenc.codecs import get_codec
from fenc.params import POINTS


def _refs(Lx, twoB):
    return [int(r) for r in ks.coarse_states(Lx, 4.0, twoB)[0]]


def test_subspace_counts_and_union_2x2():
    c = get_codec("spinnet", 2)
    refs = _refs(2, 0)
    k0 = int(c.encode(int(ks.model(2).basis.sector(0)[3]))[0][0])
    other = int(c.encode(int(ks.model(2).basis.sector(2)[0]))[0][0])          # a codeword of another sector
    idx, info = skqd_run.subspace("spinnet", 2, {k0: 5, other: 7}, 0, refs)
    assert idx.dtype == np.int64 and list(idx) == sorted(idx) and set(refs) <= set(idx) and int(ks.model(2).basis.sector(0)[3]) in idx
    assert info["shots"] == 12 and info["strings"] == 2 and info["accepted"] + sum(info["rejected"].values()) == 12
    assert info["rejected"]["sector"] == 7 and set(info["rejected"]) == set(c.reasons)


@pytest.mark.parametrize("name", ("twelve", "spinnet", "lsh"))
def test_subspace_without_shots_is_the_references(name):
    refs = _refs(2, 2)
    idx, info = skqd_run.subspace(name, 2, {}, 2, refs)
    assert list(idx) == sorted(refs) and info["shots"] == info["accepted"] == info["strings"] == 0


def test_solve_single_index_and_keys():
    refs = _refs(2, 0)
    out = skqd_run.solve(2, 4.0, 0, [refs[0]])
    assert out["size"] == 1 and out["kato_temple"] == [out["ER"], out["ER"]] and out["variational_ok"]   # alpha = inf: the package rule is True
    need = {"ER", "E0", "E1", "error", "size", "dim", "recall", "captured_weight", "false_positives", "exact_support_size", "rH",
            "weinstein", "kato_temple", "variational_ok", "weinstein_contains_E0", "gap_assumption_holds", "indices_sha256"}
    assert need <= set(out)
    import json
    json.dumps(out)
    # the diagonal element of the reference configuration: ER = <r|H|r>, residual = norm of the off-diagonal column
    H = ks.model(2).H(4.0, POINTS[4.0])
    col = H[:, refs[0]].toarray().ravel()
    assert abs(out["ER"] - col[refs[0]].real) <= 1e-12
    col[refs[0]] = 0
    assert abs(out["rH"] - np.linalg.norm(col)) <= 1e-12


def test_solve_is_order_and_duplicate_independent_and_refuses_bad_input():
    sec = [int(i) for i in ks.model(3).basis.sector(0)]
    pick = sec[5:60]
    a = skqd_run.solve(3, 4.0, 0, pick)
    b = skqd_run.solve(3, 4.0, 0, pick[::-1] + pick[:7])
    assert a == b
    for bad in ([], [-1], [ks.model(3).basis.dim], [sec[0], int(ks.model(3).basis.sector(2)[0])]):
        with pytest.raises(ValueError):
            skqd_run.solve(3, 4.0, 0, bad)


def test_subset_route_equals_the_full_eigh_of_the_package():
    """E_R, r_H, the second Ritz value (Kato-Temple) of the subset route against skqd.skqd.ritz/certify on random blocks."""
    from skqd.skqd import certify, ritz
    rng = np.random.default_rng(3)
    H = ks.model(3).H(4.0, POINTS[4.0])
    sec = np.asarray(ks.model(3).basis.sector(0))
    for n in (30, 200, 500):
        B = np.sort(rng.choice(sec, n, replace=False))
        out, res = skqd_run.solve(3, 4.0, 0, B), ritz(H, B)
        assert abs(out["ER"] - res.ER) <= 1e-12 and abs(out["rH"] - res.rH) <= 1e-10
        kt = certify(res).kato_temple
        assert (kt is None) == (out["kato_temple"] is None)
        if kt is not None:
            assert abs(out["kato_temple"][0] - kt[0]) <= 1e-10 and out["kato_temple"][1] == out["ER"]


def test_degenerate_lowest_value_uses_the_packages_vector():
    """Three symmetry-related references at 2x3, B = 1: the lowest Ritz value is triply degenerate; r_H must be the package's
    (numpy.linalg.eigh column 0), not whatever vector another LAPACK driver picks."""
    from skqd.skqd import ritz
    refs = _refs(3, 2)
    out = skqd_run.solve(3, 4.0, 2, refs)
    res = ritz(ks.model(3).H(4.0, POINTS[4.0]), refs)
    assert res.energies[1] - res.energies[0] < 1e-12
    assert abs(out["rH"] - res.rH) <= 1e-12 and abs(out["ER"] - res.ER) <= 1e-12


def test_whole_sector_recall_and_weights():
    sec = [int(i) for i in ks.model(3).basis.sector(2)]
    out = skqd_run.solve(3, 2.0, 2, sec)
    assert out["recall"] == 1.0 and out["rH"] <= 1e-10 and abs(out["error"]) <= 1e-10 and out["gap_assumption_holds"] is True
    assert out["weinstein_contains_E0"] is True and abs(out["captured_weight"] - 1.0) <= 1e-10


# ---- plan 003 step 5.4: sparse route and run_cell -----------------------------------------------------------------------
def test_route_choice_and_validation():
    sec = [int(i) for i in ks.model(3).basis.sector(0)]
    assert skqd_run.solve(3, 4.0, 0, sec[:50])["route"] == "dense"
    assert skqd_run.solve(3, 4.0, 0, sec[:50], route="sparse")["route"] == "sparse"
    assert skqd_run.DENSE_MAX == 4000
    with pytest.raises(ValueError):
        skqd_run.solve(3, 4.0, 0, sec[:50], route="lanczos")


def test_sparse_equals_dense_small_blocks():
    rng = np.random.default_rng(8)
    sec = np.asarray(ks.model(3).basis.sector(0))
    for n in (60, 300, 677):
        B = np.sort(rng.choice(sec, n, replace=False))
        d, s = skqd_run.solve(3, 4.0, 0, B, route="dense"), skqd_run.solve(3, 4.0, 0, B, route="sparse")
        assert s["route"] == "sparse" and d["route"] == "dense"
        assert abs(d["ER"] - s["ER"]) <= 1e-10 and abs(d["rH"] - s["rH"]) <= 1e-8
        assert d["indices_sha256"] == s["indices_sha256"] and d["recall"] == s["recall"]
        if d["kato_temple"] is not None:
            assert abs(d["kato_temple"][0] - s["kato_temple"][0]) <= 1e-8


def test_sparse_degenerate_lowest_uses_the_packages_vector():
    import scipy.sparse as sp
    h = sp.diags([-3.0, -3.0, -3.0, 1.0, 2.0] + [3.0] * 55).tocsr()           # triply degenerate lowest value
    w, v, deg = skqd_run._lowest_two_sparse(h)
    wf, vf = np.linalg.eigh(h.toarray())
    assert deg is True and np.allclose(w, wf[:2], atol=1e-12) and np.array_equal(v, vf[:, 0])
    h2 = sp.diags([-3.0, -1.0, 1.0] + [3.0] * 57).tocsr()
    w, v, deg = skqd_run._lowest_two_sparse(h2)
    assert deg is False and np.allclose(w, [-3.0, -1.0], atol=1e-12)


def test_sparse_matches_dense_on_a_2x4_subspace_above_4000():
    """Plan 003 step 5.4 / T19: 4000 < |B| < 6000 at 2x4: E_R to 1e-10, r_H to 1e-8 (about 25 s: the dense side)."""
    sec = np.asarray(ks.model(4).basis.sector(2))
    B = np.sort(np.random.default_rng(11).choice(sec, 4100, replace=False))
    d = skqd_run.solve(4, 4.0, 2, B, route="dense")
    s = skqd_run.solve(4, 4.0, 2, B)                                     # automatic: sparse
    assert s["route"] == "sparse" and d["route"] == "dense" and s["size"] == 4100
    assert abs(d["ER"] - s["ER"]) <= 1e-10 and abs(d["rH"] - s["rH"]) <= 1e-8
    assert abs(d["kato_temple"][0] - s["kato_temple"][0]) <= 1e-8 and d["recall"] == s["recall"]


def test_run_cell_record_determinism_and_keep():
    import json
    a = skqd_run.run_cell("spinnet", 2, 4.0, 0, 50, 7)
    b = skqd_run.run_cell("spinnet", 2, 4.0, 0, 50, 7, keep=True)
    assert "indices" not in a and np.array_equal(b["indices"], np.sort(b["indices"])) and b["indices"].dtype == np.int64
    json.dumps(a)
    assert {k: v for k, v in b.items() if k != "indices"} == a                    # same (seed, shots, c) -> same record
    assert a["n_circuits"] == 20 and a["shots_total"] == 1000 == a["accepted"] and a["m"] == 0.75 and a["route"] == "dense"
    assert a["strings"] <= 1000 and a["size"] == len(b["indices"])
    assert skqd_run.run_cell("spinnet", 2, 4.0, 0, 50, 8)["indices_sha256"] != "" and sum(a["rejected"].values()) == 0


def test_run_cell_merges_circuit_streams():
    """The merged counts are exactly the sum of sample() over c with circuit_rng(seed, shots, c)."""
    refs, states = skqd_run._states(2, 4.0, 2, 0.75)
    merged = {}
    for c, psi in enumerate(states):
        for k, n in skqd_run.sample("lsh", 2, psi, 40, skqd_run.circuit_rng(5, 40, c)).items():
            merged[k] = merged.get(k, 0) + n
    idx, info = skqd_run.subspace("lsh", 2, merged, 2, refs)
    out = skqd_run.run_cell("lsh", 2, 4.0, 2, 40, 5, keep=True)
    assert np.array_equal(out["indices"], idx) and out["strings"] == info["strings"] == len(merged) and out["n_circuits"] == 8


def test_degenerate_ceiling_is_above_the_dense_switch():
    assert skqd_run.DEGENERATE_DENSE_MAX >= skqd_run.DENSE_MAX == 4000


def test_sparse_degenerate_fallback_is_refused_above_the_ceiling(monkeypatch):
    import scipy.sparse as sp
    h = sp.diags([-3.0, -3.0, -3.0] + [1.0] * 57).tocsr()                     # degenerate lowest value, n = 60
    monkeypatch.setattr(skqd_run, "DEGENERATE_DENSE_MAX", 50)
    with pytest.raises(ValueError, match="refused above 50"):
        skqd_run._lowest_two_sparse(h)
    monkeypatch.setattr(skqd_run, "DEGENERATE_DENSE_MAX", 60)                  # at the ceiling it is still allowed
    assert skqd_run._lowest_two_sparse(h)[2] is True
