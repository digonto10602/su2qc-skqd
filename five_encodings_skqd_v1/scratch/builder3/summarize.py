import json,glob,sys
O="scratch/builder3/m3_counts_out"
print("enc Lx | step cx | n_rot | T_fixed | T(1e-6) | CZ min/med/max (mode) | verify max err | counts s / verify s")
for Lx in (2,3,4):
    for enc in ("twelve","spinnet","lsh"):
        try:
            c=json.load(open(f"{O}/counts/general_{enc}_2x{Lx}.json")); v=json.load(open(f"{O}/verify/general_{enc}_2x{Lx}.json"))
        except FileNotFoundError: print(enc,Lx,"missing"); continue
        for s in c["steps"]:
            l=s["logical_whole_step"]; z=s["cz"]
            print(f"{enc:8s} 2x{Lx} {s['label']:15s}| {l['cx']:6d} | {l['n_rot']:5d} | {l['t_fixed']:7d} | {s['T_1e-6']:7d} | {z['min']}/{z['median']}/{z['max']} ({s['cz_mode']}) | {v['summary']['max_error']:.2e} {v['summary']['status']} | {c['summary']['wall_s']} / {v['summary']['wall_s']}")
        if enc=="spinnet": b=c["baseline_package_synthesis"]; print("   baseline cx",b["cx"],"file",b["enc_compare_cx_values"],"match",b["match"])
