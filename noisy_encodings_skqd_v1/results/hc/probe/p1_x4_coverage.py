"""Planner probe: X4 coverage per sign pattern.  For each B1 start case 'start+layer:HPD' and each sign pattern, the
largest amplitude of every reachable state before every factor over the 10 seeded angle sets, classified:
covered (>= 1e-6), tiny (<= 1e-12), between.  Also: is the reachable set the same for every sign pattern."""
import json, os, sys, time
import numpy as np
STUDY = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
sys.path.insert(0, os.path.join(STUDY, "src")); sys.path.insert(0, os.path.join(STUDY, "scripts"))
import hc_units as U
OUT = sys.argv[1]
res = {"rows": []}
for Lx in (3, 4):
    for task in ("dupflux-start",):          # sector-basis quantities: independent of the encoding
        for V in ("HPD", "HD"):
            seg = U.expand_alias(f"start+layer:{V}", Lx, "start")[0]
            case = U.get_case(task, f"2x{Lx}:B1:{seg}")
            sps = case.sign_patterns()
            t0 = time.time()
            Ss = {sp: U.reachable_sets(Lx, "B1", sp, case.factors) for sp in sps}
            same_reach = all(all(np.array_equal(a, b) for a, b in zip(Ss[sps[0]], Ss[sp])) for sp in sps)
            S = Ss[sps[0]]
            per = {sp: [np.zeros(len(s)) for s in S] for sp in sps}
            per_n = {n: {sp: [np.zeros(len(s)) for s in S] for sp in sps} for n in (1, 3, 10)}
            for si in range(U.MAX_SETS):
                ang = U.angle_set(case, si); th = U.factor_thetas(case, ang)
                for sp in sps:
                    psi = U.start_vector(Lx, "B1", sp, ang.get("a"))
                    for k in range(len(S)):
                        a = np.abs(psi[S[k]])
                        for n in (1, 3, 10):
                            if si < n:
                                per_n[n][sp][k] = np.maximum(per_n[n][sp][k], a)
                        if k < len(th):
                            psi = U.apply_factors(Lx, 2, [th[k]], psi)
            row = {"case": case.key, "dim": int(U.sector(Lx, 2).dim), "sign_patterns": [list(s) for s in sps],
                   "reachable_same_for_all_patterns": bool(same_reach), "reachable_sizes": [int(len(s)) for s in S],
                   "wall_s": None, "by_nsets": {}}
            for n in (1, 3, 10):
                union = [np.max([per_n[n][sp][k] for sp in sps], axis=0) for k in range(len(S))]
                d = {"union_uncovered": int(sum(int(np.sum(u < 1e-6)) for u in union)), "patterns": []}
                for sp in sps:
                    allv = np.concatenate(per_n[n][sp])
                    cov = allv >= 1e-6; tiny = allv <= 1e-12
                    d["patterns"].append({"signs": list(sp), "n_slots": int(allv.size), "covered": int(cov.sum()),
                                          "tiny_le_1e-12": int(tiny.sum()), "between": int((~cov & ~tiny).sum()),
                                          "max_of_tiny": float(allv[tiny].max()) if tiny.any() else None,
                                          "min_of_covered": float(allv[cov].min()) if cov.any() else None,
                                          "between_values": sorted(float(x) for x in allv[~cov & ~tiny])[:8],
                                          "tiny_per_factor": [int(np.sum(per_n[n][sp][k] <= 1e-12)) for k in range(len(S))]})
                row["by_nsets"][str(n)] = d
            row["wall_s"] = time.time() - t0
            res["rows"].append(row)
            print(json.dumps(row)[:3000], flush=True)
json.dump(res, open(OUT, "w"), indent=1)
