"""Workstream H, step H3: verify the encoded HVA circuits (src/h_circuits.py) and record their two-qubit counts.

Plan in force: notes/PLAN-H-vqe.md, H3 row of section 6, check V8 of section 3.

Done-check (tolerances of the plan; changed only by the planner):
  T  each per-term circuit equals exp(-i theta H_gamma) on the valid states (codewords of the sector, ancillas 0) at
     5 seeded random angles, theta ~ U[-pi, pi]: all valid states of B=0 and B=1 at 2x3, 500 seeded random valid
     states per sector at 2x4; max |amplitude deviation| <= 1e-9 after removing ONE global phase that is common to
     every checked valid state of both sectors (a gate is defined up to a global phase, which no uncontrolled
     preparation can observe; the m7 spin-network hop programs carry a constant phase pi/4 or pi).  The
     phase-included deviation, the phase and its spread over the 5 angles are reported next to it.  Target: scipy.sparse.linalg.expm_multiply on the sector block of the package term
     (independent of the projector code of src/h_ansatz.py).
     How the circuit output is computed: the term circuit acts only on its qubit set S, so its output on a valid state
     c is (U_S |c & S>) (x) |c outside S>.  Each distinct pattern c & S is simulated once (skqd.sparse_sim, exact, no
     truncation) and lifted to every valid state; 3 states per (term, angle, sector) are also simulated directly on
     the full register and must agree with the lifted output to 1e-13 (cross-check).
  S  the B=1 start-state circuit equals the encoded start vector to 1e-12 (every sign pattern; a = the V4 optimum of
     every fixed-symmetry case and 5 seeded random a ~ U[-pi, pi]); B=0 vacuum and single-reference starts likewise.
  V8 for each (lattice, sector) the V4 case at L* (results/h/noiseless/summary.json, read at run time) is built in each
     encoding with the stored best angles, simulated without noise: weight on the valid states of the sector
     >= 1 - 1e-10, fidelity with h_ansatz.Ansatz.state >= 1 - 1e-9, energy equal to 1e-9.  dupflux is run with the
     family's finishing pass (the circuit used downstream) and without it.  Simulation: skqd.sparse_sim with the
     campaign engine's certified pruning scheme (|a| < 1e-14 removed every 32 gates, the engine uses 1e-12; bound B >= ||v - u||_2 on
     the computed v against the exact u); the pass/fail uses conservative values: weight >= (sqrt(w_v) - B)^2,
     fidelity >= (|<psi|v>| - B)^2 / (||v|| + B)^2, |E_u - E_v| <= 4 ||H||_inf B / (||v|| - B) added to the
     difference (unit vectors: |<a|H|a> - <b|H|b>| <= 2 ||H|| ||a - b||; normalising doubles the distance).  At 2x3
     the primary circuit is also simulated without any pruning (exact reference).
  counts: per-term two-qubit counts at the 5 angles (and their skeleton hashes, which must not depend on the angle),
     per-layer counts of HPD / HD / PKG, start circuits, and the tied HPD L-layer circuit at L = 1..6.

Sub-commands:  all [--workers N] [--only-lattice 3|4] [--encodings dupflux,spinnet]  |  unit <unit id>  |  merge
Units are written to results/h/circuits/parts/<unit>.json (atomic); a rerun skips finished units.
Run (desktop rule): OMP/OPENBLAS/MKL_NUM_THREADS=1, cores 15-17, inside a capped user scope:
  systemd-run --user --scope --unit=skqd-h3-verify -p MemoryMax=6G -p MemorySwapMax=0 -p OOMPolicy=continue \\
      taskset -c 15-17 python -u scripts/h_verify_circuits.py all --workers 3
Exit code 0 only when verify.json has status PASS.  A per-term circuit that is not exact at a free angle, or a V8
failure, writes results/h/BLOCKED.json (plan section 6, escalation) and stops there.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import numpy as np                                             # noqa: E402
import scipy.sparse as sp                                      # noqa: E402
import scipy.sparse.linalg as spl                              # noqa: E402

import h_ansatz as HA                                          # noqa: E402
import h_circuits as HC                                        # noqa: E402

OUTD = os.environ.get("H_CIRCUITS_OUTD", os.path.join(STUDY, "results", "h", "circuits"))   # override: smoke tests
PARTS = os.path.join(OUTD, "parts")
VERIFY = os.path.join(OUTD, "verify.json")
COUNTS = os.path.join(OUTD, "gate_counts.json")
NOISELESS = os.path.join(STUDY, "results", "h", "noiseless")
BLOCKED = os.path.join(STUDY, "results", "h", "BLOCKED.json")

# tolerances of PLAN-H-vqe.md (H3 row of section 6 and V8 of section 3)
TERM_TOL = 1e-9
START_TOL = 1e-12
V8_WEIGHT_TOL = 1e-10
V8_FID_TOL = 1e-9
V8_E_TOL = 1e-9
CROSS_TOL = 1e-13               # lifted vs direct full-register simulation (same arithmetic; a consistency check)
V8_EVERY = 32                   # pruning interval of the campaign engine (traj_sparse: every 32 gates)

N_ANGLES = 5


def _engine_tau():
    """The campaign engine's pruning threshold, read (not typed) from traj_sparse (recorded for comparison)."""
    p = os.path.join(HC.C2X4, "noise", "src")
    if p not in sys.path:
        sys.path.insert(0, p)
    import traj_sparse
    return float(traj_sparse.TAU)


