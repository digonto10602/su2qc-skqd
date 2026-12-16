"""Planner probe P4 (H5 rerun on hc_v1, block of 2026-12-15: group dupflux 2x4 HPD L=3 passed the 6 core-hour stop).

READ-ONLY on results/h/noisy_hc_v1/ (queue/plan.json, queue/state.json, chunks/**) and results/hc/frozen/timing.json.
Writes only results/h/probe/p4_h5hc_cap.json.  It runs no trajectory and does not call the queue.

What it computes
  1. per group: chunks done / planned (N4 extensions counted as the queue counts them), seconds used (sum of the
     chunks' timing_s.total), seconds predicted for the same chunks at the timing.json rates, their ratio, and the
     seconds predicted for the chunks not yet run;
  2. per cell of the blocked group: trajectories done, seconds per trajectory (mean, standard error of the mean,
     median, max; from the per_trajectory lists of the chunk records), the largest ru_maxrss of a chunk, and the
     stratified estimate of what is on disk (h_noisy.stratified, the queue's own function, bootstrap seed by the
     queue's own rule) with se(E_PS); for a cell whose base N_f is not complete the se is also scaled to the base
     N_f by sqrt(n_done / N_f) -- a projection, labelled as such, to say whether check N4 will ask for the doubling;
  3. remaining cost under stated scenarios (which cells double; which rate factor).

Run: OMP_NUM_THREADS=1 taskset -c 0 python results/h/probe/p4_h5hc_cap.py
"""
import glob, json, math, os, subprocess, sys, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(STUDY, "src"))
import h_noisy as HN  # noqa: E402

R = os.path.join(STUDY, "results", "h", "noisy_hc_v1")
BLOCKED_GROUP = "dupflux__4__HPD__3"
N4_TOL = {3: 0.05, 4: 0.2}                      # plan section 4 (read by the queue as h_queue.N4_TOL; restated, not changed)
t0 = time.time()
plan = json.load(open(os.path.join(R, "queue", "plan.json")))
state = json.load(open(os.path.join(R, "queue", "state.json")))
timing = json.load(open(os.path.join(STUDY, plan["timing_source"])))


def chunks_of(c):
    ch = [list(x) for x in c["chunks"]]
    ext = bool(state["cells"].get(c["path"], {}).get("extended"))
    if ext:
        k0, start = len(ch), c["N_f"]
        for j in range(k0):
            n = c["chunks"][j][2]
            ch.append([k0 + j, start, n, c["chunks"][j][3]])
            start += n
    return ch, ext


def cfile(c, k, ext):
    return os.path.join(R, "chunks", c["cell"], c["device"], c["cid"], f"c{k:03d}.{ext}")


groups, cells = {}, []
for g in plan["groups"]:
    groups[g["key"]] = {"N_f": g["N_f"], "last": g["last"], "predicted_core_h_timing": g["predicted_core_h_timing"],
                        "predicted_core_h_se_timing": g["predicted_core_h_se_timing"], "cells": 0, "cells_extended": 0,
                        "chunks_planned": 0, "chunks_done": 0, "used_s": 0.0, "pred_done_s": 0.0, "pred_remaining_s": 0.0,
                        "base_pred_s": 0.0, "peak_rss_MiB_max": 0.0, "state": state["groups"].get(g["key"], {})}
