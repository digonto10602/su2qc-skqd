import json, glob, pathlib, sys
S = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in ("provenance", "wall_s", "wall_s_total", "sector_known")}
    return o
bad = 0
for f in sorted((S/"results/decoder").glob("*.json")):
    if "nosector" in f.name: continue
    g = S/"scratch/tester/028/out_known"/f.name
    a, b = strip(json.load(open(f))), strip(json.load(open(g)))
    eq = a == b
    print(f.name, "IDENTICAL" if eq else "DIFF"); bad += (not eq)
    d = json.load(open(g)); assert d["sector_known"] is True and all(r["sector_known"] is True for r in d["sectors"].values())
print("n committed non-nosector:", len([f for f in (S/'results/decoder').glob('*.json') if 'nosector' not in f.name]), "diffs:", bad)
print("committed nosector files in results/decoder:", len(list((S/'results/decoder').glob('*nosector*'))))
# nosector vs independent
ind = json.load(open(S/"scratch/tester/028/indep.json"))
for k, v in ind.items():
    enc, lat = k.split("_2x"); doc = json.load(open(S/f"scratch/tester/028/out/{enc}_2x{lat}_nosector.json"))
    for t in (0, 2):
        r = doc["sectors"][f"B={t//2}"]; m = v["flips"][str(t)]
        ok = (r["flips"], r["detected"]) == (m["flips"], m["detected"]) and abs(r["random_acceptance"] - v["random_acceptance_sum_support_count"]) < 1e-18
        if v["random_acceptance_brute"] if "random_acceptance_brute" in v else False:
            ok &= abs(r["random_acceptance"] - v["random_acceptance_brute"]) < 1e-18
        print(k, f"2B={t}", "script", r["flips"], r["detected"], round(r["detected_fraction"],6), r["random_acceptance"], "| mine", m["flips"], m["detected"], round(m["detected_fraction"],6), v["random_acceptance_sum_support_count"], "OK" if ok else "MISMATCH")
# provenance once
import itertools
provs = [json.load(open(f))["provenance"] for f in sorted((S/"scratch/tester/028/out").glob("*.json"))]
keys = [k for k in provs[0] if k not in ("parameters",)]
print("provenance keys:", keys)
for k in keys:
    vals = {json.dumps(p[k], sort_keys=True) for p in provs}
    print(" ", k, "same in all 9" if len(vals) == 1 else f"DIFFERS ({len(vals)} values)")
print("cmd:", provs[0].get("command"))
print("dirty flags:", {k: provs[0][k] for k in provs[0] if "dirty" in k})
