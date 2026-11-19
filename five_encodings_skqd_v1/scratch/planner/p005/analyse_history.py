"""Planner prototype analysis (plan 005 P4): build-history dependence of the lsh-diag entries.
rr/         one worker per entry: cases in order, 21 points in order (proto_rerank.py)
rr_single/  one fresh process per build (proto_rerank.py <task> <entry> <out> <case> <point>), PYTHONHASHSEED=0
results/angles/m7_lsh_*  one fresh process per point: the m7 step, then the terms (proto_m8.py on the overlay)
out/step_lsh_*_m7        21 points in one process (proto_step_t.py)"""
import json
lines = []
for e in ("r02-F1-002", "r01-F1-001"):
    seq = {(r["case"], r["point"]): r for r in json.load(open(f"rr/lsh-diag_{e}.json"))["rows"]}
    diffs = []
    for c in ("2x2", "2x3", "2x4"):
        for i in range(21):
            r = json.load(open(f"rr_single/lsh-diag_{e}_{c}_{i}.json"))["rows"][0]
            s = seq[(c, i)]
            if (r["T"], r["cx"], r["t_fixed"]) != (s["T"], s["cx"], s["t_fixed"]):
                diffs.append((c, i, r["T"], s["T"], r["cx"], s["cx"]))
    lines.append(f"{e}: fresh process per build vs one worker for the entry: {len(diffs)} of 63 builds differ (case, point, T fresh, T worker, cx, cx): {diffs}")
diffs, n = [], 0
for L in (2, 3, 4):
    d = json.load(open(f"results/angles/m7_lsh_2x{L}.json"))
    o = json.load(open(f"out/step_lsh_{L}_m7.json"))
    for i, row in enumerate(d["rows"]):
        x = [t for t in row["terms"] if t["kind"] == "diag"][0]
        xs = [t for t in row["circuits"] if t["kind"] == "diag"][0]
        r = json.load(open(f"rr_single/lsh-diag_r02-F1-002_2x{L}_{i}.json"))["rows"][0]
        n += 1
        if (r["T"], r["cx"]) != (x["T"], x["cx"]) or x["T"] != xs["T"]:
            diffs.append((L, row["point"], r["T"], x["T"], xs["T"]))
lines.append(f"r02-F1-002: fresh process per build vs the diagonal of the m7 lsh angle files (fresh process per point: step, then terms): {len(diffs)} of {n} differ (L, point, T build, T term, T step circuit): {diffs}")
diffs = []
for L in (2, 3, 4):
    d = json.load(open(f"results/angles/m7_lsh_2x{L}.json")); o = json.load(open(f"out/step_lsh_{L}_m7.json"))
    for row, q in zip(d["rows"], o["rows"]):
        a = [t for t in row["circuits"] if t["kind"] == "diag"][0]["T"]; b = [t for t in q["circuits"] if t["kind"] == "diag"][0]["T"]
        rest_a = row["step"]["T"] - a; rest_b = q["T"] - b
        if a != b or rest_a != rest_b:
            diffs.append((L, row["point"], "diag", a, b, "rest of the step", rest_a, rest_b))
lines.append(f"m7 lsh step, fresh process per point vs 21 points in one process: {len(diffs)} of 63 points differ: {diffs}")
open("history_summary.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
