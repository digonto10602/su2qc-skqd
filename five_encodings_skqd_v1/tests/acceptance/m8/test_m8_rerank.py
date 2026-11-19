"""M8 -- every archived program rebuilt at several angles, with a record of whether it called `ctx.baseline()` (owner decisions of
2026-11-19 on Q10 and on audit 006 N5); plan prompts/005 sections 3.2, 3.3, 4; METHODS section 14 ("Key at several angles",
"Baseline record").

Interface under test (new module `fenc.compress.rerank`; the frozen evaluator and the archive entries are not changed):
    rerank.program_rows(path, task_id, points=None) -> [row]
        the program built for every case of mode "full" (task order) at every point (point order) in ONE fresh worker process under the
        vendored audit guard, `ctx.baseline` wrapped by a call counter; points None = angles.task_points(task_id, case.key), else the given
        list for every case.  lsh-diag is built at the (g2, m) of the point.  A program that violates the evaluator's static contract
        (header, import whitelist, `open` ...), fails to build, or tries to write a file is a rerank.RerankError that carries the message --
        never a row.
        row = {"case", "point", "theta", "g2", "m", "cx", "n_rot", "t_fixed", "T", "depth", "qubits", "baseline_calls",
               "same_as_baseline"}; counts by fenc.counts on the delivered circuit; same_as_baseline: the delivered circuit equals
        ctx.baseline() gate for gate.
    rerank.ISOLATE_BUILDS = ("lsh-diag",)                 tasks built ONE BUILD per fresh worker instead of one worker per program (the adopted
        lsh-diag program's circuit depends on the process history); for them the rows do not depend on which other builds are requested
    rerank.entry_rows(task_id, entry_id, points=None, root=None) -> [row]   the archived program of the entry; ValueError if the entry does not
        exist or its program does not have the recorded sha256
    rerank.statistic(rows, aggregate) -> {"cx", "depth", "qubits", "T_sum", "n_points", "T_mean", "T_min", "T_max", "T_by_point",
        "key_multi" [cx, T_sum, depth, qubits], "baseline_builds", "baseline_same_builds", "n_builds", "cases" [...]}
        aggregate "sum" | "max" over the cases as the task's key; RerankError if the CX of a case differs between points
    rerank.rank(stats: {entry id: statistic}) -> [entry id]   ascending (key_multi, id)
Tolerances: plan 005 section 7 (T25: integers, exact).
"""
import hashlib
import json
import shutil
import textwrap

import pytest

from conftest import STUDY, circuit_ops, fenc, same_ops

