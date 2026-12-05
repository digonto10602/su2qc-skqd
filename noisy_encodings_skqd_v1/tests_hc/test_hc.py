"""Unit tests of the HC1 evaluator pieces (plan notes/PLAN-HC-vqe-compression.md sections 2-3).

Fast checks only (no program build, no 2x4 simulation); the end-to-end checks are scripts/hc_selftest.py.
Run: OMP_NUM_THREADS=1 taskset -c 9 python -m pytest -q tests_hc
"""
from __future__ import annotations

import json
import os
import pathlib
import stat
import sys

import numpy as np
import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_archive as A                                            # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

GOOD_HEAD = '''"""test program

SUMMARY: test
WHY: test
"""
FAMILY = "fam"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:hop1"]
RULES = []
'''


# ------------------------------------------------------------------------------------------------ units
def test_canon_roundtrip_and_wrap():
    fac = [(0, "plaq1"), (0, "diag"), (1, "hop0"), (1, "hop1")]
    s = U.canon(fac)
    assert s == "plaq1>diag|hop0>hop1"
    assert U.parse_canon(s) == fac
    seq = U.layer_seq(3, "HPD")
    r = U.run_of(3, "HPD", len(seq) - 1, 2)
    assert r == [(0, "diag"), (1, seq[0])]


def test_aliases():
    assert U.expand_alias("pair:diag,hop0", 3, "operator") == ["diag|hop0"]
    assert U.expand_alias("layer:HPD", 3, "operator") == [">".join(U.layer_seq(3, "HPD"))]
    assert U.expand_alias("start+run:HD:2", 3, "start") == ["start+" + ">".join(U.layer_seq(3, "HD")[:2])]
    with pytest.raises(ValueError):
        U.expand_alias("start", 3, "operator")
    with pytest.raises(ValueError):
        U.expand_alias("pair:hop0,hop5", 3, "operator")          # not a run of either cyclic sequence
    assert len(U.expand_alias("term:*", 3, "operator")) == len(U.term_names(3))


def test_case_enumeration_and_seeds():
    for task in U.TASKS:
        cs = U.task_cases(task, 3)
        assert [c.index for c in cs] == list(range(len(cs)))
        assert len({c.key for c in cs}) == len(cs)
        assert U.task_cases(task, 3) is cs                      # cached, program independent
    c = U.get_case("dupflux-bulk", "2x3:hop1")
    a = U.angle_set(c, 2)
    seed = U.ANGLE_SEED_BASE + 100000 * 3 + 1000 * c.index + 2
    assert a["_seed"] == seed
    v = np.random.default_rng(seed).uniform(-np.pi, np.pi, len(c.labels))
    assert [a[k] for k in c.labels] == list(v)
    b1 = next(c for c in U.task_cases("dupflux-start", 3) if c.start == "B1")
    assert b1.has_a() and "a" in U.angle_set(b1, 0)
    assert len(b1.sign_patterns()) == 2 ** len(b1.sign_patterns()[0])


@pytest.mark.parametrize("policy", ["continued", "plan", "small_sets"])
def test_x3_quads_vanish_on_affine_maps(policy):
    c = U.get_case("dupflux-bulk", "2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag")
    sets, quads = U.x3_quads(c, policy)
    rng = np.random.default_rng(1)
    w = {k: rng.normal() for k in c.labels}

    def f(s):
        return 0.3 + sum(w[k] * s[k] for k in c.labels)

    for q in quads:
        assert abs(f(sets[q[0]]) + f(sets[q[1]]) - f(sets[q[2]]) - f(sets[q[3]])) < 1e-12
    if policy in ("small_sets", "continued"):
        for e in (U.SMALL_SCALES if policy == "small_sets" else U.CONT_SCALES):
            mags = [abs(sets[f"s{e}"][k]) for k in c.labels]
            assert all(10.0 ** -e <= m <= 2 * 10.0 ** -e for m in mags)
    if policy == "continued":                                   # Amendment A1.1 item 3: 18 builds, 8 quads, zero set
        assert len(sets) == 18 and len(quads) == 8 and "zero" in sets and ("x+y", "zero", "x", "y") in quads
        s10 = U.x1_small_set(c)
        assert all(1e-10 <= abs(s10[k]) <= 2e-10 for k in c.labels)