for c in plan["cells"]:
    G = groups[c["group"]]
    ch, ext = chunks_of(c)
    G["cells"] += 1
    G["cells_extended"] += int(ext)
    G["base_pred_s"] += sum(x[3] for x in c["chunks"])
    rec = {"path": c["path"], "group": c["group"], "device": c["device"], "cid": c["cid"], "N_f_base": c["N_f"],
           "extended": ext, "chunks_planned": len(ch), "chunks_done": 0, "trajectories_done": 0, "used_s": 0.0,
           "pred_done_s": 0.0, "pred_remaining_s": 0.0, "chunks_remaining": [], "base_pred_s": sum(x[3] for x in c["chunks"]),
           "s_per_trajectory_timing": c["s_per_trajectory_timing"], "trajectories_timed": c["trajectories_timed"],
           "used_base_chunks_s": 0.0, "used_extension_chunks_s": 0.0, "trajectories_remaining_planned": 0}
    per, peaks, zs, metas = [], [], [], []
    for k, start, n, pred in ch:
        G["chunks_planned"] += 1
        if os.path.exists(cfile(c, k, "npz")):
            m = json.load(open(cfile(c, k, "json")))
            metas.append(m)
            zs.append(np.load(cfile(c, k, "npz")))
            per += list(m["timing_s"]["per_trajectory"])
            peaks.append(m["peak_rss_MiB"])
            rec["chunks_done"] += 1
            rec["trajectories_done"] += int(m["trajectories"])
            rec["used_s"] += m["timing_s"]["total"]
            rec["used_base_chunks_s" if k < len(c["chunks"]) else "used_extension_chunks_s"] += m["timing_s"]["total"]
            rec["pred_done_s"] += pred
            G["chunks_done"] += 1
            G["used_s"] += m["timing_s"]["total"]
            G["pred_done_s"] += pred
        else:
            rec["pred_remaining_s"] += pred
            rec["chunks_remaining"].append(k)
            rec["trajectories_remaining_planned"] += n
            G["pred_remaining_s"] += pred
    if peaks:
        G["peak_rss_MiB_max"] = max(G["peak_rss_MiB_max"], max(peaks))
    if c["group"] == BLOCKED_GROUP or (metas and c["Lx"] == 4):
        per = np.asarray(per, float)
        rec.update({"s_per_trajectory_mean": float(per.mean()), "s_per_trajectory_sem": float(per.std(ddof=1) / math.sqrt(len(per))),
                    "s_per_trajectory_median": float(np.median(per)), "s_per_trajectory_max": float(per.max()),
                    "s_per_trajectory_min": float(per.min()), "chunk_size": c["chunk_size"],
                    "ratio_measured_over_timing": float(per.mean() / c["s_per_trajectory_timing"]),
                    "peak_rss_MiB_max": float(max(peaks)), "peak_rss_MiB_chunks_over_6GiB": int(sum(p > 6144 for p in peaks)),
                    "peak_rss_MiB_all": [round(p) for p in peaks]})
        cat = lambda key: np.concatenate([z[key] for z in zs])
        seed = HN.seed_of("H5_bootstrap", c["cell"], c["device"], c["cid"], len(metas))
        S = HN.stratified(metas[0]["P0"], metas[0]["clean"], cat("w"), cat("e"), cat("a"), cat("b"), seed=seed)
        tol = N4_TOL[c["Lx"]]
        rec.update({"P0": S["P0"], "Y": S["Y"], "E_PS": S["E_PS"], "se_E_PS": S["se_E_PS"], "N_f_on_disk": S["N_f"],
                    "bootstrap_seed": seed, "N4_tolerance": tol})
        if S["N_f"] < c["N_f"]:
            proj = S["se_E_PS"] * math.sqrt(S["N_f"] / c["N_f"])
            rec.update({"se_E_PS_projected_at_base_N_f": proj, "projection_rule": "se * sqrt(n_done / N_f_base) (1/sqrt(n) scaling; a projection, not a result)",
                        "N4_doubling_expected": bool(proj > tol)})
        elif not ext:
            rec["N4_doubling_expected"] = bool(S["se_E_PS"] > tol)
    cells.append(rec)

for G in groups.values():
    G["ratio_used_over_pred"] = (G["used_s"] / G["pred_done_s"]) if G["pred_done_s"] else None
    for k in ("used_s", "pred_done_s", "pred_remaining_s", "base_pred_s"):
        G[k.replace("_s", "_core_h")] = G.pop(k) / 3600

bg = groups[BLOCKED_GROUP]
bcells = [c for c in cells if c["group"] == BLOCKED_GROUP]
rem_blocked_now_h = sum(c["pred_remaining_s"] for c in bcells) / 3600
undoubled = [c for c in bcells if not c["extended"]]
ext_if_all_h = sum(c["base_pred_s"] for c in undoubled) / 3600
ext_expected_h = sum(c["base_pred_s"] for c in undoubled if c.get("N4_doubling_expected")) / 3600
others = {k: G for k, G in groups.items() if k != BLOCKED_GROUP and G["pred_remaining_core_h"] > 0}
rem_others_h = sum(G["pred_remaining_core_h"] for G in others.values())
dbl_others_h = sum(G["base_pred_core_h"] * (G["cells"] - G["cells_extended"]) / G["cells"] for G in others.values())
r_meas = bg["ratio_used_over_pred"]
scen = {}
for name, f in (("timing_rates", 1.0), ("blocked_group_measured_ratio", r_meas), ("coordinator_factor_1.3", 1.3)):
    scen[name] = {
        "factor": f,
        "blocked_group_remaining_no_new_doubling_core_h": f * rem_blocked_now_h,
        "blocked_group_remaining_expected_doublings_core_h": f * (rem_blocked_now_h + ext_expected_h),
        "blocked_group_remaining_all_cells_doubled_core_h": f * (rem_blocked_now_h + ext_if_all_h),
        "blocked_group_total_all_cells_doubled_core_h": bg["used_core_h"] + f * (rem_blocked_now_h + ext_if_all_h),
        "other_groups_remaining_no_doubling_core_h": f * rem_others_h,
        "other_groups_remaining_every_cell_doubled_core_h": f * (rem_others_h + dbl_others_h),
        "queue_remaining_expected_core_h": f * (rem_blocked_now_h + ext_expected_h + rem_others_h),
        "queue_remaining_worst_core_h": f * (rem_blocked_now_h + ext_if_all_h + rem_others_h + dbl_others_h)}

