import json, glob, sys
rows = []
for f in sorted(glob.glob(sys.argv[1])): rows += json.load(open(f))["rows"]
for r in rows:
    print(f"{r['Lx']}x p{r['plaq']} g2={r['g2']} {r['theta_label']:7s} cols {r['n_sim']}/{r['n_cover']} (B0 {r['n_sector0']}, B1 {r['n_sector2']}) comp-exact {r['compressed_err_vs_exact']:.1e} gen-exact {r['general_err_vs_exact']:.1e} comp-gen {r['compressed_vs_general']:.1e} dirty {r['compressed_dirty_anc']:.1e} negctl {r['compressed_err_vs_exact_minus_theta']:.2e} normdev {r['compressed_norm_dev']:.1e} cx {r['compressed_cx']} wires {r['compressed_wires']}")
print("MAX comp-exact", max(r['compressed_err_vs_exact'] for r in rows), "gen-exact", max(r['general_err_vs_exact'] for r in rows), "comp-gen", max(r['compressed_vs_general'] for r in rows), "dirty", max(r['compressed_dirty_anc'] for r in rows), "min negctl", min(r['compressed_err_vs_exact_minus_theta'] for r in rows), "herm", max(r['herm_Hplaq'] for r in rows))
