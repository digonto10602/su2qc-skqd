"""Workstream HC, step HC8: scripts/hc_verify_frozen.py (physics checks P1-P5 of the frozen family hc_v1).

Fast checks only (no circuit build): the certified bounds of P1-P3 hold on random examples; the P4 angle-set patch
reaches every set the evaluator derives, restores hc_units afterwards, and its seeds are disjoint from the plan's
rule; the P1-P3 circuit list covers every frozen start-exact circuit with an H2 case; the P5 IR rewrite and the
native worker; merge reports INCOMPLETE (exit 1) on an empty parts folder."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import numpy as np
import pytest
import scipy.sparse as sp

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_circuits as HCC                                         # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402
import hc_verify_frozen as V                                      # noqa: E402

SCRIPT = STUDY / "scripts" / "hc_verify_frozen.py"
PY = sys.executable


def _herm(n, rng, density=0.2):
    a = sp.random(n, n, density=density, random_state=rng, dtype=complex, data_rvs=lambda k: rng.normal(size=k)
                  + 1j * rng.normal(size=k)).tocsr()
    return ((a + a.getH()) * 0.5).tocsr()


@pytest.mark.parametrize("seed", range(6))
def test_bounds_hold_on_random_perturbations(seed):
    """For u (the 'exact' projected state) and v = u + e with ||e|| <= B: E, F0, weight of u lie within the bounds
    state_metrics computes from v alone."""
    rng = np.random.default_rng(1000 + seed)
    n = 40
    H = _herm(n, rng)
    g = rng.normal(size=n) + 1j * rng.normal(size=n)
    g /= np.linalg.norm(g)
    u = rng.normal(size=n) + 1j * rng.normal(size=n)
    u *= (1.0 - 10.0 ** -rng.uniform(2, 6)) / np.linalg.norm(u)          # weight slightly below 1
    for B in (1e-2, 1e-4, 1e-7):
        e = rng.normal(size=n) + 1j * rng.normal(size=n)
        e *= B * rng.uniform(0.2, 1.0) / np.linalg.norm(e)
        v = u + e
        m = V.state_metrics(v, H, g, u, B)
        uh = u / np.linalg.norm(u)
        E_u = float(np.vdot(uh, H @ uh).real)
        F_u = float(abs(np.vdot(g, uh)) ** 2)
        assert abs(E_u - m["E"]) <= m["E_bound_variance"] * (1 + 1e-9) + 1e-14
        assert abs(E_u - m["E"]) <= m["E_bound_crude_v8"] * (1 + 1e-9) + 1e-14
        assert abs(F_u - m["F0"]) <= m["F0_bound"] * (1 + 1e-9) + 1e-14
        assert float(np.vdot(u, u).real) >= (1.0 - m["one_minus_weight_conservative"]) - 1e-14
        if B <= 1e-4:
            assert m["E_bound_variance"] <= m["E_bound_crude_v8"]


def test_variance_bound_is_tight_to_first_order():
    """Along e = t (H - E) bhat / sigma the energy changes by 2 sigma t to first order: the bound is not loose."""
    rng = np.random.default_rng(7)
    n = 30
    H = _herm(n, rng, 0.3)
    v = rng.normal(size=n) + 1j * rng.normal(size=n)
    v /= np.linalg.norm(v)
    m = V.state_metrics(v, H, v, v, 0.0)
    d = (H @ v - m["E"] * v)
    d /= np.linalg.norm(d)
    t = 1e-6
    w = v + t * d
    w /= np.linalg.norm(w)
    dE = float(np.vdot(w, H @ w).real) - m["E"]
    assert abs(dE - 2 * m["sigma_E"] * t) <= 1e-3 * 2 * m["sigma_E"] * t


def test_fresh_angles_patch_reaches_derived_sets_and_restores():
    case = U.get_case("spinnet-start", "2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag")
    orig = U.angle_set
    n_orig = dict(U.N_RANDOM_SETS)
    old0 = U.angle_set(case, 0)
    with V.fresh_angles():
        assert U.N_RANDOM_SETS["full"] == V.P4_N_SETS
        s0 = U.angle_set(case, 0)
        assert s0["_seed"] == V.P4_SEED_BASE + 100000 * case.Lx + 1000 * case.index
        x3, _ = U.x3_quads(case, "continued")
        assert all(x3["x"][k] == s0[k] for k in case.labels) and x3["x"]["a"] == s0["a"]
        sets = E.x1_sets_for(case, "full", list(range(V.P4_N_SETS)))
        assert [si for si, _ in sets][:V.P4_N_SETS] == list(range(V.P4_N_SETS))
        assert sets[0][1]["_seed"] == s0["_seed"]
        cov = E.coverage(case, U.N_RANDOM_SETS["full"])
        assert cov["sets"][:V.P4_N_SETS] == list(range(V.P4_N_SETS))
    assert U.angle_set is orig and U.N_RANDOM_SETS == n_orig
    assert U.angle_set(case, 0) == old0
    assert all(abs(old0[k] - s0[k]) > 0 for k in case.labels)


def test_p4_seed_rule_disjoint_from_plan_rule():
    cases = [c for t in U.TASKS for Lx in U.LATTICES for c in U.task_cases(t, Lx) + U.unit_extra_cases(t, Lx)]
    old = {U.angle_set(c, si)["_seed"] for c in cases for si in range(U.MAX_SETS)}
    new = {V.p4_angle_set(c, si)["_seed"] for c in cases for si in range(U.MAX_SETS)}
    assert not old & new
    assert min(new) > max(old)


def test_phys_units_cover_every_frozen_start_circuit():
    units = V.phys_units()
    expect = 0
    for enc in U.ENCODINGS:
        for Lx in U.LATTICES:
            for cs in HCC.header(enc, Lx)["cases"].values():
                if cs["unit"] in ("U3", "U4"):
                    expect += len(cs["sign_patterns"])
    assert len(units) == expect
    assert len({u["id"] for u in units}) == len(units)
    for u in units:
        c = json.loads((STUDY / "results" / "h" / "noiseless" / f"{u['h2_case']}.json").read_text())
        assert c["order"] == u["variant"] and c["mode"] == "tied" and int(c["twoB"]) == u["twoB"]
        assert str(u["L"]) in c["levels"]
        if u["twoB"] == 2:
            assert [int(s) for s in c["spec"]["start"][1]] == u["signs"]


def test_native_ir_rewrite():
    ir = [("cz", [0, 1], None), ("cx", [1, 2], None), ("rzz", [0, 2], 0.3), ("gphase", [], 0.1)]
    out = V.native_ir(ir)
    assert out[0] == ("cp", [0, 1], np.pi)
    assert out[1:] == [(nm, list(qs), p) for nm, qs, p in ir[1:]]
    with pytest.raises(ValueError):
        V.native_ir([("s", [0], None)])


@pytest.mark.skipif(not os.path.exists(V.QUANTINUUM_PY), reason="pytket interpreter not installed")
def test_p5_worker_counts_two_qubit_gates(tmp_path):
    ir = [("h", [0], None), ("cx", [0, 1], None), ("cz", [1, 2], None), ("rzz", [0, 2], 0.37),
          ("cp", [2, 0], 0.5), ("unitary", [1], np.array([[0, 1], [1, 0]], complex)), ("gphase", [], 0.2)]
    payload = [{"id": "t", "n": 3, "ir": E.ir_to_json(V.native_ir(ir)), "ir_n_2q": E.counts(ir)["n_2q"]}]
    fi, fo = tmp_path / "in.json", tmp_path / "out.json"
    fi.write_text(json.dumps(payload))
    subprocess.run([V.QUANTINUUM_PY, str(SCRIPT), "p5-worker", str(fi), str(fo)], check=True)
    res = json.loads(fo.read_text())
    assert res["circuits"][0]["native"]["n_zz"] == E.counts(ir)["n_2q"] == 4


def test_merge_on_empty_parts_is_incomplete(tmp_path):
    env = {**os.environ, "HC_VERIFY_OUTD": str(tmp_path), "OMP_NUM_THREADS": "1"}
    r = subprocess.run([PY, str(SCRIPT), "merge"], env=env, capture_output=True, text=True)
    assert r.returncode == 1, r.stderr[-2000:]
    out = json.loads((tmp_path / "verify.json").read_text())
    assert out["status"] == "INCOMPLETE"
    assert all(out["checks"][k]["status"] == "INCOMPLETE" for k in ("P1", "P2", "P3", "P4", "P5"))


def test_owner_p4_subset_rule():
    """Owner decision 2026-12-15: every 2x3 unit case plus the cheapest 2x4 U1 and U4 case per encoding."""
    pr = V.p4_projection()
    by = {r["id"]: r["core_s"] for r in pr["per_case"]}
    sb = V.p4_subset(pr)
    fc = V.frozen_cases()
    assert set(sb["cases"]) >= {c[0] for c in fc if c[2] == 3}
    extra = [c for c in fc if c[0] in sb["cases"] and c[2] == 4]
    assert sorted((c[1], c[4]["unit"]) for c in extra) == [(e, u) for e in sorted(U.ENCODINGS) for u in ("U1", "U4")]
    for c in extra:
        same = [d for d in fc if d[1] == c[1] and d[2] == 4 and d[4]["unit"] == c[4]["unit"]]
        assert by[c[0]] == min(by[d[0]] for d in same)
    assert len(sb["cases"]) == len(set(sb["cases"]))
