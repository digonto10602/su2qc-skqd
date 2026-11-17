"""Tester spot check for plan 002 steps 1.1/1.2 (independent of the acceptance helpers)."""
import json, sys, subprocess
import numpy as np, scipy.linalg as sla
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc, fenc.ks as ks
from skqd.exact import Model
stored = json.load(open("/home/digimonk/Projects/su2qc-skqd/data/references.json"))["references"]
out = {"commit": subprocess.check_output(["git","rev-parse","--short","HEAD"],cwd="/home/digimonk/Projects/su2qc-skqd").decode().strip(),
       "seed": 20261116, "cells": []}
g2, m = 4.0, 0.75
for Lx in (2, 3):
    M = Model(Lx)                         # fresh, independent of ks cache
    # independent Hamiltonian from the package builder, compare to sum of ks.groups
    H = M.terms.H(g2, m).toarray()
    Hs = sum(g.toarray() for g in ks.groups(Lx, g2))
    herm = np.abs(Hs - Hs.conj().T).max()
    diff = np.linalg.norm(Hs - H)
    # sector E0 by dense diag of H restricted to the sector, compared with stored AND with ks.reference
    for twoB in (0, 2):
        idx = M.basis.sector(twoB)
        w = np.linalg.eigvalsh(H[np.ix_(idx, idx)])
        key = f"{Lx}x{2 if False else 2}|g2={g2}|2B={twoB}"
        key = f"2x{Lx}|g2={g2}|2B={twoB}"
        st = stored[key]
        r = ks.reference(Lx, g2, twoB)
        c = dict(Lx=Lx, twoB=twoB, dim=r["dim"], dim_stored=st["dim"], E0_ks=r["E0"], E0_stored=st["energies"][0], E0_dense=float(w[0]),
                 dE0_ks_stored=abs(r["E0"]-st["energies"][0]), dE0_dense_stored=abs(w[0]-st["energies"][0]),
                 dE_all6=float(np.abs(np.array(r["energies"])-np.array(st["energies"])).max()),
                 dW=abs(r["W"]-st["W"]), ddt=abs(r["dt"]-st["dt"]))
        out["cells"].append(c)
    # step vs dense product, and order-control (reversed groups must differ)
    rng = np.random.default_rng(20261116)
    idx = M.basis.sector(0)
    psi = np.zeros(M.basis.dim, complex); v = rng.normal(size=len(idx)) + 1j*rng.normal(size=len(idx)); psi[idx] = v/np.linalg.norm(v)
    th = 0.37
    ref = psi.copy(); gl = [g.toarray() for g in ks.groups(Lx, g2)]
    for G in gl: ref = sla.expm(-1j*th*G) @ ref
    rev = psi.copy()
    for G in reversed(gl): rev = sla.expm(-1j*th*G) @ rev
    got = ks.step(Lx, g2, psi, th)
    out[f"2x{Lx}"] = dict(herm_sum_groups=float(herm), norm_diff_sumgroups_vs_H=float(diff),
        step_vs_dense=float(np.abs(got-ref).max()), reversed_order_control=float(np.abs(got-rev).max()),
        step_norm_dev=float(abs(np.linalg.norm(got)-1)), n_groups=len(gl), names=ks.group_names(Lx))
json.dump(out, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/results/spot_m1_tester.json","w"), indent=1) if __import__("os").path.isdir("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/results") else None
print(json.dumps(out, indent=1))
