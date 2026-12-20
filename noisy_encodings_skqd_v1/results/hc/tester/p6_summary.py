"""HC10: aggregate the P6 JSON outputs into p6_summary.json and print the markdown tables (no number typed by hand)."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p6_lib as P

L = lambda n: json.load(open(os.path.join(HERE, n)))
TOL = 1e-10
s23 = L("p6_sim_2x3_u4.json"); u1 = L("p6_u1_2x3.json")
s24d = L("p6_sim_2x4_dupflux.json"); s24s = L("p6_sim_2x4_spinnet.json"); s24x = L("p6_sim_2x4_spinnet_u1hd_ext.json")
tr = L("p6_trace.json"); ng = L("p6_negctl.json"); ct = L("p6_counts.json")
b23 = L("p6_build_2x3_u4.json"); b24 = L("p6_build_2x4_dupflux_spinnet.json"); bu1 = L("p6_build_u1-2x3_all.json")

def agg(recs, keyf):
    d = {}
    for r in recs:
        d.setdefault(keyf(r), []).append(r)
    return d

rows = []
# 2x3 start-exact: per (enc, unit, signs): worst over ref + 2 fresh sets
for k, rs in sorted(agg(s23["records"], lambda r: (r["enc"], r["unit"], str(r["signs"]))).items()):
    rows.append({"group": "2x3 start-exact", "enc": k[0], "unit": k[1], "signs": k[2], "n_sets": len(rs),
                 "sets": [r["set"] for r in rs], "worst_l2": max(r["l2_distance"] for r in rs),
                 "worst_max_abs": max(r["max_abs_codeword"] for r in rs), "worst_L_nc": max(r["L_nc"] for r in rs),
                 "worst_L_sec": max(r["L_sec"] for r in rs), "n_gates": rs[0]["n_gates"], "pass": all(r["pass"] for r in rs)})
for k, rs in sorted(agg(u1["records"], lambda r: (r["enc"], r["unit"])).items()):
    rows.append({"group": "2x3 U1", "enc": k[0], "unit": k[1], "signs": "-", "n_sets": 1, "n_columns": len(rs),
                 "worst_l2": max(r["l2_distance"] for r in rs), "worst_max_abs": max(r["max_abs_codeword"] for r in rs),
                 "worst_L_nc": max(r["L_nc"] for r in rs), "worst_L_sec": max(r["L_sec"] for r in rs),
                 "phase_spread_between_columns": max(r["own_phase"] for r in rs) - min(r["own_phase"] for r in rs),
                 "n_gates": rs[0]["n_gates"], "pass": all(r["pass"] for r in rs)})
for src in (s24d, s24s):
    for k, rs in sorted(agg(src["records"], lambda r: (r["enc"], r["unit"], str(r.get("signs")) if r.get("kind") != "u1" else "-")).items()):
        isu1 = rs[0].get("kind") == "u1"
        rows.append({"group": "2x4 U1" if isu1 else "2x4 start-exact", "enc": k[0], "unit": k[1], "signs": k[2],
                     "n_sets": len({r.get("set") for r in rs}), "sets": sorted({r.get("set") for r in rs}),
                     **({"n_columns": len(rs), "phase_spread_between_columns": max(r["own_phase"] for r in rs) - min(r["own_phase"] for r in rs)} if isu1 else {}),
                     "worst_l2": max(r["l2_distance"] for r in rs), "worst_max_abs": max(r["max_abs_codeword"] for r in rs),
                     "worst_L_nc": max(r["L_nc"] for r in rs), "worst_L_sec": max(r["L_sec"] for r in rs),
                     "n_gates": rs[0]["n_gates"], "aer_s_max": max(r["aer_s"] for r in rs), "pass": all(r["pass"] for r in rs)})
ext = s24x["records"]
rows.append({"group": "2x4 U1 extended (spinnet HD, 20 columns per sector)", "enc": "spinnet", "unit": "U1 2x4 HD", "signs": "-",
             "n_sets": 1, "n_columns": len(ext), "worst_l2": max(r["l2_distance"] for r in ext),
             "worst_max_abs": max(r["max_abs_codeword"] for r in ext), "worst_L_nc": max(r["L_nc"] for r in ext),
             "worst_L_sec": max(r["L_sec"] for r in ext),
             "phase_spread_between_columns": max(r["own_phase"] for r in ext) - min(r["own_phase"] for r in ext),
             "n_gates": ext[0]["n_gates"], "pass": all(r["pass"] for r in ext)})
all_l2 = [r["worst_l2"] for r in rows]
n_runs = s23["n_circuit_runs"] + u1["n_runs"] + s24d["n_runs"] + s24s["n_runs"] + s24x["n_runs"]
n_pass_runs = s23["n_pass"] + u1["n_pass"] + s24d["n_pass"] + s24s["n_pass"] + s24x["n_pass"]
thr = 7
ch = {"builds_upper_bound": (b23["wall_s"] * 6 + b24["wall_s"] * 4 + bu1["wall_s"] * 4) / 3600,
      "aer_runs_upper_bound_7_threads": sum(x["wall_s"] for x in (s23, u1, s24d, s24s, s24x, tr, ng)) * thr / 3600,
      "note": "wall x number of cores allotted (builds: 6, 4, 4 workers; Aer: 7 threads), i.e. an upper bound; "
              "exploration and calibration runs (about 0.2 core-h) are not included"}
ch["total_upper_bound"] = ch["builds_upper_bound"] + ch["aer_runs_upper_bound_7_threads"]
out = {"provenance": P.provenance(phase="summary"), "tolerance_X1": TOL, "n_aer_runs": n_runs, "n_aer_runs_pass": n_pass_runs,
       "n_case_rows": len(rows), "n_case_rows_pass": sum(r["pass"] for r in rows), "worst_l2_over_all": max(all_l2),
       "trace_status": tr["status"], "negative_controls": ng["resolution"], "crosscheck_vs_h_ansatz_worst":
       max(r["max_abs_diff_vs_h_ansatz"] for r in ng["crosscheck"]), "recount_112": {"files": ct["n_files"], "ok": ct["n_ok"]},
       "core_hours": ch, "rows": rows}
out["verdict"] = "PASS" if (out["n_case_rows_pass"] == len(rows) and out["trace_status"] == "PASS" and ct["n_ok"] == ct["n_files"]
                            and ng["resolution"]["all_planted_faults_detected"] and ng["resolution"]["unperturbed_passes"]
                            and out["worst_l2_over_all"] <= TOL) else "FAIL"
P.dump(out, os.path.join(HERE, "p6_summary.json"))
print("| group | encoding | unit | signs | sets | columns | gates | worst l2 | worst max-abs | worst L_nc | worst L_sec |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r['group']} | {r['enc']} | {r['unit']} | {r['signs']} | {r['n_sets']} | {r.get('n_columns','1')} | {r['n_gates']} | "
          f"{r['worst_l2']:.2e} | {r['worst_max_abs']:.2e} | {r['worst_L_nc']:.1e} | {r['worst_L_sec']:.1e} |")
print(json.dumps({k: out[k] for k in ("n_aer_runs", "n_aer_runs_pass", "n_case_rows", "n_case_rows_pass", "worst_l2_over_all", "core_hours", "verdict")}, indent=1))
