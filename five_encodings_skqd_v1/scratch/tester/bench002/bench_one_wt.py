"""Benchmark worker (tester, M1 benchmark 001).  One fresh process per call.  usage: bench_one.py {model|ref|step} Lx out.json"""
import sys, time, json, resource, pathlib, platform
STUDY = pathlib.Path("/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1")
sys.path.insert(0, str(STUDY / "src"))
t_imp = time.perf_counter()
import numpy as np
import fenc
from fenc import ks
from fenc.params import POINTS, SECTORS
t_imp = time.perf_counter() - t_imp
mode, Lx, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0   # MiB (peak so far)
res = {"mode": mode, "Lx": Lx, "t_import_s": t_imp, "rss_after_import_MiB": rss()}
c0 = time.process_time()
t = time.perf_counter(); M = ks.model(Lx); res["t_model_s"] = time.perf_counter() - t
res["rss_after_model_MiB"] = rss(); res["basis_dim"] = int(M.basis.dim)
if mode == "ref":
    cells = {}
    for g2 in POINTS:
        for twoB in SECTORS:
            t = time.perf_counter(); r = ks.reference(Lx, g2, twoB); dt = time.perf_counter() - t
            cells[f"g2={g2}|2B={twoB}"] = {"t_s": dt, "dim": r["dim"], "path": "dense eigh" if r["dim"] <= 4000 else "ARPACK eigsh (SA k=6 + LA k=1)", "rss_peak_MiB": rss(), "E0": r["E0"]}
    res["cells"] = cells
elif mode == "step":
    g2, twoB = 4.0, 0
    r = ks.reference(Lx, g2, twoB)
    t = time.perf_counter(); G = ks._groups(Lx, g2, POINTS[g2]); res["t_groups_build_s"] = time.perf_counter() - t
    res["n_groups"] = len(G)
    from skqd.krylov import references, basis_vector
    refs = [int(x) for x in references(M.basis, twoB)]; res["n_refs"] = len(refs)
    psi = basis_vector(M.basis.dim, refs[0])
    ts = []
    for _ in range(5):
        t = time.perf_counter(); ks.step(Lx, g2, psi, r["dt"]); ts.append(time.perf_counter() - t)
    res["t_step_each_s"] = ts; res["t_step_median_s"] = float(np.median(ts))
    t = time.perf_counter(); refs2, st = ks.coarse_states(Lx, g2, twoB); res["t_coarse_states_kmax4_s"] = time.perf_counter() - t
    res["coarse_states_n"] = len(st); res["coarse_refs"] = len(refs2)
res["cpu_time_s"] = time.process_time() - c0
res["rss_peak_MiB"] = rss()
res["python"] = platform.python_version(); res["numpy"] = np.__version__
import scipy; res["scipy"] = scipy.__version__
json.dump(res, open(out, "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "cells"}))
