"""Workstream HC, step HC8: physics checks P1-P5 of the frozen family hc_v1 at the H2 optimised angles.

Plan in force: notes/PLAN-HC-vqe-compression.md, section 4 ("Physics checks") and section 7 row HC8; tolerances of
sections 2 and 4 (Amendments A1, A2 change neither P1-P5 nor X1-X5).  Model: scripts/h_verify_circuits.py (H3, V8).

Checks (tolerances transcribed from the plan, never changed here):
  P1  sector preservation: for every frozen start-exact unit (U3 = start + 1 layer, U4 = start + 2 or 3 layers), every
      sign pattern, at the H2 optimised angles (results/h/noiseless/<case>.json, level L, best_x): the weight w of the
      output on the valid states of the sector with ancillas zero; criterion 1 - w_lb <= 1e-10 with the conservative
      w_lb = (sqrt(w) - B)^2 (B below).
  P2  energy E and fidelity F0 = |<E0|psi>|^2 with the exact sector ground state (h_ansatz.Sector.V[:, 0]) of the frozen
      circuit against the H3 circuit (h_circuits.ansatz_ir, finish=True: the circuit H used downstream), same simulator,
      same H2 angles.  Criterion, for E and for F0 separately: |measured difference| + certified bound <= 1e-10, the
      certified bound being the sum of the two circuits' bounds (below).  If the bound part alone exceeds 1e-10 at 2x4
      the result is BLOCKED (plan section 4: report both numbers and return to the planner; never loosen).
  P3  V8 of notes/PLAN-H-vqe.md on the frozen circuits: weight >= 1 - 1e-10, fidelity with the sector-basis state
      h_ansatz.Ansatz.state >= 1 - 1e-9, |E_circuit - E_engine| <= 1e-9, with V8's conservative formulas
      (scripts/h_verify_circuits.py unit_v8; tolerances read from that script).  Judged on every P1 circuit; the V8
      selection (V4 case at L*, results/h/noiseless/summary.json) is listed separately.
  P4  X1-X5 once more on every frozen unit case (U1-U4, 64 cases) with 5 fresh seeded angle sets: the evaluator's own
      entry point hc_evaluate.evaluate_program(MARKER, task, "full", cases=[case], assembly={case.key:
      hc_circuits.spec_of(header case)}) -- the A6 path of the rounds -- with hc_units.angle_set replaced, for the
      duration of the call, by the P4 rule (below) and N_RANDOM_SETS["full"] = 5.  Tolerances are the evaluator's
      (TOL_X1, TOL_X3, COVER_MIN, ZERO_MAX); no tolerance code here.  X1 results and scratch go to
      results/hc/frozen/verify_parts/p4_work/ (resumable; not for git).
      P4 seed rule (the plan does not fix "fresh"): default_rng(P4_SEED_BASE + 100000 Lx + 1000 case_index +
      set_index), P4_SEED_BASE = 30261215 (= 20261215, the HC8 date, + 10^7); same structure as the plan's rule
      20261203 + ...  Freshness is checked here (p4_freshness): (a) no P4 seed equals any seed the old rule can produce
      (every case index of every task, both lattices, set index 0..MAX_SETS-1) or any integer recorded under a "seed"
      key in the round / freeze records; (b) no P4 angle value (any label, any case, any set) equals any old-rule
      angle value or any reference angle of the frozen headers; (c) per unit case, every P4 set (random, X3-derived,
      s10, a-affinity; not the all-zero set, which is deterministic by design) differs from every old set of the same
      construction, min L-infinity distance recorded.
  P5  native conversion at optimisation level 0 (genie manual section 3k): IR -> skqd.quantinuum_native.ir_to_pytket
      (cz rewritten as cp(pi), the manual's workaround) -> compile_native(., "H2-2", 0) in the isolated pytket env
      (~/miniforge3/envs/qpu-quantinuum, HC_QUANTINUUM_PY) -> native_counts; native ZZ count == IR two-qubit count
      (cx + cz + cp + rzz), exact.  On the 112 frozen reference circuits and on every P1 circuit (H2 angles).

Simulation and bounds (P1-P3).  skqd.sparse_sim through h_circuits.simulate_pruned with the V8 pruning parameters of
scripts/h_verify_circuits.py (tau, every 32 gates; never the unpruned simulator on compressed circuits, genie manual
5.6), on hc_evaluate.sim_ir(ir).  For each circuit B = certified pruning bound + rounding bound
(hc_evaluate.rounding_bound, genie manual 5.2): ||v - u|| <= B for the computed v against the exact u, and the same
for the sector projections (a projection is a contraction).  With bhat = Pv/||Pv|| and ahat = Pu/||Pu||:
  delta = 2 B / ||Pv|| >= ||ahat - bhat||  (||x/|x| - y/|y||| <= 2 ||x - y|| / |y|).
  energy:  |E(ahat) - E(bhat)| <= 2 sigma delta + rho delta^2, with sigma = ||(H - E(bhat)) bhat|| (computed) and
           rho = ||H - E(bhat) I||_inf >= ||H - E(bhat) I||_2 (Hermitian): expand ahat = bhat + e, the linear term is
           2 Re<e|(H - E(bhat)) bhat>.  The cruder H3 / V8 form 4 ||H||_inf B / (||Pv|| - B) is recorded beside it.
  fidelity: |F(ahat) - F(bhat)| <= (2 |<g|bhat>| + delta) delta for any unit g.
  weight:  w_lb = (sqrt(w) - B)^2.
Rounding of the projection, the norms and the energy evaluation themselves is not bounded (as in H3 and the evaluator).

Sub-commands:
  phys  [--workers N] [--only ID-substring ...]       P1-P3, one part per circuit (verify_parts/phys/<id>.json)
  p5    [--workers N]                                 P5, one part per (encoding, lattice, kind)
  p4-plan                                             P4 cost projection from the round-5 / freeze records
  p4    [--cases ID ... | --subset] [--jobs N] [--max-core-h X]  P4, one part per unit case (verify_parts/p4/<id>.json)
  p4-subset-plan                                      projected core-h of the owner's subset (x measured ratio)
  merge                                               verify.json (status PASS only when P1-P5 each PASS)
  p5-worker IN OUT                                    (internal; runs under the pytket interpreter)
Every part is written atomically; a rerun skips finished parts (a part with status ERROR is retried).
Run (desktop): OMP/OPENBLAS/MKL_NUM_THREADS=1, inside a capped user scope, cores from the allowance, e.g.
  systemd-run --user --scope -q -p MemoryMax=7G -p MemorySwapMax=20G -p OOMPolicy=continue -- \\
      taskset -c 0-2 python -u scripts/hc_verify_frozen.py phys --workers 3
Owner decision 2026-12-15: P4 runs on a documented subset (P4_SUBSET_RULE; `p4-subset-plan`, `p4 --subset`); merge then
writes P4 status "PASS (subset)" with a "p4_subset" block and never marks the full P4 as PASS.
Exit code of merge: 0 only when verify.json has status PASS; 3 for the subset pass; 1 otherwise.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import resource
import subprocess
import sys
import tempfile
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
ROOT = os.path.dirname(STUDY)
for _p in (os.path.join(STUDY, "src"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

OUTD = os.environ.get("HC_VERIFY_OUTD", os.path.join(STUDY, "results", "hc", "frozen"))
PARTS = os.path.join(OUTD, "verify_parts")
VERIFY = os.path.join(OUTD, "verify.json")
NOISELESS = os.path.join(STUDY, "results", "h", "noiseless")
FREEZE = os.path.join(STUDY, "results", "hc", "frozen", "freeze.json")
QUANTINUUM_PY = os.environ.get("HC_QUANTINUUM_PY",
                               os.path.expanduser("~/miniforge3/envs/qpu-quantinuum/bin/python"))

# plan section 4 (P1, P2); P3 tolerances are read from scripts/h_verify_circuits.py, P4 from src/hc_evaluate.py
P1_TOL = 1e-10
P2_TOL = 1e-10
P4_N_SETS = 5                         # coordinator brief / plan row P4: 5 fresh seeded angle sets
P4_SEED_BASE = 30261215               # 20261215 (HC8 date) + 10^7; rule: + 100000 Lx + 1000 case_index + set_index
P4_PROJECTION_LIMIT_CORE_H = 25.0     # coordinator brief: report before running all if the projection exceeds this
NATIVE_DEVICE = "H2-2"
NATIVE_LEVEL = 0
SEED_RECORD_DIRS = ("compress_h/archive", "compress_h/levels", "compress_h/frozen", "results/hc/frozen/freeze.json",
                    "results/hc/cache/x1")


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def cpu_s():
    a, b = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime


def peak_rss_mib():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def _C():
    import hc_common as C
    return C


def part_path(kind, pid):
    return os.path.join(PARTS, kind, f"{pid}.json")


def part_done(kind, pid):
    p = part_path(kind, pid)
    if not os.path.exists(p):
        return False
    return _C().load(p).get("status") in ("PASS", "FAIL")


def sign_tag(signs):
    return "s" + "".join("p" if int(s) > 0 else "m" for s in signs) if signs else "s0"


def unit_tag(enc, Lx, uid):
    return f"{enc}_2x{Lx}_" + uid.replace(" ", "_").replace("=", "")


# ================================================================================================ H2 angles
def h2_index() -> dict:
    """{(Lx, twoB, variant, signs): case stem} of the tied H2 cases with the frozen starts (vacuum, fixed symmetry)."""
    C = _C()
    out = {}
    for f in sorted(os.listdir(NOISELESS)):
        if not f.endswith("_tied.json") or not f.startswith("2x"):
            continue
        c = C.load(os.path.join(NOISELESS, f))
        st = c["spec"]["start"]
        if st == ["vac"]:
            key = (int(c["Lx"]), int(c["twoB"]), c["order"], ())
        elif st[0] == "sym":
            key = (int(c["Lx"]), int(c["twoB"]), c["order"], tuple(int(s) for s in st[1]))
        else:
            continue
        if key in out:
            raise RuntimeError(f"two H2 cases for {key}: {out[key]} and {f[:-5]}")
        out[key] = f[:-5]
    return out


def phys_units() -> list:
    """One entry per frozen U3 / U4 circuit (case x sign pattern) with its H2 case."""
    import hc_circuits as HCC
    import hc_units as U
    idx = h2_index()
    out = []
    for enc in U.ENCODINGS:
        for Lx in U.LATTICES:
            h = HCC.header(enc, Lx)
            for uid, cs in sorted(h["cases"].items()):
                if cs["unit"] not in ("U3", "U4"):
                    continue
                twoB = U.TWOB[cs["sector_start"]]
                for sk in sorted(cs["sign_patterns"]):
                    signs = [int(s) for s in json.loads(sk)]
                    key = (int(Lx), twoB, cs["variant"], tuple(signs))
                    if key not in idx:
                        raise KeyError(f"no H2 tied case for {enc} {uid} signs {signs} (key {key})")
                    out.append({"id": f"{unit_tag(enc, Lx, uid)}_{sign_tag(signs)}", "encoding": enc, "Lx": int(Lx),
                                "unit": uid, "signs": signs, "L": int(cs["L"]), "variant": cs["variant"],
                                "twoB": twoB, "h2_case": idx[key]})
    return out


def v8_selection() -> dict:
    """{(Lx, twoB): (case stem, L*)} of V8 (the V4 case at L*, results/h/noiseless/summary.json)."""
    C = _C()
    s = C.load(os.path.join(NOISELESS, "summary.json"))
    out = {}
    for key, v in s["checks"]["V4"]["per_sector"].items():
        if v.get("L_star") is None:
            continue
        lat, sec = key.split()
        out[(int(lat[2:]), 2 * int(sec.split("=")[1]))] = (v["case_per_L"][str(v["L_star"])], int(v["L_star"]))
    return out


# ================================================================================================ bounds (pure)
def state_metrics(v, H, g, psi, B):
    """Metrics of one simulated circuit: v = sector amplitudes of the computed state (not normalised), H the sector
    Hamiltonian (sparse, Hermitian), g the exact ground state (unit), psi the engine's ansatz state, B the certified
    bound ||v - u|| (see the module docstring)."""
    import numpy as np
    w = float(np.vdot(v, v).real)
    nrm = math.sqrt(w)
    bh = v / nrm
    Hb = H @ bh
    E = float(np.vdot(bh, Hb).real)
    sigma = float(np.linalg.norm(Hb - E * bh))
    absH = abs(H).tocsr()
    diag = np.asarray(H.diagonal())
    rows = np.asarray(absH.sum(axis=1)).ravel()
    rho = float(np.max(rows - np.abs(diag) + np.abs(diag - E)))          # ||H - E I||_inf
    h_inf = float(np.max(rows))                                            # ||H||_inf (V8)
    delta = 2.0 * B / nrm
    ov_g = float(abs(np.vdot(g, bh)))
    F0 = ov_g ** 2
    npsi = float(np.linalg.norm(psi))
    ov_psi = float(abs(np.vdot(psi, v)) / npsi)
    fid_psi = ov_psi ** 2 / w
    w_lb = max(0.0, math.sqrt(w) - B) ** 2
    fid_lb = max(0.0, ov_psi - B) ** 2 / (nrm + B) ** 2
    return {"weight_valid": w, "one_minus_weight": 1.0 - w, "one_minus_weight_conservative": 1.0 - w_lb,
            "norm_projected": nrm, "E": E, "sigma_E": sigma, "rho_inf": rho, "H_inf_norm": h_inf, "delta": delta,
            "E_bound_variance": 2.0 * sigma * delta + rho * delta ** 2,
            "E_bound_crude_v8": (4.0 * h_inf * B / (nrm - B)) if B > 0 else 0.0,
            "F0": F0, "F0_bound": (2.0 * ov_g + delta) * delta,
            "fidelity_ansatz": fid_psi, "one_minus_fidelity_ansatz": 1.0 - fid_psi,
            "one_minus_fidelity_ansatz_conservative": 1.0 - fid_lb}


# ================================================================================================ P1-P3 (phys)
_SEC = {}


def _sector(Lx, twoB):
    import h_ansatz as HA
    if (Lx, twoB) not in _SEC:
        _SEC[(Lx, twoB)] = HA.Sector(Lx, twoB, eig=True)
    return _SEC[(Lx, twoB)]


def _simulate(ir, n_wires):
    import h_circuits as HC
    import hc_evaluate as E
    import h_verify_circuits as HV
    t = time.time()
    idx, amp, pb, maxsup, ev = HC.simulate_pruned(E.sim_ir(ir), n_wires, HV.V8_TAU, HV.V8_EVERY)
    rb = float(E.rounding_bound(ir)["rounding_bound"])
    return idx, amp, {"prune_bound": pb, "rounding_bound": rb, "B": pb + rb, "max_support": maxsup,
                      "prune_events": ev, "final_support": int(len(idx)), "sim_wall_s": time.time() - t}


def phys_unit(u: dict) -> dict:
    import numpy as np
    import h_ansatz as HA
    import h_circuits as HC
    import h_noiseless as HN
    import hc_circuits as HCC
    import hc_evaluate as E
    t0, c0 = time.time(), cpu_s()
    core = sorted(os.sched_getaffinity(0))
    C = _C()
    c = C.load(os.path.join(NOISELESS, u["h2_case"] + ".json"))
    lev = c["levels"][str(u["L"])]
    sec = _sector(u["Lx"], u["twoB"])
    st = HN.start_of(sec, c["spec"]["start"])
    ans = HA.Ansatz(sec, c["order"], c["mode"], u["L"], st)
    x = np.asarray(lev["best_x"], float)
    psi = ans.state(x)
    E_eng = ans.energy(x)
    g = sec.V[:, 0]
    b = HC.get_builder(u["encoding"], u["Lx"])
    tb = time.time()
    ir_hc, info_hc = HCC.ansatz_ir(b, ans, x, cores=core[:1])
    build_hc_s = time.time() - tb
    if info_hc["unit"] != u["unit"] or list(info_hc["signs"]) != list(u["signs"]):
        raise RuntimeError(f"{u['id']}: hc_circuits resolved {info_hc['unit']} {info_hc['signs']}")
    tb = time.time()
    ir_h3, info_h3 = HC.ansatz_ir(b, ans, x, finish=True)
    build_h3_s = time.time() - tb
    runs = {}
    for name, ir in (("hc_v1", ir_hc), ("h3", ir_h3)):
        idx, amp, sim = _simulate(ir, b.n_wires)
        v, _w = HC.sector_projection(b, sec, idx, amp)
        m = state_metrics(v, sec.H, g, psi, sim["B"])
        m["E_minus_engine"] = m["E"] - E_eng
        m["abs_dE_engine_conservative_v8"] = abs(m["E"] - E_eng) + m["E_bound_crude_v8"]
        cnt = E.counts(ir)
        runs[name] = {**sim, **m, "n_2q": cnt["n_2q"], "n_gates": cnt["n_gates"], "depth_2q": cnt["depth_2q"],
                      "ir_sha256": E.ir_sha256(ir), "_v": v}
    vh, v3 = runs["hc_v1"].pop("_v"), runs["h3"].pop("_v")
    overlap = float(abs(np.vdot(vh, v3)) / (np.linalg.norm(vh) * np.linalg.norm(v3)))
    a, h = runs["hc_v1"], runs["h3"]
    import h_verify_circuits as HV
    p1 = {"one_minus_weight_conservative": a["one_minus_weight_conservative"],
          "one_minus_weight": a["one_minus_weight"], "B": a["B"], "pass": a["one_minus_weight_conservative"] <= P1_TOL}
    dE, dF = abs(a["E"] - h["E"]), abs(a["F0"] - h["F0"])
    bE, bF = a["E_bound_variance"] + h["E_bound_variance"], a["F0_bound"] + h["F0_bound"]
    p2 = {"E_hc": a["E"], "E_h3": h["E"], "dE_measured": dE, "dE_bound": bE, "dE_total": dE + bE,
          "dE_bound_crude_v8": a["E_bound_crude_v8"] + h["E_bound_crude_v8"],
          "F0_hc": a["F0"], "F0_h3": h["F0"], "dF0_measured": dF, "dF0_bound": bF, "dF0_total": dF + bF,
          "state_overlap_hc_h3": overlap,
          "pass": bool(dE + bE <= P2_TOL and dF + bF <= P2_TOL),
          "bound_part_exceeds": bool(bE > P2_TOL or bF > P2_TOL)}
    p3 = {"one_minus_weight_conservative": a["one_minus_weight_conservative"],
          "one_minus_fidelity_conservative": a["one_minus_fidelity_ansatz_conservative"],
          "abs_dE_conservative": a["abs_dE_engine_conservative_v8"],
          "E_engine": E_eng, "E_stored_h2": float(lev["E"]),
          "pass": bool(a["one_minus_weight_conservative"] <= HV.V8_WEIGHT_TOL
                       and a["one_minus_fidelity_ansatz_conservative"] <= HV.V8_FID_TOL
                       and a["abs_dE_engine_conservative_v8"] <= HV.V8_E_TOL)}
    ok = p1["pass"] and p2["pass"] and p3["pass"]
    return {**u, "status": "PASS" if ok else "FAIL", "P1": p1, "P2": p2, "P3": p3,
            "h2_level": {"L": u["L"], "E": float(lev["E"]), "best_x": x.tolist(),
                         "case_file": f"results/h/noiseless/{u['h2_case']}.json"},
            "angles": info_hc["angles"], "frozen_cache_key": info_hc["cache_key"],
            "frozen_cached": info_hc["cached"], "runs": runs, "n_wires": b.n_wires,
            "sector_dim": sec.dim, "eig_method": sec.eig_method,
            "build_hc_s": build_hc_s, "build_h3_s": build_h3_s, "core": core,
            "wall_s": time.time() - t0, "core_s": cpu_s() - c0, "peak_rss_MiB": peak_rss_mib()}


def _pool_init(q):
    core = q.get()
    if core is not None:
        os.sched_setaffinity(0, {int(core)})


def _phys_job(u):
    if part_done("phys", u["id"]):                             # finished by a concurrent run since the list was made
        return u["id"], "SKIPPED (part exists)", 0.0, None
    t0, c0 = time.time(), cpu_s()
    try:
        r = phys_unit(u)
    except Exception as exc:                                   # recorded as ERROR (never a PASS), retried on rerun
        r = {**u, "status": "ERROR", "error": f"{type(exc).__name__}: {exc}",
             "traceback": traceback.format_exc()[-4000:], "wall_s": time.time() - t0, "core_s": cpu_s() - c0}
    r["provenance"] = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pid": os.getpid()}
    _C().dump(r, part_path("phys", u["id"]))
    return u["id"], r["status"], r.get("wall_s"), r.get("error")


def _cost_rank(u):
    return (-(u["Lx"]), 0 if u["encoding"] == "spinnet" else 1, -u["L"], u["id"])


def _pool(workers, cores):
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    q = ctx.Queue()
    for k in range(workers):
        q.put(int(cores[k % len(cores)]) if cores else None)
    return ctx.Pool(workers, initializer=_pool_init, initargs=(q,))


def cmd_phys(args):
    units = phys_units()
    if args.only:
        units = [u for u in units if any(s in u["id"] for s in args.only)]
    todo = sorted([u for u in units if not part_done("phys", u["id"])], key=_cost_rank, reverse=bool(args.reverse))
    cores = args.cores or sorted(os.sched_getaffinity(0))
    log(f"phys: {len(units)} circuits, {len(todo)} to do, {args.workers} workers on cores {cores}")
    if not todo:
        return 0
    bad = 0
    with _pool(args.workers, cores) as pool:
        for pid, status, wall, err in pool.imap_unordered(_phys_job, todo):
            log(f"  {pid}: {status} ({wall:.0f} s){'  ' + err if err else ''}")
            bad += status not in ("PASS", "SKIPPED (part exists)")
    log(f"phys done; {bad} not PASS")
    return 0


# ================================================================================================ P5 (native)
P5_GATES = ("rz", "rx", "ry", "rzz", "x", "h", "gphase", "cx", "p", "cp", "unitary")     # ir_to_pytket's set


def native_ir(ir) -> list:
    """The IR handed to ir_to_pytket: cz -> cp(pi) (genie manual 3k workaround, same matrix); anything outside
    ir_to_pytket's gate set raises."""
    out = []
    for nm, qs, p in ir:
        if nm == "cz":
            out.append(("cp", list(qs), math.pi))
        elif nm in P5_GATES:
            out.append((nm, list(qs), p))
        else:
            raise ValueError(f"P5: gate {nm} has no ir_to_pytket rule")
    return out


