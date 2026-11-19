"""Plan 005 section 3.2 / 3.3 (prototype): an archived program rebuilt at the angle points with `ctx.baseline` counted; the multi-angle key."""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile

from .. import angles, counts
from . import evaluate as E
from . import tasks as T


class RerankError(Exception):
    pass


def _context(task_id, case, p):
    ctx = case.context(float(p["theta"]))
    if task_id == "lsh-diag":
        ctx.g2, ctx.m = float(p["g2"]), float(p["m"])
        ctx.amps = T.diag_target(ctx.Lx, float(p["theta"]), ctx.g2, ctx.m)[2]
    return ctx


def _jobs(task_id, points):
    task = T.get(task_id)
    out = []
    for case in task.cases("full"):
        for p in (angles.task_points(task_id, case.key) if points is None else points):
            out.append((case, dict(p)))
    return out


def _ops(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(x) for x in i.operation.params)) for i in qc.data]


ISOLATE_BUILDS = ("lsh-diag",)     # tasks whose programs are built one build per fresh worker (plan 005 section 3.1: the build of the adopted
                                   # lsh-diag program depends on what the process built before)


def _run_worker(source, task_id, jobs):
    """One fresh guarded worker for `jobs` = [(case, point)] in order -> (circuits, baseline call counts)."""
    import fenc
    from qiskit import qpy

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
                               capture_output=True, text=True, timeout=E.build_timeout_s(len(jobs)), env=env, cwd=str(work))
        except subprocess.TimeoutExpired as exc:
            raise RerankError(f"build exceeded {E.build_timeout_s(len(jobs)):g} s") from exc
        if not meta.exists() or meta.stat().st_size == 0:
            raise RerankError(f"worker ended without a report (exit {p.returncode}): {(p.stderr or p.stdout).strip()[-600:]}")
        rep = json.loads(meta.read_text())
        if rep["failure"] is not None:
            raise RerankError(rep["failure"])
        with open(out, "rb") as fh:
            circuits = qpy.load(fh)
    if len(circuits) != len(jobs) or len(rep["baseline_calls"]) != len(jobs):
        raise RerankError("incomplete worker report")
    return circuits, rep["baseline_calls"]


def program_rows(path, task_id, points=None, jobs=1):
    source = pathlib.Path(path).read_bytes()
    todo = _jobs(task_id, points)
    try:
        E._scan(source)
    except Exception as exc:  # noqa: BLE001  (ContractError / SyntaxError / UnicodeDecodeError of the vendored scanner)
        raise RerankError(f"contract: {type(exc).__name__}: {exc}") from exc
    if task_id in ISOLATE_BUILDS:
        from concurrent.futures import ThreadPoolExecutor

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
        rows.append(dict(case=case.key, point=pt["id"], theta=float(pt["theta"]), g2=float(pt["g2"]), m=float(pt["m"]), cx=lg["cx"], n_rot=lg["n_rot"],
                         t_fixed=lg["t_fixed"], T=counts.t_count(qc, T.EPS_T), depth=lg["depth"], qubits=qc.num_qubits, baseline_calls=int(calls),
                         same_as_baseline=_ops(qc) == _ops(base)))
    return rows


def entry_rows(task_id, entry_id, points=None, root=None, jobs=1):
    from . import archive as A

    f = A.archive_dir(task_id, root) / "entries" / f"{entry_id}.json"
    if not f.is_file():
        raise ValueError(f"no archive entry {task_id}/{entry_id}")
    e = json.loads(f.read_text())
    path = A._root(root) / e["program"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != e["program_sha256"]:
        raise ValueError(f"archive program {e['program']} does not have the sha256 recorded in {entry_id}")
    return program_rows(path, task_id, points, jobs)


def statistic(rows, aggregate):
    if aggregate not in ("sum", "max"):
        raise ValueError(aggregate)
    cases, ids = [], None
    by = {}
    for r in rows:
        by.setdefault(r["case"], []).append(r)
    for key, rs in by.items():
        if len({r["cx"] for r in rs}) != 1:
            raise RerankError(f"{key}: CX differs between angle points: {sorted({r['cx'] for r in rs})}")
        cases.append(dict(case=key, cx=rs[0]["cx"], depth=max(r["depth"] for r in rs), qubits=max(r["qubits"] for r in rs), T_sum=sum(r["T"] for r in rs),
                          T_min=min(r["T"] for r in rs), T_max=max(r["T"] for r in rs), n_points=len(rs),
                          baseline_builds=sum(1 for r in rs if r["baseline_calls"]), baseline_same_builds=sum(1 for r in rs if r["same_as_baseline"])))
        if ids is None:
            ids = [r["point"] for r in rs]
        elif ids != [r["point"] for r in rs]:
            raise RerankError(f"{key}: the cases do not share one list of points")
    agg = sum if aggregate == "sum" else max
    slots = [agg(by[c["case"]][i]["T"] for c in cases) for i in range(len(ids))]
    return dict(cx=agg(c["cx"] for c in cases), depth=max(c["depth"] for c in cases), qubits=max(c["qubits"] for c in cases),
                T_sum=agg(c["T_sum"] for c in cases), n_points=len(ids), T_mean=agg(c["T_sum"] for c in cases) / len(ids), T_min=min(slots), T_max=max(slots),
                T_by_point=dict(zip(ids, slots)), key_multi=[agg(c["cx"] for c in cases), agg(c["T_sum"] for c in cases), max(c["depth"] for c in cases),
                                                            max(c["qubits"] for c in cases)],
                baseline_builds=sum(c["baseline_builds"] for c in cases), baseline_same_builds=sum(c["baseline_same_builds"] for c in cases), n_builds=len(rows),
                cases=cases)


def rank(stats):
    return sorted(stats, key=lambda i: (list(stats[i]["key_multi"]), i))


def _worker(prog, spec, out, meta):
    from qiskit import qpy
    from su2plaq.compress import builder as B
    from su2plaq.compress.evaluate import _install_audit_guard, load_program

    out_fh, meta_fh = open(out, "wb"), open(meta, "w")
    built, calls_all, failure = [], [], None
    try:
        job = json.loads(pathlib.Path(spec).read_text())
        task = T.get(job["task"])
        cases = {c.key: c for c in task.cases("full")}
        ctxs = []
        for key, p in job["jobs"]:
            ctx = _context(job["task"], cases[key], p)
            calls = []
            orig = ctx.baseline
            ctx.baseline = lambda theta=None, orig=orig, calls=calls: (calls.append(1), orig(theta))[1]
            ctxs.append((key, p, ctx, calls))
        _install_audit_guard([])
        mod = load_program(prog)
        for key, p, ctx, calls in ctxs:
            b = mod.build(ctx)
            if not isinstance(b, B.Builder):
                raise TypeError(f"{key}: build must return a Builder")
            built.append(b.circuit())
            calls_all.append(len(calls))
    except BaseException as exc:  # noqa: BLE001
        failure = f"build {len(built)} ({job['jobs'][len(built)][0] if len(built) < len(job['jobs']) else '?'}): {type(exc).__name__}: {exc}"
    if failure is None:
        qpy.dump(built, out_fh)
    out_fh.close()
    meta_fh.write(json.dumps({"baseline_calls": calls_all, "failure": failure}))
    meta_fh.close()


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--worker":
        _worker(*sys.argv[2:])
    else:
        raise SystemExit("usage: python -m fenc.compress.rerank --worker <program> <jobs.json> <out.qpy> <meta.json>")
