"""Planner probe: smallest optimised layer angle (not the start angle) in every H2 noiseless result, by layer order."""
import glob, json, os, sys
STUDY = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
rows = []
for f in sorted(glob.glob(os.path.join(STUDY, "results/h/noiseless/2x*.json"))):
    d = json.load(open(f))
    if "levels" not in d:
        continue
    lv = d["levels"]
    for k, l in (lv.items() if isinstance(lv, dict) else enumerate(lv)):
        if not isinstance(l, dict) or not l.get("best_x"):
            continue
        pairs = [(abs(v), lab, v) for lab, v in zip(l["param_labels"], l["best_x"]) if lab != "start_a"]
        m = min(pairs)
        hops = [(abs(v), lab, v) for lab, v in zip(l["param_labels"], l["best_x"]) if ":hop" in lab]
        mh = min(hops) if hops else None
        rows.append({"file": os.path.basename(f), "order": d.get("order"), "mode": d.get("mode"), "L": l.get("L"),
                     "status": d.get("status"), "min_abs_layer_angle": m[0], "label": m[1], "value": m[2],
                     "min_abs_hop_angle": None if mh is None else mh[0], "hop_label": None if mh is None else mh[1],
                     "hop_value": None if mh is None else mh[2]})
out = {"n_levels": len(rows), "by_order": {}}
for o in sorted({r["order"] for r in rows}):
    rr = [r for r in rows if r["order"] == o]
    rr.sort(key=lambda r: r["min_abs_hop_angle"] if r["min_abs_hop_angle"] is not None else 9e9)
    out["by_order"][o] = {"n_levels": len(rr), "min_abs_layer_angle": min(r["min_abs_layer_angle"] for r in rr),
                          "min_abs_hop_angle": rr[0]["min_abs_hop_angle"], "smallest_hop_rows": rr[:6],
                          "n_levels_hop_below_1e-8": sum(1 for r in rr if r["min_abs_hop_angle"] is not None and r["min_abs_hop_angle"] < 1e-8),
                          "n_levels_hop_in_1e-10_1e-9": sum(1 for r in rr if r["min_abs_hop_angle"] is not None and 1e-10 < r["min_abs_hop_angle"] < 1.01e-9)}
json.dump(out, open(sys.argv[1], "w"), indent=1)
for o, v in out["by_order"].items():
    print(o, v["n_levels"], "min layer angle %.3e" % v["min_abs_layer_angle"], "min hop %.3e" % v["min_abs_hop_angle"],
          "hop<1e-8:", v["n_levels_hop_below_1e-8"], "hop in (1e-10,1e-9):", v["n_levels_hop_in_1e-10_1e-9"])
    for r in v["smallest_hop_rows"][:5]:
        print("    ", r["file"], "L", r["L"], r["hop_label"], "%.3e" % r["hop_value"])
