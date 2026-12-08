"""Unit tests of the covering choice of src/hc_assemble.py (synthetic costs on the real case keys)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import hc_assemble as A  # noqa: E402
import hc_units as U  # noqa: E402


def _single_term_costs(task, Lx, cost=10):
    out = {}
    for c in U.task_cases(task, Lx):
        if len(c.factors) == 1:
            out[c.key] = [cost, 5, 3]
    return out


def test_pieces_are_cases_and_pair_is_preferred():
    Lx, V = 3, "HPD"
    fac = A.unit_factors(Lx, V, "U2")
    keys = {c.key for c in U.task_cases("dupflux-bulk", Lx)}
    costs = _single_term_costs("dupflux-bulk", Lx)
    pair = A.piece_key(Lx, fac[len(fac) // 2 - 1:len(fac) // 2 + 1])      # the layer-boundary pair diag|hop0
    assert pair in keys
    costs[pair] = [15, 9, 6]                                                # cheaper than two single terms (20)
    cov = A.coverings(Lx, fac, costs)
    assert cov and all(p[2] in keys for c in cov for p in c["pieces"])
    assert cov[0]["n_2q"] == 10 * (len(fac) - 2) + 15
    assert any(p[2] == pair for p in cov[0]["pieces"])
    assert [c["n_2q"] for c in cov] == sorted(c["n_2q"] for c in cov) and len(cov) <= A.K_COVERINGS


def test_start_piece_and_missing_piece():
    Lx, V = 3, "HPD"
    fac = A.unit_factors(Lx, V, "U3")
    costs = _single_term_costs("dupflux-bulk", Lx)
    skeys = {c.key for c in U.task_cases("dupflux-start", Lx)}
    k0 = A.piece_key(Lx, [], "B0")
    k2 = A.piece_key(Lx, fac[:2], "B0")
    assert k0 in skeys and k2 in skeys
    costs[k0] = [4, 1, 1]
    costs[k2] = [12, 1, 1]                                                  # start + 2 terms for 12 instead of 24
    cov = A.coverings(Lx, fac, costs, start="B0")
    assert cov[0]["pieces"][0] == (0, 2, k2) and cov[0]["n_2q"] == 12 + 10 * (len(fac) - 2)
    del costs[A.piece_key(Lx, fac[-1:])]
    assert A.coverings(Lx, fac, costs, start="B0") == []


def test_assembly_job_relabels_angles():
    import hc_evaluate as E
    units = {u["id"]: u for u in A.unit_cases("dupflux")}
    u2 = units["U2 2x3 HPD"]["case"]
    m = len(U.layer_seq(3, "HPD"))
    lay = A.piece_key(3, u2.factors[:m])
    spec = {"pieces": [{"task": "dupflux-bulk", "case": lay, "lo": 0, "hi": m, "start": False, "chain": []},
                       {"task": "dupflux-bulk", "case": lay, "lo": m, "hi": 2 * m, "start": False, "chain": []}],
            "passes": []}
    ang = U.angle_set(u2, 0)
    j = E.assembly_job({"case": u2.key, "tag": "t", "signs": [], "angles": ang}, u2, spec)
    assert j["pieces"][1]["angles"] == {k.replace("L2:", "L1:"): v for k, v in ang.items() if k.startswith("L2:")}
    u4 = units["U4 2x3 B1 HD L=2"]["case"]
    mh = len(U.layer_seq(3, "HD"))
    st = A.piece_key(3, u4.factors[:mh], "B1")
    spec4 = {"pieces": [{"task": "dupflux-start", "case": st, "lo": 0, "hi": mh, "start": True, "chain": []},
                        {"task": "dupflux-bulk", "case": A.piece_key(3, u4.factors[mh:]), "lo": mh, "hi": 2 * mh,
                         "start": False, "chain": []}], "passes": []}
    a4 = U.angle_set(u4, 0)
    j4 = E.assembly_job({"case": u4.key, "tag": "t", "signs": [1], "angles": a4}, u4, spec4)
    assert j4["pieces"][0]["angles"]["a"] == a4["a"] and j4["pieces"][0]["signs"] == [1]
    assert j4["pieces"][1]["signs"] == [] and "a" not in j4["pieces"][1]["angles"]
    assert len([u for u in A.unit_cases("spinnet")]) == 2 * (4 + 2 * 2 * 3)


def test_assembly_passes_never_see_gphase_and_total_phase_is_kept():
    import hc_evaluate as E

    def crashy(ir):                                    # reads qs[-1] of every gate, like find_blocks
        for g in ir:
            _ = g[1][-1]
        return ir + [("gphase", [], 0.25)]             # a pass may itself emit a gphase

    def second(ir):
        for g in ir:
            _ = g[1][-1]
        return [g for g in ir if g[0] != "x"]

    ir = [("gphase", [], 0.5), ("h", [0], None), ("gphase", [], -0.125), ("cx", [0, 1], None), ("x", [1], None)]
    out = E.apply_passes_keeping_gphase(ir, [crashy, second])
    assert [g[0] for g in out] == ["h", "cx", "gphase"] and out[-1] == ("gphase", [], 0.5 - 0.125 + 0.25)
    assert sum(1 for g in out if g[0] == "gphase") == 1
    assert E.cost_key(E.counts(out)) == E.cost_key(E.counts([g for g in ir if g[0] not in ('gphase', 'x')]))
    # no gphase anywhere: nothing appended; no rewrites: untouched
    assert E.apply_passes_keeping_gphase([("h", [0], None)], [lambda x: x]) == [("h", [0], None)]
    assert E.apply_passes_keeping_gphase(ir, []) == ir


def test_assembly_gphase_total_is_exact():
    import hc_evaluate as E
    ir = [("gphase", [], 0.7), ("rz", [0], 0.3), ("gphase", [], 0.2)]
    out = E.apply_passes_keeping_gphase(ir, [lambda x: x, lambda x: x])
    assert out == [("rz", [0], 0.3), ("gphase", [], 0.7 + 0.2)]
