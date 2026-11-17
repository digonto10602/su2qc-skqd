"""CX / rotations / T / CZ(all-to-all) per twelve hopping link, theta = dt(B=0), g2 = 4."""
import sys
sys.path.insert(0, "src")
from skqd.exact import Model
from fenc.terms import build_term
from fenc import counts, ks
g2 = 4.0
for Lx in (2, 3, 4):
    M = ks.model(Lx); dt = float(M.reference(g2, 0).dt)
    row = []
    for l in range(M.lat.n_links):
        tc = build_term("twelve", Lx, "hop", l, dt, g2)
        c = counts.logical(tc.circuit)
        row.append((l, M.lat.links[l][2], len(tc.qubits), c["cx"], c["n_rot"], c["t_fixed"]))
    print(f"2x{Lx}: (link, dir, wires, cx, n_rot, t_fixed) {row}  sum cx {sum(r[3] for r in row)}")
