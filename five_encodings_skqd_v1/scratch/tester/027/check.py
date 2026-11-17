import json, glob, math
O="out"; TOL=1e-10
exp={("twelve",2):(2486,2303),("twelve",3):(4428,4062),("twelve",4):(6370,5821),("spinnet",2):(298,275),("spinnet",3):(1756,1710),("spinnet",4):(4370,4301),("lsh",2):(370,347),("lsh",3):(1918,1872),("lsh",4):(4622,4553)}
summary={}
for (e,L),(g,c) in exp.items():
    cj=json.load(open(f"{O}/counts/compressed_{e}_2x{L}.json")); gj=json.load(open(f"../../../results/counts/general_{e}_2x{L}.json"))
    s=cj["steps"][0]; gs=[x for x in gj["steps"] if x["label"]=="step"][0]
    vj=json.load(open(f"{O}/verify/compressed_{e}_2x{L}.json"))
    t_err=max(r["error"] for r in vj["terms"]); s_err=max(r["error"] for r in vj["steps"])
    ks=sorted({r["k"] for r in vj["steps"]}); ncols=sum(r["n_columns"] for r in vj["terms"])
    tb=json.load(open(f"{O}/counts/table_variants.json"))
    row=[r for r in tb["rows"] if r["encoding"]==e and r["Lx"]==L][0]
    ok = (gs["logical_whole_step"]["cx"],s["logical_whole_step"]["cx"])==(g,c)
    print(f"{e:8s}2x{L} CXgen {gs['logical_whole_step']['cx']} CXcomp {s['logical_whole_step']['cx']} exp ({g},{c}) {'OK' if ok else 'BAD'} | tab {row['general']['cx']}->{row['compressed']['cx']} | cz_mode {s['cz_mode']} cz {s['cz']['per_seed'] if 'per_seed' in s['cz'] else ''} | T {gs['T_1e-6']}->{s['T_1e-6']} | verify: n_terms_plaq {len(vj['terms'])} cols {ncols} ks {ks} nstep {len(vj['steps'])} max_term {t_err:.2e} max_step {s_err:.2e} status {vj['summary']['status']} identity_ok {all(r['identical_to_general'] for r in vj['identity_to_general'])}")
    summary[f"{e}2x{L}"]=dict(cx=(gs['logical_whole_step']['cx'],s['logical_whole_step']['cx']),T=(gs['T_1e-6'],s['T_1e-6']),max_term=t_err,max_step=s_err,ks=ks,cz=s['cz']['per_seed'])
    print("   shares", {k:(v['cx'],round(v['cx_fraction'],3)) for k,v in row['compressed']['shares'].items()}, "pkg", None if not row['package_synthesis'] else {k:row['package_synthesis'][k] for k in list(row['package_synthesis'])[:6]})
    if e=="twelve":
        f=json.load(open(f"{O}/verify/twelve_r05_F2_005_2x{L}.json"))
        print("   F2005", f["summary"]["status"], "min zero", f["summary"]["min_error_zero"], "max gauss", f["summary"]["max_error_gauss"], "none refused", all(r["none"]["refused"] for r in f["rows"]), "nrows", len(f["rows"]), "gauss cx", sorted({r['gauss']['cx'] for r in f['rows']}), "zero cx", sorted({r['zero']['cx'] for r in f['rows']}))
tb=json.load(open(f"{O}/counts/table_variants.json"))
print("table status",tb["summary"]["status"],tb["summary"]["checks"],"missing",tb["missing_sources"],"rows",len(tb["rows"]))
json.dump(summary,open("check_summary.json","w"),indent=1)
