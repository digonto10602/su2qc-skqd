"""Workstream H, step H4: validity checks N1-N3 of the noisy estimator (src/h_noisy.py) and the timing pass.

Plan in force: notes/PLAN-H-vqe.md, section 4 (estimator, N1-N3), section 5 (desktop rules), H4 row of section 6.
Owner decision D4: ideal measurement of the hop / plaquette sets -> every noisy number is OPTIMISTIC FOR VQE.

Units (each one process, its own JSON (+ npz arrays) under results/h/noisy/parts/, atomic; a rerun skips finished ones):
  commut__<Lx>                       every commutator inside every commuting set, full space (PLAN section 4, 1e-12)
  n1__<enc>__<Lx>__<twoB>__<var>__<L>  N1: every fault probability set to zero -> estimator = noiseless energy, Y = 1
                                     (tolerance 1e-9), for every engine the cell can use; plus the zero-noise
                                     sampling paths (no fault is ever drawn)
  n2plain__<chunk>                   N2: plain sampling, unmodified traj_sparse.Engine, 2x3 dupflux, H2-2, B=0, HPD L=1;
                                     N2_SHOTS shots in N2_PLAIN_CHUNKS chunks
  n2strat__<chunk>                   N2: stratified estimator, FastEngine, same circuit, N_F(2x3 dupflux) trajectories
  timing__<enc>__<Lx>__<var>__<L>__<engine>   timing pass: TIMING_BUDGET_S seconds of faulty trajectories in total, split
                                     equally over (B=0, B=1) x (H2-2, Helios-1), at least TIMING_MIN_TRAJ each; peak RSS
Merge -> results/h/noisy/validity.json (N1, N2, N3, commutators; status PASS only if all PASS) and
         results/h/noisy/timing.json (per cell: s per trajectory, trajectories timed, peak memory, predicted core-hours
         for the plan's N_f over 2 sectors x 2 devices, where = desktop if <= 6 core-hours else perlmutter).
If N1, N2 or N3 fails: results/h/BLOCKED.json is written and the exit code is 1.

Run (desktop rule, cores 13-17, one thread per process):
  systemd-run --user --scope --unit=skqd-h4-<name> -p MemoryMax=6G -p MemorySwapMax=0 -p OOMPolicy=continue \\
     taskset -c 13-17 python -u scripts/h_noisy_eval.py run --workers 5 [--only <prefix>,...]
  python scripts/h_noisy_eval.py merge

Circuit source (`--circuits h3|hc_v1`, default h3; plan notes/PLAN-HC-vqe-compression.md section 6, step HC9).
h3: everything above, unchanged.  hc_v1: the frozen compressed circuits (src/h_hcv1.py), output tree
results/h/noisy_hc_v1/ (env H_NOISY_OUTD overrides, e.g. results/hc/frozen for HC9), BLOCKED.json inside that tree;
units = N1 and the timing pass, both with the fast AND the block engine for every encoding (the hc_v1 block rule applies
to every circuit; on dupflux 2x3 B=0 HPD L=1 the block engine was 1.9x faster than the fast one,
results/h/noisy_hc_v1/probe/cell_dupflux_2x3_B0_HPD_L1.json); N2, N3 and the commuting-set check test the estimator, not the
circuit, and stay on H3 (plan section 6): the merge copies their status from results/h/noisy/validity.json with its
path.  `--wmax W` sets the hc_v1 block width (default h_hcv1.WMAX).  The choice is passed to the spawned workers by the
environment (H_CIRCUITS, H_HCV1_WMAX).
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
CIRCUITS_CHOICES = ("h3", "hc_v1")                   # = h_noisy.CIRCUITS (not imported here: the env is set first)
H3_OUTD = os.path.join(STUDY, "results", "h", "noisy")


def _configure():
    """Module paths from the environment: H_CIRCUITS (default h3), H_NOISY_OUTD, H_HCV1_WMAX."""
    global CIRCUITS, WMAX, OUTD, PARTS, TMP, BLOCKED
    CIRCUITS = os.environ.get("H_CIRCUITS", "h3")
    if CIRCUITS not in CIRCUITS_CHOICES:
        raise ValueError(f"H_CIRCUITS={CIRCUITS!r} not in {CIRCUITS_CHOICES}")
    WMAX = int(os.environ["H_HCV1_WMAX"]) if os.environ.get("H_HCV1_WMAX") else None
    default = H3_OUTD if CIRCUITS == "h3" else os.path.join(STUDY, "results", "h", "noisy_" + CIRCUITS)
    OUTD = os.environ.get("H_NOISY_OUTD", default)
    PARTS = os.path.join(OUTD, "parts")
    TMP = os.path.join(OUTD, "tmp")
    os.makedirs(TMP, exist_ok=True)
    os.environ["TMPDIR"] = TMP                      # c2x4's private cache dir (h_circuits) goes here, not to /tmp
    import tempfile
    tempfile.tempdir = None
    BLOCKED = (os.path.join(STUDY, "results", "h", "BLOCKED.json") if CIRCUITS == "h3"
               else os.path.join(OUTD, "BLOCKED.json"))


_configure()
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import numpy as np                                  # noqa: E402
N1_TOL = 1e-9                                        # PLAN section 4, N1
SIGMA = 3.0                                          # N2, N3: within 3 (combined) standard errors
N2_SHOTS = 20000                                     # PLAN section 4, N2
N2_PLAIN_CHUNKS = 5
N2_STRAT_CHUNKS = 4
N2_CELL = ("dupflux", 3, 0, "HPD", 1, "quantinuum_h2_2")
TIMING_BUDGET_S = 60.0                               # H4 row: 60 s on one core per cell
TIMING_MIN_TRAJ = 2
N1_KEYS = ("abs_Y_minus_1", "abs_E_PS_minus_noiseless", "P0_after_zeroing", "P0_before_zeroing", "clean_prune_bound",
           "plain_faults_drawn", "abs_plain_E_minus_noiseless", "pass")
WHERE_LIMIT_CORE_H = 6.0                             # H4 row / escalation: a desktop cell <= 6 core-hours


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def part_path(unit, ext="json"):
    return os.path.join(PARTS, f"{unit}.{ext}")


# ------------------------------------------------------------------------------------------------ unit lists
def n1_cases():
    out = []
    for enc in ("dupflux", "spinnet"):
        for twoB in (0, 2):
            for var in ("HPD", "HD"):
                for L in (1, 2, 3):
                    out.append((enc, 3, twoB, var, L))
            out.append((enc, 4, twoB, "HPD", 1))
    return out


def timing_cells():
    import h_noisy as HN
    out = []
    for (enc, Lx), d in HN.N_F.items():
        for L in sorted(d):
            for var in HN.VARIANTS:
                for eng in (("fast", "block") if enc == "spinnet" or CIRCUITS != "h3" else ("fast",)):
                    out.append((enc, Lx, var, L, eng))
    return out


def all_units():
    if CIRCUITS != "h3":                             # N2, N3, commuting sets stay on H3 (module docstring)
        u = [f"n1__{e}__{Lx}__{tb}__{v}__{L}" for e, Lx, tb, v, L in n1_cases()]
        return u + [f"timing__{e}__{Lx}__{v}__{L}__{g}" for e, Lx, v, L, g in timing_cells()]
    u = [f"commut__{Lx}" for Lx in (3, 4)]
    u += [f"n1__{e}__{Lx}__{tb}__{v}__{L}" for e, Lx, tb, v, L in n1_cases()]
    u += [f"n2plain__{c}" for c in range(N2_PLAIN_CHUNKS)] + [f"n2strat__{c}" for c in range(N2_STRAT_CHUNKS)]
    u += [f"timing__{e}__{Lx}__{v}__{L}__{g}" for e, Lx, v, L, g in timing_cells()]
    return u


def circuit(enc, Lx, twoB, var, L, ch):
    """h_noisy.Circuit of the configured circuit source (h3: the call of before, unchanged)."""
    import h_noisy as HN
    if CIRCUITS == "h3":
        return HN.Circuit(enc, Lx, twoB, var, L, ch)
    return HN.Circuit(enc, Lx, twoB, var, L, ch, circuits=CIRCUITS, wmax=WMAX)


# ------------------------------------------------------------------------------------------------ units
def _meas_tuple(m):
    return [float(m[0]), float(m[1]), [float(v) for v in m[2]], [float(v) for v in m[3]]]


def unit_commut(Lx):
    import h_noisy as HN
    t0 = time.time()
    r = HN.check_commutators(int(Lx))
    r.update({"wall_s": time.time() - t0, "peak_rss_MiB": HN.peak_rss_mib()})
    return r


def unit_n1(enc, Lx, twoB, var, L):
    import h_noisy as HN
    t0 = time.time()
    Lx, twoB, L = int(Lx), int(twoB), int(L)
    ch = HN.angles_for(Lx, twoB, var, L, allow_random=True)
    c = circuit(enc, Lx, twoB, var, L, ch)
    P = HN.Projector(c)
    dev = HN.DEVICES[0]
    engines = ["fast"] + (["block"] if enc == "spinnet" or CIRCUITS != "h3" else [])
    rows = {}
    for k in engines:
        E = HN.make_engine(k, c, dev)
        P0_noisy = HN.engine_P0(E)
        HN.zero_noise(E)
        P0 = HN.engine_P0(E)
        idx, amp, bnd = HN.engine_clean(E)
        m = P.measure(idx, amp)
        est = HN.stratified(P0, m, [], [], np.zeros((0, len(m[2]))), np.zeros((0, len(m[3]))), nboot=0)
        r = {"engine": k, "P0_before_zeroing": P0_noisy, "P0_after_zeroing": P0, "n_events": int(len(E.ev_p)),
             "max_fault_probability_after_zeroing": float(np.max(E.ev_p)) if len(E.ev_p) else 0.0,
             "clean_prune_bound": bnd, "Y": est["Y"], "E_PS": est["E_PS"], "E_noiseless": c.E_ansatz,
             "abs_Y_minus_1": abs(est["Y"] - 1.0), "abs_E_PS_minus_noiseless": abs(est["E_PS"] - c.E_ansatz)}
        if k != "block":                             # zero-noise sampling path: no fault may ever be drawn
            seed = HN.seed_of("n1_plain", enc, Lx, twoB, var, L, k)
            pr = HN.run_plain(E, P, 50, seed, m)
            pe = HN.plain(pr["w"], pr["e"], nboot=2, seed=seed)
            r.update({"plain_shots": 50, "plain_seed": seed, "plain_faults_drawn": int(pr["nf"].sum()),
                      "plain_Y": pe["Y"], "plain_E": pe["E_PS"],
                      "abs_plain_E_minus_noiseless": abs(pe["E_PS"] - c.E_ansatz)})
            ok_plain = pr["nf"].sum() == 0 and abs(pe["Y"] - 1) <= N1_TOL and abs(pe["E_PS"] - c.E_ansatz) <= N1_TOL
        else:
            ok_plain = True
        r["pass"] = bool(P0 == 1.0 and r["abs_Y_minus_1"] <= N1_TOL and r["abs_E_PS_minus_noiseless"] <= N1_TOL
                         and ok_plain)
        rows[k] = r
    return {"unit": f"n1__{enc}__{Lx}__{twoB}__{var}__{L}", "circuit": c.describe(), "device_zeroed": dev,
            "engines": rows, "tolerance": N1_TOL, "status": "PASS" if all(r["pass"] for r in rows.values()) else "FAIL",
            "wall_s": time.time() - t0, "peak_rss_MiB": HN.peak_rss_mib()}


def _n2_circuit():
    import h_noisy as HN
    enc, Lx, twoB, var, L, dev = N2_CELL
    ch = HN.angles_for(Lx, twoB, var, L)
    if ch is None:
        raise RuntimeError("N2 needs the noiseless HPD L=1 optimum (results/h/noiseless)")
    c = circuit(enc, Lx, twoB, var, L, ch)
    return c, HN.Projector(c), dev


def unit_n2plain(chunk):
    import h_noisy as HN
    t0 = time.time()
    c, P, dev = _n2_circuit()
    E = HN.make_engine("base", c, dev)
    idx, amp, bnd = HN.engine_clean(E)
    m = P.measure(idx, amp)
    n = N2_SHOTS // N2_PLAIN_CHUNKS
    seed = HN.seed_of("n2plain", *N2_CELL, chunk)
    t1 = time.time()
    r = HN.run_plain(E, P, n, seed, m)
    ts_ = time.time() - t1
    np.savez(part_path(f"n2plain__{chunk}", "tmp.npz"), w=r["w"], e=r["e"], a=r["a"], b=r["b"], nf=r["nf"])
    os.replace(part_path(f"n2plain__{chunk}", "tmp.npz"), part_path(f"n2plain__{chunk}", "npz"))
    return {"unit": f"n2plain__{chunk}", "circuit": c.describe(), "device": dev, "engine": "base",
            "engine_desc": HN.engine_desc("base"), "shots": n, "seed": seed, "P0_base_product": HN.engine_P0(E),
            "clean": _meas_tuple(m), "clean_prune_bound": bnd, "prune_bound_max": r["bound_max"],
            "fault_free_shots": int((r["nf"] == 0).sum()), "simulate_s": ts_, "noise_spec": HN.noise_spec(dev),
            "arrays": os.path.relpath(part_path(f"n2plain__{chunk}", "npz"), STUDY), "status": "DONE",
            "wall_s": time.time() - t0, "peak_rss_MiB": HN.peak_rss_mib()}


def unit_n2strat(chunk):
    import h_noisy as HN
    t0 = time.time()
    c, P, dev = _n2_circuit()
    E = HN.make_engine("fast", c, dev)
    idx, amp, bnd = HN.engine_clean(E)
    m = P.measure(idx, amp)
    n = HN.N_F[("dupflux", 3)][1] // N2_STRAT_CHUNKS
    seed = HN.seed_of("n2strat", *N2_CELL, chunk)
    t1 = time.time()
    r = HN.run_faulty(E, P, n, seed)
    ts_ = time.time() - t1
    np.savez(part_path(f"n2strat__{chunk}", "tmp.npz"), w=r["w"], e=r["e"], a=r["a"], b=r["b"], nf=r["nf"],
             t=r["t"], support=r["support"])
    os.replace(part_path(f"n2strat__{chunk}", "tmp.npz"), part_path(f"n2strat__{chunk}", "npz"))
    return {"unit": f"n2strat__{chunk}", "circuit": c.describe(), "device": dev, "engine": "fast",
            "engine_desc": HN.engine_desc("fast"), "trajectories": n, "seed": seed, "P0": HN.engine_P0(E),
            "clean": _meas_tuple(m), "clean_prune_bound": bnd, "prune_bound_max": float(r["bound"].max()),
            "s_per_trajectory": ts_ / n, "noise_spec": HN.noise_spec(dev),
            "arrays": os.path.relpath(part_path(f"n2strat__{chunk}", "npz"), STUDY), "status": "DONE",
            "wall_s": time.time() - t0, "peak_rss_MiB": HN.peak_rss_mib()}


def unit_timing(enc, Lx, var, L, eng):
    import h_noisy as HN
    t0 = time.time()
    rss0 = HN.peak_rss_mib()
    Lx, L = int(Lx), int(L)
    sub_budget = TIMING_BUDGET_S / (2 * len(HN.DEVICES))
    subs = []
    for twoB in (0, 2):
        tb = time.time()
        ch = HN.angles_for(Lx, twoB, var, L, allow_random=True)
        c = circuit(enc, Lx, twoB, var, L, ch)
        P = HN.Projector(c)
        build_s = time.time() - tb
        first = None
        for dev in HN.DEVICES:
            ti = time.time()
            E = HN.make_engine(eng, c, dev, clone_from=first if eng == "block" else None)
            init_s = time.time() - ti
            if eng == "block" and first is None:
                first = E
            idx, amp, bnd = HN.engine_clean(E)
            mc = P.measure(idx, amp)
            seed = HN.seed_of("timing", enc, Lx, twoB, var, L, eng, dev)
            r = HN.run_faulty(E, P, 0, seed, time_budget=sub_budget, min_n=TIMING_MIN_TRAJ)
            sub = {"sector": f"B={twoB // 2}", "twoB": twoB, "device": dev, "seed": seed, "noise_spec": HN.noise_spec(dev),
                   "n_2q": c.info["total_n_2q"], "angles_source": ch["source"], "P0": HN.engine_P0(E),
                   "circuit_build_s": build_s if dev == HN.DEVICES[0] else 0.0, "engine_init_s": init_s,
                   "engine_init_note": ("clone of the first device's engine (shared clean run and column cache)"
                                        if eng == "block" and dev != HN.DEVICES[0] else "own clean run"),
                   "clean_support": int(len(idx)), "clean_w": mc[0], "clean_E": mc[1] / mc[0],
                   "clean_E_minus_ansatz": mc[1] / mc[0] - c.E_ansatz, "clean_prune_bound": bnd,
                   "trajectories_timed": int(len(r["t"])), "timed_s": float(r["t"].sum()),
                   "s_per_trajectory": float(r["t"].mean()), "s_per_trajectory_median": float(np.median(r["t"])),
                   "s_per_trajectory_max": float(r["t"].max()),
                   "s_per_trajectory_sem": float(r["t"].std(ddof=1) / math.sqrt(len(r["t"]))) if len(r["t"]) > 1 else None,
                   "mean_faults": float(r["nf"].mean()), "mean_final_support": float(r["support"].mean()),
                   "max_final_support": int(r["support"].max()), "mean_w_faulty": float(r["w"].mean()),
                   "prune_bound_max": float(r["bound"].max()), "peak_rss_MiB_so_far": HN.peak_rss_mib()}
            if eng == "fast":
                sub["checkpoint_bytes"] = int(E.checkpoint_bytes())
            if eng == "block":
                sub["block_stats"] = dict(E.stats)
            if CIRCUITS != "h3":
                sub.update({"circuits": CIRCUITS, "frozen": c.describe()["frozen"], "n_blocks": len(c.blocks),
                            "block_rule": c.block_rule})
            subs.append(sub)
            del E
    return {"unit": f"timing__{enc}__{Lx}__{var}__{L}__{eng}", "encoding": enc, "lattice": f"2x{Lx}", "variant": var,
            "mode": "tied", "L": L, "engine": eng, "engine_desc": HN.engine_desc(eng), "budget_s": TIMING_BUDGET_S,
            "sub_budget_s": sub_budget, "min_trajectories_per_sub": TIMING_MIN_TRAJ, "subs": subs,
            "rss_MiB_after_imports": rss0, "peak_rss_MiB": HN.peak_rss_mib(), "status": "DONE",
            "wall_s": time.time() - t0}


def run_unit(unit):
    """Worker entry (spawned process, one unit): runs the unit and writes its JSON atomically."""
    import h_ansatz as HA
    t0 = time.time()
    p = unit.split("__")
    kind = p[0]
    if kind == "commut":
        out = unit_commut(p[1])
    elif kind == "n1":
        out = unit_n1(p[1], p[2], p[3], p[4], p[5])
    elif kind == "n2plain":
        out = unit_n2plain(int(p[1]))
    elif kind == "n2strat":
        out = unit_n2strat(int(p[1]))
    elif kind == "timing":
        out = unit_timing(p[1], p[2], p[3], p[4], p[5])
    else:
        raise ValueError(unit)
    out["unit"] = unit
    out["unit_wall_s"] = time.time() - t0
    out["provenance"] = HA.provenance()
    HA.dump(out, part_path(unit))
    return unit, out.get("status"), out["unit_wall_s"], out.get("peak_rss_MiB")


# ------------------------------------------------------------------------------------------------ merge
def _load(unit):
    with open(part_path(unit)) as fh:
        return json.load(fh)


def merge(t_run=None):
    import h_ansatz as HA
    import h_noisy as HN
    missing = [u for u in all_units() if not os.path.exists(part_path(u))]
    # ---------------- validity
    V = {"what": "H4 validity checks of the noisy estimator (PLAN-H-vqe.md section 4: N1, N2, N3; commuting sets)",
         "label": HN.LABEL, "estimator": "stratified post-selected exact expectation per trajectory (src/h_noisy.py)",
         "checks": {}}
    com = [_load(f"commut__{Lx}") for Lx in (3, 4) if os.path.exists(part_path(f"commut__{Lx}"))]
    V["checks"]["commuting_sets"] = {"rule": "every commutator inside a set, full space, <= 1e-12; sets sum to H",
                                     "per_lattice": com,
                                     "status": "PASS" if len(com) == 2 and all(c["status"] == "PASS" for c in com)
                                     else ("INCOMPLETE" if len(com) < 2 else "FAIL")}
    n1 = {}
    for e, Lx, tb, v, L in n1_cases():
        u = f"n1__{e}__{Lx}__{tb}__{v}__{L}"
        if os.path.exists(part_path(u)):
            r = _load(u)
            n1[u] = {"status": r["status"], "angles_source": r["circuit"]["angles"]["source"],
                     "n_2q": r["circuit"]["n_2q"],
                     "engines": {k: {kk: x[kk] for kk in N1_KEYS if kk in x} for k, x in r["engines"].items()}}
    n1_ok = len(n1) == len(n1_cases()) and all(r["status"] == "PASS" for r in n1.values())
    worst = lambda key: max((x[key] for r in n1.values() for x in r["engines"].values() if key in x), default=None)
    V["checks"]["N1"] = {"rule": "every fault probability zero: |Y - 1| <= 1e-9 and |E_PS - E_noiseless| <= 1e-9 "
                                 "(E_noiseless = h_ansatz sector-basis energy at the same angles); zero-noise sampling "
                                 "draws no fault", "tolerance": N1_TOL, "cases": n1,
                         "max_abs_Y_minus_1": worst("abs_Y_minus_1"),
                         "max_abs_E_PS_minus_noiseless": worst("abs_E_PS_minus_noiseless"),
                         "status": "PASS" if n1_ok else ("INCOMPLETE" if len(n1) < len(n1_cases()) else "FAIL")}
    pl = [f"n2plain__{c}" for c in range(N2_PLAIN_CHUNKS)]
    st = [f"n2strat__{c}" for c in range(N2_STRAT_CHUNKS)]
    if all(os.path.exists(part_path(u)) for u in pl + st):
        pj = [_load(u) for u in pl]
        sj = [_load(u) for u in st]
        pa = [np.load(part_path(u, "npz")) for u in pl]
        sa = [np.load(part_path(u, "npz")) for u in st]
        cat = lambda arrs, k: np.concatenate([a[k] for a in arrs])
        P0s = {j["P0"] for j in sj}
        cleans = {json.dumps(j["clean"]) for j in sj} | {json.dumps(j["clean"]) for j in pj}
        if len(P0s) != 1 or len(cleans) != 1:
            raise AssertionError(f"N2 chunks disagree on P0 {P0s} or on the clean state ({len(cleans)} versions)")
        P0 = P0s.pop()
        clean = sj[0]["clean"]
        bseed_s = HN.seed_of("n2_bootstrap_strat")
        bseed_p = HN.seed_of("n2_bootstrap_plain")
        S = HN.stratified(P0, clean, cat(sa, "w"), cat(sa, "e"), cat(sa, "a"), cat(sa, "b"), seed=bseed_s)
        Pp = HN.plain(cat(pa, "w"), cat(pa, "e"), cat(pa, "a"), cat(pa, "b"), seed=bseed_p)
        nf = cat(pa, "nf")
        comp = {}
        for q in ("Y", "E_PS"):
            se = math.sqrt(S["se_" + q] ** 2 + Pp["se_" + q] ** 2)
            d = S[q] - Pp[q]
            comp[q] = {"stratified": S[q], "plain": Pp[q], "difference": d, "se_stratified": S["se_" + q],
                       "se_plain": Pp["se_" + q], "se_combined": se, "z": d / se, "pass": bool(abs(d) <= SIGMA * se)}
        N = len(nf)
        ff = int((nf == 0).sum())
        sb = math.sqrt(P0 * (1 - P0) / N)
        n3 = {"rule": "fault-free fraction of the N2 plain shots vs FastEngine.P0 within 3 binomial standard errors",
              "shots": N, "fault_free_shots": ff, "fraction": ff / N, "P0_FastEngine": P0,
              "P0_base_engine_product": pj[0]["P0_base_product"], "binomial_se": sb, "z": (ff / N - P0) / sb,
              "status": "PASS" if abs(ff / N - P0) <= SIGMA * sb else "FAIL"}
        N_shots, key = HN.skqd_plan_shots(N2_CELL[5], N2_CELL[2])
        V["checks"]["N2"] = {
            "rule": "stratified estimator (FastEngine) vs plain sampling of all shots (unmodified traj_sparse.Engine) "
                    "within 3 combined standard errors, for Y and for E_PS",
            "cell": dict(zip(("encoding", "Lx", "twoB", "variant", "L", "device"), N2_CELL)),
            "circuit": sj[0]["circuit"], "noise_spec": sj[0]["noise_spec"],
            "stratified": {k: S[k] for k in S if k not in ("set_mean", "set_var")} | {
                "chunks": [{"unit": j["unit"], "seed": j["seed"], "trajectories": j["trajectories"]} for j in sj],
                "set_var": S["set_var"], "s_per_trajectory_mean": float(np.mean([j["s_per_trajectory"] for j in sj]))},
            "plain": {k: Pp[k] for k in Pp if k not in ("set_mean", "set_var")} | {
                "chunks": [{"unit": j["unit"], "seed": j["seed"], "shots": j["shots"]} for j in pj],
                "set_var": Pp["set_var"]},
            "comparison": comp, "sets": [lab for lab, _ in HN.commuting_sets(N2_CELL[1])],
            "sigma_shot_at_skqd_plan_shots": {"N": N_shots, "dataset": key, "source": "results/f/physics_E.json",
                                              "stratified": HN.sigma_shot(S["set_var"], S["Y"], N_shots),
                                              "plain": HN.sigma_shot(Pp["set_var"], Pp["Y"], N_shots)},
            "E_noiseless": sj[0]["circuit"]["E_ansatz"],
            "status": "PASS" if all(v["pass"] for v in comp.values()) else "FAIL"}
        V["checks"]["N3"] = n3
    else:
        V["checks"]["N2"] = {"status": "INCOMPLETE"}
        V["checks"]["N3"] = {"status": "INCOMPLETE"}
    if CIRCUITS != "h3":
        h3v_p = os.path.join(H3_OUTD, "validity.json")
        h3v = json.load(open(h3v_p)) if os.path.exists(h3v_p) else None
        for k in ("commuting_sets", "N2", "N3"):
            if k == "commuting_sets" or V["checks"][k]["status"] == "INCOMPLETE":
                st = None if h3v is None else h3v["checks"][k]["status"]
                V["checks"][k] = {"status": st if st is not None else "INCOMPLETE", "inherited_from_h3": True,
                                  "source": os.path.relpath(h3v_p, STUDY),
                                  "rule": "plan notes/PLAN-HC-vqe-compression.md section 6: N1-N3 test the "
                                          "estimator, not the circuit; they stay on the H3 circuits (N1 is rerun on "
                                          f"{CIRCUITS} here)"}
        V["circuits"] = CIRCUITS
    n7 = {}
    for dev in HN.DEVICES:
        sha, src = HN.skqd_noise_sha(dev)
        n7[dev] = {"estimator_spec": HN.noise_spec(dev), "skqd_sample_sha256": sha, "skqd_sample_file": src,
                   "identical": sha == HN.noise_spec(dev)["sha256"]}
    V["N7_preview"] = {"note": "N7 is enforced per cell in H5; recorded here for information", "per_device": n7}
    req = ("N1", "N2", "N3", "commuting_sets")
    sts = [V["checks"][k]["status"] for k in req]
    V["status"] = "PASS" if all(s == "PASS" for s in sts) else ("FAIL" if "FAIL" in sts else "INCOMPLETE")
    V["missing_units"] = missing
    # ---------------- timing
    T = {"what": "H4 timing pass: seconds per faulty trajectory (incl. fault sampling and projection) and peak memory "
                 "per (encoding, lattice, variant, L) cell of PLAN-H-vqe.md section 4; predicted cost of the plan's "
                 "N_f faulty trajectories for each of 2 sectors x 2 devices",
         "label": HN.LABEL, "cost_rule": "predicted_core_h = sum over (sector, device) of (N_f x s_per_trajectory + "
                                         "engine_init_s + circuit_build_s) / 3600; where = desktop if <= %g else "
                                         "perlmutter; spin network: the faster engine decides" % WHERE_LIMIT_CORE_H,
         "not_included": ["N4 doubling of N_f (would double the cost of a flagged cell)",
                          "the noise-aware optimisation (H7)", "check N6 (H5)"],
         "uncertainty_note": "predicted_core_h_se = sqrt(sum over (sector, device) of (N_f x SEM of the trajectory "
                             "time)^2) / 3600; trajectory times are heavy-tailed and some cells rest on 8-11 "
                             "trajectories, so the SE is itself rough (an underestimate when no rare slow trajectory "
                             "was drawn); where_within_2se_of_limit flags cells whose placement could change",
         "budget_s_per_cell": TIMING_BUDGET_S, "cells": [], "engines": {}}
    cells = {}
    for e, Lx, v, L, g in timing_cells():
        u = f"timing__{e}__{Lx}__{v}__{L}__{g}"
        if not os.path.exists(part_path(u)):
            continue
        r = _load(u)
        nf = HN.N_F[(e, Lx)][L]
        pred = sum(nf * s["s_per_trajectory"] + s["engine_init_s"] + s["circuit_build_s"] for s in r["subs"]) / 3600
        # standard error of the prediction from the per-(sector, device) standard errors of the mean trajectory time
        # (few trajectories of a heavy-tailed time distribution: an underestimate, reported as such)
        pred_se = math.sqrt(sum((nf * s["s_per_trajectory_sem"]) ** 2 for s in r["subs"])) / 3600
        row = {"encoding": e, "lattice": f"2x{Lx}", "variant": v, "L": L, "engine": g,
               "N_f_per_sector_device": nf, "n_2q": {s["sector"]: s["n_2q"] for s in r["subs"]},
               "trajectories_timed": int(sum(s["trajectories_timed"] for s in r["subs"])),
               "timed_s": float(sum(s["timed_s"] for s in r["subs"])),
               "s_per_trajectory": float(np.mean([s["s_per_trajectory"] for s in r["subs"]])),
               "s_per_trajectory_by_sub": {f"{s['sector']} {s['device']}": [s["s_per_trajectory"], s["trajectories_timed"]]
                                           for s in r["subs"]},
               "s_per_trajectory_max": float(max(s["s_per_trajectory_max"] for s in r["subs"])),
               "peak_rss_MiB": r["peak_rss_MiB"], "rss_MiB_after_imports": r["rss_MiB_after_imports"],
               "predicted_core_h": pred, "predicted_core_h_se": pred_se,
               "where_within_2se_of_limit": bool(abs(pred - WHERE_LIMIT_CORE_H) <= 2 * pred_se),
               "unit_wall_s": r["unit_wall_s"],
               "angles_source": sorted({s["angles_source"] for s in r["subs"]}),
               "plan_section4_where": HN.PLAN_WHERE[(e, Lx)][L], "part": os.path.relpath(part_path(u), STUDY)}
        T["engines"].setdefault(f"{e} 2x{Lx} {v} L={L}", {})[g] = row
        cells.setdefault((e, Lx, v, L), []).append(row)
    tot_desk, perl = 0.0, []
    for (e, Lx, v, L), rows in cells.items():
        best = min(rows, key=lambda r: r["s_per_trajectory"])
        cell = dict(best)
        cell["engine_chosen"] = best["engine"]
        cell["engines_timed"] = {r["engine"]: {"s_per_trajectory": r["s_per_trajectory"],
                                               "trajectories_timed": r["trajectories_timed"],
                                               "peak_rss_MiB": r["peak_rss_MiB"], "predicted_core_h": r["predicted_core_h"],
                                               "predicted_core_h_se": r["predicted_core_h_se"]}
                                 for r in rows}
        cell["where"] = "desktop" if cell["predicted_core_h"] <= WHERE_LIMIT_CORE_H else "perlmutter"
        if cell["where"] == "desktop":
            tot_desk += cell["predicted_core_h"]
        else:
            perl.append(f"{e} 2x{Lx} {v} L={L}")
        T["cells"].append(cell)
    T["H5_desktop_predicted_core_h"] = tot_desk
    T["H5_desktop_predicted_core_h_se"] = math.sqrt(sum(c["predicted_core_h_se"] ** 2 for c in T["cells"]
                                                        if c["where"] == "desktop"))
    T["cells_near_limit"] = [f"{c['encoding']} {c['lattice']} {c['variant']} L={c['L']}" for c in T["cells"]
                             if c["where_within_2se_of_limit"]]
    T["perlmutter_cells"] = perl
    T["n_cells"] = len(T["cells"])
    T["n_cells_expected"] = len({(e, Lx, v, L) for e, Lx, v, L, _ in timing_cells()})
    T["status"] = "DONE" if T["n_cells"] == T["n_cells_expected"] and not any(
        u.startswith("timing") for u in missing) else "INCOMPLETE"
    used = 0.0
    for u in all_units():
        if os.path.exists(part_path(u)):
            used += _load(u).get("unit_wall_s", 0.0)
    prov = HA.provenance(core_hours_used_by_units=used / 3600, merge_wall_s=t_run)
    V["provenance"] = T["provenance"] = prov
    V["core_hours_used"] = T["core_hours_used"] = used / 3600
    HA.dump(V, os.path.join(OUTD, "validity.json"))
    HA.dump(T, os.path.join(OUTD, "timing.json"))
    log(f"validity: {V['status']} ({', '.join(f'{k} {V['checks'][k]['status']}' for k in req)}); "
        f"timing: {T['status']} {T['n_cells']}/{T['n_cells_expected']} cells; core-hours used {used / 3600:.3f}")
    bad = [k for k in ("N1", "N2", "N3") if V["checks"][k]["status"] == "FAIL"]
    if bad:
        HA.dump({"step": "H4", "failed": bad, "validity": os.path.relpath(os.path.join(OUTD, "validity.json"), STUDY),
                 "rule": "PLAN-H-vqe.md section 6 escalation: N1, N2, N3 or N6 fails -> stop, return to the planner",
                 "provenance": prov}, BLOCKED)
        log(f"BLOCKED: {bad} failed; wrote {BLOCKED}")
    return V, T


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "unit", "merge", "list"])
    ap.add_argument("unit", nargs="?")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--only", default=None, help="comma-separated unit-name prefixes")
    ap.add_argument("--circuits", choices=CIRCUITS_CHOICES, default=None,
                    help="circuit source (default: env H_CIRCUITS, else h3)")
    ap.add_argument("--wmax", type=int, default=None, help="hc_v1 block width (default h_hcv1.WMAX)")
    a = ap.parse_args()
    if a.circuits is not None:
        os.environ["H_CIRCUITS"] = a.circuits         # inherited by the spawned workers
    if a.wmax is not None:
        os.environ["H_HCV1_WMAX"] = str(a.wmax)
    _configure()
    if CIRCUITS == "h3" and WMAX is not None:
        raise ValueError("--wmax applies to --circuits hc_v1 only")
    log(f"circuits {CIRCUITS}, output {OUTD}")
    os.makedirs(PARTS, exist_ok=True)
    t0 = time.time()
    if a.cmd == "list":
        for u in all_units():
            print(u, "done" if os.path.exists(part_path(u)) else "")
        return 0
    if a.cmd == "unit":
        log(str(run_unit(a.unit)))
        return 0
    if a.cmd == "run":
        units = [u for u in all_units() if not os.path.exists(part_path(u))]
        if a.only:
            pre = a.only.split(",")
            units = [u for u in units if any(u.startswith(p) for p in pre)]
        # long units first: 2x4 timing, then other timing, then N2, N1
        def rank(u):
            p = u.split("__")
            if p[0] == "timing":
                return (0, -int(p[2]), -int(p[4]), u)
            return ({"n2plain": 1, "n2strat": 1, "n1": 2, "commut": 3}[p[0]], 0, 0, u)
        units.sort(key=rank)
        log(f"{len(units)} units, {a.workers} workers")
        # one fresh spawned process per unit (peak RSS per unit); a worker killed by the scope's memory cap raises
        # BrokenProcessPool here (finished units are already on disk; a rerun skips them)
        from concurrent.futures import ProcessPoolExecutor, as_completed
        with ProcessPoolExecutor(a.workers, mp_context=mp.get_context("spawn"), max_tasks_per_child=1) as ex:
            futs = {ex.submit(run_unit, u): u for u in units}
            for f in as_completed(futs):
                u, s, w, rss = f.result()
                log(f"done {u}: {s} {w:.1f}s peak {rss:.0f} MiB")
    V, T = merge(time.time() - t0)
    if a.cmd == "merge" or a.cmd == "run":
        bad = any(V["checks"][k]["status"] == "FAIL" for k in ("N1", "N2", "N3"))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