def p5_groups() -> list:
    import hc_units as U
    return [(enc, Lx, kind) for enc in U.ENCODINGS for Lx in U.LATTICES for kind in ("reference", "h2_angles")]


def _p5_circuits(enc, Lx, kind) -> list:
    import hc_circuits as HCC
    C = _C()
    h = HCC.header(enc, Lx)
    out = []
    if kind == "reference":
        for uid, cs in sorted(h["cases"].items()):
            for sk in sorted(cs["sign_patterns"]):
                signs = json.loads(sk)
                out.append((f"{unit_tag(enc, Lx, uid)}_{sign_tag(signs)}", uid, cs["wire_limit"],
                            HCC.reference_ir(enc, Lx, uid, signs)))
        return out
    for u in phys_units():
        if u["encoding"] != enc or u["Lx"] != Lx:
            continue
        pp = part_path("phys", u["id"])
        if not os.path.exists(pp) or C.load(pp).get("status") not in ("PASS", "FAIL"):
            raise RuntimeError(f"P5 h2_angles needs the phys part of {u['id']} (run phys first)")
        ang = C.load(pp)["angles"]
        ir, _ = HCC.frozen_ir(enc, Lx, u["unit"], u["signs"], ang)
        out.append((u["id"], u["unit"], h["cases"][u["unit"]]["wire_limit"], ir))
    return out


