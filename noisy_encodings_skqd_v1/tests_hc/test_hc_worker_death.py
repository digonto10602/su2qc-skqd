"""Workstream HC: a worker process that dies (the system's OOM killer sends SIGKILL) must give an invalid result with
reason build_error, never crash the round (round 1, results/hc/logs/round01-attempt*-oom.log).

Build worker: a dummy program kills its worker on one case; the other worker of the same run_builds call still
returns its builds.  X1 pool: one of two units is killed inside its pool job; the other unit is still evaluated, and a
death that cannot be traced to a job raises.  The build worker's address-space limit turns a huge allocation into a
MemoryError inside the worker.
"""
from __future__ import annotations

import os
import pathlib
import signal
import sys
import time
from concurrent.futures.process import BrokenProcessPool

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

TASK = "dupflux-bulk"
HEAD = '''"""worker-death test program

SUMMARY: test
WHY: test
"""
FAMILY = "test"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:hop1"]
RULES = []
'''


def _two_cases():
    cs = U.cases_for(TASK, "trial", ["term:hop1", "term:hop2"])
    assert len(cs) >= 2
    return cs[0], cs[1]


def _jobs(case):
    cov = E.coverage(case, U.N_RANDOM_SETS["trial"])
    return [j for j, _ in E._jobs_for(case, "trial", cov["sets"][:1], [])][:2]


def _run_builds(tmp_path, body, cores=(12, 13)):
    c_dead, c_ok = _two_cases()
    prog = tmp_path / "prog.py"
    prog.write_text(HEAD + body.replace("KILL_CASE", repr(c_dead.key)))
    jd, jo = _jobs(c_dead), _jobs(c_ok)
    jobs = jd + jo
    chunks = [list(range(len(jd))), list(range(len(jd), len(jobs)))]
    return E.run_builds(prog, {"kind": "segment"}, TASK, jobs, chunks, [300.0, 300.0], cores=list(cores)), jd, jo


def test_killed_build_worker_is_build_error_and_other_worker_finishes(tmp_path):
    body = ("\nimport signal\n\ndef build(ctx):\n    if ctx.case == KILL_CASE:\n"
            "        signal.raise_signal(signal.SIGKILL)\n    return [('h', [0], None)]\n")
    (irs, failure, stats), jd, jo = _run_builds(tmp_path, body)
    assert failure is not None and failure["reason"] == "build_error"
    assert failure["returncode"] == -signal.SIGKILL
    assert f"worker killed (signal {int(signal.SIGKILL)}), likely out of memory" in failure["message"]
    assert "return code -9" in failure["message"]
    assert failure["index"] == 0                                    # the dead worker's chunk starts at job 0
    assert irs[:len(jd)] == [None] * len(jd)
    assert irs[len(jd):] == [[["h", [0], None]]] * len(jo)          # the other worker of the same call evaluated
    assert stats[0]["returncode"] == -signal.SIGKILL and stats[1]["worker_wall_s"] > 0


def test_build_memory_limit_gives_memoryerror_inside_worker(tmp_path, monkeypatch):
    monkeypatch.setenv(E.BUILD_MEM_ENV, "1.5")
    body = ("\nimport numpy as np\n\ndef build(ctx):\n    if ctx.case == KILL_CASE:\n"
            "        np.ones(2 ** 31)\n    return [('h', [0], None)]\n")     # 16 GiB > 1.5 GiB
    (irs, failure, stats), jd, jo = _run_builds(tmp_path, body)
    assert failure is not None and failure["reason"] == "build_error"
    assert "MemoryError" in failure["message"] and "out of memory" in failure["message"]
    assert irs[len(jd):] == [[["h", [0], None]]] * len(jo)


def test_build_memory_limit_setting(monkeypatch):
    monkeypatch.delenv(E.BUILD_MEM_ENV, raising=False)
    assert E.build_mem_limit_bytes() == 4 * 2 ** 30
    monkeypatch.setenv(E.BUILD_MEM_ENV, "none")
    assert E.build_mem_limit_bytes() is None
    monkeypatch.setenv(E.BUILD_MEM_ENV, "0.5")
    assert E.build_mem_limit_bytes() == 2 ** 29