# V8 pruning threshold: a parameter of this verifier's simulation, not a plan tolerance.  100 times below the
# engine's TAU so that the certified bound B (and with it the conservative energy margin 4 ||H|| B) stays far below
# the V8 tolerances; still above the round-off residues (~1e-16) that otherwise fill the whole register.
V8_TAU = 1e-14
ENGINE_TAU = _engine_tau()
N_STATES_2X4 = 500
N_CROSS = 3
LMAX_COUNTS = 6
SEED_ANGLES = HA.SEED_BASE + 3_000_000          # + 100000 Lx + 1000 term index
SEED_STATES = HA.SEED_BASE + 3_500_000          # + 100000 Lx + 10000 twoB
SEED_START_A = HA.SEED_BASE + 3_700_000         # + 100000 Lx
SEED_COUNTS = HA.SEED_BASE + 3_900_000          # + 100000 Lx


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def peak_rss_mib():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


# ------------------------------------------------------------------------------------------------ shared inputs
_SEC = {}


def sector(Lx, twoB):
    if (Lx, twoB) not in _SEC:
        _SEC[(Lx, twoB)] = HA.Sector(Lx, twoB, eig=False)
    return _SEC[(Lx, twoB)]


def term_names(Lx):
    return list(sector(Lx, 0).names)


def term_angles(Lx, name):
    i = term_names(Lx).index(name)
    seed = SEED_ANGLES + 100000 * Lx + 1000 * i
    return seed, np.random.default_rng(seed).uniform(-np.pi, np.pi, N_ANGLES)


def chosen_states(Lx, twoB):
    """Sector positions checked: all at 2x3; 500 seeded random (without replacement, sorted) at 2x4."""
    sec = sector(Lx, twoB)
    if Lx == 3:
        return None, np.arange(sec.dim)
    seed = SEED_STATES + 100000 * Lx + 10000 * twoB
    return seed, np.sort(np.random.default_rng(seed).choice(sec.dim, N_STATES_2X4, replace=False))


def lattices_and_encodings(args):
    lat = [3, 4] if args.only_lattice is None else [int(args.only_lattice)]
    enc = args.encodings.split(",")
    return lat, enc


def unit_list(lat, encs):
    units = []
    for Lx in lat:
        for enc in encs:
            for nm in term_names(Lx):
                units.append(f"term__{enc}__{Lx}__{nm}")
            units.append(f"start__{enc}__{Lx}")
            for twoB in (0, 2):
                units.append(f"v8__{enc}__{Lx}__{twoB}")
            units.append(f"counts__{enc}__{Lx}")
    # long units first (2x4 counts and terms), so the pool's tail is short
    return sorted(units, key=lambda u: (-int(u.split("__")[2]), 0 if u.startswith("counts") else 1, u))


def part_path(unit):
    return os.path.join(PARTS, unit + ".json")