def test_default_zero_policy_is_continued():
    assert E.ZERO_POLICY == "continued" and E.ZERO_MAX == 1e-12


# ------------------------------------------------------------------------------------------------ continuation
import hc_context as X                                            # noqa: E402


def test_periods_equal():
    assert X.PERIODS == E.PARAM_GATES


def _toy(th, nonaffine=False, switch=False):
    M = np.array([[0, 1], [1, 0]], complex)
    p = 0.25 * th + 0.3 + (4 * np.pi if th > 1 else 0.0)       # same gate modulo the period
    g = [("rz", [0], p), ("cx", [0, 1], None), ("unitary", [1], M), ("p", [1], -th + (th * th if nonaffine else 0))]
    if switch and abs(th) > 2:
        g = g[:1] + g[2:]
    return g


def test_fit_law_recovers_affine_parameters():
    law, rec = X.fit_law(_toy, X.CONT_REF, X.CONT_CLOSE, X.CONT_FAR, X.CONT_VERIFY)
    assert rec["max_param_mismatch_mod_period"] <= X.CONT_TOL
    for th in (0.0, 1e-12, -3.0, 5.5):
        got, ref = X.eval_law(law, th), _toy(th)
        assert X._skel(got) == X._skel(ref)
        for (n, q, a), (_, _, b) in zip(got, ref):
            if n in X.PERIODS:
                assert abs(X._wrap(a - b, X.PERIODS[n])) < 1e-12
            elif n == "unitary":
                assert np.array_equal(a, b)
    with pytest.raises(X.ContinuationError):
        X.fit_law(lambda t: _toy(t, nonaffine=True), X.CONT_REF, X.CONT_CLOSE, X.CONT_FAR, X.CONT_VERIFY)
    with pytest.raises(X.ContinuationError):
        X.fit_law(lambda t: _toy(t, switch=True), X.CONT_REF, X.CONT_CLOSE, X.CONT_FAR, X.CONT_VERIFY)


def test_affine_continuation_helper():
    import types
    ctx = types.SimpleNamespace(angles={"L1:hop": 1e-11, "L1:plaq": -0.4})

    def fn(v):
        g = [("rz", [0], 2 * v["L1:hop"] - v["L1:plaq"] + 0.1), ("cx", [0, 1], None), ("ry", [1], 0.5 * v["L1:plaq"])]
        if abs(v["L1:hop"]) < 1e-9:                             # a synthesis that elides a gate near zero
            g = g[:2]
        return g
    got = X.Ctx.affine_continuation(ctx, fn)
    assert X._skel(got) == [("rz", (0,)), ("cx", (0, 1)), ("ry", (1,))]
    assert abs(got[0][2] - (2e-11 + 0.4 + 0.1)) < 1e-12 and abs(got[2][2] + 0.2) < 1e-12
    with pytest.raises(X.ContinuationError):
        X.Ctx.affine_continuation(ctx, lambda v: [("rz", [0], v["L1:hop"] ** 2)])


# ------------------------------------------------------------------------------------------------ jobs and merge
def _rows(seed, n, phases):
    rng = np.random.default_rng(seed)
    valid = np.arange(16, dtype=np.int64)
    cmp = E.Comparison(valid)
    for j in range(n):
        t = rng.normal(size=16) + 1j * rng.normal(size=16)
        t /= np.linalg.norm(t)
        cmp.add(f"c{j}", "B=0", valid, t * np.exp(1j * phases[j]), valid, t, 1e-16)
    for j, r in enumerate(cmp.rows):
        r["mi"] = j
    return cmp


def test_merge_equals_single_process_and_uses_one_phase(tmp_path):
    cmp = _rows(5, 12, [0.3] * 12)
    single = cmp.result(1e-15)
    blocks = [cmp.rows[0:5], cmp.rows[5:9], cmp.rows[9:]]
    files = []
    for k, b in enumerate(blocks):
        f = tmp_path / f"b{k}.npz"
        E.save_rows(f, b)
        files.append(f)
    loaded = [E.load_rows(f) for f in files[::-1]]                 # order of arrival must not matter
    m = E.x1_merge(loaded, 1e-15, np.arange(16, dtype=np.int64), 12)
    assert m["max_error"] == single["max_error"] and m["global_phases"] == single["global_phases"]
    # a phase constant inside each job but different between jobs: the merge rejects, per-job phases would not
    bad = _rows(5, 12, [0.3] * 5 + [0.9] * 7)
    mb = E.x1_merge([bad.rows[:5], bad.rows[5:]], 1e-15, np.arange(16, dtype=np.int64), 12)
    assert mb["max_error"] > 0.1 and mb["max_error_phase_per_job"] < 1e-12
    with pytest.raises(RuntimeError):
        E.x1_merge([bad.rows[:5]], 1e-15, np.arange(16, dtype=np.int64), 12)   # the last job's rows are missing


