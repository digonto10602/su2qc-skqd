#!/usr/bin/env python
"""Workstream H, step H8: VQE (noiseless and noisy) against SKQD (noiseless and noisy) and against the exact energy.

Plan in force: notes/PLAN-H-vqe.md (H8 row of section 6, the comparison columns of section 4, owner decision D7).

Reads only finished inputs (nothing is recomputed, nothing is estimated):
  results/h/noiseless/summary.json           H2 noiseless optimisation (V3-V7)
  results/h/circuits/{verify,gate_counts}.json H3 encoded circuits (V8, two-qubit counts)
  results/h/noisy/{validity,timing,n6}.json  H4 estimator checks (N1-N3), H5 cross-check N6
  results/h/noisy/h5_summary.json + cells/** H5 noisy cells
  results/h/perlmutter/*.json + perlmutter/parts/h_vqe_*.json   H6 package (NOT run: pending, never estimated)
  results/h/opt/{h7_summary,selection}.json + results/h/opt/<device>_<sector>.json   H7 noise-aware optimisation
  results/f/physics_E.json                   noisy and noiseless SKQD at 2x3 (workstream F)
  results/hc/probe/p1_h2_small_angles.json, p1_zero_2x3.json   planner finding on small hop angles (copied with source)

Writes results/h/compare/vqe_vs_skqd.json.  Every number in it is either copied from one of the inputs (the source file
and key are recorded next to it) or is a ratio / difference of copied numbers (the rule is recorded next to it).
Per owner decision D7 the 2x4 rows are compared with the exact ground-state energy only: results/f/ holds no 2x4 SKQD
energy.

Every noisy VQE number carries the label OPTIMISTIC FOR VQE (ideal measurement of hop and plaquette sets: no
basis-rotation circuits, no readout error, shot noise added by formula only; plan section 4, owner decision D4).
"""
from __future__ import annotations

import glob
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
import time

STUDY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(STUDY)
OUT = os.path.join(STUDY, "results", "h", "compare", "vqe_vs_skqd.json")

LABEL = "OPTIMISTIC FOR VQE: ideal measurement of hop/plaquette sets (no basis-rotation circuits, no readout error)"
DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
SECTORS = ("B=0", "B=1")
LATTICES = ("2x3", "2x4")
ENCODINGS = ("dupflux", "spinnet")


def rel(p):
    return os.path.relpath(p, STUDY)


def load(relpath):
    with open(os.path.join(STUDY, relpath)) as fh:
        return json.load(fh)


def sha256(relpath):
    h = hashlib.sha256()
    with open(os.path.join(STUDY, relpath), "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def provenance():
    try:
        commit = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
        st = subprocess.check_output(["git", "-C", ROOT, "status", "--porcelain", "--",
                                      "noisy_encodings_skqd_v1/scripts"], text=True)
        git = {"commit": commit, "h_code_untracked_or_dirty": bool(st.strip())}
    except (subprocess.CalledProcessError, OSError) as exc:          # recorded, not swallowed
        git = {"commit": f"unavailable: {exc}"}
    return {"git": git, "command": " ".join([sys.executable] + sys.argv),
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "machine": {"node": platform.node(), "python": platform.python_version(),
                        "cpu_model": [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo")
                                      if l.startswith("model name")][0]},
            "cores": sorted(os.sched_getaffinity(0)),
            "python_executable": sys.executable,
            "threads": {v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}}


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1)
    os.replace(tmp, path)


def require(cond, msg):
    if not cond:
        raise SystemExit(f"h_compare: {msg}")


# --------------------------------------------------------------------------------------------- inputs
INPUTS = {
    "noiseless_summary": "results/h/noiseless/summary.json",
    "circuits_verify": "results/h/circuits/verify.json",
    "circuits_gate_counts": "results/h/circuits/gate_counts.json",
    "noisy_validity": "results/h/noisy/validity.json",
    "noisy_timing": "results/h/noisy/timing.json",
    "noisy_n6": "results/h/noisy/n6.json",
    "h5_summary": "results/h/noisy/h5_summary.json",
    "h6_request_entry": "results/h/perlmutter/request_entry.json",
    "h6_request_entry_hd_l3": "results/h/perlmutter/request_entry_hd_l3.json",
    "h6_canary": "results/h/perlmutter/canary.json",
    "h7_summary": "results/h/opt/h7_summary.json",
    "h7_selection": "results/h/opt/selection.json",
    "skqd_physics_E": "results/f/physics_E.json",
    "hc_small_angles": "results/hc/probe/p1_h2_small_angles.json",
    "hc_zero_2x3": "results/hc/probe/p1_zero_2x3.json",
}