# ------------------------------------------------------------------------------------------------ unit: per-term check
def unit_term(enc, Lx, name):
    t0 = time.time()
    b = HC.get_builder(enc, Lx)
    seed_a, angles = term_angles(Lx, name)
    per_angle = []
    for theta in angles:
        ta = time.time()
        ir = b.term_ir(name, theta)
        info = b.term_info(name, theta)
        S = HC.touched(ir)
        maskS = np.int64(sum(1 << q for q in S))
        rec = {"theta": float(theta), "n_2q": HC.n2q(ir), "n_gates": len(ir), "gate_hist": HC.gate_hist(ir),
               "skeleton_sha256": HC.skeleton_sha256(ir), "touched_qubits": S, "builder_info": info, "sectors": {}}
        pairs = []                                                  # (sector key, out_idx, out_amp, exp_idx, exp_amp)
        ovl = 0.0 + 0.0j
        for twoB in (0, 2):
            sec = sector(Lx, twoB)
            seed_s, cols = chosen_states(Lx, twoB)
            G = sec.full_groups[name][sec.idx][:, sec.idx].tocsc().astype(complex)
            B = sp.csc_matrix((np.ones(len(cols), complex), (cols, np.arange(len(cols)))), shape=(sec.dim, len(cols)))
            W = np.asarray(spl.expm_multiply(-1j * float(theta) * G, B.toarray()))
            keys_sec = b.codes[sec.idx]
            codes_j = keys_sec[cols]
            pats = codes_j & maskS
            upat, inv = np.unique(pats, return_inverse=True)
            sims = [HC.simulate(ir, b.n_wires, int(p)) for p in upat]
            dev = 0.0
            sk = f"B={twoB // 2}"
            outs = []
            for jj in range(len(cols)):
                idx, amp = sims[inv[jj]]
                out_idx = idx | (codes_j[jj] & ~maskS)
                w = W[:, jj]
                nz = np.flatnonzero(w)
                dev = max(dev, HC.sparse_diff(out_idx, amp, keys_sec[nz], w[nz]))
                ovl += np.vdot(w[nz], HC.amplitudes_on(*_sorted(out_idx, amp), keys_sec[nz]))
                outs.append((out_idx, amp))
                pairs.append((sk, out_idx, amp, keys_sec[nz], w[nz]))
            rng = np.random.default_rng(seed_a + 7 + twoB)
            cross = 0.0
            for jj in rng.choice(len(cols), N_CROSS, replace=False):
                di, da = HC.simulate(ir, b.n_wires, int(codes_j[jj]))
                cross = max(cross, HC.sparse_diff(di, da, outs[jj][0], outs[jj][1]))
            rec["sectors"][sk] = {
                "n_states_checked": int(len(cols)), "states_seed": seed_s, "sector_dim": int(sec.dim),
                "n_distinct_local_patterns": int(len(upat)), "max_dev_phase_included": dev,
                "cross_check_direct_vs_lifted": cross, "cross_check_seed": int(seed_a + 7 + twoB)}
        # ONE global phase for every checked valid state of both sectors (a gate is defined up to a global phase;
        # the phase-included deviation is kept next to it)
        phase = float(np.angle(ovl))
        rot = np.exp(-1j * phase)
        for sk in rec["sectors"]:
            rec["sectors"][sk]["max_dev"] = max(HC.sparse_diff(oi, oa * rot, ei, ea)
                                                for k, oi, oa, ei, ea in pairs if k == sk)
        rec["global_phase"] = phase
        rec["global_phase_over_pi"] = phase / np.pi
        rec["max_dev"] = max(v["max_dev"] for v in rec["sectors"].values())
        rec["max_dev_phase_included"] = max(v["max_dev_phase_included"] for v in rec["sectors"].values())
        rec["cross_check_max"] = max(v["cross_check_direct_vs_lifted"] for v in rec["sectors"].values())
        rec["wall_s"] = time.time() - ta
        per_angle.append(rec)
    ph = np.array([r["global_phase"] for r in per_angle])
    out = {"unit": f"term__{enc}__{Lx}__{name}", "encoding": enc, "lattice": f"2x{Lx}", "term": name,
           "angles_seed": seed_a, "angle_distribution": "uniform [-pi, pi]", "per_angle": per_angle,
           "max_dev": max(r["max_dev"] for r in per_angle),
           "max_dev_phase_included": max(r["max_dev_phase_included"] for r in per_angle),
           "global_phase_over_pi": [float(v) for v in ph / np.pi],
           "global_phase_spread_over_angles": float(np.max(np.abs(np.angle(np.exp(1j * (ph - ph[0])))))),
           "cross_check_max": max(r["cross_check_max"] for r in per_angle),
           "n_2q_set": sorted({r["n_2q"] for r in per_angle}),
           "skeleton_constant": len({r["skeleton_sha256"] for r in per_angle}) == 1,
           "builder": b.describe(), "wall_s": time.time() - t0, "peak_rss_MiB": peak_rss_mib()}
    out["phase_included_pass"] = bool(out["max_dev_phase_included"] <= TERM_TOL)
    out["status"] = "PASS" if (out["max_dev"] <= TERM_TOL and out["cross_check_max"] <= CROSS_TOL) else "FAIL"
    return out