def _p5_group(g):
    import hc_evaluate as E
    enc, Lx, kind = g
    t0, c0 = time.time(), cpu_s()
    circs = _p5_circuits(enc, Lx, kind)
    with tempfile.TemporaryDirectory(prefix="hc_p5_") as d:
        fin, fout = os.path.join(d, "in.json"), os.path.join(d, "out.json")
        payload = [{"id": cid, "n": int(n), "ir": E.ir_to_json(native_ir(ir)), "ir_n_2q": E.counts(ir)["n_2q"],
                    "ir_hist": E.counts(ir)["gate_hist"]} for cid, _uid, n, ir in circs]
        with open(fin, "w") as fh:
            json.dump(payload, fh)
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
        subprocess.run([QUANTINUUM_PY, os.path.abspath(__file__), "p5-worker", fin, fout], check=True, env=env)
        with open(fout) as fh:
            res = json.load(fh)
    rows = []
    for p, r in zip(payload, res["circuits"]):
        if r["id"] != p["id"]:
            raise RuntimeError(f"P5 worker order mismatch {r['id']} != {p['id']}")
        rows.append({"id": p["id"], "ir_n_2q": p["ir_n_2q"], "ir_gate_hist": p["ir_hist"], **r,
                     "equal": r["native"]["n_zz"] == p["ir_n_2q"]})
    ok = bool(rows) and all(x["equal"] for x in rows)
    out = {"group": {"encoding": enc, "lattice": f"2x{Lx}", "kind": kind}, "status": "PASS" if ok else "FAIL",
           "n_circuits": len(rows), "n_equal": sum(x["equal"] for x in rows), "circuits": rows,
           "route": res["route"], "versions": res["versions"], "interpreter": QUANTINUUM_PY,
           "wall_s": time.time() - t0, "core_s": cpu_s() - c0}
    _C().dump(out, part_path("p5", f"{enc}_2x{Lx}_{kind}"))
    return f"{enc}_2x{Lx}_{kind}", out["status"], out["n_equal"], out["n_circuits"]