def plan_prediction_factor():
    """The plan's prediction (section 4): 'more than 10 times the SKQD error'.  Read from the plan, not typed."""
    txt = open(os.path.join(STUDY, "notes", "PLAN-H-vqe.md")).read()
    m = re.search(r"post-selected VQE energy error will be more than (\d+) times the SKQD error", txt)
    require(m is not None, "plan section 4 prediction sentence not found in notes/PLAN-H-vqe.md")
    return {"factor": float(m.group(1)), "source": "notes/PLAN-H-vqe.md section 4 ('Stated in advance as a prediction')",
            "sentence": m.group(0)}


def lattice_of(case):
    return case.split("_", 1)[0]


# --------------------------------------------------------------------------------------------- SKQD (results/f)
def skqd_block(phys, gate_counts):
    out = {}
    for ds, d in phys["datasets"].items():
        device, sector = ds.split("|")
        pt, bs = d["point"], d["bootstrap"]["stats"]["E_R_minus_E0"]
        out[ds] = {
            "device": device, "sector": sector, "lattice": "2x3",
            "E_R_minus_E0": pt["E_R_minus_E0"], "E_R": pt["E_R"], "E0_exact": pt["E0"],
            "bootstrap_mean": bs["mean"], "bootstrap_sd": bs["sd"], "bootstrap_ci95": bs["ci95"],
            "bootstrap_B": d["bootstrap"]["B"], "bootstrap_seed": d["bootstrap"]["seed"],
            "plan_total_shots": d["plan_total_shots"], "accepted": d["accepted"],
            "accepted_fraction": d["accepted"] / d["plan_total_shots"],
            "subspace_size": pt["size"], "weinstein": pt["weinstein"], "E0_inside_weinstein": pt["E0_inside_weinstein"],
            "source": f"results/f/physics_E.json datasets[{ds}].point / .bootstrap.stats.E_R_minus_E0",
            "data_source": d["source"]}
    fam = gate_counts["per_cell"]["dupflux 2x3"]["builder"]
    n2q = fam["frozen_family_n_2q_per_coarse_step"]
    require(n2q["min"] == n2q["max"], "SKQD frozen family two-qubit count is not constant")
    a7 = {dev: {"M_B": v["M_B"], "M_B_minus_exact": v["M_B_minus_exact"],
                "bootstrap_mean": v["bootstrap_M_B"]["mean"], "bootstrap_sd": v["bootstrap_M_B"]["sd"],
                "source": f"results/f/physics_E.json A7[{dev}]"}
          for dev, v in phys["A7"].items()}
    return out, {"n_2q": n2q["min"], "family": fam["family"], "family_spec": fam["family_spec"],
                 "source": "results/h/circuits/gate_counts.json per_cell['dupflux 2x3'].builder."
                           "frozen_family_n_2q_per_coarse_step (min = max)",
                 "meaning": "two-qubit gates of one SKQD circuit of the noisy SKQD campaign (duplicated flux class A, "
                            "2x3; the frozen compressed family has the same count at every Krylov power)"}, \
        {"M_B_exact": phys["exact"]["baryon_mass_exact"], "per_device": a7}