def _sorted(idx, amp):
    o = np.argsort(idx, kind="stable")
    return idx[o], amp[o]


# ------------------------------------------------------------------------------------------------ unit: start states
def v4_choice():
    with open(os.path.join(NOISELESS, "summary.json")) as fh:
        s = json.load(fh)
    out = {}
    for key, v in s["checks"]["V4"]["per_sector"].items():
        Ls = v.get("L_star")
        if Ls is None:
            continue
        out[key] = {"L_star": int(Ls), "case": v["case_per_L"][str(Ls)], "V4_status": v["status"]}
    return out, {"summary_utc": s["provenance"]["utc"], "summary_status": s["status"],
                 "summary_git": s["provenance"]["git"]}


def load_case(stem):
    with open(os.path.join(NOISELESS, stem + ".json")) as fh:
        return json.load(fh)


def start_of(sec, spec_start):
    import h_noiseless as HN                                    # the H2 driver's own start constructor
    return HN.start_of(sec, spec_start)


def unit_start(enc, Lx):
    t0 = time.time()
    b = HC.get_builder(enc, Lx)
    recs = []
    for twoB, spec in [(0, ["vac"]), (2, ["ref", sector(Lx, 2).refs[0]])]:
        sec = sector(Lx, twoB)
        st = start_of(sec, spec)
        ir, info = HC.start_ir(b, sec, st, [])
        recs.append(_start_check(b, sec, st, [], ir, info, f"{spec[0]}", None))
    sec = sector(Lx, 2)
    n_pairs = sum(1 for o in sec.b1_pairs() if len(o) == 2)
    seed = SEED_START_A + 100000 * Lx
    rand_a = np.random.default_rng(seed).uniform(-np.pi, np.pi, 5)
    opt_a = {}
    for f in sorted(os.listdir(NOISELESS)):
        if f.startswith(f"2x{Lx}_B1s") and f.endswith("_HPD_tied.json"):
            c = load_case(f[:-5])
            for L, lev in c["levels"].items():
                opt_a.setdefault(tuple(c["start"]["signs"]), []).append((f[:-5], int(L), float(lev["best_x"][-1])))
    skels = set()
    for signs in [tuple(s) for s in np.array(np.meshgrid(*[[1, -1]] * n_pairs)).T.reshape(-1, n_pairs).tolist()]:
        st = sec.sym_start(signs)
        a_list = [("random", None, float(a)) for a in rand_a] + [("optimum", f"{s} L={L}", a)
                                                               for s, L, a in opt_a.get(signs, [])]
        for kind, src, a in a_list:
            ir, info = HC.start_ir(b, sec, st, [a])
            r = _start_check(b, sec, st, [a], ir, info, f"sym{list(signs)} {kind}", src)
            skels.add(info["skeleton_sha256"])
            recs.append(r)
    out = {"unit": f"start__{enc}__{Lx}", "encoding": enc, "lattice": f"2x{Lx}", "random_a_seed": seed,
           "random_a_distribution": "uniform [-pi, pi]", "checks": recs,
           "max_dev": max(r["max_dev"] for r in recs),
           "sym_skeletons_distinct": len(skels), "wall_s": time.time() - t0, "peak_rss_MiB": peak_rss_mib()}
    out["status"] = "PASS" if out["max_dev"] <= START_TOL else "FAIL"
    return out


def _start_check(b, sec, st, extra, ir, info, label, src):
    vec, _ = st.vec(np.asarray(extra, float), sec.dim)
    nz = np.flatnonzero(vec)
    idx, amp = HC.simulate(ir, b.n_wires, 0)
    dev = HC.sparse_diff(idx, amp, b.codes[sec.idx][nz], vec[nz])
    return {"label": label, "source": src, "extra": [float(v) for v in extra], "n_2q": HC.n2q(ir), "n_gates": len(ir),
            "gate_hist": HC.gate_hist(ir), "skeleton_sha256": HC.skeleton_sha256(ir),
            "structure": {k: v for k, v in info.items() if k in ("steps", "final_string", "references", "reference",
                                                                  "kind")},
            "max_dev": dev}


