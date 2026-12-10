"""Workstream HC, plan Amendment A2 (2026-12-08): build and assembly wall limits after the per-job isolation fix.

The pooled limit (one wall limit per worker over all its jobs) is replaced by L1 (start-up), L2 (one build job), L3
(exit) and L4 (a candidate's total worker-seconds); chunks are formed from single jobs; per-job times are recorded.
Tests T1-T6, T9, T10, T12, T13 of A2.8 (T7 and T8 are in test_hc_round_timeouts.py, T11 is the rest of tests_hc).
Limits are patched on the module constants to a few seconds.
"""
from __future__ import annotations

import os
import pathlib
import sys
import time
import types

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_archive as A                                            # noqa: E402
import hc_assemble as AS                                          # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

TASK = "dupflux-bulk"
CASE_KEY = "2x3:hop1"
HEAD = '''"""build-limit test program

SUMMARY: test
WHY: test
"""
FAMILY = "fam"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:hop1"]
RULES = []
'''
BODY = '''

def build(ctx):
    ir = []
    for f in ctx.factors:
        ir += ctx.term_ir(f["name"], f["theta"])
    return ir
'''
OK = HEAD + BODY
HANG_ZERO = HEAD + '''

def build(ctx):
    if all(v == 0.0 for v in ctx.angles.values()):        # the job "X3 zero": it never returns
        while True:
            pass
    ir = []
    for f in ctx.factors:
        ir += ctx.term_ir(f["name"], f["theta"])
    return ir
'''
SLEEPER = HEAD.replace("FAMILY", "import time\nFAMILY", 1) + '''

def build(ctx):
    time.sleep(0.25)                                       # every build job takes a little time
    ir = []
    for f in ctx.factors:
        ir += ctx.term_ir(f["name"], f["theta"])
    return ir
'''
PASS_HEAD = '''"""build-limit test pass

SUMMARY: test
WHY: test
"""
FAMILY = "test"
PARENT = None
KIND = "pass"
RULES = []


def rewrite(ir, ctx):
'''
HANG_LX4 = PASS_HEAD + '''    if ctx.Lx == 4:
        while True:                                        # a pass that never returns on 2x4
            pass
    return list(ir)
'''


class Spy:
    """Records every build worker handle so a test can check that no process is left alive."""

    def __init__(self, monkeypatch):
        self.handles = []
        orig = E._start_worker

        def spy(*a, **k):
            h = orig(*a, **k)
            self.handles.append(h)
            return h
        monkeypatch.setattr(E, "_start_worker", spy)

    def all_gone(self):
        return bool(self.handles) and all(h["p"].poll() is not None for h in self.handles)


def _eval(path, jobs=1, **kw):
    cores = list(range(jobs))
    return E.evaluate_program(path, TASK, "trial", jobs=jobs, cores=cores, use_cache=False, **kw)


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text)
    return p


# ------------------------------------------------------------------------------------------------ T1
def test_T1_a_build_that_never_returns_is_stopped_by_the_job_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "BUILD_JOB_LIMIT_S", 6.0)
    spy = Spy(monkeypatch)
    prog = _write(tmp_path, "hang.py", HANG_ZERO)
    r = _eval(prog)
    assert not r["valid"] and r["reason"] == "timeout"
    t = r["timeout"]
    assert t["kind"] == "job" and t["case"] == CASE_KEY and t["tag"] == "X3 zero"
    assert t["limit_s"] == 6.0 and 6.0 < t["elapsed_s"] <= 6.0 + 5.0          # stopped within the limit plus 5 s
    assert r["message"] == f"build job {CASE_KEY} X3 zero exceeded 6 s"
    assert r["cases"] == [] and r["build_limits"] == {"startup_s": 150.0, "job_s": 6.0, "total_s": E.BUILD_TOTAL_LIMIT_S}
    assert spy.all_gone()


# ------------------------------------------------------------------------------------------------ T2, T3, T9, T10
@pytest.fixture(scope="module")
def ok_runs(tmp_path_factory):
    """The same ordinary 2x3 program with 1 and with 3 build workers, with the retired pooled limits patched to 0.0."""
    d = tmp_path_factory.mktemp("ok")
    prog = d / "ok.py"
    prog.write_text(OK)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(E, "build_timeout_s", lambda *a, **k: 0.0)
        mp.setattr(E, "assembly_timeout_s", lambda *a, **k: 0.0)
        return {n: _eval(prog, jobs=n) for n in (1, 3)}


