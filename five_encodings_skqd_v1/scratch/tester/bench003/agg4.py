import json, glob, os, statistics as st, collections
B = os.path.dirname(os.path.abspath(__file__))
g = collections.defaultdict(list)
for f in sorted(glob.glob(B + "/raw/sim_*.out")):
    for l in open(f):
        if l.startswith("JSON "):
            d = json.loads(l[5:]); g[(d["enc"], d["twoB"], d["k"], d["ref_position"])].append(d)
rows = []
order = ["twelve", "spinnet", "lsh"]
for key in sorted(g, key=lambda k: (order.index(k[0]), k[1], k[2], k[3])):
    v = g[key]
    r = dict(enc=key[0], twoB=key[1], k=key[2], ref_position=key[3], n=len(v), n_refs=v[0]["n_refs"], n_circuits_step=v[0]["n_circuits"], qubits=v[0]["qubits"],
             t_apply_med=st.median(x["t_apply_step"] for x in v), t_apply_runs=[x["t_apply_step"] for x in v],
             t_build_med=st.median(x["t_build_step"] for x in v), keys_out=v[0]["keys_out"], norm2=v[0]["norm2_out"], slack=max(x["slack"] for x in v),
             rss_peak_MiB_med=st.median(x["rss_peak_MiB"] for x in v), rss_pre_MiB=st.median(x["rss_pre_MiB"] for x in v),
             first_term_apply_s=st.median(x["terms"][1]["secs"] for x in v if len(x["terms"]) > 1), max_keys_midstep=max(t["nkeys"] for t in v[0]["terms"]))
    rows.append(r)
json.dump(dict(commit=os.environ.get("COMMIT", "2ef0b50f"), g2=4.0, variant="compressed", Lx=4, rows=rows), open(B + "/bench003_item4_sim.json", "w"), indent=1)
for r in rows: print({k: (round(x, 3) if isinstance(x, float) else x) for k, x in r.items() if k != "t_apply_runs"}, [round(x, 2) for x in r["t_apply_runs"]])
