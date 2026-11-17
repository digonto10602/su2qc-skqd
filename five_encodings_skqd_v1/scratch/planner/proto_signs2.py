"""Prototype: can the sign of the J=0 recoupling column at each interior corner be chosen so that the sign of
the ladder coupling table is an AFFINE Boolean function of the local bits (plus a constant per number of odd
corners)?  If yes, the walk needs only CX toggles for the signs."""
import sys, itertools, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
from proto_recoupling import analyse
from proto_signs import gf2_solve
out = {}
for Lx, P in ((2, 0), (3, 0), (3, 1), (4, 0), (4, 1), (4, 2)):
    M, C, sup, states, h, tab, corners = analyse(Lx, P)
    ends = M.lat.ends()
    interior = [ci for ci, s in enumerate(corners) if len(ends[s]) == 3]
    bright = [(st, k, f) for st, k, f in tab if abs(k) > 1e-12]
    found = []
    for choice in itertools.product((0, 1), repeat=len(interior)):
        rows, rhs = [], []
        for st, k, f in bright:
            sb = 1 if k < 0 else 0
            for ci, fl in zip(interior, choice):
                if fl and f[f"w{ci}"] == 0 and f[f"c{ci}"] == 1 and f[f"v{ci}"] == 0:
                    sb ^= 1
            nw = sum(f[f"w{c}"] for c in range(4))
            rows.append((1 << len(sup)) | (1 << (len(sup) + 1 + nw // 2)) | st); rhs.append(sb)
        sol = gf2_solve(rows, rhs)
        if sol is not None:
            qs = [sup[q] for q in range(len(sup)) if sol.get(q, 0)]
            cls = [sol.get(len(sup) + 1 + i, 0) for i in range(3)]
            found.append((choice, sol.get(len(sup), 0), cls, qs))
    print(f"2x{Lx} plaq {P}: interior corners (positions) {interior} sites {[corners[i] for i in interior]}; "
          f"sign choices giving an affine sign: {len(found)} of {2 ** len(interior)}")
    for fnd in found[:4]:
        print("    flips", fnd[0], "const", fnd[1], "class consts (nw=0,2,4)", fnd[2], "linear bits (global qubits)", fnd[3])
    out[f"{Lx}_{P}"] = [dict(flips=f[0], const=f[1], cls=f[2], bits=f[3]) for f in found]
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1)
