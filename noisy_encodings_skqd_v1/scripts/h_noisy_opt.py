"""Workstream H, step H7: noise-aware optimisation (SPSA) of the 2x3 duplicated-flux VQE, both sectors, both devices.

Plan in force: notes/PLAN-H-vqe.md, section 4 item 2 and the H7 row of section 6.  Owner decision D4: ideal measurement
of the hop / plaquette sets, no readout error -> every noisy number written here is OPTIMISTIC FOR VQE.

Cells (cell index = 2 * device index + B, devices in h_noisy.DEVICES order; base seed 20261202 + cell index):
    0 quantinuum_h2_2 B=0, 1 quantinuum_h2_2 B=1, 2 quantinuum_helios_1 B=0, 3 quantinuum_helios_1 B=1.
Which circuit (subcommand `select`, results/h/opt/selection.json): plan section 4 item 2 says "tied, at the L that item 1
finds best"; item 1 is H5 (results/h/noisy/cells/dupflux/2x3/<device>/B<B>_<variant>_L<L>.json).  The (variant, L)
with the lowest H5 E_PS - E0 of the same device and sector is taken (the comparison table of section 4 reports
"best (variant, L)"); the start is that circuit's noiseless optimum (h_noisy.noiseless_choice, the angles H5 used).
SPSA: src/h_spsa.py (100 iterations, a_k = 0.05/(k+1)^0.602, c_k = 0.05/(k+1)^0.101, 500 faulty trajectories per
evaluation, the same trajectory seed in both evaluations of an iteration).  Final angles = theta_100, re-evaluated with
fresh trajectories, N_f = h_noisy.N_F (plan section 4 table: 8000 at 2x3 dupflux); N4 (se <= 0.05; else N_f doubled
once and flagged), N5 (E_PS >= E0 - 3 se), N7 (noise spec sha256 = the SKQD sample's).  The start angles are
re-evaluated with the SAME final trajectory seeds, so the improvement is also given as a paired difference.

Resumable: results/h/opt/state/<device>_B<B>.json holds every finished iteration (written atomically after each); a
rerun continues from the next iteration and gives the same numbers (all seeds are per iteration).
Stop: touch results/h/opt/STOP (checked before every iteration and before the final re-evaluation).
Cost guards: a cell whose projected CPU exceeds CELL_CAP_CORE_H (plan section 6: 6 core-hours per desktop cell), or the
four cells projected above TOTAL_CAP_CORE_H (coordinator: stop and report above 22 core-hours), stops before spending it.

Launch (desktop rule for H7: cores 15-17, one thread per process, capped user scope):
  systemd-run --user --scope --unit=skqd-h7 -p MemoryMax=6G -p MemorySwapMax=0 -p OOMPolicy=continue \\
    taskset -c 15-17 python -u scripts/h_noisy_opt.py run-all --workers 3 >> results/h/logs/h7_opt.log 2>&1
  python scripts/h_noisy_opt.py select | status | summary | stop | crn-check
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
TMP = os.path.join(STUDY, "results", "h", "noisy", "tmp")
os.makedirs(TMP, exist_ok=True)
os.environ["TMPDIR"] = TMP                          # c2x4's private cache dir (h_circuits), as H5

import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import multiprocessing as mp  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import h_ansatz as HA  # noqa: E402
import h_noisy as HN  # noqa: E402
import h_spsa as SP  # noqa: E402

ENC, LX = "dupflux", 3
OPT = os.path.join(STUDY, "results", "h", "opt")
STATE_DIR = os.path.join(OPT, "state")
SELECTION = os.path.join(OPT, "selection.json")
SUMMARY = os.path.join(OPT, "h7_summary.json")
STOPF = os.path.join(OPT, "STOP")
H5_CELLS = os.path.join(STUDY, "results", "h", "noisy", "cells", ENC, f"2x{LX}")
SKQD_CELL = "dupflux_classA_2x3"                    # N7: SKQD sample metadata of the same device (as H5)
N4_TOL = 0.05                                       # plan section 4, N4 at 2x3
N5_SIGMA = 3.0
CELL_CAP_CORE_H = 6.0                               # plan section 6 escalation: a desktop cell above 6 core-hours
TOTAL_CAP_CORE_H = 22.0                             # coordinator: stop and report before spending more than this
GUARD_AFTER = 3                                     # iterations measured before the cost projection is trusted
SECTORS = (0, 2)
SEEDING = "per-trajectory generators (run 2)"
RUN1 = os.path.join(OPT, "run1_stream_seed")       # run 1 (one stream per evaluation), stopped, kept for the record
CRN = os.path.join(OPT, "crn_check.json")


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), f"[{os.getpid()}]", msg, flush=True)


def rel(p):
    return os.path.relpath(p, STUDY)


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p) as fh:
        return json.load(fh)


def cells():
    out = []
    for di, dev in enumerate(HN.DEVICES):
        for twoB in SECTORS:
            i = 2 * di + twoB // 2
            out.append({"index": i, "device": dev, "twoB": twoB, "sector": f"B={twoB // 2}",
                        "name": f"{dev}_B{twoB // 2}", "base_seed": SP.SEED_BASE + i})
    return out


def out_path(c):
    return os.path.join(OPT, c["name"] + ".json")


def state_path(c):
    return os.path.join(STATE_DIR, c["name"] + ".json")


def h5_cell_path(dev, twoB, var, L):
    return os.path.join(H5_CELLS, dev, f"B{twoB // 2}_{var}_L{L}.json")


# ------------------------------------------------------------------------------------------------ selection
def select():
    rows = []
    for c in cells():
        cand = []
        for var in HN.VARIANTS:
            for L in (1, 2, 3):
                p = h5_cell_path(c["device"], c["twoB"], var, L)
                d = load(p)
                if d is None:
                    raise FileNotFoundError(f"H5 cell missing: {rel(p)}")
                if d["status"] != "COMPLETE":
                    raise RuntimeError(f"H5 cell not complete: {rel(p)}")
                cand.append({"variant": var, "L": L, "E_PS_minus_E0": d["E_PS_minus_E0"], "se_E_PS": d["se_E_PS"],
                             "E_noiseless_minus_E0": d["E_noiseless_minus_E0"], "n_2q": d["n_2q"], "P0": d["P0"],
                             "source": rel(p)})
        best = min(cand, key=lambda r: r["E_PS_minus_E0"])
        second = sorted(cand, key=lambda r: r["E_PS_minus_E0"])[1]
        ch = HN.noiseless_choice(LX, c["twoB"], best["variant"], best["L"])
        rows.append({**c, "variant": best["variant"], "L": best["L"], "mode": "tied",
                     "best_margin_to_second_in_se": ((second["E_PS_minus_E0"] - best["E_PS_minus_E0"]) /
                                                     math.hypot(second["se_E_PS"], best["se_E_PS"])),
                     "second": {"variant": second["variant"], "L": second["L"]},
                     "start": {"x": ch["x"], "start_spec": ch["start_spec"], "source": ch["source"],
                               "case": ch["case"]},
                     "h5_candidates": cand})
    obj = {"what": "H7 cell selection: per (device, sector) the H5 (variant, L) of lowest E_PS - E0 "
                   "(PLAN-H-vqe.md section 4 item 2: 'at the L that item 1 finds best')",
           "label": HN.LABEL, "encoding": ENC, "lattice": f"2x{LX}", "cells": rows,
           "provenance": HA.provenance()}
    HA.dump(obj, SELECTION)
    return obj


# ------------------------------------------------------------------------------------------------ one cell
def _final_eval(NE, x, base, nf, n_chunks, keep):
    """n_chunks chunks of nf fresh trajectories at x (seeds [base, 2, j]); returns (stratified dict, arrays, evals)."""
    evs, arrs = [], []
    for j in range(n_chunks):
        ev, ar = NE.evaluate(x, nf, SP.seed(base, "final", j), SP.seed(base, "boot_final", j), keep_arrays=True)
        evs.append(ev)
        arrs.append(ar)
    if len({a["P0"] for a in arrs}) != 1 or len({json.dumps([float(v) for v in a["clean"][:2]]) for a in arrs}) != 1:
        raise AssertionError("final chunks disagree on P0 or on the clean state")
    cat = {k: np.concatenate([a[k] for a in arrs]) for k in ("w", "e", "a", "b", "nf", "support", "bound")}
    cat.update({"P0": arrs[0]["P0"], "clean": arrs[0]["clean"]})
    bseed = SP.seed(base, "boot_final", 100 + n_chunks)
    S = HN.stratified(cat["P0"], cat["clean"], cat["w"], cat["e"], cat["a"], cat["b"], seed=bseed)
    return S, cat, evs


def _fid(sec, ans, x):
    _, ov = ans.overlaps(np.asarray(x, float))
    return {"E_noiseless": float(ans.energy(np.asarray(x, float))),
            "E_noiseless_minus_E0": float(ans.energy(np.asarray(x, float)) - sec.E[0]),
            "F0": float(ov[0]), "weight_on_level1": float(ov[1])}


def run_cell(index, quiet_guard=False):
    sel = load(SELECTION)
    if sel is None:
        raise FileNotFoundError("run `select` first")
    c = [r for r in sel["cells"] if r["index"] == index][0]
    t_cell, cpu_cell = time.time(), SP.cpu_s()
    st = load(state_path(c))
    header = {"cell": c["name"], "base_seed": c["base_seed"], "variant": c["variant"], "L": c["L"],
              "start": c["start"], "n_iter": SP.N_ITER, "n_traj_iter": SP.N_TRAJ_ITER, "seeding": SEEDING,
              "gains": {"A": SP.A_GAIN, "C": SP.C_GAIN, "alpha": SP.ALPHA, "gamma": SP.GAMMA}}
    if st is None:
        st = {"header": header, "iterations": [], "cpu_s_done": 0.0, "wall_s_done": 0.0, "sessions": []}
    elif st["header"] != header:
        raise RuntimeError(f"{rel(state_path(c))}: header differs from the current selection / settings")
    cpu0, wall0 = st["cpu_s_done"], st["wall_s_done"]
    st["sessions"].append({"utc_start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                           "from_iteration": len(st["iterations"]), "pid": os.getpid(),
                           "cores": sorted(os.sched_getaffinity(0))})
    dev, twoB, var, L, base = c["device"], c["twoB"], c["variant"], c["L"], c["base_seed"]
    NE = SP.NoisyEnergy(ENC, LX, twoB, var, L, c["start"]["start_spec"], dev)
    NE.sec.solve()
    sec = NE.sec
    ans = HA.Ansatz(sec, var, "tied", L, HN.start_of(sec, c["start"]["start_spec"]))
    x0 = np.asarray(c["start"]["x"], float)
    h5 = load(h5_cell_path(dev, twoB, var, L))
    exp = load(os.path.join(STUDY, h5["export"]["dir"], "export.json"))

    # precheck: the circuit rebuilt at the start angles is H5's circuit (IR sha256) with H5's P0 and clean energy
    c0 = NE.circuit(x0)
    E0eng = HN.make_engine("fast", c0, dev)
    pre = {"ir_sha256": c0.info["ir_sha256"], "h5_export_ir_sha256": exp["ir_sha256_h_circuits"],
           "P0": HN.engine_P0(E0eng), "h5_P0": h5["P0"], "E_ansatz": c0.E_ansatz,
           "h5_E_noiseless_ansatz": h5["E_noiseless_ansatz"], "E0_sector": float(sec.E[0]),
           "h5_E0_exact": h5["E0_exact"]}
    pre["status"] = ("PASS" if pre["ir_sha256"] == pre["h5_export_ir_sha256"] and pre["P0"] == pre["h5_P0"]
                     and abs(pre["E_ansatz"] - pre["h5_E_noiseless_ansatz"]) <= 1e-12
                     and abs(pre["E0_sector"] - pre["h5_E0_exact"]) <= 1e-9 else "FAIL")
    if pre["status"] != "PASS":
        raise AssertionError(f"{c['name']}: rebuilt start circuit differs from H5's: {pre}")
    del E0eng
    log(f"{c['name']}: {var} L={L}, start {c['start']['start_spec']}, resume at iteration {len(st['iterations'])}")

    def save():
        st["cpu_s_done"] = cpu0 + SP.cpu_s() - cpu_cell
        st["wall_s_done"] = wall0 + time.time() - t_cell
        HA.dump(st, state_path(c))

    theta = (x0 if not st["iterations"] else np.asarray(st["iterations"][-1]["theta_next"], float))
    while len(st["iterations"]) < SP.N_ITER:
        k = len(st["iterations"])
        if os.path.exists(STOPF):
            save()
            log(f"{c['name']}: STOP file, stopped before iteration {k}")
            return {"cell": c["name"], "status": "STOPPED", "iterations": k}
        a_k, c_k = SP.gains(k)
        d = SP.delta(base, k, len(theta))
        ts, bs = SP.seed(base, "traj", k), SP.seed(base, "boot_iter", k)
        ep = NE.evaluate(theta + c_k * d, SP.N_TRAJ_ITER, ts, bs)
        em = NE.evaluate(theta - c_k * d, SP.N_TRAJ_ITER, ts, bs)
        g, nxt = SP.spsa_step(theta, k, ep["E_PS"], em["E_PS"], d)
        st["iterations"].append({"k": k, "a_k": a_k, "c_k": c_k, "delta": d.tolist(), "theta": theta.tolist(),
                                 "E_noiseless_theta": float(ans.energy(theta)),
                                 "plus": ep, "minus": em, "gradient_estimate": g.tolist(), "theta_next": nxt.tolist()})
        theta = nxt
        save()
        kk = k + 1
        per_it = st["cpu_s_done"] / max(kk, 1)
        if kk >= GUARD_AFTER:
            final_est = per_it / (2 * SP.N_TRAJ_ITER) * 2 * HN.N_F[(ENC, LX)][L] * 2   # final + start, N_f each
            proj_h = (per_it * SP.N_ITER + final_est) / 3600
            st["projected_cell_core_h"] = proj_h
            if proj_h > CELL_CAP_CORE_H or 4 * proj_h > TOTAL_CAP_CORE_H:
                save()
                log(f"{c['name']}: projected {proj_h:.2f} core-h per cell (x4 = {4 * proj_h:.2f}) above a cap: stop")
                return {"cell": c["name"], "status": "STOPPED_COST", "projected_cell_core_h": proj_h}
        if kk % 10 == 0 or kk == 1:
            log(f"{c['name']}: it {kk}/{SP.N_ITER}  E+ {ep['E_PS']:.4f}  E- {em['E_PS']:.4f}  "
                f"E_noiseless(theta) {st['iterations'][-1]['E_noiseless_theta']:.5f}  cpu {st['cpu_s_done']:.0f} s")

    if os.path.exists(STOPF):
        save()
        log(f"{c['name']}: STOP file, stopped before the final re-evaluation")
        return {"cell": c["name"], "status": "STOPPED", "iterations": SP.N_ITER}

    # final re-evaluation with fresh trajectories (and the start angles on the same trajectory seeds)
    xf = np.asarray(st["iterations"][-1]["theta_next"], float)
    nf = HN.N_F[(ENC, LX)][L]
    flags = []
    Sf, Af, evf = _final_eval(NE, xf, base, nf, 1, True)
    n_chunks = 1
    if Sf["se_E_PS"] > N4_TOL:
        flags.append(f"N4: se(E_PS) {Sf['se_E_PS']:.5g} > {N4_TOL} with N_f {nf}: N_f doubled once (plan section 4)")
        n_chunks = 2
        Sf, Af, evf = _final_eval(NE, xf, base, nf, 2, True)
    Ss, As, evs = _final_eval(NE, x0, base, nf, n_chunks, True)
    E0 = float(sec.E[0])
    se = Sf["se_E_PS"]
    n4 = {"rule": f"bootstrap se(E_PS) <= {N4_TOL} (2x3); if not, double N_f once and flag", "tolerance": N4_TOL,
          "se_E_PS": se, "N_f_planned": nf, "N_f_used": Sf["N_f"], "doubled": n_chunks == 2,
          "status": "PASS" if se <= N4_TOL else "FLAGGED"}
    n5 = {"rule": "E_PS >= E0 - 3 se(E_PS)", "E0": E0, "E_PS": Sf["E_PS"], "se_E_PS": se,
          "margin_in_se": (Sf["E_PS"] - E0) / se, "status": "PASS" if Sf["E_PS"] >= E0 - N5_SIGMA * se else "FAIL"}
    sha_skqd, src = HN.skqd_noise_sha(dev, SKQD_CELL)
    spec = HN.noise_spec(dev)
    n7 = {"rule": f"noise spec sha256 == the one in the SKQD sample metadata of the same device ({SKQD_CELL})",
          "sha256": spec["sha256"], "skqd_sample_sha256": sha_skqd, "skqd_sample_file": src,
          "status": "PASS" if sha_skqd == spec["sha256"] else "FAIL"}
    pair = SP.paired_difference(Af, As, HN.NBOOT, SP.seed(base, "boot_final", 999))
    N_plan, key = HN.skqd_plan_shots(dev, twoB)
    d_h5 = Sf["E_PS"] - E0 - h5["E_PS_minus_E0"]
    its = st["iterations"]
    skel_ok = all(it[s]["skeleton_same_as_first"] for it in its for s in ("plus", "minus")) and \
        all(e["skeleton_sha256"] == its[0]["plus"]["skeleton_sha256"] for e in evf + evs)
    save()
    st["sessions"][-1]["utc_end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    HA.dump(st, state_path(c))
    out = {
        "what": "H7 noise-aware optimisation: SPSA on the stratified post-selected energy E_PS "
                "(PLAN-H-vqe.md section 4 item 2)",
        "label": HN.LABEL, "optimistic_for_vqe": True,
        "encoding": ENC, "lattice": f"2x{LX}", "device": dev, "sector": c["sector"], "variant": var, "mode": "tied",
        "L": L, "engine": HN.engine_desc("fast"), "cell_index": index, "base_seed": base,
        "selection": {k: c[k] for k in ("best_margin_to_second_in_se", "second")} | {"file": rel(SELECTION)},
        "spsa": {"n_iter": SP.N_ITER, "n_traj_per_evaluation": SP.N_TRAJ_ITER,
                 "a_k": f"{SP.A_GAIN}/(k+1)^{SP.ALPHA}", "c_k": f"{SP.C_GAIN}/(k+1)^{SP.GAMMA}",
                 "seed_rule": {"delta_k": "numpy.random.default_rng([base, 0, k]).choice([-1, 1], n)",
                               "trajectories_k": "trajectory t: default_rng([base, 1, k, t]) (both evaluations of "
                                                 "iteration k)",
                               "bootstrap_k": "[base, 3, k]", "final": "trajectory t of chunk j: [base, 2, j, t]",
                               "final_bootstrap": "[base, 4, 100 + n_chunks]; paired: [base, 4, 999]"},
                 "n_params": len(x0), "skeleton_constant": skel_ok,
                 "note": "the Quantinuum RZZ error rate depends on the angle, so P0 and the fault probabilities move "
                         "with theta; with one generator per trajectory a fault-set divergence affects that trajectory "
                         "only (results/h/opt/crn_check.json)",
                 "seeding": SEEDING, "run1_archive": rel(RUN1)},
        "E0_exact": E0,
        "start": {"x": x0.tolist(), "source": c["start"]["source"], "start_spec": c["start"]["start_spec"],
                  **_fid(sec, ans, x0)},
        "final_angles": {"x": xf.tolist(), "rule": "theta_100 (the iterate after the last SPSA step)",
                         **_fid(sec, ans, xf)},
        "final": {"E_PS": Sf["E_PS"], "se_E_PS": se, "E_PS_minus_E0": Sf["E_PS"] - E0, "Y": Sf["Y"],
                  "se_Y": Sf["se_Y"], "P0": Sf["P0"], "E_clean": Sf["E_clean"], "N_f": Sf["N_f"],
                  "n_2q": evf[0]["n_2q"], "estimator": {k: v for k, v in Sf.items() if k not in ("set_mean",)},
                  "sigma_shot_at_skqd_plan_shots": HN.sigma_shot(Sf["set_var"], Sf["Y"], N_plan),
                  "N_skqd_plan": N_plan, "N_source": f"results/f/physics_E.json datasets[{key}].plan_total_shots",
                  "chunks": [{k: e[k] for k in ("traj_seed", "N_f", "wall_s", "cpu_s", "prune_bound_max",
                                                "clean_prune_bound", "n_events")} for e in evf]},
        "start_reevaluated_same_seeds": {"E_PS": Ss["E_PS"], "se_E_PS": Ss["se_E_PS"], "E_PS_minus_E0": Ss["E_PS"] - E0,
                                         "Y": Ss["Y"], "P0": Ss["P0"], "N_f": Ss["N_f"]},
        "improvement_paired": {**pair, "meaning": "E_PS(final angles) - E_PS(start angles), same trajectory seeds"},
        "h5_reference": {"file": rel(h5_cell_path(dev, twoB, var, L)), "E_PS_minus_E0": h5["E_PS_minus_E0"],
                         "se_E_PS": h5["se_E_PS"], "Y": h5["Y"], "P0": h5["P0"], "N_f": h5["N_f"],
                         "meaning": "noiseless-optimised angles evaluated under noise (H5, independent seeds)"},
        "final_minus_h5": {"difference": d_h5, "combined_se": math.hypot(se, h5["se_E_PS"]),
                           "z": SP.combined_z(d_h5, se, h5["se_E_PS"]),
                           "ratio_final_over_h5_error": (Sf["E_PS"] - E0) / h5["E_PS_minus_E0"]},
        "checks": {"precheck_start_circuit_is_h5s": pre, "N4": n4, "N5": n5, "N7": n7},
        "flags": flags,
        "trace": [{"k": it["k"], "E_plus": it["plus"]["E_PS"], "E_minus": it["minus"]["E_PS"],
                   "E_noiseless_theta": it["E_noiseless_theta"], "Y_plus": it["plus"]["Y"],
                   "Y_minus": it["minus"]["Y"]} for it in its],
        "iterations": its,
        "noise_spec": spec,
        "cost": {"cpu_s": st["cpu_s_done"], "core_hours": st["cpu_s_done"] / 3600, "wall_s": st["wall_s_done"],
                 "sessions": st["sessions"], "peak_rss_MiB": HN.peak_rss_mib()},
        "state_file": rel(state_path(c)),
        "provenance": HA.provenance(cores_note="skqd-h7 scope, taskset 15-17, one thread per process")}
    HA.dump(out, out_path(c))
    log(f"{c['name']}: done; final E_PS - E0 {Sf['E_PS'] - E0:.4f} +- {se:.4f} vs H5 {h5['E_PS_minus_E0']:.4f}"
        f" +- {h5['se_E_PS']:.4f}; N4 {n4['status']} N5 {n5['status']} N7 {n7['status']}")
    return {"cell": c["name"], "status": "DONE"}


def _worker(i):
    try:
        return run_cell(i)
    except Exception:                                # recorded and re-raised in the parent (never swallowed)
        return {"cell": i, "status": "ERROR", "traceback": traceback.format_exc()}


def run_all(workers):
    if load(SELECTION) is None:
        select()
    todo = [c["index"] for c in cells() if not os.path.exists(out_path(c))]
    log(f"run-all: cells {todo} on {workers} workers, cores {sorted(os.sched_getaffinity(0))}")
    with mp.get_context("fork").Pool(workers, maxtasksperchild=1) as pool:
        res = pool.map(_worker, todo, chunksize=1)
    for r in res:
        log(f"result: {json.dumps({k: v for k, v in r.items() if k != 'traceback'})}")
        if r["status"] == "ERROR":
            log(r["traceback"])
    errs = [r for r in res if r["status"] == "ERROR"]
    summary()
    if errs:
        raise RuntimeError(f"{len(errs)} cell(s) failed: {[r['cell'] for r in errs]}")


# ------------------------------------------------------------------------------------------------ CRN check
def crn_check(n=300, index=0):
    """Common random numbers in the two seeding schemes (why run 2 uses one generator per trajectory): for cell `index`
    and two angle pairs -- the SPSA pair theta_0 +- c_0 Delta_0 and (start, run-1 final angles) -- the number of
    trajectories with identical fault lists, the first divergence, and the correlation of w_t and e_t."""
    t0, c0 = time.time(), SP.cpu_s()
    sel = load(SELECTION)
    c = [r for r in sel["cells"] if r["index"] == index][0]
    NE = SP.NoisyEnergy(ENC, LX, c["twoB"], c["variant"], c["L"], c["start"]["start_spec"], c["device"])
    x0 = np.asarray(c["start"]["x"], float)
    _, c_0 = SP.gains(0)
    d0 = SP.delta(c["base_seed"], 0, len(x0))
    pairs = [("spsa_iteration_0", x0 + c_0 * d0, x0 - c_0 * d0)]
    r1 = load(os.path.join(RUN1, c["name"] + ".json"))
    if r1 is not None:
        pairs.append(("start_vs_run1_final", x0, np.asarray(r1["final_angles"]["x"], float)))
    seed_pre = [int(c["base_seed"]), 77]
    rows = []
    for lab, xa, xb in pairs:
        eng = []
        for x in (xa, xb):
            NE.circuit(x)
            eng.append(HN.make_engine("fast", NE.circuit(x), c["device"]))
        dp = np.abs(eng[0].ev_p - eng[1].ev_p)
        row = {"pair": lab, "x_a": xa.tolist(), "x_b": xb.tolist(), "n": n, "P0_a": eng[0].P0, "P0_b": eng[1].P0,
               "event_positions_equal": [e[:3] for e in eng[0].events] == [e[:3] for e in eng[1].events],
               "max_abs_dp": float(dp.max()), "sum_abs_dp": float(dp.sum())}
        for scheme in ("one_stream", "per_trajectory"):
            if scheme == "one_stream":
                ga, gb = np.random.default_rng(seed_pre), np.random.default_rng(seed_pre)
                fa = [eng[0].sample_faults_given_one(ga) for _ in range(n)]
                fb = [eng[1].sample_faults_given_one(gb) for _ in range(n)]
                ra = HN.run_faulty(eng[0], NE.proj, n, seed_pre)
                rb = HN.run_faulty(eng[1], NE.proj, n, seed_pre)
            else:
                fa = [eng[0].sample_faults_given_one(np.random.default_rng(seed_pre + [t])) for t in range(n)]
                fb = [eng[1].sample_faults_given_one(np.random.default_rng(seed_pre + [t])) for t in range(n)]
                ra = SP.run_faulty_per_trajectory(eng[0], NE.proj, n, seed_pre)
                rb = SP.run_faulty_per_trajectory(eng[1], NE.proj, n, seed_pre)
            same = np.array([x == y for x, y in zip(fa, fb)])
            k = np.flatnonzero(same)
            row[scheme] = {"identical_fault_lists": int(same.sum()),
                           "first_divergence": None if same.all() else int(np.argmin(same)),
                           "corr_e": float(np.corrcoef(ra["e"], rb["e"])[0, 1]),
                           "corr_w": float(np.corrcoef(ra["w"], rb["w"])[0, 1]),
                           "corr_e_identical_faults": (float(np.corrcoef(ra["e"][k], rb["e"][k])[0, 1])
                                                       if len(k) > 2 else None),
                           "var_e_difference": float(np.var(ra["e"] - rb["e"], ddof=1))}
        rows.append(row)
    obj = {"what": "H7 common-random-number check of the two trajectory seeding schemes (src/h_spsa.py docstring)",
           "cell": c["name"], "variant": c["variant"], "L": c["L"], "seed_prefix": seed_pre, "pairs": rows,
           "cpu_s": SP.cpu_s() - c0, "wall_s": time.time() - t0, "provenance": HA.provenance()}
    HA.dump(obj, CRN)
    return obj


# ------------------------------------------------------------------------------------------------ summary / status
def summary():
    rows, ok = [], True
    total_cpu = 0.0
    for c in cells():
        d = load(out_path(c))
        stt = load(state_path(c))
        if stt is not None:
            total_cpu += stt["cpu_s_done"]
        if d is None:
            ok = False
            rows.append({"cell": c["name"], "present": False,
                         "iterations_done": 0 if stt is None else len(stt["iterations"])})
            continue
        its = d["iterations"]
        both = all(("plus" in it and "minus" in it and it["plus"]["E_PS"] is not None and it["minus"]["E_PS"]
                    is not None) for it in its)
        r = {"cell": c["name"], "present": True, "device": d["device"], "sector": d["sector"],
             "variant": d["variant"], "L": d["L"], "iterations_logged": len(its), "both_evaluations_each": both,
             "final_present": "final" in d, "N4": d["checks"]["N4"]["status"], "N5": d["checks"]["N5"]["status"],
             "N7": d["checks"]["N7"]["status"], "flags": d["flags"],
             "final_E_PS_minus_E0": d["final"]["E_PS_minus_E0"], "final_se": d["final"]["se_E_PS"],
             "h5_E_PS_minus_E0": d["h5_reference"]["E_PS_minus_E0"], "h5_se": d["h5_reference"]["se_E_PS"],
             "final_minus_h5": d["final_minus_h5"], "improvement_paired": d["improvement_paired"]["difference"],
             "improvement_paired_se": d["improvement_paired"]["se_paired"],
             "start_E_noiseless_minus_E0": d["start"]["E_noiseless_minus_E0"],
             "final_E_noiseless_minus_E0": d["final_angles"]["E_noiseless_minus_E0"],
             "start_F0": d["start"]["F0"], "final_F0": d["final_angles"]["F0"],
             "final_Y": d["final"]["Y"], "final_P0": d["final"]["P0"],
             "sigma_shot_at_skqd_plan_shots": d["final"]["sigma_shot_at_skqd_plan_shots"],
             "core_hours": d["cost"]["core_hours"], "file": rel(out_path(c))}
        r["done_check"] = ("PASS" if (r["iterations_logged"] == SP.N_ITER and both and r["final_present"]
                                      and r["N4"] == "PASS" and r["N5"] == "PASS") else "FAIL")
        ok = ok and r["done_check"] == "PASS"
        rows.append(r)
    r1 = [load(os.path.join(RUN1, "state", c["name"] + ".json")) for c in cells()]
    run1 = {"dir": rel(RUN1), "why_stopped": "one random stream per evaluation lost the common random numbers after the "
                                             "first fault-set divergence (crn_check.json); replaced by run 2",
            "iterations_done": {c["name"]: (None if r is None else len(r["iterations"])) for c, r in zip(cells(), r1)},
            "cpu_s": sum(r["cpu_s_done"] for r in r1 if r is not None)}
    cj = load(CRN)
    crn = None if cj is None else {"file": rel(CRN), "cpu_s": cj["cpu_s"],
                                   "pairs": [{"pair": p["pair"], **{s_: p[s_] for s_ in ("one_stream", "per_trajectory")}}
                                             for p in cj["pairs"]]}
    obj = {"what": "H7 summary: noise-aware optimisation, 2x3 dupflux (PLAN-H-vqe.md section 4 item 2, H7 row)",
           "label": HN.LABEL, "done_check": "100 iterations logged with both evaluations per iteration; final "
                                            "re-evaluation present with N4, N5 PASS",
           "status": "PASS" if ok else "INCOMPLETE_OR_FAIL", "cells": rows,
           "core_hours_used": total_cpu / 3600, "budget_core_hours_plan": 15.0,
           "run1_stream_seed": run1, "crn_check": crn,
           "core_hours_all_h7_runs": (total_cpu + run1["cpu_s"] + (crn["cpu_s"] if crn else 0.0)) / 3600,
           "provenance": HA.provenance()}
    HA.dump(obj, SUMMARY)
    return obj


def status():
    for c in cells():
        st = load(state_path(c))
        n = 0 if st is None else len(st["iterations"])
        print(f"{c['name']:28s} iterations {n:3d}/{SP.N_ITER}  final {'yes' if os.path.exists(out_path(c)) else 'no'}"
              + ("" if st is None else f"  cpu {st['cpu_s_done']:.0f} s  proj {st.get('projected_cell_core_h')}"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("select")
    r = sub.add_parser("run")
    r.add_argument("--cell", type=int, required=True)
    ra = sub.add_parser("run-all")
    ra.add_argument("--workers", type=int, default=3)
    sub.add_parser("summary")
    sub.add_parser("status")
    sub.add_parser("stop")
    cc = sub.add_parser("crn-check")
    cc.add_argument("--n", type=int, default=300)
    a = ap.parse_args()
    if a.cmd == "select":
        obj = select()
        for r_ in obj["cells"]:
            print(r_["name"], r_["variant"], r_["L"], r_["start"]["source"])
    elif a.cmd == "run":
        print(run_cell(a.cell))
    elif a.cmd == "run-all":
        if os.path.exists(STOPF):
            os.remove(STOPF)
        run_all(a.workers)
    elif a.cmd == "summary":
        print(json.dumps({k: v for k, v in summary().items() if k != "provenance"}, indent=1))
    elif a.cmd == "status":
        status()
    elif a.cmd == "crn-check":
        obj = crn_check(a.n)
        print(json.dumps(obj["pairs"], indent=1))
    elif a.cmd == "stop":
        os.makedirs(OPT, exist_ok=True)
        open(STOPF, "w").close()
        print("STOP written:", STOPF)


if __name__ == "__main__":
    main()