meas = {"rule": "per cell: (trajectories still planned + N_f_base more if the N4 doubling is expected) x measured mean seconds per "
                "trajectory of that cell; uncertainty = the same count x the standard error of that mean (heavy-tailed times: rough)",
        "cells": {}, "core_h": 0.0, "core_h_se": 0.0}
for c in bcells:
    n = c["trajectories_remaining_planned"] + (c["N_f_base"] if (not c["extended"] and c.get("N4_doubling_expected")) else 0)
    meas["cells"][c["path"]] = {"trajectories": n, "s_per_trajectory_mean": c["s_per_trajectory_mean"],
                                "core_h": n * c["s_per_trajectory_mean"] / 3600, "core_h_se": n * c["s_per_trajectory_sem"] / 3600}
    meas["core_h"] += n * c["s_per_trajectory_mean"] / 3600
    meas["core_h_se"] = math.sqrt(meas["core_h_se"] ** 2 + (n * c["s_per_trajectory_sem"] / 3600) ** 2)
meas["group_total_core_h"] = bg["used_core_h"] + meas["core_h"]
split = {"used_base_chunks_core_h": sum(c["used_base_chunks_s"] for c in bcells) / 3600,
         "used_extension_chunks_core_h": sum(c["used_extension_chunks_s"] for c in bcells) / 3600,
         "base_chunks_not_run_at_timing_rates_core_h": sum(x[3] for c in bcells for x in next(p for p in plan["cells"] if p["path"] == c["path"])["chunks"]
                                                           if x[0] in c["chunks_remaining"]) / 3600}
exports_h = 0.0
for e in plan["exports"]:
    f = os.path.join(STUDY, plan["export_root"], e["cell"], e["cid"], "export.json")
    if os.path.exists(f):
        exports_h += json.load(open(f))["export_wall_s"] / 3600
jl = subprocess.run(["journalctl", "--user", "--since", "2026-12-15 13:50", "--until", "2026-12-15 18:30", "--no-pager", "-g", "skqd-h5hc"],
                    capture_output=True, text=True).stdout.strip().splitlines()
# groups whose cells were ALL doubled by N4 in the earlier run on the uncompressed circuits (results/h/noisy/h5_summary.json flags):
# an indication only -- hc_v1 has other circuits and a higher P0
h3 = json.load(open(os.path.join(STUDY, "results", "h", "noisy", "h5_summary.json")))
h3_doubled = {}
for r in h3["rows"]:
    h3_doubled.setdefault(r["group"], []).append(any(f.startswith("N4:") for f in r["flags"]))
likely = sorted(k for k in others if k in h3_doubled and all(h3_doubled[k]))
likely_h = sum(others[k]["base_pred_core_h"] for k in likely)
run_used = sum(G["used_core_h"] for G in groups.values()) + exports_h
table = {"run_core_h_used": run_used, "likely_doubled_other_groups_from_h3_precedent": likely, "likely_doubling_core_h": likely_h, "rows": {
    "measured_cell_rates_no_other_doubling": {"blocked_group": meas["core_h"], "other_groups": rem_others_h},
    "timing_rates_b0_doubled": {"blocked_group": rem_blocked_now_h + ext_expected_h, "other_groups": rem_others_h},
    "timing_rates_b0_doubled_plus_likely": {"blocked_group": rem_blocked_now_h + ext_expected_h, "other_groups": rem_others_h + likely_h},
    "factor_1.3_b0_doubled": {"blocked_group": 1.3 * (rem_blocked_now_h + ext_expected_h), "other_groups": 1.3 * rem_others_h},
    "factor_1.3_b0_doubled_plus_likely": {"blocked_group": 1.3 * (rem_blocked_now_h + ext_expected_h), "other_groups": 1.3 * (rem_others_h + likely_h)},
    "factor_1.3_every_cell_doubled": {"blocked_group": 1.3 * (rem_blocked_now_h + ext_if_all_h), "other_groups": 1.3 * (rem_others_h + dbl_others_h)}}}
for row in table["rows"].values():
    row["queue_remaining"] = row["blocked_group"] + row["other_groups"]
    row["run_total"] = run_used + row["queue_remaining"]
