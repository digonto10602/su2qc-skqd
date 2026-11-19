"""Planner prototype analysis (plan 005 P3): T comparisons between variants and encodings, point by point; distance of the points from multiples of pi/2."""
import json, math, statistics as st
lines = []
for e in ("twelve", "spinnet", "lsh"):
    for L in (2, 3, 4):
        T = {v: [r["T"] for r in json.load(open(f"out/step_{e}_{L}_{v}.json"))["rows"]] for v in ("general", "compressed", "m7")}
        for a, b in (("general", "compressed"), ("compressed", "m7")):
            lines.append(f"{e} 2x{L} {a} -> {b}: mean {st.mean(T[a]):.1f} -> {st.mean(T[b]):.1f}; fewer T at {sum(y < x for x, y in zip(T[a], T[b]))}, "
                         f"more at {sum(y > x for x, y in zip(T[a], T[b]))}, equal at {sum(y == x for x, y in zip(T[a], T[b]))} of 21 points; counting angle {T[a][5]} -> {T[b][5]}")
for L in (2, 3, 4):
    for v in ("general", "compressed", "m7"):
        T = {e: [r["T"] for r in json.load(open(f"out/step_{e}_{L}_{v}.json"))["rows"]] for e in ("twelve", "spinnet", "lsh")}
        win = [min(T, key=lambda e: T[e][i]) for i in range(21)]
        lines.append(f"2x{L} {v}: encoding with the fewest T per point {dict((e, win.count(e)) for e in T)}; by mean: {min(T, key=lambda e: st.mean(T[e]))}")
worst = (9, None)
for L in (2, 3, 4):
    for r in json.load(open(f"out/step_twelve_{L}_general.json"))["rows"]:
        x = r["theta"] / (math.pi / 2)
        worst = min(worst, (abs(x - round(x)), f"2x{L} {r['label']} theta {r['theta']:.6f}"))
lines.append(f"smallest distance of a point from a multiple of pi/2, in units of pi/2: {worst[0]:.4f} ({worst[1]})")
open("pairs_summary.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines[-12:]))
