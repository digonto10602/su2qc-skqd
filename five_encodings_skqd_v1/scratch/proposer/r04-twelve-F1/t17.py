from feat import *
from scipy.optimize import linprog
ctx = ctxs()[0]; hint = PAR.HINTS[0]
S, h1, comps, cent = prep(ctx)
ops = PAR.P_ops(hint['kinds'], hint['sw'], hint['extra'])
phases = PAR.solve_phases(ops, S, comps, cent, hint['sign'])
base = frame_gates_hook(ops, phases, {})
t0 = table(ctx, h1, S, base, 1)
print('base patterns', len(t0))
def l1sparse(tgt, nb):
    pats = sorted(tgt); y = np.array([tgt[p] for p in pats])
    W = np.array([[(-1) ** bin(p & m).count('1') for m in range(1 << nb)] for p in pats], float)
    best = None
    w = np.ones(1 << nb)
    for it in range(6):
        n = W.shape[1]
        c = np.concatenate([w, w])
        res = linprog(c, A_eq=np.concatenate([W, -W], axis=1), b_eq=y, bounds=(0, None), method='highs')
        x = res.x[:n] - res.x[n:]
        sup = [m for m in range(n) if abs(x[m]) > 1e-7]
        # refit on support
        cc = np.linalg.lstsq(W[:, sup], y, rcond=None)[0]
        if np.abs(W[:, sup] @ cc - y).max() < 1e-9:
            if best is None or len(sup) < len(best): best = sup
        w = 1.0 / (np.abs(x) + 1e-3)
    return best
print('base L1 support', len(l1sparse(t0, 7)))
seen = set()
for p in range(len(ops) + 1):
    for w in range(7):
        gates = frame_gates_hook(ops, phases, {p: [('cx', w, 'g1')]})
        tg = table(ctx, h1, S, gates, 2)
        if tg is None: continue
        key = tuple(sorted(tg.items()))
        if key in seen: continue
        seen.add(key)
        sp = l1sparse(tg, 8)
        print(p, w, 'patterns', len(tg), 'support', None if sp is None else len(sp), flush=True)