# ------------------------------------------------------------------------------------------------ X1 pool
def _units():
    case = _two_cases()[0]
    out = []
    for order, ir in enumerate(([("x", [0], None)], [])):           # the 1-gate IR is the one that "runs out of memory"
        ang = U.angle_set(case, 0)
        n = len(E.x1_plan(case, ir)["cols"])
        ang = {k: v for k, v in ang.items() if not k.startswith("_")}
        sp = tuple(case.sign_patterns()[0])
        out.append({"key": E.x1_key(case, sp, ang, ir, n), "task": TASK, "case": case.key, "ir": ir, "angles": ang,
                    "signs": sp, "set": order, "batch": n, "order": order})
    return out


_REAL_X1_BLOCK = E.x1_block


def _x1_block_or_die(case, ir, *a):
    """The 1-gate unit dies once the other unit's job is running (so that job is lost with the pool and must be run
    again); the other unit's first attempt waits long enough to be in flight when the pool breaks."""
    ok_pid = os.path.join(E.SCRATCH_DIR, os.environ["HC_TEST_OK_KEY"], "block0000.npz.pid")
    if len(ir) == 1:
        for _ in range(200):
            if os.path.exists(ok_pid):
                break
            time.sleep(0.05)
        os.kill(os.getpid(), signal.SIGKILL)
    first = os.path.join(E.SCRATCH_DIR, "first-attempt")
    if not os.path.exists(first):
        open(first, "w").close()
        time.sleep(3.0)
    else:
        open(os.path.join(E.SCRATCH_DIR, "second-attempt"), "w").close()
    return _REAL_X1_BLOCK(case, ir, *a)


def _no_pid_job(spec):
    os.kill(os.getpid(), signal.SIGKILL)


def test_killed_x1_pool_worker_marks_its_unit_and_the_other_unit_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "SCRATCH_DIR", str(tmp_path / "scratch"))
    monkeypatch.setattr(E, "CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(E, "x1_block", _x1_block_or_die)          # forked pool workers inherit the patch
    dead, ok = _units()
    monkeypatch.setenv("HC_TEST_OK_KEY", ok["key"])
    res, timing = E.run_x1_units([dead, ok], jobs=2, cores=[12, 13], use_cache=False)
    assert os.path.exists(os.path.join(E.SCRATCH_DIR, "second-attempt"))   # the lost job ran again in a new pool
    r = res[dead["key"]]
    assert r["worker_killed"] and r["returncode"] == -signal.SIGKILL and r["block"] == 0
    assert f"worker killed (signal {int(signal.SIGKILL)}), likely out of memory" in r["message"]
    assert "max_error" in res[ok["key"]] and res[ok["key"]]["max_error"] >= 0
    assert not os.path.exists(E._cache_path(dead["key"])) and os.path.exists(E._cache_path(ok["key"]))  # never cached
    assert any(t.get("worker_killed") for t in timing)


def test_x1_pool_death_without_a_traceable_job_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "SCRATCH_DIR", str(tmp_path / "scratch"))
    monkeypatch.setattr(E, "CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(E, "_x1_job", _no_pid_job)
    with pytest.raises(BrokenProcessPool):
        E.run_x1_units(_units(), jobs=2, cores=[12, 13], use_cache=False)


def _x1_block_die(case, ir, *a):
    os.kill(os.getpid(), signal.SIGKILL)


def test_evaluate_program_turns_a_killed_x1_worker_into_build_error(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "SCRATCH_DIR", str(tmp_path / "scratch"))
    monkeypatch.setattr(E, "CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(E, "x1_block", _x1_block_die)
    seed = STUDY / "compress_h" / "programs" / TASK / "seed" / "000-h3-terms.py"
    r = E.evaluate_program(seed, TASK, "trial", only_segments=["term:hop1"], jobs=2, cores=[12, 13], use_cache=False)
    assert not r["valid"] and r["reason"] == "build_error"
    assert "worker killed (signal 9), likely out of memory" in r["message"] and r["x1_worker_killed"]
    row = next(c for c in r["cases"] if c["checks"].get("X1", {}).get("worker_killed"))
    assert row["reason"] == "build_error" and not row["checks"]["X1"]["pass"]