def cmd_p5(args):
    todo = [g for g in p5_groups() if not part_done("p5", f"{g[0]}_2x{g[1]}_{g[2]}")
            and (not args.kinds or g[2] in args.kinds)]
    cores = args.cores or sorted(os.sched_getaffinity(0))
    log(f"p5: {len(todo)} groups to do, {args.workers} workers")
    if not todo:
        return 0
    with _pool(args.workers, cores) as pool:
        for gid, status, ne, n in pool.imap_unordered(_p5_group, todo):
            log(f"  {gid}: {status} ({ne}/{n} equal)")
    return 0


def cmd_p5_worker(args):
    """Runs under the pytket interpreter: no study module is imported (only skqd.quantinuum_native)."""
    import numpy as np
    sys.path.insert(0, os.path.join(ROOT, "src"))
    import skqd.quantinuum_native as qn
    with open(args.inp) as fh:
        payload = json.load(fh)
    out = []
    for c in payload:
        t = time.time()
        ir = []
        for nm, qs, p in c["ir"]:
            if isinstance(p, dict):
                p = np.asarray(p["re"], float) + 1j * np.asarray(p["im"], float)
            ir.append((nm, list(qs), p))
        pc = qn.ir_to_pytket(ir, int(c["n"]), measure=True)
        nat = qn.compile_native(pc, NATIVE_DEVICE, NATIVE_LEVEL)
        out.append({"id": c["id"], "native": qn.native_counts(nat), "compile_s": time.time() - t})
    res = {"circuits": out, "versions": qn.versions(),
           "route": (f"hc IR (cz -> cp(pi)) -> skqd.quantinuum_native.ir_to_pytket(measure every wire) -> "
                     f"compile_native(., '{NATIVE_DEVICE}', optimisation_level={NATIVE_LEVEL}) [offline backend, "
                     f"allow_implicit_swaps False, ZZPhase] -> native_counts (n_zz = ZZPhase + ZZMax)")}
    with open(args.out, "w") as fh:
        json.dump(res, fh)
    return 0


# ================================================================================================ P4 (X1-X5, fresh sets)
def p4_angle_set(case, set_index: int) -> dict:
    """hc_units.angle_set with the P4 seed base (same structure: one uniform [-pi, pi] value per label, then a)."""
    import numpy as np
    seed = P4_SEED_BASE + 100000 * case.Lx + 1000 * case.index + int(set_index)
    v = np.random.default_rng(seed).uniform(-np.pi, np.pi, len(case.labels) + (1 if case.has_a() else 0))
    d = {lab: float(x) for lab, x in zip(case.labels, v)}
    if case.has_a():
        d["a"] = float(v[-1])
    d["_seed"] = seed
    return d


@contextlib.contextmanager
def fresh_angles():
    """hc_units.angle_set -> p4_angle_set and N_RANDOM_SETS['full'] -> P4_N_SETS for the duration (every derived set
    of the evaluator -- X3 sets, s_k, s10, a-affinity, coverage extension -- goes through angle_set)."""
    import hc_units as U
    orig, orig_n = U.angle_set, dict(U.N_RANDOM_SETS)
    U.angle_set = p4_angle_set
    U.N_RANDOM_SETS["full"] = P4_N_SETS
    try:
        yield
    finally:
        U.angle_set = orig
        U.N_RANDOM_SETS.clear()
        U.N_RANDOM_SETS.update(orig_n)


def frozen_cases() -> list:
    """[(id, encoding, Lx, uid, header case)] of every frozen unit case."""
    import hc_circuits as HCC
    import hc_units as U
    out = []
    for enc in U.ENCODINGS:
        for Lx in U.LATTICES:
            for uid, cs in sorted(HCC.header(enc, Lx)["cases"].items()):
                out.append((unit_tag(enc, Lx, uid), enc, int(Lx), uid, cs))
    return out


def _case_sets(case) -> tuple:
    """({name: angles} of the seeded random sets 0..MAX_SETS-1, {name: angles} of every derived non-zero set the
    evaluator builds from them: X3 sets, s10, a-affinity) under the current hc_units.angle_set."""
    import hc_units as U
    clean = lambda d: {a: float(b) for a, b in d.items() if not a.startswith("_")}       # noqa: E731
    rnd = {f"r{si}": clean(U.angle_set(case, si)) for si in range(U.MAX_SETS)}
    der = {f"x3:{k}": clean(v) for k, v in U.x3_quads(case, "continued")[0].items() if k != "zero"}
    der["s10"] = clean(U.x1_small_set(case))
    if case.has_a():
        der.update({f"aff:{k}": clean(v) for k, v in U.a_affinity_sets(case).items()})
    return rnd, der


def _linf(a, b, rel=False):
    labs = sorted(set(a) & set(b))
    d = max(abs(a[k] - b[k]) for k in labs)
    return d / max(abs(b[k]) for k in labs) if rel else d


def _recorded_seeds() -> set:
    out = set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if "seed" in str(k).lower() and isinstance(v, int) and not isinstance(v, bool):
                    out.add(int(v))
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for rel in SEED_RECORD_DIRS:
        p = os.path.join(STUDY, rel)
        files = [p] if os.path.isfile(p) else [os.path.join(dp, f) for dp, _, fs in os.walk(p) for f in fs
                                                  if f.endswith(".json")]
        for f in sorted(files):
            with open(f) as fh:
                walk(json.load(fh))
    return out


