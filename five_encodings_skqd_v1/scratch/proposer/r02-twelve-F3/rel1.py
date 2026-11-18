import itertools, cmath, numpy as np, sys
from qiskit.quantum_info import Operator
import fenc.compress.tasks as T
t = T.get("twelve-hop"); cs = t.cases("full")
ctx = [c for c in cs if c.name == 'eta=+1'][0].context(0.37) if hasattr(cs[0],'name') else cs[1].context(0.37)
PIV = 1
FOLD_L = [('cx', 0, 1), ('cx', 0, 5), ('ccx', 1, 1, 5, 1, 0), ('cch', 1, 1, 6, 1, 0),
          ('cx', 0, 5), ('cx', 1, 6), ('cx', 6, 0)]
FOLD_R = [('z', 4), ('cx', 3, 2), ('cx', 3, 4), ('ccx', 2, 1, 4, 1, 3), ('cch', 2, 1, 7, 1, 3),
          ('cx', 3, 4), ('cx', 2, 7), ('cx', 7, 3)]
CORE = [('cx', 0, 3), ('cx', 1, 2), ('cch', 3, 1, 2, 0, 0), ('ccx', 1, 0, 3, 0, 0), ('cx', 1, 0), ('cx', 1, 3)]
KILL = [('rccx', 3, 0, 5, 0, 6), ('rccx', 0, 0, 7, 0, 6)]
OPS = [('cx', 6, 7)] + FOLD_L + FOLD_R + CORE + KILL
TOF = [i for i, o in enumerate(OPS) if o[0] in ('ccx', 'cch')]

def rel4(b, a, c, t):
    # CCX * CSdg(a,c): H, parity network on t, H
    b.h(t); b.t(t); b.cx(a, t); b.tdg(t); b.cx(c, t); b.t(t); b.cx(a, t); b.tdg(t); b.cx(c, t); b.h(t)

def emit_op(b, it, var):
    nm = it[0]
    if nm == 'cx': b.cx(it[1], it[2]); return
    if nm == 'z': b.z(it[1]); return
    if nm == 'ph': b.p(it[2], it[1]); return
    _, a, pa, c, pc, t = it
    if not pa: b.x(a)
    if not pc: b.x(c)
    if var == 0: f = lambda: b.ccx(a, c, t)
    elif var == 1: f = lambda: b.rccx(a, c, t)
    elif var == 2: f = lambda: b.rccx(c, a, t)
    elif var == 3: f = lambda: rel4(b, a, c, t)
    if nm == 'rccx': b.rccx(a, c, t)
    elif nm == 'cch':
        b.sdg(t); b.h(t); b.t(t); b.h(t); b.s(t)
        f()
        b.sdg(t); b.h(t); b.tdg(t); b.h(t); b.s(t)
    else: f()
    if not pa: b.x(a)
    if not pc: b.x(c)

phi = cmath.phase(ctx.eta)
S = np.asarray(ctx.states, dtype=np.int64)
H = np.asarray(ctx.h)
d = np.exp(1j * phi * (((S >> 0) & 1) + ((S >> 1) & 1)))
h1 = d.conj()[:, None] * H * d[None, :]

def frameU(vars_):
    fb = ctx.new_builder(); fb.alloc(1)
    for i, o in enumerate(OPS):
        emit_op(fb, o, vars_.get(i, 0))
    return Operator(fb.circuit()).data

def analyze(U):
    V = U[:, S]; G = V @ h1 @ V.conj().T
    pb = 1 << PIV
    occ = np.abs(V).sum(1) > 1e-9
    lam = {}
    G2 = G.copy()
    for s in range(G.shape[0]):
        if s & pb: continue
        if occ[s] or occ[s | pb]:
            lam[s] = G[s, s | pb]; G2[s, s | pb] = 0; G2[s | pb, s] = 0
    return lam, np.abs(G2).max(), occ

if __name__ == '__main__':
    print(TOF, ctx.eta)
    res = []
    for combo in itertools.product(range(4), repeat=len(TOF)):
        vars_ = dict(zip(TOF, combo))
        lam, bad, occ = analyze(frameU(vars_))
        if bad > 1e-9: continue
        ph = sorted(set(round((cmath.phase(v) / (np.pi / 4))) % 8 for v in lam.values() if abs(v) > 1e-9))
        cost = sum({0: 6, 1: 3, 2: 3, 3: 4}[c] for c in combo)
        res.append((cost, combo, ph))
    res.sort()
    print(len(res))
    for r in res[:30]: print(r)
