import json, struct, subprocess, sys, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc, numpy as np
from fenc import ks
from fenc.params import POINTS
d = [json.load(open(f"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/builder5/dt_proc{i}.json")) for i in (1, 2, 3, 4)]
print("bit-identical procs 1-3:", d[0] == d[1] == d[2], "| proc 4 (default threads):", d[0] == d[3])
f = lambda h: struct.unpack(">d", bytes.fromhex(h))[0]
worst = 0
for Lx in (2, 3, 4):
    for g2, m in POINTS.items():
        for twoB in (0, 2):
            t = time.time()
            pk = ks.model(Lx).reference(g2, twoB, m=m)        # package route (unseeded at 2x4)
            mine = f(d[0][f"{Lx}|{g2}|{twoB}"][2])
            rel = abs(mine - pk.dt) / pk.dt
            relE0 = abs(f(d[0][f"{Lx}|{g2}|{twoB}"][0]) - pk.E0) / abs(pk.E0)
            relEm = abs(f(d[0][f"{Lx}|{g2}|{twoB}"][1]) - pk.emax) / abs(pk.emax)
            print(Lx, g2, twoB, ks.reference_route(Lx, twoB), f"dt {mine!r} rel diff to package {rel:.2e} (E0 {relE0:.1e}, Emax {relEm:.1e}) [{time.time()-t:.1f}s]")
            worst = max(worst, rel)
print("worst rel diff dt:", worst)
