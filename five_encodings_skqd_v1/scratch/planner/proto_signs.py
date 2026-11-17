"""Prototype: sign structure of the ladder coupling table k(y) after recoupling.
Tests (1) k = -2^(1-nw/2) * prod_c sigma_c(w_c, v_c, c_c)  (per-corner sign factors), by GF(2) elimination;
(2) whether each sigma_c is an affine Boolean function of (a_c [first inner bit], w_c, v_c, c_c)."""
import sys, itertools, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
from proto_recoupling import analyse

def gf2_solve(rows, rhs):
    rows = [int(r) for r in rows]; rhs = list(rhs)
    piv = []
    for r, b in zip(rows, rhs):
        for (p, pr, pb) in piv:
            if (r >> p) & 1:
                r ^= pr; b ^= pb
        if r == 0:
            if b: return None
        else:
            piv.append((r.bit_length() - 1, r, b))
    # back substitution
    sol = {}
    for (p, pr, pb) in reversed(piv):
        v = pb
        for q in range(p):
            if (pr >> q) & 1: v ^= sol.get(q, 0)
        sol[p] = v
    return sol

out = {}
for Lx, P in ((2, 0), (3, 0), (3, 1), (4, 0), (4, 1), (4, 2)):
    M, C, sup, states, h, tab, corners = analyse(Lx, P)
    bright = [(st, k, f) for st, k, f in tab if abs(k) > 1e-12]
    # magnitude rule
    for st, k, f in bright:
        nw = sum(f[f"w{c}"] for c in range(4))
        assert abs(abs(k) - 2.0 ** (1 - nw / 2)) < 1e-10
    # (1) per-corner sign factors: unknown x[c][(w,v,c)] (4*8 unknowns) + const
    def var(c, w, v, cc): return c * 8 + w * 4 + v * 2 + cc
    rows, rhs = [], []
    for st, k, f in bright:
        nw = sum(f[f"w{c}"] for c in range(4))
        r = (1 << 32) | (1 << (33 + nw // 2))
        for c in range(4):
            r ^= 1 << var(c, f[f"w{c}"], f[f"v{c}"], f[f"c{c}"])
        rows.append(r); rhs.append(1 if k < 0 else 0)
    sol = gf2_solve(rows, rhs)
    print(f"2x{Lx} plaq {P}: per-corner sign factorisation solvable: {sol is not None}")
    # (2) affine in the raw bits of the support?  sign bit = c0 + sum_q x_q bit_q(st)
    rows = [(1 << len(sup)) | (1 << (len(sup) + 1 + sum(f[f"w{c}"] for c in range(4)) // 2)) | st for st, k, f in bright]
    sol2 = gf2_solve(rows, [1 if k < 0 else 0 for st, k, f in bright])
    print(f"   sign = affine in the {len(sup)} local bits + a constant per number of odd corners: {sol2 is not None}")
    if sol2 is not None:
        qs = [sup[q] for q in range(len(sup)) if sol2.get(q, 0)]
        print("   one affine solution: const", sol2.get(len(sup), 0), "bits (global qubits)", qs,
              "| link qubits of plaquette", [M.lat.plaquettes[P][k] for k in "brtl"],
              "| vertex qubits", [C.vertex_qubit(s) for s in corners])
    # sign pattern summary by (nw, n vertex bits set, n third-link bits set)
    summ = {}
    for st, k, f in bright:
        key = (sum(f[f"w{c}"] for c in range(4)),)
        summ.setdefault(key, [0, 0])[0 if k > 0 else 1] += 1
    print("   (#odd corners): [n positive, n negative]", summ)
    out[f"{Lx}_{P}"] = dict(factorises=sol is not None, affine=sol2 is not None)
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1)
