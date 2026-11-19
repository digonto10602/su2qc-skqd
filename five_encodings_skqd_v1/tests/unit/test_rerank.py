"""Plan 005 step 8.3: fenc.compress.rerank -- failure modes of the worker, the statistic of one case, dominance, process protocol (small programs)."""
import json
import pathlib
import subprocess
import textwrap

import pytest

from fenc.compress import rerank

HEAD = '"""SUMMARY: test program\n"""\nFAMILY = "test"\nPARENT = None\n'
COUNTER = '''
BUILDS = [0]


def build(ctx):
    BUILDS[0] += 1
    b = ctx.new_builder()
    for w in range(BUILDS[0]):
        b.t(w)
    return b
'''
STUDY = pathlib.Path(__file__).resolve().parents[2]


def _pt(theta, g2=4.0, m=0.75):
    return {"id": f"t:{theta:g}", "origin": "generic", "theta": float(theta), "g2": g2, "m": m, "twoB": None, "k": None}


def _prog(tmp_path, body=COUNTER, name="001-x.py"):
    p = tmp_path / name
    p.write_text(HEAD + textwrap.dedent(body))
    return p


# ---------------------------------------------------------------------------------------------- the worker report
class _Done:
    returncode, stdout, stderr = 0, "", ""


def _fake_run(meta_text=None, exc=None):
    def run(cmd, **kw):
        if exc is not None:
            raise exc
        meta = pathlib.Path(cmd[-1])
        if meta_text is not None:
            meta.write_text(meta_text)
        return _Done()
    return run


def test_a_worker_without_a_report_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(subprocess, "run", _fake_run(None))
    with pytest.raises(rerank.RerankError, match="without a report"):
        rerank.program_rows(_prog(tmp_path), "twelve-hop", points=[_pt(0.37)])


def test_a_failure_text_of_the_worker_is_raised_with_its_message(monkeypatch, tmp_path):
    monkeypatch.setattr(subprocess, "run", _fake_run(json.dumps({"baseline_calls": [], "failure": "build 0 (eta=i): RuntimeError: boom"})))
    with pytest.raises(rerank.RerankError, match="boom"):
        rerank.program_rows(_prog(tmp_path), "twelve-hop", points=[_pt(0.37)])


def test_an_incomplete_worker_report_is_an_error(monkeypatch, tmp_path):
    """The report claims success but delivers fewer circuits / call counts than builds."""
    from qiskit import QuantumCircuit, qpy

    def run(cmd, **kw):
        out, meta = pathlib.Path(cmd[-2]), pathlib.Path(cmd[-1])
        with open(out, "wb") as fh:
            qpy.dump([QuantumCircuit(2)], fh)
        meta.write_text(json.dumps({"baseline_calls": [0], "failure": None}))
        return _Done()

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(rerank.RerankError, match="incomplete worker report"):
        rerank.program_rows(_prog(tmp_path), "twelve-hop", points=[_pt(0.37)])          # 3 cases x 1 point = 3 builds


def test_a_timeout_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(subprocess, "run", _fake_run(exc=subprocess.TimeoutExpired(cmd="x", timeout=1)))
    with pytest.raises(rerank.RerankError, match="exceeded"):
        rerank.program_rows(_prog(tmp_path), "twelve-hop", points=[_pt(0.37)])


def test_a_contract_violation_is_an_error_before_anything_runs(tmp_path):
    p = tmp_path / "002-bad.py"
    p.write_text("import os\n")
    with pytest.raises(rerank.RerankError, match="contract"):
        rerank.program_rows(p, "twelve-hop", points=[_pt(0.37)])


# ---------------------------------------------------------------------------------------------- statistic, rank, dominance
def _rows(case, cx, Ts, depth=5, qubits=4):
    return [{"case": case, "point": f"p{i}", "theta": 0.1, "g2": 4.0, "m": 0.75, "cx": cx, "n_rot": 1, "t_fixed": 0, "T": t, "depth": depth, "qubits": qubits,
             "baseline_calls": 0, "same_as_baseline": False} for i, t in enumerate(Ts)]


def test_statistic_of_one_case_and_its_refusals():
    s = rerank.statistic(_rows("only", 7, [10, 12, 11]), "sum")
    assert (s["cx"], s["T_sum"], s["T_min"], s["T_max"], s["n_points"], s["n_builds"]) == (7, 33, 10, 12, 3, 3)
    assert s["T_mean"] == 11.0 and s["T_by_point"] == {"p0": 10, "p1": 12, "p2": 11} and s["key_multi"] == [7, 33, 5, 4]
    assert [c["case"] for c in s["cases"]] == ["only"] and rerank.statistic(_rows("only", 7, [10, 12, 11]), "max")["key_multi"] == s["key_multi"]
    with pytest.raises(rerank.RerankError, match="no rows"):
        rerank.statistic([], "sum")
    with pytest.raises(rerank.RerankError, match="share one list of points"):
        rerank.statistic(_rows("a", 1, [1, 2]) + _rows("b", 1, [1, 2, 3]), "sum")
    with pytest.raises(ValueError):
        rerank.statistic(_rows("a", 1, [1]), "median")


def test_dominance_needs_everything_nowhere_worse_and_one_strict():
    def st(cx, depth, qubits, T):
        return {"cx": cx, "depth": depth, "qubits": qubits, "T_by_point": dict(enumerate(T))}

    a = st(10, 5, 4, [100, 100])
    assert rerank.dominates(st(10, 5, 4, [100, 99]), a) and rerank.dominates(st(9, 5, 4, [100, 100]), a)
    assert not rerank.dominates(a, a)                                          # equal everywhere: no strict element
    assert not rerank.dominates(st(10, 5, 4, [90, 101]), a)                    # fewer T at one angle, more at the other: order depends on the angle
    assert not rerank.dominates(st(10, 6, 4, [50, 50]), a)                     # deeper


# ---------------------------------------------------------------------------------------------- process protocol
@pytest.mark.slow
def test_the_rows_of_an_isolated_task_do_not_depend_on_jobs(tmp_path):
    prog = _prog(tmp_path)
    pts = [_pt(0.37)]
    one = rerank.program_rows(prog, "lsh-diag", points=pts, jobs=1)
    four = rerank.program_rows(prog, "lsh-diag", points=pts, jobs=4)
    assert one == four and [r["t_fixed"] for r in one] == [1, 1, 1]