# --------------------------------------------------------------------------------------------- VQE noiseless (H2)
def vqe_noiseless(summary, gate_counts, skqd):
    chk = summary["checks"]
    rep = summary["reported"]
    per_L = rep["E_minus_E0_and_F0_vs_L"]
    out = {}
    for key, v4 in chk["V4"]["per_sector"].items():
        lat, sec = key.split(" ")
        Ls = v4["L_star"]
        v5 = chk["V5"]["per_sector"][key]
        case_L6 = v4["case_per_L"]["6"]
        row = {"lattice": lat, "sector": sec, "L_star": Ls, "tolerance_V4": v4["tolerance"],
               "M_B_exact": v4["M_B_exact"], "case_at_L_star": v5["case"],
               "E_minus_E0_at_L_star": v4["E_minus_E0_per_L"][str(Ls)],
               "F0_at_L_star": v5["fidelity_E0"], "partner_weight_at_L_star": v5["partner_weight"],
               "F0_min_V5": v5["F0_min"], "partner_max_V5": v5["partner_max"],
               "E_minus_E0_per_L": v4["E_minus_E0_per_L"], "case_per_L": v4["case_per_L"],
               "E_minus_E0_L6": v4["E_minus_E0_per_L"]["6"], "case_L6": case_L6,
               "F0_L6": per_L[case_L6]["6"]["fidelity_E0"], "weight_E1_L6": per_L[case_L6]["6"]["weight_E1"],
               "source": f"results/h/noiseless/summary.json checks.V4/V5.per_sector['{key}']"}
        twoB = sec.split("=")[1]
        n2q = {}
        for enc in ENCODINGS:
            ac = gate_counts["per_cell"][f"{enc} {lat}"]["ansatz_circuits"][f"B={twoB} HPD tied L={Ls}"]
            n2q[enc] = ac["n_2q_finished"]
        row["n_2q_at_L_star"] = n2q
        row["n_2q_source"] = f"results/h/circuits/gate_counts.json per_cell['<enc> {lat}'].ansatz_circuits" \
                             f"['B={twoB} HPD tied L={Ls}'].n_2q_finished"
        if lat == "2x3":
            vs = rep["vqe_vs_noiseless_skqd_2x3"]["per_sector"][sec]
            sk = skqd[f"noiseless|{sec}"]
            row["skqd_noiseless_E_R_minus_E0"] = vs["skqd_noiseless_E_R_minus_E0"]
            row["smallest_L_VQE_at_or_below_skqd_noiseless"] = vs["smallest_L_VQE_at_or_below"]
            row["ratio_vqe_L_star_over_skqd_noiseless"] = row["E_minus_E0_at_L_star"] / sk["E_R_minus_E0"]
            row["skqd_noiseless_shots"] = sk["plan_total_shots"]
        out[key] = row
    # variants: lowest E - E0 over sign patterns per (lattice, sector, variant/mode, L), with the state identity
    var = {}
    for case, levels in per_L.items():
        lat = lattice_of(case)
        sec = "B=0" if "_B0_" in case else "B=1"
        if "ref" in case:                                   # single-reference contrast (reported separately)
            tag = case.split("_", 2)[2] + "_singleref"
        else:
            tag = case.split("_", 2)[2]                     # e.g. HPD_tied
        k = f"{lat} {sec} {tag}"
        for L, v in levels.items():
            cur = var.setdefault(k, {}).get(L)
            if cur is None or v["E_minus_E0"] < cur["E_minus_E0"]:
                var[k][L] = {"case": case, "E_minus_E0": v["E_minus_E0"], "F0": v["fidelity_E0"],
                             "weight_E1": v["weight_E1"], "n_params": v["n_params"]}
    return out, var


# --------------------------------------------------------------------------------------------- VQE noisy (H5)
def noiseless_identity(summary, angles_source):
    m = re.match(r"results/h/noiseless/(\S+)\.json levels\[(\d+)\]", angles_source)
    require(m is not None, f"cannot parse angles_source {angles_source!r}")
    case, L = m.group(1), m.group(2)
    v = summary["reported"]["E_minus_E0_and_F0_vs_L"][case][L]
    return case, int(L), v


def noisy_cells(summary):
    rows = []
    files = sorted(glob.glob(os.path.join(STUDY, "results/h/noisy/cells/**/*.json"), recursive=True))
    for f in files:
        c = json.load(open(f))
        require(c.get("optimistic_for_vqe") is True, f"{rel(f)} lacks optimistic_for_vqe")
        case, Lc, v = noiseless_identity(summary, c["angles_source"])
        require(Lc == c["L"], f"{rel(f)}: angles level {Lc} != L {c['L']}")
        rows.append({
            "file": rel(f), "encoding": c["encoding"], "lattice": c["lattice"], "device": c["device"],
            "sector": c["sector"], "variant": c["variant"], "mode": c["mode"], "L": c["L"], "status": c["status"],
            "complete": c["status"] == "COMPLETE",
            "E_PS_minus_E0": c["E_PS_minus_E0"], "se_E_PS": c["se_E_PS"], "Y": c["Y"], "se_Y": c["se_Y"],
            "P0": c["P0"], "N_f": c["N_f"], "n_2q": c["n_2q"], "E0_exact": c["E0_exact"],
            "E_noiseless_minus_E0": c["E_noiseless_minus_E0"], "clean_share_of_kept": c["clean_share_of_kept"],
            "sigma_shot_at_skqd_plan_shots": c["sigma_shot"]["at_skqd_plan_shots"],
            "sigma_shot_N": c["sigma_shot"]["N_skqd_plan"],
            "angles_case": case, "F0_of_angles": v["fidelity_E0"], "weight_E1_of_angles": v["weight_E1"],
            "holds_partner_state": v["weight_E1"] > v["fidelity_E0"],
            "checks": {k: c["checks"][k]["status"] for k in ("N4", "N5", "N7")},
            "flags": c["flags"], "label": LABEL})
    return rows


