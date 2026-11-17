import json,glob,sys
for f in sorted(glob.glob("scratch/tester/024/phys*x*.json")):
    d=json.load(open(f))
    for r in d["rows"]:
        print(f.split("/")[-1], "2x%d p%d g2=%g %s ncols=%d/%d"%(r["Lx"],r["plaq"],r["g2"],r["theta_label"],r["n_sim"],r["n_cover"]),"comp %.1e gen %s c-vs-g %s dirty %.0e -theta %.2e cx %s/%s"%(r["compressed_err_vs_exact"],"%.1e"%r["general_err_vs_exact"] if "general_err_vs_exact" in r else "-","%.1e"%r["compressed_vs_general"] if "compressed_vs_general" in r else "-",r["compressed_dirty_anc"],r["compressed_err_vs_exact_minus_theta"],r["compressed_cx"],r.get("general_cx","-")))
