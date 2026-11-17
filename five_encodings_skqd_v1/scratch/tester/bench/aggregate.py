import json, statistics as st, subprocess
B="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench/"
med=lambda v: float(st.median(v))
R={}
for mode in ("model","ref","step"):
    for Lx in (2,3,4):
        rs=[json.load(open(f"{B}{mode}_{Lx}_{r}.json")) for r in (1,2,3)]
        ms=[json.load(open(f"{B}m_{mode}_{Lx}_{r}.json")) for r in (1,2,3)]
        d={"t_model_s":[x["t_model_s"] for x in rs],"t_model_median_s":med([x["t_model_s"] for x in rs]),
           "proc_wall_s":[m["wall_s"] for m in ms],"proc_wall_median_s":med([m["wall_s"] for m in ms]),
           "peak_rss_MiB":max(m["peak_single_rss_MiB"] for m in ms),"ru_maxrss_MiB":[x["rss_peak_MiB"] for x in rs],"basis_dim":rs[0]["basis_dim"]}
        if mode=="ref":
            d["cells"]={k:{"dim":rs[0]["cells"][k]["dim"],"path":rs[0]["cells"][k]["path"],"t_s":[x["cells"][k]["t_s"] for x in rs],"t_median_s":med([x["cells"][k]["t_s"] for x in rs])} for k in rs[0]["cells"]}
            d["t_all4_median_s"]=sum(c["t_median_s"] for c in d["cells"].values())
        if mode=="step":
            for k in ("n_groups","n_refs","coarse_states_n"): d[k]=rs[0][k]
            d["t_groups_build_s"]=[x["t_groups_build_s"] for x in rs]
            d["t_step_median_s"]=med([x["t_step_median_s"] for x in rs]); d["t_step_all_s"]=[x["t_step_median_s"] for x in rs]
            d["t_coarse_states_s"]=[x["t_coarse_states_kmax4_s"] for x in rs]; d["t_coarse_median_s"]=med(d["t_coarse_states_s"])
        R[f"{mode}_2x{Lx}"]=d
for name,key in (("m1refs","m1refs"),("suite","suite"),("F1","F1")):
    try:
        ms=[json.load(open(f"{B}m_{key}_{r}.json")) for r in (1,2,3)]
    except FileNotFoundError:
        ms=[json.load(open(f"{B}m_{key}.json"))]
    R[name]={"wall_s":[m["wall_s"] for m in ms],"wall_median_s":med([m["wall_s"] for m in ms]),"peak_tree_rss_sum_MiB":max(m["peak_tree_rss_sum_MiB"] for m in ms),
             "peak_single_rss_MiB":max(m["peak_single_rss_MiB"] for m in ms),"max_procs":max(m["max_procs"] for m in ms),"returncodes":[m["returncode"] for m in ms],
             "cpu_user_s":[m["children_cpu_user_s"] for m in ms]}
sh=lambda c: subprocess.run(c,shell=True,capture_output=True,text=True,cwd="/home/digimonk/Projects/su2qc-skqd").stdout.strip()
R["meta"]={"commit":sh("git rev-parse --short HEAD"),"host":sh("hostname"),"cpu":sh("lscpu | grep 'Model name' | sed 's/.*: *//'"),"affinity":"taskset -c 9-17 (9 logical cores)","threads":"OMP/OPENBLAS/MKL=1",
 "seed":None,"seed_note":"no stochastic step; ARPACK start vector in skqd.exact.sector_reference is unseeded (scipy default), dim>4000 cells only",
 "date":sh("date -u +%FT%TZ"),"loadavg_end":sh("cat /proc/loadavg"),"packages":sh("source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding && python -c \"import sys,numpy,scipy,qiskit,pytest;print(sys.version.split()[0],numpy.__version__,scipy.__version__,qiskit.__version__,pytest.__version__)\"")}
json.dump(R,open(B+"../bench_m1_001.json","w"),indent=1)
print(json.dumps(R,indent=1))
