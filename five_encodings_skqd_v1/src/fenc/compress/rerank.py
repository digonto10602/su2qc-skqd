"""An archived program rebuilt at several angles, with a record of whether it called `ctx.baseline()`, and the multi-angle key
(plan prompts/005 sections 3.2, 3.3, 4; owner decisions of 2026-11-19 on Q10 and audit 006 N5; METHODS section 14).

The frozen evaluator (`fenc.compress.evaluate`) and the 48 archive entries are NOT changed: this module is a side record.  The program is built in a
fresh worker process under the vendored audit guard (the evaluator's isolation: no file writes, spawns or sockets; wall limit
`evaluate.build_timeout_s`), every `ctx.baseline` wrapped by a call counter.  The parent receives the circuits (QPY) and the call counts, counts the
circuits itself (`fenc.counts`) and sets `same_as_baseline` by comparing the delivered circuit with its own `ctx.baseline()` gate for gate.
`baseline_calls` is counted inside the worker: an audit aid, not a security boundary (a program written to hide a call could reach the unwrapped
function); `same_as_baseline` cannot be forged.

  program_rows(path, task_id, points=None, jobs=1)          rows, one per (case of mode "full", point), cases in task order, points in order
  entry_rows(task_id, entry_id, points=None, root=None, jobs=1)   the archived bytes of an entry or nothing (ValueError)
  statistic(rows, aggregate) / rank(stats)                  the key' of plan 005 D27: (CX, sum over the points of T, depth, wires), ties by id
  python -m fenc.compress.rerank --worker PROG JOBS OUT META   (internal) the worker

Row = {"case", "point" (id), "theta", "g2", "m", "cx", "n_rot", "t_fixed", "T", "depth", "qubits", "baseline_calls", "same_as_baseline"}.
Process protocol (plan 005 D26): one fresh worker per program, except the tasks of ISOLATE_BUILDS, which get one fresh worker per build (the circuit of
the adopted `lsh-diag` program depends on what its process built before, audit 006 N2).
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from .. import angles, counts
from . import evaluate as E
from . import tasks as T

TOL_PARAM = angles.TOL_PARAM
ISOLATE_BUILDS = ("lsh-diag",)      # tasks built one build per fresh worker; the others: one worker per program (plan 005 section 3.1)


class RerankError(Exception):
    """A program that cannot be re-built under the evaluator's rules (contract, build failure, timeout, gate set), a worker that did not report, or
    rows that contradict the skeleton rule (CX depending on the angle).  Never a row."""


# ------------------------------------------------------------------------------------------------ jobs
def _context(task_id, case, point):
    """The build context of `case` at `point`: ctx = case.context(theta); for lsh-diag also the coupling (g2, m) and the target amplitudes of the point
    (as `fenc.terms.m7` does)."""
    ctx = case.context(float(point["theta"]))
    if task_id == "lsh-diag":
        ctx.g2, ctx.m = float(point["g2"]), float(point["m"])
        ctx.amps = T.diag_target(ctx.Lx, float(point["theta"]), ctx.g2, ctx.m)[2]
    return ctx


def _jobs(task_id, points):
    """[(case, point)]: the cases of mode "full" in task order, for each the given points (None: angles.task_points(task_id, case.key))."""
    out = []
    for case in T.get(task_id).cases("full"):
        for p in (angles.task_points(task_id, case.key) if points is None else points):
            out.append((case, dict(p)))
    return out


def _ops(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(x) for x in i.operation.params)) for i in qc.data]


def _same_circuit(a, b) -> bool:
    """Gate-for-gate equality of two QuantumCircuits: wires, gate names and wires in order, parameters to TOL_PARAM (plan 005 T27)."""
    if a.num_qubits != b.num_qubits:
        return False
    x, y = _ops(a), _ops(b)
    return len(x) == len(y) and all(n1 == n2 and q1 == q2 and len(p1) == len(p2) and all(abs(u - v) <= TOL_PARAM for u, v in zip(p1, p2))
                                    for (n1, q1, p1), (n2, q2, p2) in zip(x, y))


# ------------------------------------------------------------------------------------------------ worker
def _run_worker(source: bytes, task_id, jobs):
    """One fresh guarded worker for `jobs` = [(case, point)] in order -> (circuits, baseline call counts)."""
    import fenc
    from qiskit import qpy

    timeout = E.build_timeout_s(len(jobs))
    with tempfile.TemporaryDirectory(prefix="fenc-rerank-") as td:
        td = pathlib.Path(td)
        prog, spec, out, meta, work = td / "program.py", td / "jobs.json", td / "out.qpy", td / "meta.json", td / "cwd"
        prog.write_bytes(source)
        spec.write_text(json.dumps({"task": task_id, "jobs": [[c.key, p] for c, p in jobs]}))
        work.mkdir()
        env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(work),
               "PYTHONPATH": str(pathlib.Path(fenc.__file__).resolve().parents[1]) + os.pathsep + os.environ.get("PYTHONPATH", "")}
        try:
            p = subprocess.run([sys.executable, "-m", "fenc.compress.rerank", "--worker", str(prog), str(spec), str(out), str(meta)],
                               capture_output=True, text=True, timeout=timeout, env=env, cwd=str(work))
        except subprocess.TimeoutExpired as exc:
            raise RerankError(f"build exceeded {timeout:g} s") from exc
        if not meta.exists() or meta.stat().st_size == 0:
            raise RerankError(f"worker ended without a report (exit {p.returncode}): {(p.stderr or p.stdout).strip()[-600:]}")
        rep = json.loads(meta.read_text())
        if rep["failure"] is not None:
            raise RerankError(rep["failure"])
        with open(out, "rb") as fh:
            circuits = qpy.load(fh)
    if len(circuits) != len(jobs) or len(rep["baseline_calls"]) != len(jobs):
        raise RerankError(f"incomplete worker report: {len(circuits)} circuits and {len(rep['baseline_calls'])} call counts for {len(jobs)} builds")
    return circuits, rep["baseline_calls"]


def _worker(prog, spec, out, meta):
    """The body of the worker process: builds the circuits under the audit guard and writes `out` (QPY) and `meta` (call counts, failure text)."""
    from qiskit import qpy
    from su2plaq.compress import builder as B
    from su2plaq.compress.evaluate import _install_audit_guard, load_program

    out_fh, meta_fh = open(out, "wb"), open(meta, "w")          # opened before the guard is installed: it denies every later write
    built, calls_all, failure = [], [], None
    job = json.loads(pathlib.Path(spec).read_text())
    try:
        task = T.get(job["task"])
        cases = {c.key: c for c in task.cases("full")}
        ctxs = []
        for key, p in job["jobs"]:
            ctx = _context(job["task"], cases[key], p)
            calls = []
            orig = ctx.baseline
            ctx.baseline = lambda theta=None, orig=orig, calls=calls: (calls.append(1), orig(theta))[1]
            ctxs.append((key, ctx, calls))
        _install_audit_guard([])
        mod = load_program(prog)
        for key, ctx, calls in ctxs:
            b = mod.build(ctx)
            if not isinstance(b, B.Builder):
                raise TypeError(f"{key}: build must return a Builder")
            built.append(b.circuit())
            calls_all.append(len(calls))
    except BaseException as exc:  # noqa: BLE001  -- reported to the parent as the failure text, which raises RerankError there
        n = len(built)
        failure = f"build {n} ({job['jobs'][n][0] if n < len(job['jobs']) else '?'}): {type(exc).__name__}: {exc}"
    if failure is None:
        qpy.dump(built, out_fh)
    out_fh.close()
    meta_fh.write(json.dumps({"baseline_calls": calls_all, "failure": failure}))
    meta_fh.close()


# ------------------------------------------------------------------------------------------------ rows
def program_rows(path, task_id, points=None, jobs=1) -> list:
    """The rows of the program at `path` for `task_id` (module docstring).  ValueError: unknown task.  RerankError: the evaluator's static scan fails
    (contract), a build fails, times out or writes a file, a gate outside the allowed set, an incomplete worker report -- with the program's message.
    `jobs`: how many build workers of an ISOLATE_BUILDS task run at a time (the rows do not depend on it); ignored for the other tasks."""
    source = pathlib.Path(path).read_bytes()
    todo = _jobs(task_id, points)
    try:
        E._scan(source)
    except Exception as exc:  # noqa: BLE001  -- ContractError / SyntaxError / UnicodeDecodeError of the vendored scanner, re-raised with its message
        raise RerankError(f"contract: {type(exc).__name__}: {exc}") from exc
    if task_id in ISOLATE_BUILDS:
        with ThreadPoolExecutor(max_workers=max(1, int(jobs))) as ex:
            parts = list(ex.map(lambda j: _run_worker(source, task_id, [j]), todo))
        circuits = [c for cs, _ in parts for c in cs]
        calls_all = [k for _, ks in parts for k in ks]
    else:
        circuits, calls_all = _run_worker(source, task_id, todo)
    rows = []
    for (case, pt), qc, calls in zip(todo, circuits, calls_all):
        bad = E._gate_violations(qc)
        if bad:
            raise RerankError(f"{case.key}: gates outside the allowed set: {bad}")
        lg = counts.logical(qc)
        base = _context(task_id, case, pt).baseline()
        rows.append({"case": case.key, "point": pt["id"], "theta": float(pt["theta"]), "g2": float(pt["g2"]), "m": float(pt["m"]), "cx": lg["cx"],
                     "n_rot": lg["n_rot"], "t_fixed": lg["t_fixed"], "T": counts.t_count(qc, T.EPS_T), "depth": lg["depth"], "qubits": qc.num_qubits,
                     "baseline_calls": int(calls), "same_as_baseline": _same_circuit(qc, base)})
    return rows


def entry_rows(task_id, entry_id, points=None, root=None, jobs=1) -> list:
    """`program_rows` of the archived program of the entry.  ValueError if the entry does not exist or if its program does not have the sha256
    recorded in the entry (the archived bytes are run, or nothing)."""
    from . import archive as A

    f = A.archive_dir(task_id, root) / "entries" / f"{entry_id}.json"
    if not f.is_file():
        raise ValueError(f"no archive entry {task_id}/{entry_id}")
    e = json.loads(f.read_text())
    path = A._root(root) / e["program"]
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != e["program_sha256"]:
        raise ValueError(f"archive program {e['program']} does not have the sha256 recorded in the entry {entry_id}")
    return program_rows(path, task_id, points, jobs)


# ------------------------------------------------------------------------------------------------ the key at several angles
def statistic(rows, aggregate) -> dict:
    """The multi-angle statistic of the rows of ONE entry (plan 005 D27).  `aggregate` "sum" | "max" over the cases (the task's own aggregation of the
    key); ValueError otherwise.  Every case must have the same list of points and one CX value (RerankError: the CX of a case depends on the angle).
    Keys: "cx", "depth", "qubits" (depth, wires: maximum over cases and points), "T_sum" (aggregate over the cases of the sum over the points),
    "n_points", "T_mean" = T_sum / n_points, "T_min", "T_max" (over the points of T aggregated over the cases), "T_by_point" {point id: T aggregated over
    the cases}, "key_multi" = [cx, T_sum, depth, qubits], "baseline_builds" (builds with baseline_calls > 0), "baseline_same_builds" (builds that
    returned the baseline circuit), "n_builds", "cases" [{"case", "cx", "depth", "qubits", "T_sum", "T_min", "T_max", "n_points", "baseline_builds",
    "baseline_same_builds"}]."""
    if aggregate not in ("sum", "max"):
        raise ValueError(f"aggregate must be 'sum' or 'max', not {aggregate!r}")
    agg = sum if aggregate == "sum" else max
    by = {}
    for r in rows:
        by.setdefault(r["case"], []).append(r)
    cases, ids = [], None
    for key, rs in by.items():
        if len({r["cx"] for r in rs}) != 1:
            raise RerankError(f"{key}: CX differs between angle points: {sorted({r['cx'] for r in rs})}")
        cases.append({"case": key, "cx": rs[0]["cx"], "depth": max(r["depth"] for r in rs), "qubits": max(r["qubits"] for r in rs),
                      "T_sum": sum(r["T"] for r in rs), "T_min": min(r["T"] for r in rs), "T_max": max(r["T"] for r in rs), "n_points": len(rs),
                      "baseline_builds": sum(1 for r in rs if r["baseline_calls"]), "baseline_same_builds": sum(1 for r in rs if r["same_as_baseline"])})
        if ids is None:
            ids = [r["point"] for r in rs]
        elif ids != [r["point"] for r in rs]:
            raise RerankError(f"{key}: the cases do not share one list of points")
    if not cases:
        raise RerankError("no rows")
    slots = [agg(by[c["case"]][i]["T"] for c in cases) for i in range(len(ids))]
    cx, t_sum = agg(c["cx"] for c in cases), agg(c["T_sum"] for c in cases)
    depth, qubits = max(c["depth"] for c in cases), max(c["qubits"] for c in cases)
    return {"cx": cx, "depth": depth, "qubits": qubits, "T_sum": t_sum, "n_points": len(ids), "T_mean": t_sum / len(ids), "T_min": min(slots),
            "T_max": max(slots), "T_by_point": dict(zip(ids, slots)), "key_multi": [cx, t_sum, depth, qubits],
            "baseline_builds": sum(c["baseline_builds"] for c in cases), "baseline_same_builds": sum(c["baseline_same_builds"] for c in cases),
            "n_builds": len(rows), "cases": cases}


def rank(stats) -> list:
    """The entry ids of `stats` ({entry id: statistic}) in ascending order of (key_multi, id)."""
    return sorted(stats, key=lambda i: (list(stats[i]["key_multi"]), i))


def dominates(b, a) -> bool:
    """Plan 005 section 3.2: the statistic `b` dominates `a` iff CX, depth and wires of `b` are <= those of `a`, T at every point of `a` is <= and at least
    one of these is strict.  Only a dominance is an angle-independent statement "b is cheaper"."""
    pts = list(a["T_by_point"])
    le = b["cx"] <= a["cx"] and b["depth"] <= a["depth"] and b["qubits"] <= a["qubits"] and all(b["T_by_point"][p] <= a["T_by_point"][p] for p in pts)
    lt = b["cx"] < a["cx"] or b["depth"] < a["depth"] or b["qubits"] < a["qubits"] or any(b["T_by_point"][p] < a["T_by_point"][p] for p in pts)
    return le and lt


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--worker":
        _worker(*sys.argv[2:])
    else:
        raise SystemExit("usage: python -m fenc.compress.rerank --worker <program> <jobs.json> <out.qpy> <meta.json>")
