from gen import *
from lower import lower
ctx = ctxs()[0]
hint = P4.HINTS[0]
S, h1, comps, cent = prep(ctx)
ops = P4.P_ops(hint['kinds'], hint['sw'])
phases = P4.solve_phases(ops, S, comps, cent, hint['sign'], hint['odd'])
res = P4.try_config(ctx, h1, S, comps, cent, hint['kinds'], hint['sw'], hint['sign'], hint['mwires'], hint['support'], (), hint['odd'])
_, terms, mw = res
wl = [AN if w == 'an' else w for w in mw]
path = P4.held_karp(list(terms))
fr = frame(ops, phases)
gs = full(fr, mux(path, terms, wl, ctx.theta), cmath.phase(ctx.eta))
print('raw depth', depth(gs, 8), 'n', len(gs), 'cx', sum(g[0] == 'cx' for g in gs), 'T', sum(g[0] in ('t', 'tdg') for g in gs))
print('check', check(ctx, gs))
g2 = merge_diag(gs)
print('merged depth', depth(g2, 8), 'n', len(g2), 'T', sum(g[0] in ('t', 'tdg') for g in g2))
g3, L = schedule(g2)
print('sched depth', depth(g3, 8), L, 'check', check(ctx, g3))
import collections
c = collections.Counter(w for g in g2 for w in wires(g)); print(sorted(c.items()))
# per-layer listing of wire 6 activity
d = [0]*8; 
for g in g3:
    ws = wires(g); m = max(d[w] for w in ws) + 1
    for w in ws: d[w] = m
    if 6 in ws or g[0]=='cx': pass
fr2 = merge_diag(fr)
print('frame alone depth', schedule(fr2)[1], 'mux depth', depth(mux(path, terms, wl, 0.3), 8))