# ------------------------------------------------------------------------------------------------ unit: V8
def unit_v8(enc, Lx, twoB):
    t0 = time.time()
    b = HC.get_builder(enc, Lx)
    choice, sinfo = v4_choice()
    key = f"2x{Lx} B={twoB // 2}"
    if key not in choice:
        return {"unit": f"v8__{enc}__{Lx}__{twoB}", "status": "NOT_AVAILABLE",
                "reason": f"summary.json has no V4 L_star for {key}", "summary": sinfo}
    ch = choice[key]
    c = load_case(ch["case"])
    lev = c["levels"][str(ch["L_star"])]
    sec = HA.Sector(Lx, twoB, eig=False)
    st = start_of(sec, c["spec"]["start"])
    ans = HA.Ansatz(sec, c["order"], c["mode"], ch["L_star"], st)
    x = np.asarray(lev["best_x"], float)
    psi = ans.state(x)
    E_eng = ans.energy(x)
    out = {"unit": f"v8__{enc}__{Lx}__{twoB}", "encoding": enc, "lattice": f"2x{Lx}", "sector": f"B={twoB // 2}",
           "v4_choice": ch, "noiseless_summary": sinfo, "case_file": f"results/h/noiseless/{ch['case']}.json",
           "order": c["order"], "mode": c["mode"], "start": st.describe(), "best_x": x.tolist(),
           "E_engine": E_eng, "E_stored": float(lev["E"]), "E_engine_minus_stored": E_eng - float(lev["E"]),
           "runs": {}}
    h_inf = float(abs(sec.H).sum(axis=1).max())                    # ||H||_inf >= ||H||_2 (Hermitian)
    out["H_inf_norm"] = h_inf
    out["pruning"] = {"tau": V8_TAU, "every": V8_EVERY, "engine_tau_for_comparison": ENGINE_TAU,
                      "note": "verifier parameter, not a plan tolerance; certified bound recorded per run"}
    runs = [(True, "pruned"), (False, "pruned")] if enc == "dupflux" else [(False, "pruned")]
    if Lx == 3:                                                     # exact (unpruned) reference of the primary circuit
        runs.append((enc == "dupflux", "exact"))
    for fin, sim in runs:
        tr = time.time()
        ir, info = HC.ansatz_ir(b, ans, x, finish=fin)
        if sim == "exact":
            idx, amp = HC.simulate(ir, b.n_wires, 0)
            bound, maxsup, events = 0.0, None, 0
        else:
            idx, amp, bound, maxsup, events = HC.simulate_pruned(ir, b.n_wires, V8_TAU, V8_EVERY)
        v, w = HC.sector_projection(b, sec, idx, amp)
        nrm = float(np.linalg.norm(v))
        npsi = float(np.linalg.norm(psi))
        ov = float(abs(np.vdot(psi, v)) / npsi)
        fid = ov ** 2 / nrm ** 2
        E_c = float(np.vdot(v, sec.H @ v).real / nrm ** 2)
        # conservative versions for the exact circuit state u, ||u - v|| <= bound (see module docstring)
        w_lb = max(0.0, np.sqrt(w) - bound) ** 2
        fid_lb = max(0.0, ov - bound) ** 2 / (nrm + bound) ** 2
        dE_ub = abs(E_c - E_eng) + (4.0 * h_inf * bound / (nrm - bound) if bound > 0 else 0.0)
        r = {"finished": fin, "simulation": sim, "circuit": info, "n_wires": b.n_wires,
             "final_support": int(len(idx)), "max_support": maxsup, "prune_events": events, "prune_bound": bound,
             "weight_valid": w, "one_minus_weight": 1.0 - w, "one_minus_weight_conservative": 1.0 - w_lb,
             "fidelity": fid, "one_minus_fidelity": 1.0 - fid, "one_minus_fidelity_conservative": 1.0 - fid_lb,
             "E_circuit": E_c, "E_circuit_minus_engine": E_c - E_eng, "abs_dE_conservative": dE_ub,
             "pass": bool(1.0 - w_lb <= V8_WEIGHT_TOL and 1.0 - fid_lb <= V8_FID_TOL and dE_ub <= V8_E_TOL),
             "wall_s": time.time() - tr}
        out["runs"][("finished" if fin else "raw") + "_" + sim] = r
    out["status"] = "PASS" if all(r["pass"] for r in out["runs"].values()) else "FAIL"
    out["wall_s"] = time.time() - t0
    out["peak_rss_MiB"] = peak_rss_mib()
    return out


