import json, glob, statistics as st, collections, sys, os
B = os.path.dirname(os.path.abspath(__file__))
rows = collections.defaultdict(list)
for f in sorted(glob.glob(B + "/raw/build_*.out")):
    for l in open(f):
        if l.startswith("JSON "):
            d = json.loads(l[5:]); rows[(d["enc"], d["Lx"], d["variant"], d["mode"])].append(d)
res = []
med = st.median
for (enc, L, var, mode), v in sorted(rows.items(), key=lambda kv: (kv[0][1], ["twelve", "spinnet", "lsh"].index(kv[0][0]), kv[0][2], kv[0][3])):
    r = dict(enc=enc, Lx=L, variant=var, mode=mode, n=len(v), total_med=med(x["total"] for x in v), total_runs=[x["total"] for x in v],
             rss_peak_MiB_med=med(x["rss_peak_MiB"] for x in v), rss_pre_MiB_med=med(x["rss_pre_MiB"] for x in v),
             t_model_med=med(x["t_model"] for x in v), t_import_med=med(x["t_import"] for x in v))
    if mode == "term":
        for k in ("diag", "hop", "plaq"):
            r[k + "_sum_med"] = med(x["by_kind"][k]["sum"] for x in v); r[k + "_max_med"] = med(x["by_kind"][k]["max"] for x in v); r[k + "_n"] = v[0]["by_kind"][k]["n"]
    else:
        r["n_circuits"] = v[0]["n_circuits"]; r["max_wires"] = v[0]["max_wires"]; r["gates"] = v[0]["gates"]
    res.append(r)
json.dump(dict(commit=os.environ.get("COMMIT", "2ef0b50f"), seeds="none (deterministic); g2=4.0 theta=dt(B=0)", rows=res), open(B + "/bench003_item1_build.json", "w"), indent=1)
for r in res: print({k: (round(x, 4) if isinstance(x, float) else x) for k, x in r.items() if k != "total_runs"})
