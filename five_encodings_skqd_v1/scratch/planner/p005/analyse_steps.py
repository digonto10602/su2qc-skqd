import json, statistics as st
out = {}
print("enc Lx variant | cx (n distinct) | n_rot distinct | T min mean max spread% | T@dt(g2=4,B=0) committed | T@0.37 | adopted-set distinct | fallbacks")
for L in (2, 3, 4):
    for e in ("twelve", "spinnet", "lsh"):
        for v in ("general", "compressed", "m7"):
            d = json.load(open(f"out/step_{e}_{L}_{v}.json"))
            rows = d["rows"]
            T = [r["T"] for r in rows]
            cx = sorted({r["cx"] for r in rows}); nr = sorted({r["n_rot"] for r in rows}); tf = sorted({r["t_fixed"] for r in rows})
            ad = {tuple(c["m7"] for c in r["circuits"]) for r in rows}
            fb = sum(c["fallback"] for r in rows for c in r["circuits"])
            c = json.load(open(f"../../../results/counts/{v}_{e}_2x{L}.json"))
            ct = [s for s in c["steps"] if s["label"] == "step"][0]
            p5 = rows[5]
            assert abs(p5["theta"] - c["provenance"]["parameters"]["theta"]) < 1e-15
            gen = [r["T"] for r in rows if r["origin"] == "generic"]; prod = [r["T"] for r in rows if r["origin"] == "production"]
            print(f"{e:8s} {L} {v:10s} | cx {cx} | n_rot {nr} t_fixed {tf} | {min(T)} {st.mean(T):.1f} {max(T)} {100*(max(T)-min(T))/st.mean(T):.2f}% | proto {p5['T']} committed {ct['T_1e-6']} cx {ct['logical_whole_step']['cx']} | {rows[0]['T']} | gen mean {st.mean(gen):.1f} prod mean {st.mean(prod):.1f} | {len(ad)} | {fb} | wall {sum(r['wall_s'] for r in rows):.0f}s")
            out[f"{e}|{L}|{v}"] = dict(T=T, cx=cx, n_rot=nr)
json.dump(out, open("step_summary.json", "w"), indent=1)
