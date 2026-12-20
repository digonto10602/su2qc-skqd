"""Which states make the two ends of the A1 bootstrap 95 % range (explain/results_2x3_2x4.html, test A1, rare-state block).

Owner's question (2026-12-15): "removing what states give me those numbers" -- which states does the replica at the lower
end, and the one at the upper end, of the A1 bootstrap range lack?

The A1 range is [2.5th, 97.5th percentile] of the replica energies E_R(S_b) - E_0, b = 0..B-1 (numpy.percentile, linear
interpolation, as scripts/f_physics.py summarize and explain/data/f2x4_tests.py summarize).  Replica b redraws the N_c
plan shots of every circuit c N_c times with replacement (f_common.bootstrap_supports, seed recorded in the physics
JSON); its support S_b = reference states + the distinct accepted states drawn.  Every replica draws from the recorded
shots, so S_b is a subset of the sample subspace S and E_R(S_b) = E_R(S minus M_b) with the missed set M_b = S \\ S_b.

This script, for each of the 12 A1 data sets (2x3 / 2x4, B = 0 / B = 1, noiseless / H2-2 / Helios-1):
  1. redraws ALL replica supports with the recorded seed (the A1 function, f_common.bootstrap_supports) and recomputes
     every replica energy with the A1 replica solver of the lattice (2x3: f_common.ritz_point, dense; 2x4:
     f2x4_tests.er0, skqd_shots.lowest_eig); checks: each equals the stored value to TOL_REPLICA, and numpy.percentile
     of the recomputed energies equals the stored ci95 to TOL_CI;
  2. for each end of the range: the two neighbouring sorted replicas numpy.percentile interpolates between (ranks,
     replica indices, energies, weight), and the nearest one;
  3. for every replica: M_b by count class (seen 1, 2, 3, 4-5, >5 times), the TOP_MISSED missed states with the largest
     dE (positions into rare_states.json states), totals (number, summed dE, summed Ritz and ground-state weight), the
     additive estimate sum_{s in M_b} dE(s) next to the true shift E_R(S_b) - E_R(S), and the share of the true shift
     that the TOP_K largest-dE missed states give additively;
  4. for the highlighted replicas (both interpolation neighbours of each end, the median replica): E_R after removing
     ONLY those TOP_K states from S (exact, not additive), the share of the true shift it gives;
  5. per count class: the mean fraction of the class a replica misses, next to the mean P_miss of the class.
dE, counts, weights and P_miss are read from explain/data/rare_states.json (written by explain/data/rare_states.py from
the same samples); the script checks that its own S equals the one in that file.

"Median replica" (my rule): the replica at sorted rank (B - 1) // 2 (the lower of the two middle ranks when B is even).
"Additive estimate" is my label for the first-order sum of single-state removal shifts (as in rare_states.py).

Commands (repository root):
    python explain/data/rare_ends.py                 # both lattices (two worker processes), then assemble
    python explain/data/rare_ends.py --worker 2x3    # one lattice -> explain/data/rare_ends_parts/<lat>.json
    python explain/data/rare_ends.py --assemble      # merge, run the checks -> explain/data/rare_ends.json
Read-only inputs: noisy_encodings_skqd_v1/** and explain/data/rare_states.json.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rare_states as RS  # noqa: E402  (Lat23, Lat24, provenance, dump, constants)

ROOT = RS.ROOT
PARTS = os.path.join(HERE, "rare_ends_parts")
OUT = os.path.join(HERE, "rare_ends.json")
RARE = os.path.join(HERE, "rare_states.json")
CLASSES = (("1", 1, 1), ("2", 2, 2), ("3", 3, 3), ("4-5", 4, 5), (">5", 6, 10 ** 18))
TOP_MISSED = 25
TOP_K = 5
TOP_RARE = 10                  # "the 10 rare states with the largest dE", rare = count <= RARE_MAX (my label)
RARE_MAX = 5
TOL_REPLICA = 1e-10            # owner: every recomputed replica energy equals the stored one to 1e-10
TOL_CI = 1e-12                 # owner: percentile end points equal the stored ci95 to 1e-12
QS = (("lower", 2.5), ("upper", 97.5))


def cls_of(c):
    for j, (_, lo, hi) in enumerate(CLASSES):
        if lo <= c <= hi:
            return j
    raise ValueError(c)


def interp(sorted_vals, q):
    """The two sorted ranks numpy.percentile (method 'linear') interpolates between, and the weight on the upper one."""
    n = len(sorted_vals)
    h = (n - 1) * q / 100.0
    r0 = int(np.floor(h))
    r1 = min(r0 + 1, n - 1)
    w = h - r0
    val = sorted_vals[r0] + w * (sorted_vals[r1] - sorted_vals[r0])
    return r0, r1, float(w), float(val)


def one_dataset(L, name, sec, tb, rec, rare):
    F = L.F
    t0 = time.time()
    lab, plan, src = L.dataset(name, sec)
    S, st = F.support_from(lab, plan, tb)
    refs = set(F.references(tb))
    stt = rare["states"]
    states = stt["index"]
    pos = {s: i for i, s in enumerate(states)}
    dE = np.array(stt["dE"])
    count = np.array(stt["count"], dtype=np.int64)
    wr = np.array(stt["w_ritz"])
    we = np.array(stt["w_exact"])
    cls = np.array([cls_of(int(c)) for c in count])
    n_cls = np.bincount(cls, minlength=len(CLASSES))
    same_S = sorted(int(s) for s in S if s not in refs) == list(states) and len(S) == rare["summary"]["n_states_S"]
    # ---- point on S with the replica solver (the true shifts are replica minus this)
    e_full, solver = L.replica_energy(S, tb)
    E_pt = rec["point"]["E_R_minus_E0"]
    # ---- all replicas
    nb, seed = int(rec["bootstrap"]["B"]), int(rec["bootstrap"]["seed"])
    t = time.time()
    boots = F.bootstrap_supports(lab, plan, tb, nb, seed)
    stored = np.array(L.stored_replicas(rec), dtype=float)
    Sset = set(int(s) for s in S)
    subset_ok = True
    E = np.zeros(nb)
    reps = []
    missed_masks = []
    for b, Bb in enumerate(boots):
        Bs = set(int(x) for x in Bb)
        subset_ok &= Bs <= Sset and refs <= Bs
        E[b], _ = L.replica_energy(Bb, tb)
        inb = np.zeros(len(states), dtype=bool)
        for s in Bs:
            i = pos.get(s)
            if i is not None:
                inb[i] = True
        miss = ~inb
        missed_masks.append(miss)
        mi = np.nonzero(miss)[0]
        order = mi[np.lexsort((np.array(states)[mi], -dE[mi]))]          # dE descending, ties: lower basis index
        add = float(dE[mi].sum())
        top_add = float(dE[order[:TOP_K]].sum())
        reps.append({"n_missed": int(len(mi)), "by_class": np.bincount(cls[mi], minlength=len(CLASSES)).tolist(),
                     "additive": add, "topk_additive": top_add,
                     "sum_w_ritz_missed": float(wr[mi].sum()), "sum_w_exact_missed": float(we[mi].sum()),
                     "top": order[:TOP_MISSED].tolist()})
    t_rep = time.time() - t
    diff = np.abs(E - stored)
    srt = np.argsort(E, kind="stable")
    rank = np.empty(nb, dtype=int)
    rank[srt] = np.arange(nb)
    pct_mine = [float(np.percentile(E, q)) for _, q in QS]
    ci_st = rec["bootstrap"]["stats"]["E_R_minus_E0"]["ci95"]
    for b in range(nb):
        reps[b]["E_R_minus_E0"] = float(E[b])
        reps[b]["stored"] = float(stored[b])
        reps[b]["true_shift"] = float(E[b] - E_pt)
        reps[b]["rank"] = int(rank[b])
    # ---- the ends and the median
    ends = {}
    for (lab_q, q), pm in zip(QS, pct_mine):
        r0, r1, w, val = interp(E[srt], q)
        b0, b1 = int(srt[r0]), int(srt[r1])
        ends[lab_q] = {"q": q, "virtual_index": (nb - 1) * q / 100.0, "ranks": [r0, r1], "replicas": [b0, b1],
                       "energies": [float(E[b0]), float(E[b1])], "weight_on_second": w, "value_interp": val,
                       "value_np_percentile": pm, "stored_ci95": ci_st[0 if lab_q == "lower" else 1],
                       "nearest": b1 if w > 0.5 else b0}
    rmed = (nb - 1) // 2
    median = {"rule": "sorted rank (B - 1) // 2", "rank": rmed, "replica": int(srt[rmed]), "energy": float(E[srt[rmed]]),
              "np_median": float(np.median(E))}
    # ---- the TOP_RARE rare states with the largest dE (my label) and how many each highlighted replica missed
    rare_ids = [i for i in np.lexsort((np.array(states), -dE)) if count[i] <= RARE_MAX][:TOP_RARE]
    # ---- exact removal of only the TOP_K missed states, for the highlighted replicas
    hi = sorted(set(ends["lower"]["replicas"] + ends["upper"]["replicas"] + [median["replica"]]))
    t = time.time()
    for b in hi:
        top = reps[b]["top"][:TOP_K]
        drop = set(states[i] for i in top)
        e, _ = L.replica_energy([s for s in S if s not in drop], tb)
        reps[b]["topk_exact_shift"] = float(e - e_full)
    t_hi = time.time() - t
    for b in range(nb):
        reps[b]["n_top_rare_missed"] = int(sum(1 for i in rare_ids if missed_masks[b][i]))
    # ---- per count class: mean fraction missed per replica vs mean P_miss
    MM = np.array(missed_masks)
    pmiss = np.array(stt["P_miss"])
    class_stats = []
    for j, (cl, _, _) in enumerate(CLASSES):
        m = cls == j
        class_stats.append({"class": cl, "n_states": int(m.sum()),
                            "mean_fraction_missed": float(MM[:, m].mean()) if m.any() else None,
                            "mean_P_miss": float(pmiss[m].mean()) if m.any() else None})
    # ---- checks
    nos = rare["summary"]["E_R_minus_E0_no_singletons"]
    checks = {
        "S_matches_rare_states": {"ok": bool(same_S), "n_S": len(S)},
        "replicas_subset_of_S_and_contain_refs": {"ok": bool(subset_ok)},
        "replica_solver_on_S_vs_point": {"mine": e_full, "point": E_pt, "abs_diff": abs(e_full - E_pt), "tol": TOL_REPLICA,
                                         "ok": bool(abs(e_full - E_pt) <= TOL_REPLICA)},
        "all_replicas_reproduced": {"n": nb, "max_abs_diff": float(diff.max()), "tol": TOL_REPLICA,
                                    "ok": bool(diff.max() <= TOL_REPLICA)},
        "ci95_lower_np_percentile_vs_stored": {"mine": pct_mine[0], "stored": ci_st[0], "abs_diff": abs(pct_mine[0] - ci_st[0]),
                                               "tol": TOL_CI, "ok": bool(abs(pct_mine[0] - ci_st[0]) <= TOL_CI)},
        "ci95_upper_np_percentile_vs_stored": {"mine": pct_mine[1], "stored": ci_st[1], "abs_diff": abs(pct_mine[1] - ci_st[1]),
                                               "tol": TOL_CI, "ok": bool(abs(pct_mine[1] - ci_st[1]) <= TOL_CI)},
        "interpolation_vs_np_percentile": {"max_abs_diff": max(abs(ends[k]["value_interp"] - ends[k]["value_np_percentile"])
                                                               for k in ends), "tol": TOL_CI,
                                           "ok": bool(all(abs(ends[k]["value_interp"] - ends[k]["value_np_percentile"]) <= TOL_CI
                                                          for k in ends))},
        "replica_E_at_or_above_point": {"min_true_shift": float((E - E_pt).min()), "tol": RS.TOL_NEG,
                                        "ok": bool((E - E_pt).min() >= RS.TOL_NEG)},
        "seed_and_B_match_rare_states": {"ok": bool(seed == rare["a1"]["bootstrap_seed"] and nb == rare["a1"]["bootstrap_B"])},
    }
    out = {"lattice": L.lat, "name": name, "sector": sec, "twoB": tb, "B": nb, "seed": seed, "solver": solver,
           "E_R_minus_E0_point": E_pt, "E_R_minus_E0_no_singletons": nos,
           "no_singletons_n_replicas_below": int(np.sum(E < nos)), "ci95_stored": ci_st, "ci95_mine": pct_mine,
           "bootstrap_mean_stored": rec["bootstrap"]["stats"]["E_R_minus_E0"]["mean"],
           "n_states_by_class": n_cls.tolist(), "class_stats": class_stats,
           "ends": ends, "median": median, "highlight": hi, "top_rare_states": [int(i) for i in rare_ids],
           "replicas": reps, "checks": checks,
           "timing_s": {"replicas": t_rep, "topk_exact": t_hi, "total": time.time() - t0}}
    lo, up = ends["lower"]["nearest"], ends["upper"]["nearest"]
    print(f"{L.lat} {name} {sec}: B {nb} max|dE_rep| {diff.max():.2e} ci {abs(pct_mine[0]-ci_st[0]):.1e}/{abs(pct_mine[1]-ci_st[1]):.1e} "
          f"lower b{lo} {reps[lo]['by_class']} upper b{up} {reps[up]['by_class']} {time.time()-t0:.0f}s", flush=True)
    return out


def worker(lat):
    t0 = time.time()
    L = RS.Lat23() if lat == "2x3" else RS.Lat24()
    phys = json.load(open(os.path.join(ROOT, RS.PHYS[lat])))
    rare = json.load(open(RARE))
    res = {"lattice": lat, "datasets": {}}
    for name in RS.NAMES:
        for sec, tb in RS.SECS:
            k = f"{lat}|{name}|{sec}"
            res["datasets"][k] = one_dataset(L, name, sec, tb, phys["datasets"][f"{name}|{sec}"], rare["datasets"][k])
    res["provenance"] = RS.provenance(wall_s=time.time() - t0, physics_json=RS.PHYS[lat], rare_states_json="explain/data/rare_states.json",
                                      rare_states_utc=rare["provenance"]["utc"], noisy_source_env=os.environ.get("F_NOISY_SOURCE"))
    print(RS.dump(res, os.path.join(PARTS, f"{lat}.json")), f"{time.time() - t0:.0f}s", flush=True)


def assemble():
    parts = {lat: json.load(open(os.path.join(PARTS, f"{lat}.json"))) for lat in ("2x3", "2x4")}
    ds = {}
    for lat in ("2x3", "2x4"):
        ds.update(parts[lat]["datasets"])
    flat = [{"dataset": k, "check": c, "ok": v["ok"]} for k, d in ds.items() for c, v in d["checks"].items()]
    bad = [c for c in flat if not c["ok"]]
    out = {
        "what": "which bootstrap replicas make the two ends of the A1 95 % range and which states they miss "
                "(see the docstring of explain/data/rare_ends.py)",
        "formulas": {
            "range": "[percentile 2.5, percentile 97.5] of the B replica values E_R(S_b) - E_0, numpy.percentile linear: "
                     "virtual index h = (B - 1) q / 100, value = E_(floor h) + (h - floor h) (E_(floor h + 1) - E_(floor h)) "
                     "on the sorted values",
            "missed_set": "M_b = S minus S_b (S_b is a subset of S), so E_R(S_b) = E_R(S minus M_b)",
            "additive": "sum over s in M_b of dE(s), dE from explain/data/rare_states.json (single-state removal shift)",
            "true_shift": "E_R(S_b) - E_R(S) = replica E_R - E_0 minus the A1 point E_R - E_0",
            "topk_additive": f"sum of dE over the {TOP_K} missed states with the largest dE",
            "topk_exact_shift": f"E_R(S minus those {TOP_K} states) - E_R(S), re-diagonalized (highlighted replicas only)",
            "classes": "count classes: seen 1, 2, 3, 4-5, more than 5 times (accepted shots over all circuits)",
            "top_rare_states": f"the {TOP_RARE} non-reference states with count <= {RARE_MAX} and the largest dE (my label: "
                               "'the large-shift rare states')"},
        "params": {"CLASSES": [c[0] for c in CLASSES], "TOP_MISSED": TOP_MISSED, "TOP_K": TOP_K, "TOP_RARE": TOP_RARE,
                   "RARE_MAX": RARE_MAX, "TOL_REPLICA": TOL_REPLICA, "TOL_CI": TOL_CI},
        "datasets": ds, "checks": flat, "n_checks": len(flat), "n_failed": len(bad),
        "provenance": RS.provenance(parts={lat: parts[lat]["provenance"] for lat in parts}),
    }
    print(RS.dump(out, OUT), "checks", len(flat), "failed", len(bad))
    for c in bad:
        print("FAIL", c)
    if bad:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", choices=("2x3", "2x4"))
    ap.add_argument("--assemble", action="store_true")
    a = ap.parse_args()
    if a.worker:
        worker(a.worker)
        return
    if not a.assemble:
        procs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker", lat], cwd=ROOT)
                 for lat in ("2x3", "2x4")]
        rc = [p.wait() for p in procs]
        if any(rc):
            raise SystemExit(f"worker exit codes {rc}")
    assemble()


if __name__ == "__main__":
    main()
