import json, glob, numpy as np
B = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench004"
allrows = []
for f in sorted(glob.glob(B + "/scaling/random_*.json")):
    d = json.load(open(f))
    for r in d["rows"]:
        allrows.append(dict(src=f.split("/")[-1], g2=d["g2"], twoB=d["twoB"], n=r["n"], t_sparse=r["sparse"]["t"], t_dense=r.get("dense", {}).get("t"),
                            route_sparse=r["sparse"]["route_used"], dER=r.get("dER"), drH=r.get("drH"), rss=r.get("dense", r["sparse"])["peak_rss_gib_so_far"]))
print("random subsets"); print("src g2 2B n t_sparse t_dense dER drH route rss")
for r in sorted(allrows, key=lambda r: (r["g2"], r["twoB"], r["n"], r["src"])):
    print(r["src"], r["g2"], r["twoB"], r["n"], f"{r['t_sparse']:.4f}", None if r["t_dense"] is None else f"{r['t_dense']:.3f}", r["dER"], r["drH"], r["route_sparse"], f"{r['rss']:.2f}")
# power-law fit of dense time vs n for n>=1000
x = [(r["n"], r["t_dense"]) for r in allrows if r["t_dense"] and r["n"] >= 1000 and r["g2"] == 4 and r["twoB"] == 0]
n, t = np.array(x).T; p = np.polyfit(np.log(n), np.log(t), 1)
xs = [(r["n"], r["t_sparse"]) for r in allrows if r["n"] >= 1000 and r["g2"] == 4 and r["twoB"] == 0]
ns, ts = np.array(xs).T; ps = np.polyfit(np.log(ns), np.log(ts), 1)
print("dense fit exponent", p[0], "prefactor", np.exp(p[1]), "; sparse exponent", ps[0])
res = dict(random_rows=allrows, dense_fit_exponent=float(p[0]), dense_fit_prefactor=float(np.exp(p[1])), sparse_fit_exponent=float(ps[0]))
real = []
for f in sorted(glob.glob(B + "/scaling/real_*.json")):
    d = json.load(open(f))
    for r in d["rows"]:
        real.append(dict(enc=d["enc"], g2=d["g2"], twoB=d["twoB"], shots=r["shots"], n=r["n"], t_sparse=r["sparse"]["t"], t_dense=r.get("dense", {}).get("t"),
                         dER=r.get("dER"), drH=r.get("drH"), route_sparse=r["sparse"]["route_used"], route_dense=r.get("dense", {}).get("route_used"), route_default=r["route_default"]))
print("real sampled subspaces"); print("enc g2 2B shots n t_sparse t_dense dER drH routes")
for r in real:
    print(r["enc"], r["g2"], r["twoB"], r["shots"], r["n"], f"{r['t_sparse']:.4f}", None if r["t_dense"] is None else f"{r['t_dense']:.3f}", r["dER"], r["drH"], r["route_sparse"], r["route_dense"])
res["real_rows"] = real; json.dump(res, open(B + "/item3_scaling.json", "w"), indent=1)
