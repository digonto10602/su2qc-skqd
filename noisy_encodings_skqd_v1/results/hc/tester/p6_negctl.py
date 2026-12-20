"""HC10: negative controls for the P6 check (the check must be able to fail) and a target-vs-target cross-check
against h_ansatz (the H pipeline's own exact ansatz) -- the latter is a sanity check of the tester's re-derived
conventions, not part of the P6 verdict."""
from __future__ import annotations

import copy
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p6_lib as P                                                  # noqa: E402
import p6_run as R                                                  # noqa: E402

TOL = 1e-10


def main():
    t0 = time.time()
    out = {"controls": [], "crosscheck": []}
    for enc in R.ENCS:
        T = P.Target(enc, 3)
        h = P.read_header(enc, 3)
        uid = "U4 2x3 B1 HD L=2"
        cs = h["cases"][uid]
        signs = [1]
        sp_ = cs["sign_patterns"][str(signs)]
        c = {"enc": enc, "Lx": 3, "uid": uid, "signs": signs, **R.parse_uid(uid)}
        ir = P.read_ir_file(enc, 3, sp_["file"])
        n = R.reg_size(T, ir)
        psi, _ = P.run_aer(P.to_qiskit(ir, n), 7)
        ang = sp_["angles"]

        def dist(tgt):
            return T.compare(psi, 2, tgt)["l2_distance"]
        base = dist(T.ansatz_state("B1", signs, "HD", 2, ang))
        out["controls"].append({"enc": enc, "unit": uid, "control": "unperturbed", "l2": base, "detected": base > TOL})
        out["controls"].append({"enc": enc, "unit": uid, "control": "target with the other sign pattern",
                                "l2": dist(T.ansatz_state("B1", [-1], "HD", 2, ang)), "detected": None})
        for d in (1e-6, 1e-8, 1e-9):
            a2 = dict(ang)
            a2["L1:hop"] += d
            out["controls"].append({"enc": enc, "unit": uid, "control": f"target angle L1:hop shifted by {d:g}",
                                    "l2": dist(T.ansatz_state("B1", signs, "HD", 2, a2)), "detected": None})
        # circuit-side perturbations: shift the last rotation angle of the circuit by d (gphase excluded)
        k = max(i for i, g in enumerate(ir) if g[0] in ("rz", "p", "ry", "rx"))
        for d in (1e-6, 1e-9):
            ir2 = list(ir)
            nm, qs, par = ir2[k]
            ir2[k] = (nm, qs, par + d)
            psi2, _ = P.run_aer(P.to_qiskit(ir2, n), 7)
            out["controls"].append({"enc": enc, "unit": uid, "control": f"circuit gate {k} ({nm} on {qs}) angle shifted by {d:g}",
                                    "l2": T.compare(psi2, 2, T.ansatz_state("B1", signs, "HD", 2, ang))["l2_distance"],
                                    "detected": None})
        ir3 = [g for i, g in enumerate(ir) if i != next(j for j, g in enumerate(ir) if g[0] == "cx" and j > len(ir) // 2)]
        psi3, _ = P.run_aer(P.to_qiskit(ir3, n), 7)
        out["controls"].append({"enc": enc, "unit": uid, "control": "circuit with one CX deleted",
                                "l2": T.compare(psi3, 2, T.ansatz_state("B1", signs, "HD", 2, ang))["l2_distance"], "detected": None})
        for r in out["controls"]:
            if r["detected"] is None and r["enc"] == enc and r["unit"] == uid:
                r["detected"] = bool(r["l2"] > TOL)
        # target vs h_ansatz (H pipeline's exact ansatz), same angles
        import h_ansatz as HA
        for (start, sg, var, L) in (("B0", [], "HPD", 2), ("B1", [1], "HD", 2), ("B1", [-1], "HPD", 3)):
            twoB = 0 if start == "B0" else 2
            sec = HA.Sector(3, twoB, eig=False)
            st = sec.basis_start(sec.refs[0]) if start == "B0" else sec.sym_start(tuple(sg))
            ans = HA.Ansatz(sec, var, "tied", L, st)
            uidx = f"{'U3' if L == 1 else 'U4'} 2x3 {start} {var} L={L}"
            labels = h["cases"][uidx]["angle_labels"]
            ang2 = R.P.fresh_angles(61229500 + L, labels)
            x = [ang2[l] for l in labels if l != "a"] + ([ang2["a"]] if "a" in labels else [])
            # h_ansatz parameter order [layer1 (diag,hop,plaq), layer2, ..., start a] == label order of the header
            psiH = ans.state(np.array(x))
            psiT = T.ansatz_state(start, sg, var, L, ang2)
            out["crosscheck"].append({"enc": enc, "case": uidx, "signs": sg, "max_abs_diff_vs_h_ansatz": float(np.abs(psiH - psiT).max()),
                                      "norm_tester": float(np.linalg.norm(psiT)), "dim": len(psiT)})
        out["sector_closure"] = {str(k): v["leak_out_of_sector"] for k, v in T.sec.items()}
    out["resolution"] = {"tolerance": TOL, "all_planted_faults_detected":
                         all(r["detected"] for r in out["controls"] if r["control"] != "unperturbed"),
                         "unperturbed_passes": all(not r["detected"] for r in out["controls"] if r["control"] == "unperturbed")}
    out["provenance"] = P.provenance(phase="negctl")
    out["wall_s"] = time.time() - t0
    P.dump(out, os.path.join(HERE, "p6_negctl.json"))
    for r in out["controls"]:
        print(f"{r['enc']:8s} {r['control'][:60]:60s} l2 {r['l2']:.3e} detected {r['detected']}")
    for r in out["crosscheck"]:
        print(r)


if __name__ == "__main__":
    main()