used_all = sum(G["used_core_h"] for G in groups.values())
out = {"what": "planner probe P4: state of the H5 hc_v1 queue at the block of 2026-12-15 (group dupflux 2x4 HPD L=3 over 6 core-h)",
       "read_only_inputs": ["results/h/noisy_hc_v1/queue/plan.json", "results/h/noisy_hc_v1/queue/state.json",
                            "results/h/noisy_hc_v1/chunks/**", plan["timing_source"]],
       "blocked_group": BLOCKED_GROUP, "groups": groups, "cells_2x4_with_chunks": [c for c in cells if "E_PS" in c],
       "remaining": {"blocked_group_chunks_not_run": {c["path"]: c["chunks_remaining"] for c in bcells if c["chunks_remaining"]},
                     "blocked_group_remaining_at_timing_rates_core_h": rem_blocked_now_h,
                     "blocked_group_extension_if_expected_cells_double_core_h": ext_expected_h,
                     "blocked_group_extension_if_all_undoubled_cells_double_core_h": ext_if_all_h,
                     "other_groups_remaining_at_timing_rates_core_h": rem_others_h,
                     "other_groups_extra_if_every_cell_doubles_core_h": dbl_others_h,
                     "other_groups": {k: {"pred_remaining_core_h": G["pred_remaining_core_h"], "base_pred_core_h": G["base_pred_core_h"],
                                          "chunks": f"{G['chunks_done']}/{G['chunks_planned']}"} for k, G in others.items()}},
       "scenarios": scen, "chunk_core_h_used_all_groups": used_all, "export_core_h_used": exports_h,
       "run_core_h_used_chunks_plus_exports": used_all + exports_h,
       "blocked_group_base_vs_extension": split, "blocked_group_remaining_at_measured_cell_rates": meas,
       "systemd_journal_lines_skqd_h5hc": jl,
       "cost_table_core_h": table, "scope_skqd_h5hc2_cpu_over_2_workers_wall": (7 * 3600 + 40 * 60 + 9.246) / (2 * (3 * 3600 + 52 * 60 + 9.153)),
       "timing_table_note": {k: timing[k] for k in ("not_included", "cells_near_limit", "H5_desktop_predicted_core_h", "H5_desktop_predicted_core_h_se")},
       "provenance": {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "wall_s": time.time() - t0,
                      "git": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=STUDY).stdout.strip(),
                      "command": "OMP_NUM_THREADS=1 taskset -c 0 python results/h/probe/p4_h5hc_cap.py", "numpy": np.__version__}}
out["provenance"]["wall_s"] = time.time() - t0
path = os.path.join(HERE, "p4_h5hc_cap.json")
with open(path + ".tmp", "w") as fh:
    json.dump(out, fh, indent=1)
os.replace(path + ".tmp", path)

print(f"{'group':24s} cells ext chunks   used_h pred_done ratio  pred_rem  peakMiB")
for k, G in groups.items():
    r = "  nan" if G["ratio_used_over_pred"] is None else f"{G['ratio_used_over_pred']:5.3f}"
    print(f"{k:24s} {G['cells']:3d} {G['cells_extended']:3d} {G['chunks_done']:3d}/{G['chunks_planned']:3d} {G['used_core_h']:7.3f} {G['pred_done_core_h']:7.3f} {r} {G['pred_remaining_core_h']:7.3f} {G['peak_rss_MiB_max']:8.0f}")
print()
for c in out["cells_2x4_with_chunks"]:
    print(c["device"], c["cid"], "ext" if c["extended"] else "base", f"chunks {c['chunks_done']}/{c['chunks_planned']} traj {c['trajectories_done']}",
          f"s/traj {c['s_per_trajectory_mean']:.2f}+-{c['s_per_trajectory_sem']:.2f} (median {c['s_per_trajectory_median']:.2f}, max {c['s_per_trajectory_max']:.1f}; timing {c['s_per_trajectory_timing']:.2f} on {c['trajectories_timed']})",
          f"ratio {c['ratio_measured_over_timing']:.3f} peak {c['peak_rss_MiB_max']:.0f} MiB (>6GiB in {c['peak_rss_MiB_chunks_over_6GiB']} chunks)",
          f"E_PS {c['E_PS']:.4f} se {c['se_E_PS']:.4f} Y {c['Y']:.4f} P0 {c['P0']:.4f}",
          f"proj se@base {c.get('se_E_PS_projected_at_base_N_f')}", f"doubling expected {c.get('N4_doubling_expected')}", f"rem chunks {c['chunks_remaining']}")
print()
print(json.dumps(out["remaining"], indent=1))
print(json.dumps(scen, indent=1))
print(json.dumps(split, indent=1)); print(json.dumps(meas, indent=1)); print("exports", exports_h, "run used", used_all + exports_h); print(jl)
print(json.dumps(table, indent=1)); print("cpu/wall", out["scope_skqd_h5hc2_cpu_over_2_workers_wall"])
print("chunk core-h used, all groups:", used_all, "wall", out["provenance"]["wall_s"])