# ------------------------------------------------------------------------------------------------ checks
def _ir(t):
    return [("h", [0], None), ("rz", [0], 2 * t + 0.1), ("cx", [0, 1], None), ("p", [1], -t)]


def test_affine_residual():
    x, y = 0.7, -1.9
    irs = {"x": _ir(x), "y": _ir(y), "zero": _ir(0.0), "x+y": _ir(x + y)}
    assert E.affine_residual(irs)["pass"]
    # a parameter shifted by a full period is the same gate
    sh = _ir(x + y)
    sh[1] = ("rz", [0], sh[1][2] + 4 * np.pi)
    assert E.affine_residual({**irs, "x+y": sh})["pass"]
    sq = {k: v + [("rz", [1], t * t)] for (k, v), t in zip(irs.items(), (x, y, 0.0, x + y))}
    r = E.affine_residual(sq)
    assert not r["pass"] and r["max_residual"] > 1.0


def test_gate_set_and_wires():
    assert E.gate_set_violations([("cx", [0, 1], None), ("rz", [0], 0.2), ("gphase", [], 0.1)]) == []
    assert E.gate_set_violations([("ccx", [0, 1, 2], None)])
    assert E.gate_set_violations([("cx", [0, 0], None)])
    assert E.gate_set_violations([("rz", [0], None)])
    assert E.wire_violations([("cx", [0, 5], None)], 5) == [5]


def test_counts_and_key():
    ir = [("h", [0], None), ("cx", [0, 1], None), ("cx", [2, 3], None), ("cx", [1, 2], None), ("rz", [3], 0.1)]
    c = E.counts(ir)
    assert (c["n_2q"], c["depth_2q"], c["n_1q"]) == (3, 2, 2)
    assert E.cost_key(c) == [3, 2, 2]


def test_simulate_columns_matches_dense():
    ir = [("h", [0], None), ("cx", [0, 1], None), ("ry", [2], 0.4), ("cp", [1, 2], 0.9), ("rzz", [0, 2], -0.3)]
    n = 3
    inputs = [(np.array([j], np.int64), np.array([1.0 + 0j])) for j in range(2 ** n)]
    outs, bounds, _ = E.simulate_columns(ir, n, inputs)
    from skqd.sparse_sim import SparseState, apply_ir
    for j in range(2 ** n):
        st = SparseState(n, idx=np.array([j], np.int64), amp=np.array([1.0 + 0j]))
        apply_ir(st, E.sim_ir(ir))
        st.to_sparse()
        ref = dict(zip(st.idx.tolist(), st.amp.tolist()))
        got = dict(zip(outs[j][0].tolist(), outs[j][1].tolist()))
        for k in set(ref) | set(got):
            assert abs(ref.get(k, 0) - got.get(k, 0)) < 1e-13
        assert bounds[j] >= 0


def test_comparison_sector_phase():
    rng = np.random.default_rng(3)
    valid = np.arange(8, dtype=np.int64)

    def run(phi0, phi1):
        cmp = E.Comparison(valid)
        for lab, sec, ph in (("a", "B0", phi0), ("b", "B0", phi0), ("c", "B1", phi1)):
            t = rng.normal(size=8) + 1j * rng.normal(size=8)
            t /= np.linalg.norm(t)
            cmp.add(lab, sec, valid, t * np.exp(1j * ph), valid, t, 0.0)
        return cmp.result(0.0)

    same = run(0.4, 0.4)
    assert same["max_error"] < 1e-12
    diff = run(0.4, 0.4 + np.pi / 2)
    assert diff["max_error"] > 0.1                              # one phase common to both sectors (plan X1)
    assert diff["max_error_per_sector_phase"] < 1e-12           # ... and it is only a sector phase