# ------------------------------------------------------------------------------------------------ unit: counts
def unit_counts(enc, Lx):
    """Two-qubit counts per layer (HPD / HD / PKG, at one seeded random angle vector; the skeletons are angle
    independent, checked in the term units) and of the tied HPD L-layer circuit at L = 1..6 with each start."""
    t0 = time.time()
    b = HC.get_builder(enc, Lx)
    seed = SEED_COUNTS + 100000 * Lx
    rng = np.random.default_rng(seed)
    names = term_names(Lx)
    th = {nm: float(rng.uniform(-np.pi, np.pi)) for nm in names}
    term_irs = {nm: b.term_ir(nm, th[nm]) for nm in names}
    per_term = {nm: HC.n2q(term_irs[nm]) for nm in names}
    layers = {}
    sec0 = sector(Lx, 0)
    for order in HA.ORDERS:
        seq = sec0.layer(order)
        raw = [g for nm in seq for g in term_irs[nm]]
        layers[order] = {"terms": seq, "n_2q_raw": HC.n2q(raw), "n_2q_finished": HC.n2q(b.finish(raw)),
                         "by_kind_raw": {k: sum(per_term[nm] for nm in seq if _kind(nm) == k)
                                         for k in ("diag", "hop", "plaq")}}
    circuits = {}
    for twoB, spec in [(0, ["vac"]), (2, ["sym", [1] * sum(1 for o in sector(Lx, 2).b1_pairs() if len(o) == 2)])]:
        sec = sector(Lx, twoB)
        st = start_of(sec, spec)
        for order in ("HPD", "HD"):
            for L in range(1, LMAX_COUNTS + 1):
                ans = HA.Ansatz(sec, order, "tied", L, st)
                x = np.concatenate([rng.uniform(-np.pi, np.pi, ans.n_angles), st.default_extra()])
                ir, info = HC.ansatz_ir(b, ans, x, finish=True)
                circuits[f"B={twoB // 2} {order} tied L={L}"] = {
                    "start_n_2q": info["start_n_2q"], "n_2q_raw": info["total_n_2q_raw"],
                    "n_2q_finished": info["total_n_2q"], "n_gates_finished": info["n_gates"],
                    "skeleton_sha256": info["skeleton_sha256"]}
    out = {"unit": f"counts__{enc}__{Lx}", "encoding": enc, "lattice": f"2x{Lx}", "angles_seed": seed,
           "per_term_n_2q": per_term, "layers": layers, "ansatz_circuits": circuits, "builder": b.describe(),
           "wall_s": time.time() - t0, "peak_rss_MiB": peak_rss_mib(), "status": "DONE"}
    return out


def _kind(nm):
    return "diag" if nm == "diag" else ("hop" if nm.startswith("hop") else "plaq")


# ------------------------------------------------------------------------------------------------ driver
def run_unit(unit):
    p = part_path(unit)
    if os.path.exists(p):
        return unit, "skipped (exists)"
    parts = unit.split("__")
    kind, enc, Lx = parts[0], parts[1], int(parts[2])
    t0 = time.time()
    if kind == "term":
        r = unit_term(enc, Lx, parts[3])
    elif kind == "start":
        r = unit_start(enc, Lx)
    elif kind == "v8":
        r = unit_v8(enc, Lx, int(parts[3]))
    elif kind == "counts":
        r = unit_counts(enc, Lx)
    else:
        raise ValueError(unit)
    r["c2x4_cache"] = HC.c2x4_cache_report()
    r["provenance"] = HA.provenance(unit=unit, unit_wall_s=time.time() - t0)
    if r.get("status") != "NOT_AVAILABLE":
        HA.dump(r, p)
    return unit, f"{r.get('status')} max_dev={r.get('max_dev', '-')} wall={time.time() - t0:.1f}s"