def pick_best(rows):
    done = [r for r in rows if r["complete"]]
    if not done:
        return None
    b = min(done, key=lambda r: r["E_PS_minus_E0"])
    second = sorted(done, key=lambda r: r["E_PS_minus_E0"])[1] if len(done) > 1 else None
    out = {k: b[k] for k in ("file", "encoding", "variant", "L", "E_PS_minus_E0", "se_E_PS", "Y", "se_Y", "P0", "N_f",
                             "n_2q", "E_noiseless_minus_E0", "sigma_shot_at_skqd_plan_shots", "angles_case",
                             "F0_of_angles", "weight_E1_of_angles", "holds_partner_state", "clean_share_of_kept",
                             "flags")}
    if second is not None:
        out["second"] = {"encoding": second["encoding"], "variant": second["variant"], "L": second["L"],
                         "E_PS_minus_E0": second["E_PS_minus_E0"], "se_E_PS": second["se_E_PS"]}
        out["margin_to_second_in_combined_se"] = (second["E_PS_minus_E0"] - b["E_PS_minus_E0"]) / math.hypot(
            second["se_E_PS"], b["se_E_PS"])
    out["rule"] = "lowest E_PS - E0 among COMPLETE cells (partial desktop cells excluded)"
    out["label"] = LABEL
    return out


# --------------------------------------------------------------------------------------------- pending (H6)
def pending_perlmutter():
    out = []
    for relp in ("results/h/perlmutter/request_entry.json", "results/h/perlmutter/request_entry_hd_l3.json"):
        e = load(relp)
        ent = e["entry"]
        per_cid = {}
        for part in ent["parts"]:
            p = load(os.path.relpath(os.path.join(ROOT, part), STUDY))
            for cid, _chunk, _start, ntraj, _pred in p["chunks"]:
                d = per_cid.setdefault((p["device"], cid), {"device": p["device"], "cid": cid, "trajectories": 0,
                                                             "chunks": 0})
                d["trajectories"] += ntraj
                d["chunks"] += 1
        out.append({"entry_id": ent["id"], "enabled": ent["enabled"], "source": relp, "parts": ent["parts"],
                    "cells": sorted(per_cid.values(), key=lambda d: (d["cid"], d["device"])),
                    "n_cells": len(per_cid), "trajectories_total": sum(d["trajectories"] for d in per_cid.values()),
                    "status": "pending owner approval: not run, no number estimated"})
    return out


# --------------------------------------------------------------------------------------------- H7
def noise_aware(h7):
    rows = []
    for c in h7["cells"]:
        d = load(c["file"])
        rows.append({"device": c["device"], "sector": c["sector"], "variant": c["variant"], "L": c["L"],
                     "final_E_PS_minus_E0": c["final_E_PS_minus_E0"], "final_se": c["final_se"],
                     "h5_E_PS_minus_E0": c["h5_E_PS_minus_E0"], "h5_se": c["h5_se"],
                     "final_minus_h5": c["final_minus_h5"],
                     "improvement_paired": c["improvement_paired"], "improvement_paired_se": c["improvement_paired_se"],
                     "improvement_paired_meaning": d["improvement_paired"]["meaning"],
                     "start_E_noiseless_minus_E0": c["start_E_noiseless_minus_E0"],
                     "final_E_noiseless_minus_E0": c["final_E_noiseless_minus_E0"],
                     "start_F0": c["start_F0"], "final_F0": c["final_F0"],
                     "start_weight_E1": d["start"]["weight_on_level1"],
                     "final_weight_E1": d["final_angles"]["weight_on_level1"],
                     "holds_partner_state": d["final_angles"]["weight_on_level1"] > c["final_F0"],
                     "start_source": d["start"]["source"],
                     "final_Y": c["final_Y"], "final_P0": c["final_P0"], "final_N_f": d["final"]["N_f"],
                     "sigma_shot_at_skqd_plan_shots": c["sigma_shot_at_skqd_plan_shots"],
                     "spsa_iterations": c["iterations_logged"], "n_traj_per_evaluation": d["spsa"]["n_traj_per_evaluation"],
                     "checks": {k: c[k] for k in ("N4", "N5", "N7")}, "core_hours": c["core_hours"],
                     "file": c["file"], "label": LABEL})
    return {"status": h7["status"], "rows": rows, "core_hours_used": h7["core_hours_used"],
            "budget_core_hours_plan": h7["budget_core_hours_plan"]}