# ------------------------------------------------------------------------------------------------ contract
def test_scan_source():
    h = E.scan_source(GOOD_HEAD + "\ndef build(ctx):\n    return []\n")
    assert h["family"] == "fam" and h["kind"] == "segment"
    bad = {
        "no WHY": GOOD_HEAD.replace("WHY: test\n", "") + "\ndef build(ctx):\n    return []\n",
        "import os": GOOD_HEAD + "import os\n\ndef build(ctx):\n    return []\n",
        "open": GOOD_HEAD + "\ndef build(ctx):\n    open('x')\n    return []\n",
        "dunder": GOOD_HEAD + "\ndef build(ctx):\n    return ctx.__class__\n",
        "no build": GOOD_HEAD + "\ndef rewrite(ir, ctx):\n    return ir\n",
        "non-literal": GOOD_HEAD.replace('FAMILY = "fam"', "FAMILY = str(1)") + "\ndef build(ctx):\n    return []\n",
    }
    for what, src in bad.items():
        with pytest.raises(E.ContractError):
            E.scan_source(src)


def test_contract_failure_is_reported(tmp_path):
    p = tmp_path / "bad.py"
    p.write_text(GOOD_HEAD + "import subprocess\n\ndef build(ctx):\n    return []\n")
    r = E.evaluate_program(p, "dupflux-bulk", "trial")
    assert not r["valid"] and r["reason"] == "contract"


# ------------------------------------------------------------------------------------------------ archive
def _fake_eval(keys):
    def ev(path, task, mode, chains=None):
        import hashlib
        sha = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
        head = E.scan_source(pathlib.Path(path).read_text())
        cases = [{"key": k, "valid": True, "reason": "ok", "cost_key": v, "chain": (chains or {}).get(k, [])}
                 for k, v in keys.items()]
        return {"task": task, "mode": mode, "program_sha256": sha, "valid": True, "reason": "ok", "message": "",
                "cases": cases, "keys": dict(keys), **{k: head[k] for k in ("summary", "family", "parent", "kind")}}
    return ev


def test_archive_roundtrip(tmp_path):
    task = "dupflux-bulk"
    d = tmp_path / "compress_h" / "programs" / task / "fam"
    d.mkdir(parents=True)
    p1 = d / "000-a.py"
    p1.write_text(GOOD_HEAD + "\ndef build(ctx):\n    return []\n")
    p2 = d / "001-b.py"
    p2.write_text(GOOD_HEAD + "\ndef build(ctx):\n    return [] + []\n")
    e1 = A.add(task, p1, 0, root=tmp_path, evaluate=_fake_eval({"2x3:hop1": [5, 3, 2]}))
    assert e1["id"] == "r00-fam-000"
    assert not (p1.stat().st_mode & stat.S_IWUSR)               # read-only once archived
    with pytest.raises(A.ArchiveError):
        A.add(task, p1, 1, root=tmp_path, evaluate=_fake_eval({}))   # same sha256
    A.add(task, p2, 1, root=tmp_path, evaluate=_fake_eval({"2x3:hop1": [4, 9, 9]}))
    best = A.best_per_case(task, root=tmp_path)
    assert best["2x3:hop1"][0]["id"] == "r01-fam-001" and best["2x3:hop1"][1] == [4, 9, 9]
    assert A.check(task, root=tmp_path) == []
    os.chmod(p2, 0o644)
    p2.write_text(p2.read_text() + "\n# changed\n")
    assert any("sha256" in x for x in A.check(task, root=tmp_path))
    idx = json.loads((tmp_path / "compress_h" / "archive" / task / "index.json").read_text())
    assert [r["id"] for r in idx] == ["r00-fam-000", "r01-fam-001"]


def test_archive_refuses_partial(tmp_path):
    task = "dupflux-bulk"
    d = tmp_path / "compress_h" / "programs" / task / "fam"
    d.mkdir(parents=True)
    p = d / "000-a.py"
    p.write_text(GOOD_HEAD + "\ndef build(ctx):\n    return []\n")

    def ev(*a, **k):
        r = _fake_eval({"2x3:hop1": [1, 1, 1]})(*a, **k)
        r["only_segments"] = ["term:hop1"]
        return r
    with pytest.raises(A.ArchiveError):
        A.add(task, p, 0, root=tmp_path, evaluate=ev)
