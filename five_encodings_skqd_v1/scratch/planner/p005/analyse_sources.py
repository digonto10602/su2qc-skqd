"""Planner prototype analysis (plan 005 P7): where the circuits of the steps come from, from the prototype angle files."""
import json, pathlib
R = pathlib.Path("results/angles")
lines = []
for v in ("compressed", "m7"):
    for e in ("twelve", "spinnet", "lsh"):
        for L in (2, 3, 4):
            f = R / f"{v}_{e}_2x{L}.json"
            if not f.exists():
                lines.append(f"{v} {e} 2x{L}: (file missing)")
                continue
            d = json.loads(f.read_text())
            s = d["sources"]
            unc = [x["term"] for x in s["circuits"] if x["source"] == "uncompressed"]
            why = sorted({x["why"] for x in s["circuits"] if x["source"] == "uncompressed"})
            kinds = {}
            for x in s["circuits"]:
                kinds.setdefault(x["source"], []).append(x["term"])
            lines.append(f"{v} {e} 2x{L}: {s['n_uncompressed_circuits']} of {s['n_circuits']} circuits uncompressed, {s['cx_uncompressed']} of {s['cx_step']} CX "
                         f"({100 * s['cx_uncompressed'] / s['cx_step']:.1f} %), fallbacks {s['n_fallbacks']}, constant over points {s['constant_over_points']}; "
                         f"uncompressed: {unc} why {why}; others: " + "; ".join(f"{k}: {len(t)}" for k, t in kinds.items() if k != "uncompressed"))
open("sources_summary.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