# --------------------------------------------------------------------------------------------- small-angle finding
def small_angle_finding(sa, z23):
    pkg = sa["by_order"]["PKG"]
    windows = {}
    for r in z23["rows"]:
        if r.get("theta_star_pos") is None:
            continue
        bs = r["x1"]["below_star"]
        windows[r["term"]] = {"theta_star_bracket": r["theta_star_pos"], "below_star_theta": bs["theta"],
                              "below_star_max_error": bs["max_error"],
                              "star_over_10_theta": r["x1"]["star/10"]["theta"],
                              "star_over_10_max_error": r["x1"]["star/10"]["max_error"],
                              "generic_max_error": r["x1"]["generic_0.37"]["max_error"]}
    h3_tol = load("results/h/circuits/verify.json")["tolerances"]["term"]
    src = open(os.path.join(STUDY, "src", "hc_evaluate.py")).read()
    m = re.search(r"^TOL_X1\s*=\s*([0-9.eE+-]+)", src, re.M)
    require(m is not None, "TOL_X1 not found in src/hc_evaluate.py")
    x1_tol = float(m.group(1))
    # terms whose error inside their window exceeds the HC X1 tolerance ("exact for every angle")
    bad_terms = sorted(t for t, w in windows.items() if w["below_star_max_error"] > x1_tol)
    require(bad_terms, "no term exceeds the X1 tolerance inside its window: the finding is not reproduced")
    widest = max(w["theta_star_bracket"][1] for t, w in windows.items() if t in bad_terms)
    in_window = [r for r in pkg["smallest_hop_rows"] if r["min_abs_hop_angle"] < widest]
    # inside the window the error equals |theta| (finding 2), so it exceeds X1 only for |theta| > TOL_X1
    affected = [r for r in in_window if r["min_abs_hop_angle"] > x1_tol]
    return {
        "source": ["results/hc/probe/p1_h2_small_angles.json", "results/hc/probe/p1_zero_2x3.json",
                   "notes/PLAN-HC-vqe-compression.md amendment A1 findings 2 and 6"],
        "what": "H3 spin-network term circuits switch to another gate list for hop angles below a threshold theta*; "
                "inside that window two hop circuits at 2x3 have an X1 error equal to |theta|",
        "x1_tolerance_HC": x1_tol, "x1_tolerance_HC_source": "src/hc_evaluate.py TOL_X1 (PLAN-HC section 2, X1)",
        "term_tolerance_H3": h3_tol, "term_tolerance_H3_source": "results/h/circuits/verify.json tolerances.term",
        "max_error_inside_windows": max(w["below_star_max_error"] for w in windows.values()),
        "windows_2x3": windows,
        "terms_with_error_above_tolerance": bad_terms,
        "theta_star_upper_of_those_terms": widest,
        "min_abs_hop_angle": {o: sa["by_order"][o]["min_abs_hop_angle"] for o in sa["by_order"]},
        "n_levels": {o: sa["by_order"][o]["n_levels"] for o in sa["by_order"]},
        "pkg_levels_below_theta_star": [{"file": r["file"], "L": r["L"], "hop_value": r["hop_value"]}
                                        for r in in_window],
        "affected_levels": [{"file": r["file"], "L": r["L"], "hop_value": r["hop_value"]} for r in affected],
        "hpd_hd_affected": any(sa["by_order"][o]["min_abs_hop_angle"] < widest for o in ("HPD", "HD")),
        "note": "PKG (package order) is a noiseless sector-basis contrast only; no PKG circuit was simulated in H3 V8, "
                "H5 or H7.  At 2x4 the same hop circuits appear (hop1, hop9) but their X1 error was not computed."}