def merge(lat, encs, t_start=None):
    units = unit_list(lat, encs)
    have = {u: json.load(open(part_path(u))) for u in units if os.path.exists(part_path(u))}
    missing = [u for u in units if u not in have]
    terms = {u: r for u, r in have.items() if u.startswith("term")}
    starts = {u: r for u, r in have.items() if u.startswith("start")}
    v8 = {u: r for u, r in have.items() if u.startswith("v8")}
    cnt = {u: r for u, r in have.items() if u.startswith("counts")}

    def agg(rs, key):
        return max((r[key] for r in rs.values()), default=None)

    checks = {
        "T_term_exactness": {"rule": f"max deviation <= {TERM_TOL} after removing ONE global phase common to every "
                                     "checked valid state of both sectors; 5 angles U[-pi,pi]; all valid states (2x3) / "
                                     "500 per sector (2x4).  The phase-included deviation and the phase are reported.",
                             "max_dev": agg(terms, "max_dev"), "cross_check_max": agg(terms, "cross_check_max"),
                             "max_dev_phase_included": agg(terms, "max_dev_phase_included"),
                             "units_with_nonzero_global_phase": sorted(u for u, r in terms.items()
                                                                       if not r["phase_included_pass"]),
                             "per_unit": {u: {"max_dev": r["max_dev"], "status": r["status"],
                                              "max_dev_phase_included": r["max_dev_phase_included"],
                                              "global_phase_over_pi": r["global_phase_over_pi"],
                                              "global_phase_spread_over_angles": r["global_phase_spread_over_angles"],
                                              "n_2q_set": r["n_2q_set"], "skeleton_constant": r["skeleton_constant"]}
                                          for u, r in sorted(terms.items())},
                             "status": "PASS" if terms and all(r["status"] == "PASS" for r in terms.values()) and
                             not any(u.startswith("term") for u in missing) else
                             ("FAIL" if any(r["status"] == "FAIL" for r in terms.values()) else "INCOMPLETE")},
        "S_start_state": {"rule": f"max deviation <= {START_TOL}", "max_dev": agg(starts, "max_dev"),
                          "per_unit": {u: {"max_dev": r["max_dev"], "status": r["status"],
                                           "n_checks": len(r["checks"])} for u, r in sorted(starts.items())},
                          "status": "PASS" if starts and all(r["status"] == "PASS" for r in starts.values()) and
                          not any(u.startswith("start") for u in missing) else
                          ("FAIL" if any(r["status"] == "FAIL" for r in starts.values()) else "INCOMPLETE")},
        "V8": {"rule": f"1 - weight <= {V8_WEIGHT_TOL}, 1 - fidelity <= {V8_FID_TOL}, |E_circ - E_engine| <= {V8_E_TOL}",
               "per_unit": {u: {"status": r["status"], "L_star": r["v4_choice"]["L_star"], "case": r["v4_choice"]["case"],
                                **{k: {"one_minus_weight": x["one_minus_weight"],
                                       "one_minus_weight_conservative": x["one_minus_weight_conservative"],
                                       "one_minus_fidelity": x["one_minus_fidelity"],
                                       "one_minus_fidelity_conservative": x["one_minus_fidelity_conservative"],
                                       "E_circuit_minus_engine": x["E_circuit_minus_engine"],
                                       "abs_dE_conservative": x["abs_dE_conservative"],
                                       "prune_bound": x["prune_bound"], "pass": x["pass"],
                                       "n_2q": x["circuit"]["total_n_2q"]} for k, x in r["runs"].items()}}
                            for u, r in sorted(v8.items())},
               "status": "PASS" if v8 and all(r["status"] == "PASS" for r in v8.values()) and
               not any(u.startswith("v8") for u in missing) else
               ("FAIL" if any(r["status"] == "FAIL" for r in v8.values()) else "INCOMPLETE")},
    }
    skel = {u: r["skeleton_constant"] for u, r in terms.items()}
    status = "PASS" if all(c["status"] == "PASS" for c in checks.values()) else (
        "FAIL" if any(c["status"] == "FAIL" for c in checks.values()) else "INCOMPLETE")
    core_h = sum(r["provenance"]["unit_wall_s"] for r in have.values()) / 3600.0
    ver = {"what": "H3 encoded-circuit verification (PLAN-H-vqe.md section 6 row H3, check V8 of section 3)",
           "status": status, "checks": checks, "missing_units": missing,
           "skeleton_angle_independent": {"all": all(skel.values()) if skel else None,
                                          "not_constant": sorted(u for u, v in skel.items() if not v)},
           "tolerances": {"term": TERM_TOL, "start": START_TOL, "v8_weight": V8_WEIGHT_TOL, "v8_fidelity": V8_FID_TOL,
                          "v8_energy": V8_E_TOL, "lifted_vs_direct": CROSS_TOL},
           "seeds": {"angles": f"{SEED_ANGLES} + 100000 Lx + 1000 term_index",
                     "states_2x4": f"{SEED_STATES} + 100000 Lx + 10000 twoB",
                     "start_a": f"{SEED_START_A} + 100000 Lx", "counts": f"{SEED_COUNTS} + 100000 Lx",
                     "cross_check": "angles seed + 7 + twoB"},
           "units_core_hours": core_h, "parts_dir": os.path.relpath(PARTS, STUDY),
           "provenance": HA.provenance(wall_s_this_command=(time.time() - t_start) if t_start else None)}
    HA.dump(ver, VERIFY)
    gc = {"what": "H3 two-qubit gate counts (IR two-qubit gates: cx, cz, cp, rzz) of the encoded HVA circuits",
          "per_cell": {}, "provenance": ver["provenance"]}
    for u, r in sorted(cnt.items()):
        enc, Lx = r["encoding"], r["lattice"]
        tunits = {k: v for k, v in terms.items() if v["encoding"] == enc and v["lattice"] == Lx}
        gc["per_cell"][f"{enc} {Lx}"] = {
            "builder": r["builder"],
            "per_term_n_2q": r["per_term_n_2q"],
            "per_term_n_2q_over_5_angles": {v["term"]: v["n_2q_set"] for v in tunits.values()},
            "per_term_skeleton_constant": {v["term"]: v["skeleton_constant"] for v in tunits.values()},
            "layers": r["layers"], "ansatz_circuits": r["ansatz_circuits"],
            "start_circuits_n_2q": sorted({(c["label"].replace(" random", "").replace(" optimum", ""), c["n_2q"])
                                           for s in starts.values()
                                           if s["encoding"] == enc and s["lattice"] == Lx for c in s["checks"]}),
            "counts_unit": os.path.relpath(part_path(u), STUDY)}
    HA.dump(gc, COUNTS)
    if checks["T_term_exactness"]["status"] == "FAIL" or checks["V8"]["status"] == "FAIL":
        bad_t = [u for u, r in terms.items() if r["status"] == "FAIL"]
        bad_v = [u for u, r in v8.items() if r["status"] == "FAIL"]
        HA.dump({"step": "H3", "plan": "notes/PLAN-H-vqe.md section 6 (escalation)",
                 "reason": ("per-term circuit not exact at a free angle" if bad_t else "") +
                           ("; " if bad_t and bad_v else "") + ("V8 failed" if bad_v else ""),
                 "failing_term_units": {u: terms[u]["max_dev"] for u in bad_t},
                 "failing_v8_units": bad_v, "verify_json": os.path.relpath(VERIFY, STUDY),
                 "provenance": HA.provenance()}, BLOCKED)
    return ver


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["all", "unit", "merge", "units"])
    ap.add_argument("unit", nargs="?")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--only-lattice", default=None)
    ap.add_argument("--encodings", default="dupflux,spinnet")
    a = ap.parse_args()
    os.makedirs(PARTS, exist_ok=True)
    t0 = time.time()
    lat, encs = lattices_and_encodings(a)
    if a.cmd == "units":
        print("\n".join(unit_list(lat, encs)))
        return 0
    if a.cmd == "unit":
        log(str(run_unit(a.unit)))
        return 0
    if a.cmd == "all":
        units = unit_list(lat, encs)
        ctx = mp.get_context("fork")
        with ctx.Pool(a.workers, maxtasksperchild=4) as pool:
            for u, msg in pool.imap_unordered(run_unit, units, chunksize=1):
                log(f"{u}: {msg}")
    ver = merge(lat, encs, t0)
    log(f"verify status {ver['status']}  " + "  ".join(f"{k}={v['status']}" for k, v in ver["checks"].items()) +
        f"  unit core-h {ver['units_core_hours']:.3f}")
    return 0 if ver["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
