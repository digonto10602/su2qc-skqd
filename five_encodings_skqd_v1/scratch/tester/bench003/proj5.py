"""M5 grid projection (step 5.5).  Inputs: raw/proxy_<L>_<g2>_<B>.out (PROXY, unit codecs: package functions, one seed) and raw/proxytw_<L>_<g2>_<B>.out (PROXY, twelve: production
sampler of commit 27a1a619 + overlap-rule decode + same solve; one seed).  2x2: not measured, set to 0 for twelve (unit proxy ~ 0.01 s per record).
T_job(enc, L, g2) = sum_{B in (0,2)} [ T_states(L,g2,B) + 5 seeds * sum_{s in SHOTS} t_rec(enc,L,g2,B,s) ]   (t_rec of spinnet = lsh = unit proxy)."""
import json, glob, os, numpy as np
B = os.path.dirname(os.path.abspath(__file__))
P = {}; PT = {}
for f in glob.glob(B + "/raw/proxy_*.out"):
    for l in open(f):
        if l.startswith("JSON "):
            d = json.loads(l[5:]); P[(d["Lx"], d["g2"], d["twoB"])] = d
for f in glob.glob(B + "/raw/proxytw_*.out"):
    for l in open(f):
        if l.startswith("JSON "):
            d = json.loads(l[5:]); PT[(d["Lx"], d["g2"], d["twoB"])] = d
SH = [10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000]
def extra(L, nc, s):
    if L < 4: return 0.0
    xs = [0, 1e4, 3e4, 1e5]; ys = [0, 1.0, 14.0, 24.0]
    return nc / 44.0 * float(np.interp(s, xs, ys))
out = {"jobs": [], "notes": "estimate; see docstring"}
tot = {}
for enc in ("twelve", "spinnet", "lsh"):
    for L in (2, 3, 4):
        for g2 in (4.0, 2.0):
            t = 0.0; det = {}
            for tb in (0, 2):
                d = (PT if enc == "twelve" else P).get((L, g2, tb))
                if d is None: continue
                rec = {r["shots"]: r["t_record"] for r in d["records"]}
                s_unit = sum(rec[s] for s in SH)
                s_ext = 0.0
                tb_total = d["t_coarse_states"] + 5 * (s_unit + s_ext)
                det[tb] = dict(t_states=d["t_coarse_states"], sum_records_unit_1seed=s_unit, sum_records_extra_1seed=s_ext, total_5seeds=tb_total, n_circuits=d["n_circuits"])
                t += tb_total
            out["jobs"].append(dict(enc=enc, Lx=L, g2=g2, seconds=t, minutes=t / 60, detail=det))
            tot[enc] = tot.get(enc, 0.0) + t
out["total_by_enc_s"] = tot; out["total_s"] = sum(tot.values()); out["total_h"] = out["total_s"] / 3600
json.dump(out, open(B + "/bench003_item5_projection.json", "w"), indent=1)
for j in out["jobs"]: print(j["enc"], j["Lx"], j["g2"], round(j["minutes"], 1), "min", {k: round(v["total_5seeds"]) for k, v in j["detail"].items()})
print({k: round(v / 60, 1) for k, v in tot.items()}, "min; total", round(out["total_h"], 2), "h")