def p4_freshness() -> dict:
    """The proof that the P4 sets are fresh (module docstring, P4 (a)-(c))."""
    import numpy as np
    import hc_units as U
    tasks = sorted(U.TASKS)
    all_cases = [c for t in tasks for Lx in U.LATTICES for c in U.task_cases(t, Lx) + U.unit_extra_cases(t, Lx)]
    max_idx = max(c.index for c in all_cases)
    old_rule = {U.ANGLE_SEED_BASE + 100000 * Lx + 1000 * i + si
                for Lx in U.LATTICES for i in range(max_idx + 1) for si in range(U.MAX_SETS)}
    recorded = _recorded_seeds()
    fresh_seeds = {P4_SEED_BASE + 100000 * c.Lx + 1000 * c.index + si for c in all_cases for si in range(U.MAX_SETS)}
    seed_hits = sorted(fresh_seeds & (old_rule | recorded))
    # (b) scalar values: every P4 random value vs every old-rule value and every frozen reference angle
    old_vals, new_vals = [], []
    for c in all_cases:
        for si in range(U.MAX_SETS):
            old_vals += [v for k, v in U.angle_set(c, si).items() if not k.startswith("_")]
            new_vals += [v for k, v in p4_angle_set(c, si).items() if not k.startswith("_")]
    ref_vals = []
    per_case = []
    for pid, enc, Lx, uid, cs in frozen_cases():
        for sp in cs["sign_patterns"].values():
            ref_vals += [float(v) for v in sp["angles"].values()]
    scalar_hits = int(np.isin(np.asarray(new_vals), np.asarray(old_vals + ref_vals)).sum())
    # (c) per unit case: every P4 random set vs every old set of the case (random, derived, frozen reference sets),
    # absolute L-inf; every P4 derived set vs the old set of the same construction, L-inf relative to the old set
    for pid, enc, Lx, uid, cs in frozen_cases():
        case = U.get_case(cs["task"], cs["case"])
        o_rnd, o_der = _case_sets(case)
        refs = {f"ref{k}": {a: float(b) for a, b in sp["angles"].items()} for k, sp in cs["sign_patterns"].items()}
        with fresh_angles():
            n_rnd, n_der = _case_sets(case)
        old_all = {**o_rnd, **o_der, **refs}
        r_min, r_arg = min((_linf(vn, vo), (kn, ko)) for kn, vn in n_rnd.items() for ko, vo in old_all.items())
        d_min, d_arg = min((_linf(n_der[k], o_der[k], rel=True), k) for k in n_der)
        per_case.append({"id": pid, "random_min_linf": r_min, "random_closest_pair": list(r_arg),
                         "derived_min_rel_linf": d_min, "derived_closest": d_arg,
                         "n_new_random": len(n_rnd), "n_new_derived": len(n_der), "n_old_compared": len(old_all)})
    worst = min(per_case, key=lambda r: r["random_min_linf"])
    worst_d = min(per_case, key=lambda r: r["derived_min_rel_linf"])
    ok = (not seed_hits and scalar_hits == 0 and worst["random_min_linf"] > 0.0
          and worst_d["derived_min_rel_linf"] > 0.0)
    return {"rule": f"numpy.random.default_rng({P4_SEED_BASE} + 100000 Lx + 1000 case_index + set_index), uniform "
                    f"[-pi, pi] per label then a; {P4_N_SETS} random sets (+ coverage extension up to "
                    f"{U.MAX_SETS}); X3, s10 and a-affinity sets derived from them as in hc_units",
            "seed_base": P4_SEED_BASE, "old_seed_base": U.ANGLE_SEED_BASE, "n_old_rule_seeds": len(old_rule),
            "n_recorded_seeds": len(recorded), "record_paths": list(SEED_RECORD_DIRS),
            "n_fresh_seeds": len(fresh_seeds), "seed_collisions": seed_hits[:20],
            "n_scalar_values_compared": [len(new_vals), len(old_vals) + len(ref_vals)],
            "scalar_coincidences": scalar_hits, "per_case_min_linf_worst": worst,
            "per_case_derived_min_rel_linf_worst": worst_d, "per_case": per_case,
            "zero_set_note": "the all-zero X3 set is deterministic and common to every rule by design (X2/X3 only)",
            "pass": bool(ok)}


def p4_projection() -> dict:
    """P4 cost per case from the records: builds = sign patterns x (sets + s10) + X3 sets (+ a-affinity sets), each at
    the case's freeze build time (results/hc/frozen/freeze.json); X1 = per sign pattern (sets x mean random-set X1
    core-s + s10 X1 core-s) of the round-5 A6 verification (compress_h/levels/assembly-r05.json)."""
    import hc_units as U
    C = _C()
    fz = C.load(FREEZE)
    asm = C.load(os.path.join(STUDY, fz["sources"]["assembly_record"]))
    bs = {}
    for c in fz["circuits"]:
        k = (c["encoding"], c["unit"])
        bs[k] = max(bs.get(k, 0.0), float(c["build_s"]))
    rows = []
    for pid, enc, Lx, uid, cs in frozen_cases():
        case = U.get_case(cs["task"], cs["case"])
        ver = asm["units"][enc][uid]["verification"]
        sets = ver.get("X1_sets", [])
        rnd = [float(s["core_s"]) for s in sets if not str(s["set"]).startswith("s") and s.get("core_s") is not None]
        sm = [float(s["core_s"]) for s in sets if str(s["set"]).startswith("s") and s.get("core_s") is not None]
        nsp = len(cs["sign_patterns"])
        cov_used = (ver.get("coverage") or {}).get("n_sets_used") or 0
        nset = max(P4_N_SETS, int(cov_used))
        n_x3 = len(U.x3_quads(case, "continued")[0])
        nb = nsp * (nset + 1) + n_x3 + (len(U.a_affinity_sets(case)) if case.has_a() else 0)
        b_core = nb * bs[(enc, uid)]
        x1_core = nsp * (nset * (sum(rnd) / len(rnd)) + (sum(sm) / len(sm) if sm else 0.0)) if rnd else 0.0
        rows.append({"id": pid, "n_builds": nb, "build_s_each": bs[(enc, uid)], "build_core_s": b_core,
                     "n_sets": nset, "x1_core_s": x1_core, "core_s": b_core + x1_core,
                     "record_x1_core_s": sum(rnd) + sum(sm)})
    tot = sum(r["core_s"] for r in rows)
    return {"method": p4_projection.__doc__.strip().replace("\n    ", " "), "per_case": rows,
            "total_core_h": tot / 3600.0, "build_core_h": sum(r["build_core_s"] for r in rows) / 3600.0,
            "x1_core_h": sum(r["x1_core_s"] for r in rows) / 3600.0,
            "limit_core_h": P4_PROJECTION_LIMIT_CORE_H,
            "sources": {"freeze": "results/hc/frozen/freeze.json", "assembly": fz["sources"]["assembly_record"]}}


def cmd_p4_plan(args):
    pr = p4_projection()
    for r in sorted(pr["per_case"], key=lambda r: r["core_s"]):
        log(f"  {r['id']}: {r['core_s'] / 3600:.3f} core-h ({r['n_builds']} builds x {r['build_s_each']:.0f} s, "
            f"X1 {r['x1_core_s'] / 3600:.3f})")
    log(f"projection: {pr['total_core_h']:.1f} core-h (builds {pr['build_core_h']:.1f}, X1 {pr['x1_core_h']:.1f})")
    _C().dump({**pr, "provenance": _C().provenance()}, os.path.join(PARTS, "p4_projection.json"))
    return 0


def _trim_set(s):
    keep = ("set", "signs", "angle_seed", "max_error", "n_columns", "n_columns_failing", "cached", "max_prune_bound",
            "rounding_bound", "global_phases", "core_s", "wall_s", "max_outside_weight_X5", "max_support")
    return {k: s[k] for k in keep if k in s}


