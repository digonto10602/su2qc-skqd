import sys, cmath, itertools, numpy as np
sys.path.insert(0, '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3')
import rel1
from rel1 import OPS, TOF, emit_op, analyze, ctx
from qiskit.quantum_info import Operator

def frameU2(vars_, phases):
    # phases: list of (pos, wire, k) -> p(k pi/4) on wire after op pos (pos=-1: before all)
    fb = ctx.new_builder(); fb.alloc(1)
    for (p, w, k) in phases:
        if p == -1: fb.p(k * np.pi / 4, w)
    for i, o in enumerate(OPS):
        emit_op(fb, o, vars_.get(i, 0))
        for (p, w, k) in phases:
            if p == i: fb.p(k * np.pi / 4, w)
    return Operator(fb.circuit()).data

def units(lam, keys):
    return np.array([cmath.phase(lam[s]) / (np.pi / 4) for s in keys])

def solve(vars_):
    lam0, bad0, _ = analyze(frameU2(vars_, []))
    assert bad0 < 1e-9
    keys = [s for s in sorted(lam0) if abs(lam0[s]) > 1e-9]
    a0 = units(lam0, keys)
    cols = []
    for p in range(-1, len(OPS)):
        for w in range(8):
            lam, bad, _ = analyze(frameU2(vars_, [(p, w, 1)]))
            if bad > 1e-9: continue
            dlt = np.round(units(lam, keys) - a0).astype(int) % 8
            # verify integer
            if np.max(np.abs(((units(lam, keys) - a0 + 0.5) % 8) - 0.5 - (((dlt + 0.5) % 8) - 0.5))) > 1e-6: continue
            cols.append(((p, w), tuple(dlt % 4)))
    target = tuple((-np.round(a0).astype(int)) % 4)
    # also allow overall pivot phase (S on pivot right before mux): adds uniform? handled by global: allow const shift of 0 or 2
    # BFS over subgroup of Z4^n
    n = len(keys)
    seen = {tuple([0] * n): []}
    frontier = [tuple([0] * n)]
    gens = {}
    for pw, c in cols:
        if any(c) and c not in gens: gens[c] = pw
    G = list(gens.items())
    while frontier:
        nf = []
        for v in frontier:
            for c, pw in G:
                u = tuple((x + y) % 4 for x, y in zip(v, c))
                if u not in seen:
                    seen[u] = seen[v] + [pw]; nf.append(u)
                    if len(seen) > 2000000: raise RuntimeError('big')
        frontier = nf
    sols = []
    for sh in range(4):
        tt = tuple((x + sh) % 4 for x in target)
        if tt in seen: sols.append(seen[tt])
    return keys, a0, sols, len(seen)

if __name__ == '__main__':
    combo = eval(sys.argv[1])
    vars_ = dict(zip(TOF, combo))
    keys, a0, sols, ns = solve(vars_)
    print('a0', np.round(a0).astype(int) % 8, 'subgroup', ns)
    print('sols', sols)
