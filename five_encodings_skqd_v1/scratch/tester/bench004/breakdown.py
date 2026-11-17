"""Item 2: per-record cost breakdown of fenc.skqd_run.run_cell at 2x4, in the same order of calls as run_cell, using timers
in this harness only (module attributes of the worktree package are wrapped at run time; no source edit).
usage: breakdown.py WT ENC G2 OUT.json"""
import json, sys, time, subprocess, platform
WT, enc, g2, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
sys.path.insert(0, WT + "/src")
import numpy as np
import fenc
from fenc import ks, skqd_run as sr
from fenc.params import KMAX
t = {}
def acc(k, dt): t[k] = t.get(k, 0.0) + dt
def wrap(mod, name, key, only_if=None):
    f = getattr(mod, name)
    def g(*a, **kw):
        t0 = time.perf_counter(); r = f(*a, **kw); acc(key, time.perf_counter() - t0); return r
    setattr(mod, name, g)
# cold build of the class tables is counted separately (miss detection)
_ct = sr._class_table
def ct(Lx, c):
    miss = (Lx, c) not in sr._tables
    t0 = time.perf_counter(); r = _ct(Lx, c); dt = time.perf_counter() - t0
    if miss: acc("table_build_cold", dt)
    return r
sr._class_table = ct
wrap(sr, "_H", "solve_H_cached_or_cold")
wrap(ks, "_reference", "solve_ref_lookup")
wrap(sr, "_lowest_two", "solve_eig_dense")
wrap(sr, "_lowest_two_sparse", "solve_eig_sparse")
import skqd.skqd as sk
wrap(sk, "support_metrics", "solve_support_metrics")
m = 0.75 if g2 == 4 else 0.375
doc = {"enc": enc, "Lx": 4, "g2": g2, "m": m, "cpu_note": "taskset by caller", "python": platform.python_version(),
       "commit": subprocess.run(["git", "-C", WT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
       "seeds": [20261116, 20261117], "records": [], "cold": {}}
t0 = time.perf_counter(); M = ks.model(4); doc["cold"]["model_s"] = time.perf_counter() - t0
t0 = time.perf_counter(); sr._H(4, g2, m); doc["cold"]["H_s"] = time.perf_counter() - t0
for twoB in (0, 2):
    t0 = time.perf_counter(); ks._reference(4, g2, twoB, m); doc["cold"][f"reference_exact_2B{twoB}_s"] = time.perf_counter() - t0
    t0 = time.perf_counter(); refs, states = sr._states(4, g2, twoB, m); doc["cold"][f"coarse_states_2B{twoB}_s"] = time.perf_counter() - t0
    doc["cold"][f"n_circuits_2B{twoB}"] = len(states)
    for shots in (1000, 100000):
        for seed in doc["seeds"]:
            t.clear()
            tt = time.perf_counter()
            counts = {}
            ts = time.perf_counter()
            for c, psi in enumerate(states):
                for key, n in sr.sample(enc, 4, psi, shots, sr.circuit_rng(seed, shots, c)).items():
                    counts[key] = counts.get(key, 0) + n
            t_sample = time.perf_counter() - ts
            ts = time.perf_counter(); idx, info = sr.subspace(enc, 4, counts, twoB, refs); t_sub = time.perf_counter() - ts
            ts = time.perf_counter(); r = sr.solve(4, g2, twoB, idx, m=m); t_solve = time.perf_counter() - ts
            total = time.perf_counter() - tt
            snap = dict(t)
            # whole run_cell for consistency (same seed -> same record)
            ts = time.perf_counter(); r2 = sr.run_cell(enc, 4, g2, twoB, shots, seed); t_rc = time.perf_counter() - ts
            rec = {"twoB": twoB, "shots": shots, "seed": seed, "t_sample": t_sample, "t_subspace": t_sub, "t_solve": t_solve,
                   "t_sum": total, "t_run_cell_whole": t_rc, "size": r["size"], "strings": info["strings"], "route": r["route"],
                   "ER": r["ER"], "ER_run_cell": r2["ER"], "same_as_run_cell": (r["ER"] == r2["ER"] and r["indices_sha256"] == r2["indices_sha256"]),
                   "table_build_cold_s_within_sample": snap.get("table_build_cold", 0.0),
                   "solve_parts_first_call": {k: v for k, v in snap.items() if k.startswith("solve_")}}
            doc["records"].append(rec)
            print(f"{enc} g2={g2} 2B={twoB} shots={shots} seed={seed}: sample {t_sample:.3f} (cold tables {snap.get('table_build_cold',0):.3f}) sub {t_sub:.3f} "
                  f"solve {t_solve:.3f} [{r['route']}, |B|={r['size']}, strings {info['strings']}] run_cell {t_rc:.3f}", flush=True)
json.dump(doc, open(out, "w"), indent=1)