def test_T2_the_pooled_limit_is_gone(ok_runs, tmp_path, monkeypatch):
    import inspect
    for n, r in ok_runs.items():
        assert r["valid"] and r["reason"] == "ok", (n, r["reason"], r["message"])
    assert "timeouts" not in inspect.signature(E.run_builds).parameters
    assert "timeout" not in inspect.signature(E.run_assembly).parameters
    assert "timeout" not in inspect.signature(E._run_worker).parameters
    monkeypatch.setattr(E, "build_timeout_s", lambda *a, **k: 0.0)
    monkeypatch.setattr(E, "assembly_timeout_s", lambda *a, **k: 0.0)
    el = E.chain_element(_write(tmp_path, "ok.py", OK), "segment")
    irs, stats = E.run_assembly([_assembly_job([el], [], "t2")])
    assert len(irs) == 1 and len(irs[0]) > 0


def test_T3_the_verdict_does_not_depend_on_the_split(ok_runs, tmp_path, monkeypatch):
    assert (ok_runs[1]["valid"], ok_runs[1]["reason"]) == (ok_runs[3]["valid"], ok_runs[3]["reason"]) == (True, "ok")
    monkeypatch.setattr(E, "BUILD_JOB_LIMIT_S", 6.0)
    prog = _write(tmp_path, "hang.py", HANG_ZERO)
    r1, r3 = _eval(prog, jobs=1), _eval(prog, jobs=3)
    assert (r1["valid"], r1["reason"]) == (r3["valid"], r3["reason"]) == (False, "timeout")
    assert {k: r1["timeout"][k] for k in ("kind", "case", "tag", "index")} == \
        {k: r3["timeout"][k] for k in ("kind", "case", "tag", "index")}


def test_T9_records(ok_runs):
    for n, r in ok_runs.items():
        assert "build_timeout_s" not in r
        assert r["build_limits"] == {"startup_s": 150.0, "job_s": 1800.0, "total_s": 172800.0}
        w = r["worker"]
        assert len(w) == n
        for s in w:
            assert len(s["job_s"]) == s["n_jobs"] == len(s["job_index"])      # one number per finished job
            assert all(t >= 0 for t in s["job_s"])
            assert sum(s["job_s"]) <= s["worker_wall_s"]
        assert sorted(i for s in w for i in s["job_index"]) == list(range(r["n_build_jobs"]))
        bj = r["build_job_s"]
        assert set(bj) == {CASE_KEY} and bj[CASE_KEY]["n"] == r["n_build_jobs"]
        assert bj[CASE_KEY]["sum_s"] == pytest.approx(sum(sum(s["job_s"]) for s in w))
        assert bj[CASE_KEY]["max_s"] == max(t for s in w for t in s["job_s"])
        assert r["build_worker_s"] >= sum(s["worker_wall_s"] for s in w) and r["build_worker_s"] == \
            pytest.approx(sum(s["worker_s"] for s in w))
        # reference figure of the retired limit: 150 s per chunk plus 5 + 3 * max(1, factors) * (1 + chain) per job
        assert r["build_pooled_reference_s"] == 150.0 * n + (5.0 + 3.0 * 1 * 1) * r["n_build_jobs"]


def test_T10_chunks_are_formed_from_single_jobs():
    case = types.SimpleNamespace(factors=[(0, "hop1")])
    plan = [(case, None, 0, 6, [])]
    assert E._chunks(plan, 3) == [[0, 3], [1, 4], [2, 5]]
    assert E._chunks(plan, 20) == [[i] for i in range(6)]
    assert E._chunks(plan, 1) == [list(range(6))] and E._chunks(plan, 0) == [list(range(6))]
    # weights 5 + 3 max(1, n_f)(1 + chain): decreasing weight, ties by job index, least loaded chunk (ties: lowest)
    big, small = types.SimpleNamespace(factors=[(0, "a")] * 3), types.SimpleNamespace(factors=[(0, "b")])
    plan = [(big, None, 0, 2, []), (small, None, 2, 4, [])]
    assert E._chunks(plan, 2) == [[0, 2, 4], [1, 3, 5]]
    chains = [{"chain": []}] * 2 + [{"chain": [1, 2]}] * 4                  # small: 5 + 3 * 1 * 3 = 14, big: 14
    assert E._chunks(plan, 2, chains) == [[0, 2, 4], [1, 3, 5]]
    chains = [{"chain": []}] * 2 + [{"chain": [1]}] * 4                      # small: 11 < big: 14
    assert E._chunks(plan, 3, chains) == [[0, 4], [1, 5], [2, 3]]
    for n in (2, 3, 7):
        ch = E._chunks(plan, n, chains)
        assert sorted(i for c in ch for i in c) == list(range(6)) and all(c == sorted(c) for c in ch)
        assert all(ch) and len(ch) <= n


