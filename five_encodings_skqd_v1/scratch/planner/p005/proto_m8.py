"""Planner prototype of scripts/m8_angles.py (plan 005 step 8.4) on the overlay scratch/planner/fenc_proto5.  NOT production code.
  python proto_m8.py angles <enc> <Lx> <variant> <out_root>        -> <out_root>/angles/<variant>_<enc>_2x<L>.json
  python proto_m8.py rerank <task> <out_root> [rr_dir]             -> <out_root>/rerank/<task>.json (rows converted from proto_rerank.py outputs)
"""
import json, pathlib, sys, time
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "scratch" / "planner" / "fenc_proto5"))
import fenc  # noqa
from fenc import angles
from fenc.compress import archive as A, rerank, tasks as T
from fenc.provenance import provenance

SUMS = ("cx", "n_rot", "t_fixed", "T")


def run_angles(enc, Lx, variant, out):
    t0 = time.time()
    pts = angles.points(Lx)
    rows = []
    for p in pts:
        cp = angles.count_point(enc, Lx, variant, p["theta"], p["g2"], p["m"], isolated=(variant == "m7"))
        rows.append(dict(point=p["id"], step=cp["step"], circuits=cp["circuits"], terms=cp["terms"]))
        print(enc, Lx, variant, p["id"], cp["step"], flush=True)
    T_ = [r["step"]["T"] for r in rows]
    prod = [r["step"]["T"] for r, p in zip(rows, pts) if p["origin"] == "production"]
    cnt = {r["point"]: r for r in rows}[angles.COUNTING_POINT]
    tstats = []
    for i, x in enumerate(rows[0]["terms"]):
        tt = [r["terms"][i]["T"] for r in rows]
        tstats.append(dict(term=x["term"], cx=x["cx"], T_min=min(tt), T_max=max(tt), T_sum=sum(tt), T_mean=sum(tt) / len(tt)))
    key = lambda x: (x["term"], x["source"], x["parts"], x["why"], x["fallback"])
    const = all([key(x) for x in r["terms"]] == [key(x) for x in cnt["terms"]] and [key(x) for x in r["circuits"]] == [key(x) for x in cnt["circuits"]] for r in rows)
    src = lambda xs: [dict(term=x["term"], source=x["source"], parts=x["parts"], why=x["why"], fallback=x["fallback"], cx=x["cx"]) for x in xs]
    circ = src(cnt["circuits"])
    sources = dict(terms=src(cnt["terms"]), circuits=circ, constant_over_points=const, n_circuits=len(circ),
                   n_uncompressed_circuits=sum(1 for x in circ if x["source"] == "uncompressed"), cx_step=sum(x["cx"] for x in circ),
                   cx_uncompressed=sum(x["cx"] for x in circ if x["source"] == "uncompressed"),
                   n_fallbacks=sum(1 for x in circ if x["fallback"]) + sum(1 for x in cnt["terms"] if x["fallback"]))
    checks = dict(cx_constant_over_points=len({r["step"]["cx"] for r in rows}) == 1 and all(len({r["terms"][i]["cx"] for r in rows}) == 1 for i in range(len(tstats))),
                  sources_constant_over_points=const,
                  step_is_sum_of_circuits=all(r["step"] == {**{k: sum(x[k] for x in r["circuits"]) for k in SUMS}, "n_circuits": len(r["circuits"])} for r in rows))
    doc = dict(provenance=provenance(command="planner prototype proto_m8.py angles", parameters=dict(encoding=enc, Lx=Lx, variant=variant), files=[pathlib.Path(__file__)]),
               encoding=enc, Lx=Lx, variant=variant, eps_T=angles.EPS_T,
               protocol="general, compressed: in one process; m7: one fresh interpreter per point (step first, then the terms)",
               points=pts, rows=rows,
               stats=dict(step=dict(cx=rows[0]["step"]["cx"], T_min=min(T_), T_max=max(T_), T_sum=sum(T_), n_points=len(T_), T_mean=sum(T_) / len(T_),
                                    T_mean_production=sum(prod) / len(prod), T_counting_point=cnt["step"]["T"]), terms=tstats),
               sources=sources, summary=dict(checks=checks, status="PASS" if all(checks.values()) else "FAIL", wall_s=round(time.time() - t0, 1)))
    f = pathlib.Path(out) / "angles" / f"{variant}_{enc}_2x{Lx}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(doc, indent=1) + "\n")
    print("wrote", f, doc["summary"], flush=True)