HEAD = '"""SUMMARY: {summary}\n"""\nFAMILY = "test"\nPARENT = None\n'
SEED_BODY = '''
def build(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''
EPS_T = 1e-6


def _pt(theta, g2=4.0, m=0.75, tag=None):
    return {"id": tag or f"t:{theta:g}", "origin": "generic", "theta": float(theta), "g2": g2, "m": m, "twoB": None, "k": None}


def _program(tmp_path, name, body, summary="test program"):
    p = tmp_path / name
    p.write_text(HEAD.format(summary=summary) + textwrap.dedent(body))
    return p


def _recount(qc):
    from su2plaq.metrics.cliffordt import pygridsynth_tcount
    from su2plaq.metrics.logical import logical_metrics

    m = logical_metrics(qc)
    return {"cx": int(m["cx"]), "n_rot": int(m["n_rot"]), "t_fixed": int(m["t_fixed"]), "depth": int(m["depth"]),
            "T": int(m["t_fixed"] + sum(pygridsynth_tcount(a, EPS_T) for a in m["rz_angles"]))}


def _seed(task):
    return STUDY / "compress" / "programs" / task / "seed" / "000-general.py"


# ------------------------------------------------------------------------------------------------ the baseline record
@pytest.mark.parametrize("task", ["twelve-hop", "lsh-transcoder", pytest.param("spinnet-hop", marks=pytest.mark.slow),
                                  pytest.param("lsh-diag", marks=pytest.mark.slow)])
def test_M8_R1_the_seed_is_recorded_as_the_baseline_circuit(task):
    """The seed re-emits ctx.baseline(): every build must be recorded as a baseline call that returned the baseline circuit, with the
    production counts (positive control of the record)."""
    rerank, tasks = fenc("compress.rerank"), fenc("compress.tasks")
    pts = [_pt(0.37), _pt(-0.91, 2.0, 0.375)]
    rows = rerank.program_rows(_seed(task), task, points=pts)
    cases = tasks.get(task).cases("full")
    assert [(r["case"], r["point"]) for r in rows] == [(c.key, p["id"]) for c in cases for p in pts]
    it = iter(rows)
    for c in cases:
        for p in pts:
            r = next(it)
            assert set(r) == {"case", "point", "theta", "g2", "m", "cx", "n_rot", "t_fixed", "T", "depth", "qubits", "baseline_calls", "same_as_baseline"}
            assert r["baseline_calls"] >= 1 and r["same_as_baseline"] is True, (task, c.key, p["id"])
            ctx = c.context(p["theta"])
            if task == "lsh-diag":                       # the diagonal depends on the coupling: the point's (g2, m), not the angle's default
                ctx.g2, ctx.m = p["g2"], p["m"]
            base = ctx.baseline()
            want = _recount(base)
            assert {k: r[k] for k in want} == want and r["qubits"] == base.num_qubits, (task, c.key, p["id"])
            assert (r["theta"], r["g2"], r["m"]) == (p["theta"], p["g2"], p["m"])


def test_M8_R2_own_circuit_baseline_call_and_fallback_are_told_apart(tmp_path):
    """Three behaviours in one program: builds its own circuit (theta = 0.37), calls ctx.baseline() but returns its own circuit (theta =
    -0.91), falls back to the baseline circuit (theta = 1.7)."""
    from su2plaq.metrics.cliffordt import pygridsynth_tcount

    rerank = fenc("compress.rerank")
    body = '''
    def build(ctx):
        b = ctx.new_builder()
        if ctx.theta > 1:
            qc = ctx.baseline()
            anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
            b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
            return b
        if ctx.theta < 0:
            ctx.baseline()
        b.cx(0, 1)
        b.rz(ctx.theta, 0)
        return b
    '''
    pts = [_pt(0.37), _pt(-0.91), _pt(1.7)]
    rows = rerank.program_rows(_program(tmp_path, "001-three.py", body), "twelve-hop", points=pts)
    assert len(rows) == 3 * 3
    for r in rows:
        if r["point"] == "t:1.7":
            assert r["baseline_calls"] == 1 and r["same_as_baseline"] is True and r["cx"] > 1
            continue
        assert r["same_as_baseline"] is False and r["baseline_calls"] == (1 if r["point"] == "t:-0.91" else 0)
        assert (r["cx"], r["n_rot"], r["t_fixed"], r["qubits"]) == (1, 1, 0, 7)
        assert r["T"] == pygridsynth_tcount(r["theta"], EPS_T) > 0


def test_M8_R3_a_build_failure_is_an_error_not_a_row(tmp_path):
    rerank = fenc("compress.rerank")
    boom = _program(tmp_path, "002-boom.py", "\ndef build(ctx):\n    raise RuntimeError('boom-in-build')\n")
    with pytest.raises(rerank.RerankError, match="boom-in-build"):
        rerank.program_rows(boom, "twelve-hop", points=[_pt(0.37)])
    leak = tmp_path / "leak.txt"
    static = _program(tmp_path, "003-open.py", SEED_BODY.replace("    b = ctx.new_builder()\n", f"    open({str(leak)!r}, 'w').write('x')\n    b = ctx.new_builder()\n"))
    with pytest.raises(rerank.RerankError, match="open"):  # refused by the evaluator's static scan (contract), nothing is executed
        rerank.program_rows(static, "twelve-hop", points=[_pt(0.37)])
    writer = _program(tmp_path, "004-writer.py", "\nimport numpy as np\n" + SEED_BODY.replace(
        "    b = ctx.new_builder()\n", f"    np.savetxt({str(leak)!r}, np.zeros(2))\n    b = ctx.new_builder()\n"))
    with pytest.raises(rerank.RerankError, match="may not write"):   # passes the scan; the worker's audit guard denies the write
        rerank.program_rows(writer, "twelve-hop", points=[_pt(0.37)])
    assert not leak.exists()
    with pytest.raises(ValueError):
        rerank.program_rows(_seed("twelve-hop"), "no-such-task", points=[_pt(0.37)])


def test_M8_R4_entry_rows_runs_the_archived_bytes_or_nothing(tmp_path):
    rerank = fenc("compress.rerank")
    task, eid = "lsh-transcoder", "r00-seed-000"
    src = STUDY / "compress" / "archive" / task / "entries" / f"{eid}.json"
    e = json.loads(src.read_text())
    (tmp_path / "compress" / "archive" / task / "entries").mkdir(parents=True)
    shutil.copy(src, tmp_path / "compress" / "archive" / task / "entries" / f"{eid}.json")
    prog = tmp_path / e["program"]
    prog.parent.mkdir(parents=True)
    prog.write_bytes((STUDY / e["program"]).read_bytes())
    prog.chmod(0o644)
    assert hashlib.sha256(prog.read_bytes()).hexdigest() == e["program_sha256"]
    rows = rerank.entry_rows(task, eid, points=[_pt(0.37)], root=tmp_path)
    assert rows == rerank.entry_rows(task, eid, points=[_pt(0.37)]) and len(rows) == 2 and all(r["same_as_baseline"] for r in rows)
    prog.write_text(prog.read_text() + "\n# edited after archiving\n")
    with pytest.raises(ValueError, match="sha256"):
        rerank.entry_rows(task, eid, points=[_pt(0.37)], root=tmp_path)
    with pytest.raises(ValueError):
        rerank.entry_rows(task, "r99-none-999", points=[_pt(0.37)], root=tmp_path)


@pytest.mark.slow
def test_M8_R5_lsh_diag_is_built_at_the_coupling_of_the_point():
    """The LSH diagonal depends on (g2, m).  At one angle, two couplings on and one off the study's line m = 3 g2 / 16: the seed must deliver the
    production diagonal of THAT coupling (compared gate for gate with fenc.terms.build_term lowered)."""
    from su2plaq.metrics.logical import lower

    rerank, terms = fenc("compress.rerank"), fenc("terms")
    pts = [_pt(0.5, 4.0, 0.75, "a"), _pt(0.5, 2.0, 0.375, "b"), _pt(0.5, 4.0, 0.3, "c")]
    rows = [r for r in rerank.program_rows(_seed("lsh-diag"), "lsh-diag", points=pts) if r["case"] == "2x2"]
    assert [r["point"] for r in rows] == ["a", "b", "c"]
    counts = []
    for r, p in zip(rows, pts):
        qc = lower(terms.build_term("lsh", 2, "diag", 0, p["theta"], p["g2"], p["m"]).circuit)
        want = _recount(qc)
        assert {k: r[k] for k in want} == want and r["same_as_baseline"] is True, p["id"]
        counts.append(circuit_ops(qc))
    assert not same_ops(counts[0], counts[1]) and not same_ops(counts[0], counts[2])      # the three couplings really give different circuits


# ------------------------------------------------------------------------------------------------ the process protocol
COUNTER_BODY = '''
BUILDS = [0]