def p4_case(pid, enc, Lx, uid, cs, jobs, cores) -> dict:
    import hc_assemble as HA_
    import hc_circuits as HCC
    import hc_evaluate as E
    import hc_units as U
    t0 = time.time()
    HCC._check_programs(cs)
    case = U.get_case(cs["task"], cs["case"])
    work = os.path.join(PARTS, "p4_work")
    E.CACHE_DIR, E.SCRATCH_DIR, E.QUEUE_DIR = (os.path.join(work, "x1_cache"), os.path.join(work, "scratch"),
                                               os.path.join(work, "queue"))
    with fresh_angles():
        expect_sets = {si: p4_angle_set(case, si)["_seed"] for si in range(U.MAX_SETS)}
        r = E.evaluate_program(HA_.MARKER, cs["task"], "full", cases=[case], assembly={case.key: HCC.spec_of(cs)},
                               jobs=jobs, cores=cores, heavy="run", use_cache=True,
                               log=lambda m: log(f"    [{pid}] {m}"))
    rows = r.get("cases") or []
    row = rows[0] if rows else None
    checks = {}
    if row is not None:
        x1 = row["checks"].get("X1", {})
        per = x1.get("per_set", [])
        seeds_ok = all((str(s["set"]).startswith("s") and s.get("angle_seed") is None)
                       or s.get("angle_seed") == expect_sets.get(s["set"]) for s in per)
        n_rand = len({s["set"] for s in per if not str(s["set"]).startswith("s")})
        frozen_same = {}
        for sk, sp in cs["sign_patterns"].items():
            got = (row.get("costs") or {}).get(sk, {})
            frozen_same[sk] = {k: got.get(k) == sp[k] for k in ("n_2q", "depth_2q", "n_1q", "skeleton_sha256")}
        checks = {"X1": {"max_error": x1.get("max_error"), "tolerance": E.TOL_X1, "complete": x1.get("complete"),
                         "pass": x1.get("pass"), "x1_status": row.get("x1_status"),
                         "per_set": [_trim_set(s) for s in per]},
                  "X2_skeleton": row["checks"].get("skeleton"), "X3_affine": row["checks"].get("affine"),
                  "X4_coverage": row.get("coverage"), "X5_max_outside_weight":
                      row["checks"].get("X5", {}).get("max_outside_weight"),
                  "gate_set": row["checks"].get("gate_set"), "wires": row["checks"].get("wires"),
                  "affine_in_start_angle": row["checks"].get("affine_in_start_angle"),
                  "fresh_seeds_used": seeds_ok, "n_random_sets": n_rand,
                  "same_as_frozen": frozen_same}
        ok = bool(r["valid"] and row["valid"] and x1.get("pass") and x1.get("complete")
                  and row.get("x1_status") == "full" and seeds_ok and n_rand >= P4_N_SETS
                  and all(all(v.values()) for v in frozen_same.values()))
    else:
        ok = False
    return {"id": pid, "encoding": enc, "lattice": f"2x{Lx}", "unit": uid, "case": case.key, "task": cs["task"],
            "status": "PASS" if ok else "FAIL", "valid": r["valid"], "reason": r["reason"],
            "message": (r.get("message") or "")[:800], "row_reason": None if row is None else row.get("reason"),
            "checks": checks, "tolerances": r.get("tolerances"), "zero_policy": r.get("zero_policy"),
            "interpretations_evaluator": r.get("interpretations"),
            "evaluation": {k: r.get(k) for k in ("core_s", "wall_s", "build_wall_s", "x1_wall_s", "n_build_jobs",
                                                  "build_worker_s", "jobs", "cores")},
            "x1_units": r.get("x1_units"), "wall_s": time.time() - t0}


P4_SUBSET_RULE = ("owner decision 2026-12-15: every 2x3 unit case of both encodings (U1-U4, all sign patterns) plus, "
                  "at 2x4, per encoding the U1 case and the U4 case with the smallest projected core-h in "
                  "verify_parts/p4_projection.json (the selection rule of P6)")
P4_SUBSET_LIMIT_CORE_H = 40.0           # owner decision 2026-12-15: stop and report above this (corrected projection)


def p4_subset(pr=None) -> dict:
    """The owner's P4 subset (P4_SUBSET_RULE), from the record-based projection."""
    pr = pr or p4_projection()
    by = {r["id"]: r for r in pr["per_case"]}
    ids, picks = [], {}
    for pid, enc, Lx, uid, cs in frozen_cases():
        if Lx == 3:
            ids.append(pid)
    for enc in sorted({c[1] for c in frozen_cases()}):
        for unit in ("U1", "U4"):
            cand = [c for c in frozen_cases() if c[1] == enc and c[2] == 4 and c[4]["unit"] == unit]
            best = min(cand, key=lambda c: (by[c[0]]["core_s"], c[0]))
            picks[f"{enc} 2x4 {unit}"] = best[0]
            ids.append(best[0])
    return {"rule": P4_SUBSET_RULE, "cases": ids, "picks_2x4": picks,
            "projected_core_h": sum(by[i]["core_s"] for i in ids) / 3600.0}


def cmd_p4(args):
    cases = frozen_cases()
    if args.subset:
        if args.cases:
            raise ValueError("--subset and --cases are exclusive")
        args.cases = p4_subset()["cases"]
    if args.cases:
        cases = [c for c in cases if c[0] in args.cases]
        miss = sorted(set(args.cases) - {c[0] for c in cases})
        if miss:
            raise KeyError(f"unknown case ids {miss}")
    todo = [c for c in cases if not part_done("p4", c[0])]
    pr = p4_projection()
    by = {r["id"]: r for r in pr["per_case"]}
    proj_todo = sum(by[c[0]]["core_s"] for c in todo) / 3600.0
    log(f"p4: {len(cases)} cases, {len(todo)} to do, projected {proj_todo:.2f} core-h (all 64: "
        f"{pr['total_core_h']:.1f})")
    if args.max_core_h is not None and proj_todo > args.max_core_h:
        log(f"p4: projection {proj_todo:.2f} core-h exceeds --max-core-h {args.max_core_h}; nothing run")
        return 3
    cores = args.cores or sorted(os.sched_getaffinity(0))
    for pid, enc, Lx, uid, cs in todo:
        log(f"p4 {pid}: start (projected {by[pid]['core_s'] / 3600:.3f} core-h)")
        res = p4_case(pid, enc, Lx, uid, cs, args.jobs, cores)
        res["projected_core_s"] = by[pid]["core_s"]
        res["provenance"] = _C().provenance(p4_seed_base=P4_SEED_BASE, p4_n_sets=P4_N_SETS)
        _C().dump(res, part_path("p4", pid))
        ev = res["evaluation"]
        log(f"p4 {pid}: {res['status']} ({res['reason']}) core {ev['core_s'] / 3600:.3f} h vs projected "
            f"{by[pid]['core_s'] / 3600:.3f} h, wall {ev['wall_s']:.0f} s")
    return 0


