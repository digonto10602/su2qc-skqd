"""Planner probe: affine continuation of the H3 spin-network term circuits (generic skeleton, parameters a + b*theta).
Checks (1) the fit is consistent at other generic angles mod period, (2) the X1 error of the continued circuit at
special / tiny angles (2x3 only when x1 requested)."""
import json, math, os, sys, time
import numpy as np
STUDY = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
sys.path.insert(0, os.path.join(STUDY, "src")); sys.path.insert(0, os.path.join(STUDY, "scripts"))
import hc_units as U, hc_evaluate as E, h_circuits as HC
OUT = sys.argv[1]; Lx = int(sys.argv[2]); do_x1 = sys.argv[3] == "x1"
b = HC.get_builder("spinnet", Lx)
sk = lambda ir: [(g[0], tuple(g[1])) for g in ir]
TA, TB = 0.37, 0.38
CHECK = (0.91, -2.3, 1.7, 3.0, -0.05)
def wrap(r, per): return (r + per / 2) % per - per / 2
def fit(nm):
    A, B = b.term_ir(nm, TA), b.term_ir(nm, TB)
    assert sk(A) == sk(B)
    law = []
    for (n, q, pa), (_, _, pb_) in zip(A, B):
        if n in E.PARAM_GATES:
            per = E.PARAM_GATES[n]
            sl = wrap(float(pb_) - float(pa), per) / (TB - TA)
            law.append((n, tuple(q), float(pa) - sl * TA, sl))
        else:
            law.append((n, tuple(q), pa, None))
    return law
def cont(law, th):
    return [(n, q, (a + s * th) if s is not None else a) for n, q, a, s in law]
res = {"lattice": f"2x{Lx}", "ref_angles": [TA, TB], "check_angles": list(CHECK), "rows": []}
pb = E.problem("spinnet", Lx)
for nm in U.term_names(Lx):
    t0 = time.time()
    law = fit(nm)
    slopes = sorted({round(s, 9) for _, _, _, s in law if s is not None})
    worst, same_all = 0.0, True
    for th in CHECK:
        ref = b.term_ir(nm, th); c = cont(law, th)
        if sk(ref) != sk(c):
            same_all = False; continue
        for (n, q, p1), (_, _, p2) in zip(ref, c):
            if n in E.PARAM_GATES:
                worst = max(worst, abs(wrap(float(p1) - float(p2), E.PARAM_GATES[n])))
            elif n == "unitary":
                worst = max(worst, float(np.abs(np.asarray(p1) - np.asarray(p2)).max()))
    row = {"term": nm, "n_gates": len(law), "n_param": sum(1 for l in law if l[3] is not None),
           "distinct_slopes": slopes, "generic_skeleton_same_at_checks": same_all, "max_param_mismatch_mod_period": worst}
    if do_x1:
        case = U.get_case("spinnet-bulk", f"2x{Lx}:{nm}")
        inputs = E.operator_inputs(case); lab = case.labels[0]
        errs = {}
        for tag, th in (("0.37", 0.37), ("-2.3", -2.3), ("1e-2", 1e-2), ("1e-8", 1e-8), ("5e-10", 5e-10), ("1.5e-10", 1.5e-10),
                        ("3e-12", 3e-12), ("0", 0.0), ("pi", math.pi), ("pi+1e-12", math.pi + 1e-12), ("2pi", 2 * math.pi),
                        ("4pi", 4 * math.pi)):
            r = E.x1_operator(case, cont(law, th), {lab: th}, inputs, pb)
            raw = b.term_ir(nm, th)
            rr = E.x1_operator(case, raw, {lab: th}, inputs, pb)
            errs[tag] = {"theta": th, "continued_max_error": r["max_error"], "raw_h3_max_error": rr["max_error"],
                         "raw_h3_same_skeleton": sk(raw) == sk(cont(law, th)), "raw_n_gates": len(raw),
                         "raw_n_2q": HC.n2q(raw)}
        row["x1"] = errs
    row["wall_s"] = time.time() - t0
    res["rows"].append(row)
    print(nm, json.dumps({k: v for k, v in row.items() if k != "x1"}), flush=True)
    if do_x1:
        for k, v in row["x1"].items(): print("   ", k, v, flush=True)
json.dump(res, open(OUT, "w"), indent=1)
