import json, statistics as st
B = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench004"
rows = [json.loads(l) for l in open(B + "/raw/ab_build.jsonl")]
combos = {}
for x in rows:
    r = x["r"]; combos.setdefault((r["enc"], r["Lx"], r["variant"]), {"head": [], "tag": []})[x["which"]].append(r)
out = []
print(f"{'combo':24s} {'step head med (runs)':32s} {'step tag med (runs)':32s} ratio | model h/t  ref h/t  gates h/t  rss h/t")
for k, v in combos.items():
    h = [r["total"] for r in v["head"]]; t = [r["total"] for r in v["tag"]]
    mh, mt = st.median(h), st.median(t)
    d = dict(enc=k[0], Lx=k[1], variant=k[2], head_runs=h, tag_runs=t, head_med=mh, tag_med=mt, ratio=mh / mt,
             model_head=st.median(r["t_model"] for r in v["head"]), model_tag=st.median(r["t_model"] for r in v["tag"]),
             ref_head=st.median(r["t_reference"] for r in v["head"]), ref_tag=st.median(r["t_reference"] for r in v["tag"]),
             gates_head=v["head"][0]["gates"], gates_tag=v["tag"][0]["gates"],
             rss_head=max(r["rss_peak_MiB"] for r in v["head"]), rss_tag=max(r["rss_peak_MiB"] for r in v["tag"]),
             circuits=v["head"][0]["n_circuits"])
    out.append(d)
    print(f"{str(k):24s} {st.median(h):.3f} {[round(x,3) for x in h]!s:20s} {st.median(t):.3f} {[round(x,3) for x in t]!s:20s} {d['ratio']:.3f} | {d['model_head']:.2f}/{d['model_tag']:.2f} {d['ref_head']:.3f}/{d['ref_tag']:.3f} {d['gates_head']}/{d['gates_tag']} {d['rss_head']:.0f}/{d['rss_tag']:.0f}")
json.dump(out, open(B + "/item6_ab_build.json", "w"), indent=1)