# ================================================================================================ merge
def _load_parts(kind):
    C = _C()
    d = os.path.join(PARTS, kind)
    if not os.path.isdir(d):
        return {}
    return {f[:-5]: C.load(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith(".json")}


def _worst(rows, key):
    rows = [r for r in rows if r.get(key) is not None]
    return max(rows, key=lambda r: r[key]) if rows else None


def cmd_merge(args):
    import h_verify_circuits as HV
    import hc_evaluate as E
    C = _C()
    t0 = time.time()
    units = phys_units()
    phys = _load_parts("phys")
    got = [phys[u["id"]] for u in units if u["id"] in phys and phys[u["id"]].get("status") in ("PASS", "FAIL")]
    missing = [u["id"] for u in units if u["id"] not in {g["id"] for g in got}]
    errors = {k: v.get("error") for k, v in phys.items() if v.get("status") == "ERROR"}

    def st(passes, complete):
        return "PASS" if (complete and passes) else ("FAIL" if not passes else "INCOMPLETE")

    p1rows = [{"id": g["id"], "v": g["P1"]["one_minus_weight_conservative"], "B": g["P1"]["B"],
               "lattice": f"2x{g['Lx']}"} for g in got]
    w1 = _worst(p1rows, "v")
    P1 = {"rule": f"1 - w_lb <= {P1_TOL}, w_lb = (sqrt(w) - B)^2, every frozen U3/U4 circuit at the H2 angles",
          "n": len(got), "n_expected": len(units), "worst": w1, "status": st(all(g["P1"]["pass"] for g in got),
                                                                          not missing)}
    p2rows = [{"id": g["id"], "lattice": f"2x{g['Lx']}", **{k: g["P2"][k] for k in (
        "dE_measured", "dE_bound", "dE_total", "dE_bound_crude_v8", "dF0_measured", "dF0_bound", "dF0_total",
        "state_overlap_hc_h3")}} for g in got]
    bound_blocked = [r["id"] for r, g in zip(p2rows, got) if g["P2"]["bound_part_exceeds"] and g["Lx"] == 4]
    P2 = {"rule": f"|E_hc - E_h3| + bound <= {P2_TOL} and |F0_hc - F0_h3| + bound <= {P2_TOL} (bounds: module "
                  f"docstring); crude V8-form energy bound recorded beside",
          "n": len(got), "worst_dE_total": _worst(p2rows, "dE_total"), "worst_dF0_total": _worst(p2rows, "dF0_total"),
          "worst_dE_measured": _worst(p2rows, "dE_measured"), "worst_dE_bound": _worst(p2rows, "dE_bound"),
          "worst_dF0_bound": _worst(p2rows, "dF0_bound"), "worst_dE_bound_crude_v8": _worst(p2rows,
                                                                                            "dE_bound_crude_v8"),
          "min_state_overlap": min((r["state_overlap_hc_h3"] for r in p2rows), default=None),
          "bound_part_exceeds_at_2x4": bound_blocked,
          "status": ("BLOCKED" if bound_blocked else st(all(g["P2"]["pass"] for g in got), not missing))}
    sel = v8_selection()
    p3rows = [{"id": g["id"], **{k: g["P3"][k] for k in ("one_minus_weight_conservative",
                                                         "one_minus_fidelity_conservative", "abs_dE_conservative")},
               "v8_selection": sel.get((g["Lx"], g["twoB"])) == (g["h2_case"], g["L"])} for g in got]
    P3 = {"rule": f"V8 (PLAN-H-vqe.md): 1 - w <= {HV.V8_WEIGHT_TOL}, 1 - fidelity(engine state) <= {HV.V8_FID_TOL}, "
                  f"|E - E_engine| <= {HV.V8_E_TOL} (conservative, B = prune + rounding bound), every P1 circuit",
          "n": len(got), "v8_selection": [r["id"] for r in p3rows if r["v8_selection"]],
          "worst_weight": _worst(p3rows, "one_minus_weight_conservative"),
          "worst_fidelity": _worst(p3rows, "one_minus_fidelity_conservative"),
          "worst_energy": _worst(p3rows, "abs_dE_conservative"),
          "tolerances": {"weight": HV.V8_WEIGHT_TOL, "fidelity": HV.V8_FID_TOL, "energy": HV.V8_E_TOL},
          "status": st(all(g["P3"]["pass"] for g in got), not missing)}
    # P4
    cases = frozen_cases()
    p4 = _load_parts("p4")
    p4got = [p4[c[0]] for c in cases if c[0] in p4]
    p4miss = [c[0] for c in cases if c[0] not in p4]
    pj = os.path.join(PARTS, "p4_projection.json")
    proj = C.load(pj) if os.path.exists(pj) else None
    meas = [{"id": r["id"], "core_s": r["evaluation"]["core_s"], "projected_core_s": r.get("projected_core_s")}
            for r in p4got]
    ratio = (sum(m["core_s"] for m in meas) / sum(m["projected_core_s"] for m in meas)) if meas else None
    x1rows = [{"id": r["id"], "max_error": r["checks"].get("X1", {}).get("max_error")} for r in p4got]
    fr = C.load(os.path.join(PARTS, "p4_freshness.json")) if os.path.exists(os.path.join(PARTS,
                                                                                         "p4_freshness.json")) else None
    P4 = {"rule": "hc_evaluate.evaluate_program full mode on the frozen assembly spec, fresh angle sets "
                  f"(P4 seed rule), tolerances X1 {E.TOL_X1}, X3 {E.TOL_X3}, X4 cover {E.COVER_MIN}",
          "n": len(p4got), "n_expected": len(cases), "missing": p4miss,
          "failed": [r["id"] for r in p4got if r["status"] != "PASS"],
          "worst_X1": _worst(x1rows, "max_error"),
          "max_X5": max((r["checks"].get("X5_max_outside_weight") or 0.0 for r in p4got), default=None),
          "seed_rule": None if fr is None else fr["rule"], "freshness_pass": None if fr is None else fr["pass"],
          "measured_vs_projected": meas, "measured_over_projected": ratio,
          "projection_total_core_h": None if proj is None else proj["total_core_h"],
          "projection_scaled_by_measured_core_h": (None if (proj is None or ratio is None)
                                                   else proj["total_core_h"] * ratio),
          "status": st(all(r["status"] == "PASS" for r in p4got) and (fr is None or fr["pass"]),
                       not p4miss and fr is not None)}
    scaled = P4["projection_scaled_by_measured_core_h"]
    if P4["status"] == "INCOMPLETE" and scaled is not None and scaled > P4_PROJECTION_LIMIT_CORE_H:
        P4["status"] = "BLOCKED"
        P4["blocked_reason"] = (f"{len(p4miss)} of {len(cases)} cases not run: the projected cost of all cases "
                                f"({scaled:.1f} core-h, record-based projection x measured/projected ratio of the "
                                f"cases run) exceeds the {P4_PROJECTION_LIMIT_CORE_H:g} core-h limit of the HC8 "
                                f"brief; capacity decision for the planner / owner (plan Amendment A1.6 HC-D12)")
    p5 = _load_parts("p5")
    groups = [f"{g[0]}_2x{g[1]}_{g[2]}" for g in p5_groups()]
    p5miss = [g for g in groups if g not in p5]
    p5bad = [(g, c["id"], c["ir_n_2q"], c["native"]["n_zz"]) for g, r in p5.items() for c in r["circuits"]
             if not c["equal"]]
    P5 = {"rule": f"native ZZ count (compile_native {NATIVE_DEVICE}, level {NATIVE_LEVEL}) == IR n_2q, exact",
          "n_circuits": sum(r["n_circuits"] for r in p5.values()), "n_equal": sum(r["n_equal"] for r in p5.values()),
          "missing_groups": p5miss, "mismatches": p5bad[:20],
          "versions": next(iter(p5.values()))["versions"] if p5 else None,
          "status": st(not p5bad and all(r["status"] == "PASS" for r in p5.values()), not p5miss)}
    sb = p4_subset(proj) if proj is not None else p4_subset()
    sb_got = [p4[i] for i in sb["cases"] if i in p4]
    sb_miss = [i for i in sb["cases"] if i not in p4]
    sb_ok = (not sb_miss and all(p4[i]["status"] == "PASS" for i in sb["cases"]) and fr is not None and fr["pass"])
    P4["p4_subset"] = {"rule": sb["rule"], "picks_2x4": sb["picks_2x4"], "cases": sb["cases"],
                       "n_cases": len(sb["cases"]), "cases_run": [r["id"] for r in sb_got],
                       "cases_failed": [r["id"] for r in sb_got if r["status"] != "PASS"],
                       "subset_missing": sb_miss,
                       "not_run": [c[0] for c in cases if c[0] not in p4],
                       "core_h": sum(r["evaluation"]["core_s"] or 0.0 for r in sb_got) / 3600.0,
                       "projected_core_h": sb["projected_core_h"],
                       "worst_X1": _worst([{"id": r["id"], "max_error": r["checks"]["X1"]["max_error"]}
                                           for r in sb_got], "max_error"),
                       "full_P4_status": P4["status"]}
    if P4["status"] != "FAIL" and sb_ok:
        P4["status"] = "PASS (subset)"
    checks = {"P1": P1, "P2": P2, "P3": P3, "P4": P4, "P5": P5}
    sts = [v["status"] for v in checks.values()]
    if all(s == "PASS" for s in sts):
        status = "PASS"
    elif P4["status"] == "PASS (subset)" and all(checks[k]["status"] == "PASS" for k in ("P1", "P2", "P3", "P5")):
        status = "PASS (P1-P3 and P5 PASS; P4 PASS on the owner's subset only, full P4 not run)"
    else:
        status = ("FAIL" if "FAIL" in sts else "BLOCKED" if "BLOCKED" in sts else "INCOMPLETE")
    core = (sum(g.get("core_s") or 0.0 for g in phys.values()) + sum(r["evaluation"]["core_s"] or 0.0 for r in p4got)
            + sum(r.get("core_s") or 0.0 for r in p5.values()))
    fz = C.load(FREEZE)
    out = {"what": "HC8 physics checks P1-P5 of the frozen family hc_v1 (PLAN-HC-vqe-compression.md section 4, "
                   "section 7 row HC8)",
           "status": status, "checks": checks, "missing_phys": missing, "phys_errors": errors,
           "family": {"name": "hc_v1", "freeze": "results/hc/frozen/freeze.json", "freeze_status": fz["status"],
                      "freeze_commit": fz["provenance"]["git"]["commit"],
                      "headers": {k: v.get("header_sha256") for k, v in fz["folders"].items()}},
           "tolerances": {"P1": P1_TOL, "P2": P2_TOL, "P3": P3["tolerances"],
                          "P4": {"X1": E.TOL_X1, "X3": E.TOL_X3, "X4_cover": E.COVER_MIN, "X4_zero": E.ZERO_MAX},
                          "P5": "exact"},
           "seeds": {"P4": None if fr is None else {k: fr[k] for k in ("rule", "seed_base", "pass",
                                                                         "seed_collisions", "scalar_coincidences",
                                                                         "per_case_min_linf_worst",
                                                                         "per_case_derived_min_rel_linf_worst")},
                     "angles_P1_P3": "H2 best_x (results/h/noiseless), no random numbers"},
           "simulation": {"tau": HV.V8_TAU, "every": HV.V8_EVERY, "engine": "skqd.sparse_sim via "
                          "h_circuits.simulate_pruned; bound B = certified prune + rounding (hc_evaluate)"},
           "P2_bound_pending_signoff": {
               "used": "per circuit 2 sigma delta + rho delta^2 (energy), (2 |<g|bhat>| + delta) delta (F0); "
                       "delta = 2 B / ||Pv||, sigma = ||(H - E) bhat||, rho = ||H - E I||_inf",
               "alongside": "crude V8-style energy bound 4 ||H||_inf B / (||Pv|| - B) (dE_bound_crude_v8)",
               "worst_dE_bound_used": (P2["worst_dE_bound"] or {}).get("dE_bound"),
               "worst_dE_bound_crude_v8": (P2["worst_dE_bound_crude_v8"] or {}).get("dE_bound_crude_v8"),
               "tolerance": P2_TOL, "tolerance_changed": False,
               "note": "P2 passes with the bound used; with the crude bound the bound part exceeds the tolerance "
                       "(2x3 and 2x4).  Pending the planner's sign-off (coordinator, 2026-12-15)."},
           "interpretations": [
               "P1-P3 are evaluated on every frozen start-exact circuit (U3 = U4 at L = 1, U4 at L = 2, 3; every "
               "sign pattern), not only on U4 at L = 2, 3",
               "P2 energy bound: 2 sigma delta + rho delta^2 (first-order perturbation with the computed energy "
               "spread, rigorous); the cruder V8 form is recorded as dE_bound_crude_v8",
               "P3 is judged on every P1 circuit (a superset of V8's selection) with B including the rounding bound",
               "P4 fresh sets: P4 seed rule; 5 random sets plus the evaluator's derived sets; X1 states at 2x4 are the "
               "evaluator's seeded states (unchanged)",
               "P5 on the 112 reference circuits and on every P1 circuit"],
           "core_hours": core / 3600.0,
           "provenance": C.provenance(wall_s_this_command=time.time() - t0)}
    C.dump(out, VERIFY)
    log(f"verify.json: {status}  " + "  ".join(f"{k} {v['status']}" for k, v in checks.items()))
    return 0 if status == "PASS" else 3 if status.startswith("PASS (") else 1


def _measured_ratio():
    p4 = _load_parts("p4")
    m = [r for r in p4.values() if r.get("projected_core_s")]
    return (sum(r["evaluation"]["core_s"] for r in m) / sum(r["projected_core_s"] for r in m)) if m else None, len(m)


def cmd_p4_subset_plan(args):
    sb = p4_subset()
    ratio, n = _measured_ratio()
    done = set(_load_parts("p4"))
    pr = {r["id"]: r for r in p4_projection()["per_case"]}
    todo = [i for i in sb["cases"] if i not in done]
    out = {**sb, "measured_over_projected": ratio, "n_cases_measured": n,
           "projected_core_h_corrected": sb["projected_core_h"] * ratio,
           "remaining_projected_core_h_corrected": sum(pr[i]["core_s"] for i in todo) / 3600.0 * ratio,
           "n_cases": len(sb["cases"]), "n_done": len(sb["cases"]) - len(todo), "limit_core_h": P4_SUBSET_LIMIT_CORE_H,
           "provenance": _C().provenance()}
    _C().dump(out, os.path.join(PARTS, "p4_subset_plan.json"))
    log(f"subset: {out['n_cases']} cases ({out['n_done']} done); projected {sb['projected_core_h']:.2f} core-h x "
        f"{ratio:.3f} = {out['projected_core_h_corrected']:.2f} core-h (remaining "
        f"{out['remaining_projected_core_h_corrected']:.2f}); 2x4 picks {sb['picks_2x4']}")
    return 0 if out["projected_core_h_corrected"] <= P4_SUBSET_LIMIT_CORE_H else 3


def cmd_freshness(args):
    fr = p4_freshness()
    fr["provenance"] = _C().provenance()
    _C().dump(fr, os.path.join(PARTS, "p4_freshness.json"))
    log(f"freshness: {'PASS' if fr['pass'] else 'FAIL'}; seed collisions {len(fr['seed_collisions'])}, scalar "
        f"coincidences {fr['scalar_coincidences']}, worst random-set min L-inf "
        f"{fr['per_case_min_linf_worst']['random_min_linf']:.3e}, worst derived-set min relative L-inf "
        f"{fr['per_case_derived_min_rel_linf_worst']['derived_min_rel_linf']:.3e}")
    return 0 if fr["pass"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("phys")
    a.add_argument("--workers", type=int, default=1)
    a.add_argument("--cores", type=int, nargs="*")
    a.add_argument("--only", nargs="*")
    a.add_argument("--reverse", action="store_true", help="cheapest first (a second run working from the other end)")
    a = sub.add_parser("p5")
    a.add_argument("--workers", type=int, default=1)
    a.add_argument("--kinds", nargs="*", choices=("reference", "h2_angles"))
    a.add_argument("--cores", type=int, nargs="*")
    sub.add_parser("p4-plan")
    sub.add_parser("p4-subset-plan")
    sub.add_parser("freshness")
    a = sub.add_parser("p4")
    a.add_argument("--cases", nargs="*")
    a.add_argument("--jobs", type=int, default=1)
    a.add_argument("--cores", type=int, nargs="*")
    a.add_argument("--max-core-h", type=float, default=P4_PROJECTION_LIMIT_CORE_H)
    a.add_argument("--subset", action="store_true", help="the owner's subset (P4_SUBSET_RULE)")
    sub.add_parser("merge")
    a = sub.add_parser("p5-worker")
    a.add_argument("inp")
    a.add_argument("out")
    args = ap.parse_args(argv)
    return {"phys": cmd_phys, "p5": cmd_p5, "p4-plan": cmd_p4_plan, "p4-subset-plan": cmd_p4_subset_plan, "freshness": cmd_freshness, "p4": cmd_p4,
            "merge": cmd_merge, "p5-worker": cmd_p5_worker}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