# --------------------------------------------------------------------------------------------- main
def main():
    t0, c0 = time.perf_counter(), time.process_time()
    inp = {k: load(v) for k, v in INPUTS.items()}
    statuses = {
        "H2 noiseless (V3-V7)": inp["noiseless_summary"]["status"],
        "H3 circuits (term exactness, start state, V8)": inp["circuits_verify"]["status"],
        "H4 estimator (N1-N3, commuting sets)": inp["noisy_validity"]["status"],
        "H4 timing": inp["noisy_timing"]["status"],
        "H5 cells (N4, N5, N7)": inp["h5_summary"]["status"],
        "H5 N6 shot-based cross-check": inp["noisy_n6"]["status"],
        "H7 noise-aware optimisation": inp["h7_summary"]["status"],
    }
    pred = plan_prediction_factor()
    skqd, skqd_n2q, mass = skqd_block(inp["skqd_physics_E"], inp["circuits_gate_counts"])
    nl, nl_var = vqe_noiseless(inp["noiseless_summary"], inp["circuits_gate_counts"], skqd)
    cells = noisy_cells(inp["noiseless_summary"])
    require(len(cells) == inp["h5_summary"]["cells_total"], "cell count differs from h5_summary")

    # best per (lattice, device, sector): overall and per encoding
    best = {}
    for lat in LATTICES:
        for dev in DEVICES:
            for sec in SECTORS:
                sel = [r for r in cells if (r["lattice"], r["device"], r["sector"]) == (lat, dev, sec)]
                key = f"{lat}|{dev}|{sec}"
                gs = [r for r in sel if not r["holds_partner_state"]]
                best[key] = {"overall": pick_best(sel),
                             "per_encoding": {enc: pick_best([r for r in sel if r["encoding"] == enc])
                                              for enc in ENCODINGS},
                             "overall_ground_state_only": pick_best(gs),
                             "per_encoding_ground_state_only": {enc: pick_best([r for r in gs if r["encoding"] == enc])
                                                                for enc in ENCODINGS},
                             "ground_state_only_rule": "cells whose noiseless angles hold the exact ground state "
                                                       "(F0 > weight on exact level 1); excludes the partner-state cells",
                             "partial_cells": [r["file"] for r in sel if not r["complete"]]}

    h7 = noise_aware(inp["h7_summary"])
    h7_by = {(r["device"], r["sector"]): r for r in h7["rows"]}

    # 2x3 comparison rows (plan section 4 'Comparison with noisy SKQD')
    comp23 = []
    for dev in DEVICES:
        for sec in SECTORS:
            sk = skqd[f"{dev}|{sec}"]
            b = best[f"2x3|{dev}|{sec}"]
            row = {"device": dev, "sector": sec, "skqd": sk, "skqd_n_2q_per_circuit": skqd_n2q["n_2q"],
                   "skqd_noiseless_E_R_minus_E0": skqd[f"noiseless|{sec}"]["E_R_minus_E0"],
                   "vqe_best_overall": b["overall"], "vqe_best_per_encoding": b["per_encoding"],
                   "vqe_best_overall_ground_state_only": b["overall_ground_state_only"],
                   "vqe_best_per_encoding_ground_state_only": b["per_encoding_ground_state_only"],
                   "vqe_noise_aware_dupflux": h7_by.get((dev, sec)), "label": LABEL}
            ratios = {}
            for enc, bb in b["per_encoding"].items():
                ratios[enc] = {
                    "vqe_over_skqd_point": bb["E_PS_minus_E0"] / sk["E_R_minus_E0"],
                    "vqe_over_skqd_bootstrap_mean": bb["E_PS_minus_E0"] / sk["bootstrap_mean"],
                    "vqe_sigma_shot_over_skqd_bootstrap_sd": bb["sigma_shot_at_skqd_plan_shots"] / sk["bootstrap_sd"],
                    "vqe_n_2q_over_skqd_n_2q": bb["n_2q"] / skqd_n2q["n_2q"]}
            ratios["overall"] = {"vqe_over_skqd_point": b["overall"]["E_PS_minus_E0"] / sk["E_R_minus_E0"]}
            ratios["overall_ground_state_only"] = {
                "vqe_over_skqd_point": b["overall_ground_state_only"]["E_PS_minus_E0"] / sk["E_R_minus_E0"]}
            if h7_by.get((dev, sec)):
                ratios["noise_aware_dupflux"] = {"vqe_over_skqd_point":
                                                 h7_by[(dev, sec)]["final_E_PS_minus_E0"] / sk["E_R_minus_E0"]}
            row["ratios"] = ratios
            row["ratio_rule"] = "VQE E_PS - E0 (best COMPLETE cell) divided by SKQD E_R - E0 (point value, and " \
                                "bootstrap mean); sigma_shot ratio = VQE shot noise of one energy evaluation at the " \
                                "SKQD plan's total shots over the SKQD bootstrap sd of E_R - E0"
            comp23.append(row)
    pmin = min(r["ratios"]["overall"]["vqe_over_skqd_point"] for r in comp23)
    pmin_gs = min(r["ratios"]["overall_ground_state_only"]["vqe_over_skqd_point"] for r in comp23)
    prediction = {**pred, "min_ratio_over_rows": pmin, "holds": pmin > pred["factor"],
                  "min_ratio_over_rows_ground_state_only": pmin_gs, "holds_ground_state_only": pmin_gs > pred["factor"],
                  "rule": "holds if the smallest ratio VQE best E_PS - E0 / SKQD E_R - E0 over the four "
                          "(device, sector) rows at 2x3 exceeds the factor"}

    # 2x4 rows: exact E0 only (D7)
    comp24 = []
    for dev in DEVICES:
        for sec in SECTORS:
            b = best[f"2x4|{dev}|{sec}"]
            e0 = [r["E0_exact"] for r in cells if (r["lattice"], r["device"], r["sector"]) == ("2x4", dev, sec)]
            require(max(e0) - min(e0) <= 1e-9, "2x4 E0 differs between cells by more than 1e-9")
            comp24.append({"device": dev, "sector": sec, "E0_exact": e0[0], "E0_spread_over_cells": max(e0) - min(e0),
                           "vqe_best_overall": b["overall"],
                           "vqe_best_overall_ground_state_only": b["overall_ground_state_only"],
                           "vqe_best_per_encoding": b["per_encoding"], "partial_cells": b["partial_cells"],
                           "skqd": None, "skqd_note": "no 2x4 SKQD energy in results/f/ (owner decision D7)",
                           "label": LABEL})

    # noisy baryon mass from the cells: same (encoding, device, variant, L) in both sectors
    mb = []
    for enc in ENCODINGS:
        for lat in LATTICES:
            for dev in DEVICES:
                pairs = {}
                for r in cells:
                    if (r["encoding"], r["lattice"], r["device"]) == (enc, lat, dev) and r["complete"]:
                        pairs.setdefault((r["variant"], r["L"]), {})[r["sector"]] = r
                for (vr, L), d in sorted(pairs.items()):
                    if set(d) != set(SECTORS):
                        continue
                    b0, b1 = d["B=0"], d["B=1"]
                    mbx = nl[f"{lat} B=1"]["M_B_exact"]
                    val = (b1["E_PS_minus_E0"] + b1["E0_exact"]) - (b0["E_PS_minus_E0"] + b0["E0_exact"])
                    mb.append({"encoding": enc, "lattice": lat, "device": dev, "variant": vr, "L": L,
                               "M_B_PS": val, "M_B_PS_minus_exact": val - mbx,
                               "se": math.hypot(b0["se_E_PS"], b1["se_E_PS"]), "M_B_exact": mbx,
                               "B1_holds_partner_state": b1["holds_partner_state"],
                               "rule": "E_PS(B=1) - E_PS(B=0), same encoding, device, variant and L; se combined "
                                       "in quadrature (independent seeds)", "label": LABEL})

    partner = [{"file": r["file"], "lattice": r["lattice"], "device": r["device"], "encoding": r["encoding"],
                "variant": r["variant"], "L": r["L"], "angles_case": r["angles_case"],
                "F0_of_angles": r["F0_of_angles"], "weight_E1_of_angles": r["weight_E1_of_angles"]}
               for r in cells if r["holds_partner_state"]]
    b1_L1_not_partner = [{"file": r["file"], "lattice": r["lattice"], "device": r["device"], "encoding": r["encoding"],
                          "L": r["L"],
                          "variant": r["variant"], "angles_case": r["angles_case"], "F0_of_angles": r["F0_of_angles"],
                          "weight_E1_of_angles": r["weight_E1_of_angles"]}
                         for r in cells if r["sector"] == "B=1" and r["L"] == 1 and not r["holds_partner_state"]]
    exact_split = {"2x3": inp["skqd_physics_E"]["exact"]["B=1"]["splitting_E1_minus_E0"]}

    v8 = inp["circuits_verify"]["checks"]
    out = {
        "what": "H8 comparison: VQE (noiseless, noisy, noise-aware) against SKQD (noiseless, noisy) at 2x3 and against "
                "the exact ground-state energy at 2x3 and 2x4 (PLAN-H-vqe.md sections 4 and 6, owner decision D7)",
        "label": LABEL,
        "units": "energies in the package's units (hopping coefficient 1), g2 = 4, m = 0.75 "
                 "(results/f/physics_E.json params)",
        "params": inp["skqd_physics_E"]["params"],
        "inputs": {k: {"path": v, "sha256": sha256(v)} for k, v in INPUTS.items()},
        "input_statuses": statuses,
        "all_inputs_pass": all(s == ("DONE" if k == "H4 timing" else "PASS") for k, s in statuses.items()),
        "input_status_rule": "every input PASS; the H4 timing pass has no pass/fail and must be DONE",
        "h3_checks": {k: {"status": v8[k]["status"], "max_dev": v8[k].get("max_dev")} for k in v8},
        "h3_tolerances": inp["circuits_verify"]["tolerances"],
        "h4_checks": {k: inp["noisy_validity"]["checks"][k].get("status")
                      for k in inp["noisy_validity"]["checks"]},
        "h4_N3": {k: inp["noisy_validity"]["checks"]["N3"][k]
                  for k in ("shots", "fraction", "P0_FastEngine", "binomial_se", "z", "status")},
        "h5_N6": inp["h5_summary"]["N6"],
        "h5_N6_cell": inp["noisy_n6"]["cell"],
        "h5_counts": {"cells_total": inp["h5_summary"]["cells_total"], "cells_ok": inp["h5_summary"]["cells_ok"],
                      "cells_complete": sum(r["complete"] for r in cells),
                      "cells_partial": sum(not r["complete"] for r in cells),
                      "core_hours_used": inp["h5_summary"]["core_hours_used"]},
        "noiseless_checks": {k: inp["noiseless_summary"]["checks"][k]["status"] for k in
                             inp["noiseless_summary"]["checks"]},
        "noiseless_V3_min_E_minus_E0": inp["noiseless_summary"]["checks"]["V3"]["min_E_minus_E0"],
        "noiseless_core_hours": inp["noiseless_summary"]["core_hours_used"],
        "multistart_disagreements": len(inp["noiseless_summary"]["reported"]["multistart_disagreements"]),
        "skqd_2x3": skqd,
        "skqd_n_2q_per_circuit_2x3": skqd_n2q,
        "vqe_layer_n_2q": {k: {lv: {"raw": x["n_2q_raw"], "finished": x["n_2q_finished"]}
                               for lv, x in v["layers"].items()}
                           for k, v in inp["circuits_gate_counts"]["per_cell"].items()},
        "vqe_layer_n_2q_source": "results/h/circuits/gate_counts.json per_cell[<enc lattice>].layers[<variant>]",
        "partner_state_counts": {"noisy_cells": None, "h7_runs": None},
        "baryon_mass": {**mass, "vqe_noiseless_per_L": inp["noiseless_summary"]["reported"]["baryon_mass_and_partner"],
                        "vqe_noisy_same_cell": mb},
        "exact_B1_splitting": exact_split,
        "vqe_noiseless": nl,
        "vqe_noiseless_variants": nl_var,
        "vqe_noisy_cells": cells,
        "vqe_noisy_best": best,
        "comparison_2x3": comp23,
        "comparison_2x4": comp24,
        "prediction_plan_section4": prediction,
        "vqe_noise_aware_h7": h7,
        "partner_state_cells": partner,
        "b1_L1_cells_not_partner": b1_L1_not_partner,
        "pending_perlmutter": pending_perlmutter(),
        "small_angle_finding": small_angle_finding(inp["hc_small_angles"], inp["hc_zero_2x3"]),
        "provenance": provenance(),
    }
    out["partner_state_counts"] = {"noisy_cells": len(partner),
                                   "h7_runs": sum(r["holds_partner_state"] for r in h7["rows"]),
                                   "b1_L1_cells_2x3": sum(1 for r in cells if r["lattice"] == "2x3"
                                                          and r["sector"] == "B=1" and r["L"] == 1),
                                   "b1_L1_cells_2x4": sum(1 for r in cells if r["lattice"] == "2x4"
                                                          and r["sector"] == "B=1" and r["L"] == 1)}
    out["status"] = "PASS" if out["all_inputs_pass"] else "FAIL"
    out["provenance"]["seeds"] = "none: deterministic (reads finished inputs, draws no random numbers)"
    out["provenance"]["wall_s"] = time.perf_counter() - t0
    out["provenance"]["cpu_s"] = time.process_time() - c0
    out["provenance"]["timing_note"] = "wall_s / cpu_s measured with time.perf_counter / time.process_time from " \
                                       "the start of main() to just before the JSON is written"
    dump(out, OUT)
    print(f"h_compare: wrote {rel(OUT)} status {out['status']}")
    for r in comp23:
        b = r["vqe_best_overall"]
        print(f"  2x3 {r['device']:20s} {r['sector']}: SKQD {r['skqd']['E_R_minus_E0']:.3e}  VQE best "
              f"{b['encoding']} {b['variant']} L={b['L']} {b['E_PS_minus_E0']:.4f} +- {b['se_E_PS']:.4f} "
              f"(x{r['ratios']['overall']['vqe_over_skqd_point']:.0f}; optimistic for VQE)")
    for r in comp24:
        b = r["vqe_best_overall"]
        print(f"  2x4 {r['device']:20s} {r['sector']}: VQE best {b['encoding']} {b['variant']} L={b['L']} "
              f"{b['E_PS_minus_E0']:.4f} +- {b['se_E_PS']:.4f} (optimistic for VQE)")
    return 0 if out["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
