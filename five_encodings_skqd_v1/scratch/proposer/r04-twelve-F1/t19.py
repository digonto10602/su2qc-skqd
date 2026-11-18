from feat import *
import itertools
ctx = ctxs()[0]; hint = PAR.HINTS[0]
S, h1, comps, cent = prep(ctx)
ops = PAR.P_ops(hint['kinds'], hint['sw'], hint['extra'])
phases = PAR.solve_phases(ops, S, comps, cent, hint['sign'])
def gates_with(inserts, neg):
    g = frame_gates_hook(ops, phases, inserts)
    tail = g[-7:]
    g = g[:-7]
    if neg: g += [('x', PAR.AN), ('ch', 6, 4), ('ch', PAR.AN, 0), ('x', PAR.AN)]
    else: g += [('ch', 6, 4), ('ch', PAR.AN, 0)]
    return g
ok = []
cands = [(p, w) for p in range(len(ops) + 1) for w in range(7)]
for (p, w) in cands:
    for neg in (0, 1):
        tg = table(ctx, h1, S, gates_with({p: [('cx', w, PAR.AN)]}, neg), 1)
        if tg is not None: ok.append((p, w, neg)); print('single', p, w, neg, len(tg), flush=True)
print('singles ok', len(ok))