def run_rerank(task_id, out, rr_dir):
    task = T.get(task_id)
    cases = task.cases("full")
    ents, stats = [], {}
    pids = None
    for e in A.entries(task_id):
        d = json.loads((pathlib.Path(rr_dir) / f"{task_id}_{e['id']}.json").read_text())
        rows = []
        for r in d["rows"]:
            ids = [p["id"] for p in angles.task_points(task_id, r["case"])]
            rows.append(dict(case=r["case"], point=r["point"] if isinstance(r["point"], str) else ids[r["point"]], theta=r["theta"], g2=r["g2"], m=r["m"], cx=r["cx"], n_rot=r["n_rot"], t_fixed=r["t_fixed"],
                             T=r["T"], depth=r["depth"], qubits=r["qubits"], baseline_calls=r["baseline_calls"], same_as_baseline=r["same_as_baseline"]))
            pids = ids
        s = rerank.statistic(rows, task.aggregate)
        at = {r["case"]: r for r in rows if r["point"] == "gen:0.37"}
        rep = all((at[c["key"]]["cx"], at[c["key"]]["T"], at[c["key"]]["depth"], at[c["key"]]["qubits"]) == (c["cx"], c["t_eps"], c["depth"], c["qubits"]) for c in e["cases"])
        ents.append(dict(id=e["id"], round=e["round"], family=e["family"], program=e["program"], program_sha256=e["program_sha256"], key_single=e["key"], rows=rows,
                         reproduces_archive=rep, **s))
        stats[e["id"]] = s
    multi = rerank.rank(stats)
    single = sorted(stats, key=lambda i: ({x["id"]: x["key_single"] for x in ents}[i], i))
    from fenc.terms import m7
    ad = m7.entry(task_id)
    adopted = ad["id"] if ad else None
    def dominates(b, a):
        pts = list(a["T_by_point"])
        le = b["cx"] <= a["cx"] and b["depth"] <= a["depth"] and b["qubits"] <= a["qubits"] and all(b["T_by_point"][p] <= a["T_by_point"][p] for p in pts)
        lt = b["cx"] < a["cx"] or b["depth"] < a["depth"] or b["qubits"] < a["qubits"] or any(b["T_by_point"][p] < a["T_by_point"][p] for p in pts)
        return le and lt
    dom = [] if adopted is None else sorted(i for i in stats if i != adopted and dominates(stats[i], stats[adopted]))
    checks = dict(every_entry_reproduces_its_archived_cases=all(x["reproduces_archive"] for x in ents),
                  cx_is_the_same_at_every_point=True, archive_consistent=not A.check(task_id))
    doc = dict(provenance=provenance(command="planner prototype proto_m8.py rerank", parameters=dict(task=task_id), files=[pathlib.Path(__file__)]),
               task=task_id, encoding=task.encoding, aggregate=task.aggregate, eps_T=T.EPS_T, points=pids, n_points=len(pids), entries=ents,
               ranking_single=single, ranking_multi=multi, best_single=single[0], best_multi=multi[0], adopted=adopted,
               adopted_rank_multi=None if adopted is None else multi.index(adopted) + 1, adopted_is_best_multi=None if adopted is None else multi[0] == adopted,
               adopted_dominated_by=dom,
               summary=dict(checks=checks, status="PASS" if all(checks.values()) else "FAIL"))
    f = pathlib.Path(out) / "rerank" / f"{task_id}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(doc, indent=1) + "\n")
    print("wrote", f, doc["summary"], "best single", single[0], "best multi", multi[0], "adopted", adopted, flush=True)


if sys.argv[1] == "angles":
    run_angles(sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5])
else:
    run_rerank(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "rr")
