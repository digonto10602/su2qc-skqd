"""Workstream HC: the assembly jobs of hc_assemble.choose are split over the round's worker processes.  The split
must not change the circuits (every job has fresh program modules), the job order of the result is kept, and a failure
in any chunk raises E.AssemblyError with the failure record of the first failing job (program named), so that the
crasher rule of scripts/hc_round.py works unchanged."""
from __future__ import annotations

import pathlib
import sys

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

TASK = "dupflux-bulk"
HEAD = '''"""parallel assembly test pass

SUMMARY: test
WHY: test
"""
FAMILY = "test"
PARENT = None
KIND = "pass"
RULES = []


def rewrite(ir, ctx):
'''
MARK = HEAD + '''    return list(ir) + [("rz", [1], float(ctx.Lx))]      # records the lattice of the job
'''
CRASH_LX4 = HEAD + '''    if ctx.Lx == 4:
        raise RuntimeError("test-crasher: only the 2x4 job fails")
    return list(ir)
'''


def _case(Lx):
    return next(c for c in U.task_cases(TASK, Lx) if len(c.factors) == 1)


def _job(case, passes, tag):
    spec = {"pieces": [{"task": TASK, "case": case.key, "lo": 0, "hi": 1, "start": False, "chain": []}],
            "passes": passes}
    return E.assembly_job({"case": case.key, "tag": tag, "signs": [], "angles": U.angle_set(case, 0)}, case, spec)


def test_assembly_chunks_partition_and_balance(tmp_path):
    p = tmp_path / "m.py"
    p.write_text(MARK)
    els = [E.chain_element(p, "pass")]
    jobs = [_job(_case(3 + k % 2), els, f"j{k}") for k in range(7)]
    for n in (1, 2, 3, 20):
        ch = E.assembly_chunks(jobs, n)
        assert sorted(i for c in ch for i in c) == list(range(7))
        assert all(c == sorted(c) for c in ch) and len(ch) == min(n, 7)
    assert E.assembly_chunks(jobs, 0) == [list(range(7))]
    # per-chunk limit follows the one-worker formula applied to the chunk's own jobs
    ch = E.assembly_chunks(jobs, 2)
    assert sum(E.assembly_timeout_s([jobs[i] for i in c]) - E.BUILD_STARTUP_S for c in ch) == pytest.approx(
        E.assembly_timeout_s(jobs) - E.BUILD_STARTUP_S)


def test_two_way_and_one_way_split_give_identical_irs(tmp_path):
    p = tmp_path / "m.py"
    p.write_text(MARK)
    els = [E.chain_element(p, "pass")]
    jobs = [_job(_case(3), els, "a"), _job(_case(4), els, "b"), _job(_case(3), els, "c"), _job(_case(4), els, "d")]
    one, _ = E.run_assembly(jobs, n_workers=1)
    two, st = E.run_assembly(jobs, n_workers=2, cores=[0, 1])
    assert len(st) == 2 and sorted(s["n_jobs"] for s in st) == [2, 2]
    assert [E.ir_to_json(list(x)) for x in one] == [E.ir_to_json(list(x)) for x in two]   # same IRs, same order
    assert [ir[-1][2] for ir in two] == [3.0, 4.0, 3.0, 4.0]                # job order kept, each sees its lattice


def test_failure_in_second_chunk_raises_assembly_error_naming_the_program(tmp_path):
    ok, bad = tmp_path / "ok.py", tmp_path / "bad.py"
    ok.write_text(MARK)
    bad.write_text(CRASH_LX4)
    eok, ebad = E.chain_element(ok, "pass"), E.chain_element(bad, "pass")
    jobs = [_job(_case(3), [eok, ebad], "x0"), _job(_case(4), [eok, ebad], "x1"), _job(_case(3), [eok, ebad], "x2")]
    ch = E.assembly_chunks(jobs, 2)
    assert 1 not in ch[0] and 1 in ch[1]                                   # the failing job is in the second chunk
    with pytest.raises(E.AssemblyError) as ei:
        E.run_assembly(jobs, n_workers=2)
    f = ei.value.failure
    assert f["reason"] == "build_error" and "test-crasher" in f["message"] and f["index"] == 1
    assert f["program"] == {"path": str(bad), "sha256": ebad["sha256"], "kind": "pass"}
    assert isinstance(ei.value, RuntimeError) and str(ei.value).startswith("assembly failed: build_error: ")
    with pytest.raises(E.AssemblyError) as e1:                              # the one-worker run reports the same job
        E.run_assembly(jobs, n_workers=1)
    assert e1.value.failure["index"] == f["index"] and e1.value.failure["program"] == f["program"]
