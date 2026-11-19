"""Planner prototype (plan 005): every archive entry rebuilt at the study's angle points with ctx.baseline wrapped.  Not production code.
usage: python proto_rerank.py <task> <entry-id> <out.json> [case-key point-index]   (the optional pair: ONE build in a fresh process)
The program runs in this process under the vendored audit guard (no file writes, no process spawns); the result leaves through stdout."""
import hashlib, json, pathlib, sys, time
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "src"))
import fenc  # noqa
from fenc import counts, ks
from fenc.params import POINTS
from fenc.compress import tasks as T

GENERIC = (0.37, -0.91, 1.7, 0.123, -2.9)

def lattice_points(Lx):
    out = [dict(label=f"generic {th:g}", origin="generic", theta=th, g2=T.diag_point(th)[0], m=T.diag_point(th)[1]) for th in GENERIC]
    for g2 in (4.0, 2.0):
        for twoB in (0, 2):
            dt = ks.reference(Lx, g2, twoB)["dt"]
            out += [dict(label=f"2x{Lx} g2={g2:g} 2B={twoB} k={k}", origin="production", theta=k * dt, g2=g2, m=POINTS[g2]) for k in (1, 2, 3, 4)]
    return out

def case_points(task_id, case):
    if task_id in ("spinnet-hop", "lsh-diag"):
        return lattice_points(int(case.key[2]))
    if task_id == "twelve-hop":
        pts = lattice_points(2)[:5]
        for Lx in (2, 3, 4):
            pts += lattice_points(Lx)[5:]
        return pts
    return lattice_points(2)[:5]            # lsh-transcoder: angle-free circuits; the five generic angles show it

def ops(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(p) for p in i.operation.params)) for i in qc.data]

def main():
    task_id, eid, outp = sys.argv[1:4]
    only = (sys.argv[4], int(sys.argv[5])) if len(sys.argv) > 5 else None
    e = json.loads((STUDY / "compress/archive" / task_id / "entries" / f"{eid}.json").read_text())
    path = STUDY / e["program"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == e["program_sha256"]
    task = T.get(task_id)
    jobs = []
    for case in task.cases("full"):
        for ip, p in enumerate(case_points(task_id, case)):
            if only and (case.key, ip) != only:
                continue
            ctx = case.context(p["theta"])
            if task_id == "lsh-diag":
                ctx.g2, ctx.m = float(p["g2"]), float(p["m"])
                ctx.amps = T.diag_target(ctx.Lx, float(p["theta"]), ctx.g2, ctx.m)[2]
            jobs.append((case, ip, p, ctx))
    from su2plaq.compress.evaluate import _install_audit_guard, load_program
    from su2plaq.compress import builder as B
    import su2plaq.metrics.cliffordt, su2plaq.metrics.logical  # noqa
    counts.t_count(jobs[0][3].baseline(), 1e-6)          # warm imports before the guard
    fh = open(outp, "w")
    _install_audit_guard([])
    mod = load_program(path)
    rows = []
    t0 = time.time()
    for case, ip, p, ctx in jobs:
        calls = []
        orig = ctx.baseline
        ctx.baseline = lambda theta=None, orig=orig, calls=calls: (calls.append(1), orig(theta))[1]
        t1 = time.time()
        b = mod.build(ctx)
        assert isinstance(b, B.Builder)
        qc = b.circuit()
        tb = time.time() - t1
        lg = counts.logical(qc)
        rows.append(dict(case=case.key, point=ip, label=p["label"], origin=p["origin"], theta=p["theta"], g2=p["g2"], m=p["m"], cx=lg["cx"], n_rot=lg["n_rot"],
                         t_fixed=lg["t_fixed"], depth=lg["depth"], qubits=qc.num_qubits, T=counts.t_count(qc, 1e-6), baseline_calls=len(calls),
                         same_as_baseline=ops(qc) == ops(orig()), build_s=round(tb, 3)))
    fh.write(json.dumps(dict(task=task_id, entry=eid, key=e["key"], aggregate=task.aggregate, rows=rows, wall_s=round(time.time() - t0, 1)), indent=1))
    fh.close()
    print(task_id, eid, "builds", len(rows), "wall", round(time.time() - t0, 1), "s", "baseline calls in", sum(1 for r in rows if r["baseline_calls"]), "builds", flush=True)

main()
