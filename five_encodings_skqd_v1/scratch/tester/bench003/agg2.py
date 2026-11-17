import json, re, os, glob
B = os.path.dirname(os.path.abspath(__file__))
res = []
def sumw(rows): return sum(r.get("wall_s", 0.0) for r in rows)
for sc in ("m3", "m4"):
    for L in (2, 3, 4):
        for enc in ("twelve", "spinnet", "lsh"):
            f = f"{B}/raw/script_{sc}_{enc}_{L}.out"
            if not os.path.exists(f): continue
            txt = open(f).read()
            m = re.search(r"\[peakrun\] exit (\d+) wall ([\d.]+)s peak_rss ([\d.]+) GiB", txt)
            if not m: continue
            r = dict(script=sc, enc=enc, Lx=L, exit=int(m.group(1)), wall_s=float(m.group(2)), peak_rss_GiB=float(m.group(3)))
            o = f"{B}/out/{sc}_{enc}_{L}"
            var = "general" if sc == "m3" else "compressed"
            cf = f"{o}/counts/{var}_{enc}_2x{L}.json"; vf = f"{o}/verify/{var}_{enc}_2x{L}.json"
            if os.path.exists(cf):
                c = json.load(open(cf)); r["counts_total_s"] = c["summary"]["wall_s"]; r["counts_terms_s"] = sumw(c["terms"]); r["counts_steps_s"] = sumw(c["steps"]); r["counts_status"] = c["summary"]["status"]
                r["counts_term_max_s"] = max(t["wall_s"] for t in c["terms"])
                r["cz_mode"] = sorted({s.get("cz_mode") for s in c["steps"]})
            if os.path.exists(vf):
                v = json.load(open(vf)); r["verify_total_s"] = v["summary"]["wall_s"]; r["verify_terms_s"] = sumw(v["terms"]); r["verify_steps_s"] = sumw(v["steps"]); r["verify_status"] = v["summary"]["status"]; r["verify_max_error"] = v["summary"].get("max_error")
            ff = f"{o}/verify/twelve_r05_F2_005_2x{L}.json"
            if os.path.exists(ff):
                v = json.load(open(ff)); r["f2005_total_s"] = v["summary"]["wall_s"]; r["f2005_status"] = v["summary"].get("status")
            res.append(r)
json.dump(dict(commit=os.environ.get("COMMIT", "2ef0b50f"), rows=res), open(B + "/bench003_item2_scripts.json", "w"), indent=1)
for r in res: print({k: (round(x, 2) if isinstance(x, float) else x) for k, x in r.items()})
