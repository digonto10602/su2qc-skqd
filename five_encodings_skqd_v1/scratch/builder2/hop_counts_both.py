"""CX / rotations / T_fixed / T(1e-6) per twelve hopping link, both constructions; theta = dt(B=0), g2 = 4."""
import sys
sys.path[:0] = ["src", "../src", "vendor/su2qc-encoding-0eb4b72/src"]
from fenc import counts, ks
from fenc.terms import twelve as t12
g2 = 4.0
for Lx in (2, 3, 4):
    M = ks.model(Lx); dt = float(M.reference(g2, 0).dt)
    for cons in ("structured", "block"):
        per = {}
        tot = dict(cx=0, n_rot=0, T=0)
        for l in range(M.lat.n_links):
            tc = t12.build_term(Lx, "hop", l, dt, g2, hop_construction=cons)
            c = counts.logical(tc.circuit); T = counts.t_count(tc.circuit, 1e-6)
            kind = M.lat.links[l][2]
            per.setdefault(kind, set()).add((c["cx"], c["n_rot"], c["t_fixed"], T, tc.n_anc))
            tot["cx"] += c["cx"]; tot["n_rot"] += c["n_rot"]; tot["T"] += T
        print(f"2x{Lx} {cons:10s} per link (cx, n_rot, t_fixed, T(1e-6), n_anc) by link direction {per}  hop sum: {tot}", flush=True)