def test_T10_builds_do_not_depend_on_the_number_of_workers(ok_runs):
    def facts(r):
        row = r["cases"][0]
        return row["cost_key"], {sp: (c["ir_sha256"], c["skeleton_sha256"]) for sp, c in row["costs"].items()}
    assert facts(ok_runs[1]) == facts(ok_runs[3])
    assert ok_runs[1]["keys"] == ok_runs[3]["keys"]


# ------------------------------------------------------------------------------------------------ T4
def _assembly_job(chain, passes, tag, Lx=3):
    case = next(c for c in U.task_cases(TASK, Lx) if len(c.factors) == 1)
    spec = {"pieces": [{"task": TASK, "case": case.key, "lo": 0, "hi": 1, "start": False, "chain": chain}],
            "passes": passes}
    return E.assembly_job({"case": case.key, "tag": tag, "signs": [], "angles": U.angle_set(case, 0)}, case, spec)


def test_T4_total_limit_applies_to_candidates_only(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "IMPORT_WHITELIST", E.IMPORT_WHITELIST | {"time"})
    prog = _write(tmp_path, "sleeper.py", SLEEPER)
    r0 = _eval(prog)                                                   # no patch: the candidate is fine
    assert r0["valid"] and r0["reason"] == "ok", (r0["reason"], r0["message"])
    w0 = r0["build_worker_s"]
    assert w0 > 5.0 and r0["build_limits"]["total_s"] == 172800.0
    limit = 0.5 * w0                                                   # below the sum of the build times
    monkeypatch.setattr(E, "BUILD_TOTAL_LIMIT_S", limit)
    spy = Spy(monkeypatch)
    r = _eval(prog)
    assert not r["valid"] and r["reason"] == "timeout" and r["timeout"]["kind"] == "total"
    assert r["timeout"]["limit_s"] == limit and r["timeout"]["elapsed_s"] > limit
    assert r["message"] == f"build total exceeded {limit:.0f} worker-s"
    assert r["build_limits"]["total_s"] == limit and r["timeout"]["case"] == CASE_KEY and spy.all_gone()
    # the same jobs through an assembly (L4 off) are not stopped, by either path
    el = E.chain_element(prog, "segment")
    irs, _ = E.run_assembly([_assembly_job([el], [], "t4a"), _assembly_job([el], [], "t4b")], n_workers=2)
    assert len(irs) == 2
    case = U.get_case(TASK, CASE_KEY)
    asm = {CASE_KEY: {"pieces": [{"task": TASK, "case": CASE_KEY, "lo": 0, "hi": 1, "start": False, "chain": [el]}],
                      "passes": []}}
    rv = E.evaluate_program(AS.MARKER, TASK, "trial", cases=[case], assembly=asm, jobs=1, cores=[0], use_cache=False)
    assert rv["reason"] == "ok" and rv["build_limits"]["total_s"] is None and rv["build_worker_s"] > limit


# ------------------------------------------------------------------------------------------------ T5
def test_T5_framework_timeout_is_not_a_verdict_and_archives_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "BUILD_STARTUP_S", 0.01)
    spy = Spy(monkeypatch)
    prog = _write(tmp_path, "ok.py", OK)
    with pytest.raises(E.BuildFrameworkTimeout) as ei:
        _eval(prog)
    assert ei.value.phase == "startup" and ei.value.worker == 0 and ei.value.limit_s == 0.01
    assert ei.value.elapsed_s > 0.01 and isinstance(ei.value, RuntimeError) and spy.all_gone()
    d = tmp_path / "compress_h" / "programs" / TASK / "fam"
    d.mkdir(parents=True)
    p = d / "000-ok.py"
    p.write_text(OK)
    with pytest.raises(E.BuildFrameworkTimeout):
        A.add(TASK, p, 0, root=tmp_path, mode="trial")
    ad = tmp_path / "compress_h" / "archive" / TASK
    assert not (ad / "entries").exists() and not (ad / "index.json").exists()
    assert os.access(p, os.W_OK)                                       # not made read-only: it was not archived


