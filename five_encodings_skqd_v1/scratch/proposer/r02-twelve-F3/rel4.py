import sys, cmath, itertools, numpy as np
sys.path.insert(0, 'scratch/proposer/r02-twelve-F3')
from rel1 import OPS, TOF, emit_op, ctx, S, h1, PIV
from qiskit.quantum_info import Operator
N = 256
def opU(o, var):
    fb = ctx.new_builder(); fb.alloc(1); emit_op(fb, o, var); return Operator(fb.circuit()).data
CACHE = {}
def getU(i, var):
    k = (i, var)
    if k not in CACHE: CACHE[k] = opU(OPS[i], var)
    return CACHE[k]
bits = np.array([[(s >> w) & 1 for w in range(8)] for s in range(N)])
pb = 1 << PIV

def Gof(V):
    Vs = V[:, S]; return Vs @ h1 @ Vs.conj().T, np.abs(Vs).sum(1) > 1e-9

def slots(G, occ):
    lam = {}; G2 = G.copy()
    for s in range(N):
        if s & pb: continue
        if occ[s] or occ[s | pb]:
            lam[s] = G[s, s | pb]; G2[s, s | pb] = 0; G2[s | pb, s] = 0
    return lam, np.abs(G2).max()

def analyze_combo(combo, extra_quad=True):
    vars_ = dict(zip(TOF, combo))
    Us = [getU(i, vars_.get(i, 0)) for i in range(len(OPS))]
    pre = [np.eye(N)]
    for U in Us: pre.append(U @ pre[-1])
    suf = [np.eye(N)] * (len(Us) + 1)
    for i in range(len(Us) - 1, -1, -1): suf[i] = suf[i + 1] @ Us[i]
    V = pre[-1]
    G, occ = Gof(V); lam0, bad = slots(G, occ)
    if bad > 1e-9: return None
    keys = [s for s in sorted(lam0) if abs(lam0[s]) > 1e-9]
    a0 = np.array([cmath.phase(lam0[s]) / (np.pi / 4) for s in keys])
    def probe(diag, pos):
        Vp = suf[pos] @ (diag[:, None] * pre[pos])
        G, occ = Gof(Vp); lam, bad = slots(G, occ)
        if bad > 1e-9: return None
        a = np.array([cmath.phase(lam[s]) / (np.pi / 4) for s in keys]) - a0
        r = np.round(a)
        if np.max(np.abs(a - r)) > 1e-6: return None
        return tuple(int(x) % 4 for x in r)
    free = {}; paid = {}
    w8 = np.exp(1j * np.pi / 4)
    for pos in range(len(OPS) + 1):
        for w in range(8):
            c = probe(w8 ** bits[:, w], pos)
            if c and any(c) and c not in free: free[c] = ('p', pos, w)
        if extra_quad:
            for w1, w2 in itertools.combinations(range(8), 2):
                c = probe(1j ** (bits[:, w1] * bits[:, w2]), pos)
                if c and any(c) and c not in free and c not in paid: paid[c] = ('cs', pos, w1, w2)
    n = len(keys)
    seen = {tuple([0] * n): []}; fr = [tuple([0] * n)]
    G_ = list(free.items())
    while fr:
        nf = []
        for v in fr:
            for c, g in G_:
                u = tuple((x + y) % 4 for x, y in zip(v, c))
                if u not in seen: seen[u] = seen[v] + [g]; nf.append(u)
        fr = nf
    tgt = [(-int(round(x))) % 4 for x in a0]
    best = None
    for sh in range(4):
        tt = tuple((x + sh) % 4 for x in tgt)
        if tt in seen: return (0, seen[tt], keys)
    for c, g in paid.items():
        for sh in range(4):
            tt = tuple((x + sh - y) % 4 for x, y in zip(tgt, c))
            if tt in seen: return (4, seen[tt] + [g], keys)
    return (99, None, keys)

if __name__ == '__main__':
    res = []
    for combo in itertools.product(range(4), repeat=len(TOF)):
        cost = sum({0: 6, 1: 3, 2: 3, 3: 4}[c] for c in combo)
        if cost > 28: continue
        r = analyze_combo(combo)
        if r is None: continue
        tot = 2 * cost + r[0]
        res.append((tot, combo, r[0], r[1]))
        if r[0] < 99: print(tot, combo, r[0], r[1], flush=True)
    res.sort(key=lambda x: x[0])
    print('BEST', res[:5])
