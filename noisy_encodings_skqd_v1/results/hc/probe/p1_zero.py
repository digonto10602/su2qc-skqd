"""Planner probe (read-only on the repo): where do the H3 spin-network term skeletons change near theta = 0 and pi,
what is removed, and what is the X1 error of the H3 term circuit on each side of the change (2x3 only)."""
import json, math, os, sys, time
import numpy as np
STUDY = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
sys.path.insert(0, os.path.join(STUDY, "src")); sys.path.insert(0, os.path.join(STUDY, "scripts"))
import hc_units as U, hc_evaluate as E, h_circuits as HC
OUT = sys.argv[1]; Lx = int(sys.argv[2]); do_x1 = sys.argv[3] == "x1"
b = HC.get_builder("spinnet", Lx)
sk = lambda ir: [(g[0], tuple(g[1])) for g in ir]
def is_subseq(small, big):
    it = iter(range(len(big))); idx = []
    for s in small:
        for j in it:
            if big[j] == s:
                idx.append(j); break
        else:
            return None
    return idx
res = {"lattice": f"2x{Lx}", "rows": []}
pb = E.problem("spinnet", Lx)
for nm in U.term_names(Lx):
    t0 = time.time()
    ref = b.term_ir(nm, 0.37); sref = sk(ref)
    same = lambda th: sk(b.term_ir(nm, th)) == sref
    row = {"term": nm, "n_gates": len(ref), "n_2q": HC.n2q(ref)}
    if same(0.0):
        row["changes_at_zero"] = False
        res["rows"].append(row); continue
    row["changes_at_zero"] = True
    # top transition near zero: largest theta with another skeleton (log bisection between 1e-14 and 1e-2)
    for sgn in (1.0, -1.0):
        lo, hi = 1e-14, 1e-2
        assert not same(sgn * lo) and same(sgn * hi)
        while hi / lo > 1.05:
            mid = math.sqrt(lo * hi)
            if same(sgn * mid): hi = mid
            else: lo = mid
        row["theta_star_pos" if sgn > 0 else "theta_star_neg"] = [lo, hi]
    # window around pi and 2 pi
    for name, c in (("pi", math.pi), ("2pi", 2 * math.pi)):
        if same(c):
            row[f"changes_at_{name}"] = False; continue
        row[f"changes_at_{name}"] = True
        lo, hi = 1e-16, 1e-2
        if same(c + lo):
            row[f"window_{name}"] = "only the exact float"; continue
        while hi / lo > 1.05:
            mid = math.sqrt(lo * hi)
            if same(c + mid): hi = mid
            else: lo = mid
        row[f"window_{name}"] = [lo, hi]
    # what is removed at zero / just below the top transition
    ts = row["theta_star_pos"][0]
    for tag, th in (("zero", 0.0), ("below_star", ts * 0.9), ("pi", math.pi), ("2pi", 2 * math.pi)):
        ir = b.term_ir(nm, th); s = sk(ir)
        idx = is_subseq(s, sref)
        d = {"theta": th, "n_gates": len(ir), "n_2q": HC.n2q(ir), "subsequence_of_generic": idx is not None}
        if idx is not None:
            miss = sorted(set(range(len(sref))) - set(idx))
            hist = {}
            for j in miss: hist[sref[j][0]] = hist.get(sref[j][0], 0) + 1
            d["missing_by_name"] = hist
            # parameter of the missing gates in the generic skeleton just above the transition and at 1e-8
            g8 = b.term_ir(nm, row["theta_star_pos"][1] * 1.2)
            if sk(g8) == sref:
                pv = [abs(float(g8[j][2])) if isinstance(g8[j][2], (int, float)) else None for j in miss]
                nums = [p for p in pv if p is not None]
                d["missing_param_abs_at_1.2star"] = {"n_numeric": len(nums), "max": max(nums) if nums else None,
                                                    "min": min(nums) if nums else None, "n_nonnumeric": len(pv) - len(nums)}
        else:
            hs, hr = {}, {}
            for n_, _ in s: hs[n_] = hs.get(n_, 0) + 1
            for n_, _ in sref: hr[n_] = hr.get(n_, 0) + 1
            d["name_hist"] = hs; d["generic_name_hist"] = hr
        row[f"at_{tag}"] = d
    if do_x1:
        case = U.get_case("spinnet-bulk", f"2x{Lx}:{nm}")
        inputs = E.operator_inputs(case)
        lab = case.labels[0]
        errs = {}
        tp = row["theta_star_pos"]
        for tag, th in (("generic_0.37", 0.37), ("1e-8", 1e-8), ("above_star", tp[1] * 1.05), ("below_star", tp[0] * 0.95),
                        ("star/10", tp[0] / 10), ("1e-12", 1e-12), ("zero", 0.0), ("pi", math.pi), ("2pi", 2 * math.pi)):
            ir = b.term_ir(nm, th)
            r = E.x1_operator(case, ir, {lab: th}, inputs, pb)
            errs[tag] = {"theta": th, "n_gates": len(ir), "same_skeleton_as_generic": sk(ir) == sref,
                         "max_error": r["max_error"], "rounding_bound": r["rounding_bound"],
                         "max_prune_bound": r["max_prune_bound"], "X5": r["max_outside_weight_X5"]}
        row["x1"] = errs
    row["wall_s"] = time.time() - t0
    res["rows"].append(row)
    print(nm, json.dumps({k: v for k, v in row.items() if k != "x1"})[:900], flush=True)
    if do_x1:
        for k, v in row["x1"].items(): print("   ", k, v, flush=True)
json.dump(res, open(OUT, "w"), indent=1)