# ------------------------------------------------------------------------------------------------ T6
def test_T6_assembly_timeout_is_not_an_assembly_error(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "BUILD_JOB_LIMIT_S", 5.0)
    spy = Spy(monkeypatch)
    ok = _write(tmp_path, "ok.py", PASS_HEAD + "    return list(ir)\n")
    hang = _write(tmp_path, "hang.py", HANG_LX4)
    passes = [E.chain_element(ok, "pass"), E.chain_element(hang, "pass")]
    jobs = [_assembly_job([], passes, "a", 3), _assembly_job([], passes, "b", 4), _assembly_job([], passes, "c", 3)]
    ch = E.assembly_chunks(jobs, 2)
    assert 1 in ch[1] and 1 not in ch[0]                               # the 2x4 job is alone in the second chunk
    with pytest.raises(E.AssemblyTimeout) as ei:
        E.run_assembly(jobs, n_workers=2)
    assert not isinstance(ei.value, E.AssemblyError) and isinstance(ei.value, RuntimeError)
    t = ei.value.timeout
    assert set(t) == {"kind", "index", "case", "tag", "elapsed_s", "limit_s"}
    assert t["kind"] == "job" and t["tag"] == "b" and t["index"] == 1 and t["case"] == jobs[1]["case"]
    assert t["limit_s"] == 5.0 and 5.0 < t["elapsed_s"] <= 10.0
    assert len(spy.handles) == 2 and spy.all_gone()                    # both workers gone
    with pytest.raises(E.AssemblyTimeout) as e1:                       # one worker: same record
        E.run_assembly(jobs, n_workers=1)
    assert e1.value.timeout["tag"] == "b"


# ------------------------------------------------------------------------------------------------ T12, T13
def test_T12_constants():
    assert E.BUILD_JOB_LIMIT_S == E.JOB_LIMIT_S == 1800.0
    assert E.BUILD_STARTUP_S == 150.0 and E.BUILD_TOTAL_LIMIT_S == 172800.0
    assert E.BUILD_PER_JOB_S == 5.0 and E.BUILD_PER_FACTOR_S == 3.0
    assert E.TOL_X1 == 1e-10 and E.TOL_X3 == 1e-9 and E.COVER_MIN == 1e-6 and E.ZERO_MAX == 1e-12


def test_T13_decision_function_at_its_boundaries():
    f = E.worker_limit_hit
    assert f(100.0, None, 250.0) is None                               # exactly 150 s without a line: no hit
    h = f(100.0, None, 250.001)
    assert h[0] == "startup" and h[2] == 150.0 and h[1] == pytest.approx(150.001)
    job = {"phase": "job", "index": 4, "t": 10.0}
    assert f(0.0, job, 1810.0) is None
    h = f(0.0, job, 1810.001)
    assert h[0] == "job" and h[2] == 1800.0
    assert f(0.0, {"phase": "job", "index": 0, "t": 10.0}, 5000.0)[0] == "job"      # the start time no longer counts
    end = {"phase": "end", "t": 500.0}
    assert f(0.0, end, 650.0) is None
    h = f(0.0, end, 650.001)
    assert h[0] == "end" and h[2] == 150.0
    g = E.total_limit_hit
    spans = [(0.0, 100.0), (10.0, 90.0), (30.0, None)]
    assert g(spans, 30.0, 180.0) is None                               # sum = 100 + 80 + 0 exactly at the limit
    h = g(spans, 30.001, 180.0)
    assert h[0] == "total" and h[1] == pytest.approx(180.001) and h[2] == 180.0
    assert g(spans, 1e9, None) is None                                 # L4 off never hits
    assert g([], 5.0, 0.0) is None


def test_T13_progress_file_reading_ignores_an_incomplete_last_line(tmp_path):
    p = tmp_path / "progress.jsonl"
    assert E.read_progress(p) is None                                  # no file
    p.write_text('{"phase": "job", "index": 0, "t": 1.0}\n{"phase": "job", "index": 1, "t"')
    assert E.read_progress(p) == {"phase": "job", "index": 0, "t": 1.0}
    p.write_text('{"phase": "job", "index": 0, "t": 1.0}\n{"phase": "end", "t": 2.0}\n')
    assert E.read_progress(p) == {"phase": "end", "t": 2.0}
    p.write_text('{"phase": "job", "index": 0, "t": 1.0}')            # no newline yet
    assert E.read_progress(p) is None