def build(ctx):
    BUILDS[0] += 1                      # how many builds this interpreter has done, written into the circuit as T gates on distinct wires
    b = ctx.new_builder()
    for w in range(BUILDS[0]):
        b.t(w)
    return b
'''


def test_M8_R7_one_worker_per_entry_builds_in_the_order_of_the_rows(tmp_path):
    """Protocol of plan 005 section 3.1: one fresh worker per program, cases in task order, points in order.  A program that counts its own
    builds shows it (twelve-hop: 3 cases x 2 points)."""
    rerank = fenc("compress.rerank")
    assert "twelve-hop" not in rerank.ISOLATE_BUILDS and "spinnet-hop" not in rerank.ISOLATE_BUILDS
    prog = _program(tmp_path, "005-counter.py", COUNTER_BODY)
    rows = rerank.program_rows(prog, "twelve-hop", points=[_pt(0.37), _pt(1.7)])
    assert [r["t_fixed"] for r in rows] == [1, 2, 3, 4, 5, 6] and all(r["cx"] == 0 and r["baseline_calls"] == 0 for r in rows)
    again = rerank.program_rows(prog, "twelve-hop", points=[_pt(0.37), _pt(1.7)])
    assert [r["t_fixed"] for r in again] == [1, 2, 3, 4, 5, 6]            # a new worker every call: nothing survives between calls


@pytest.mark.slow
def test_M8_R7_lsh_diag_is_built_one_build_per_fresh_worker(tmp_path):
    """The adopted lsh-diag program's circuit depends on what its process built before (audit 006 N2; plan 005 P4: 3 of 63 builds), so this task
    gets one fresh worker per build: the counting program sees one build every time."""
    rerank = fenc("compress.rerank")
    assert tuple(rerank.ISOLATE_BUILDS) == ("lsh-diag",)
    prog = _program(tmp_path, "006-counter.py", COUNTER_BODY)
    rows = rerank.program_rows(prog, "lsh-diag", points=[_pt(0.37), _pt(-0.91, 2.0, 0.375)])
    assert len(rows) == 6 and [r["t_fixed"] for r in rows] == [1] * 6


# ------------------------------------------------------------------------------------------------ the multi-angle key
def _rows(case, cx, Ts, depth=5, qubits=4, calls=None, same=None):
    calls = calls or [0] * len(Ts)
    same = same or [False] * len(Ts)
    return [{"case": case, "point": f"p{i}", "theta": 0.1 * (i + 1), "g2": 4.0, "m": 0.75, "cx": cx, "n_rot": 1, "t_fixed": 0, "T": t, "depth": depth,
             "qubits": qubits, "baseline_calls": c, "same_as_baseline": s} for i, (t, c, s) in enumerate(zip(Ts, calls, same))]


def test_M8_R6_statistic_and_rank():
    rerank = fenc("compress.rerank")
    rows = _rows("a", 10, [100, 104, 99], depth=7, qubits=5, calls=[0, 2, 1], same=[False, False, True]) + _rows("b", 3, [50, 40, 61], depth=9, qubits=4)
    s = rerank.statistic(rows, "sum")
    assert (s["cx"], s["depth"], s["qubits"], s["T_sum"], s["n_points"], s["n_builds"]) == (13, 9, 5, 454, 3, 6)
    assert s["T_mean"] == pytest.approx(454 / 3, rel=1e-15) and (s["T_min"], s["T_max"]) == (144, 160)          # per point: 150, 144, 160
    assert s["T_by_point"] == {"p0": 150, "p1": 144, "p2": 160} and s["key_multi"] == [13, 454, 9, 5]
    assert (s["baseline_builds"], s["baseline_same_builds"]) == (2, 1)
    assert [(c["case"], c["cx"], c["T_sum"], c["T_min"], c["T_max"], c["n_points"], c["baseline_builds"]) for c in s["cases"]] == \
        [("a", 10, 303, 99, 104, 3, 2), ("b", 3, 151, 40, 61, 3, 0)]
    m = rerank.statistic(rows, "max")                       # twelve-hop: every element is the maximum over the cases
    assert (m["cx"], m["depth"], m["qubits"], m["T_sum"], m["T_min"], m["T_max"]) == (10, 9, 5, 303, 99, 104) and m["key_multi"] == [10, 303, 9, 5]
    assert m["T_by_point"] == {"p0": 100, "p1": 104, "p2": 99}
    bad = _rows("a", 10, [100, 104]) + [dict(_rows("a", 11, [99])[0], point="p2")]
    with pytest.raises(rerank.RerankError):                 # CX is the first key element: it must not depend on the angle
        rerank.statistic(bad, "sum")
    with pytest.raises(ValueError):
        rerank.statistic(rows, "mean")
    stats = {"r02-B-002": {"key_multi": [10, 300, 9, 5]}, "r01-A-001": {"key_multi": [10, 300, 9, 5]}, "r03-C-003": {"key_multi": [10, 299, 50, 9]},
             "r00-seed-000": {"key_multi": [11, 1, 1, 1]}}
    assert rerank.rank(stats) == ["r03-C-003", "r01-A-001", "r02-B-002", "r00-seed-000"]          # CX first, then T sum, depth, wires; ties by id
