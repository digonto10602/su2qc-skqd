from search import *
import cProfile, pstats
res = P4.try_config(ctx, h1, S, comps, cent, hint['kinds'], hint['sw'], hint['sign'], hint['mwires'], hint['support'], (), hint['odd'])
_, terms, mw = res
wl = [AN if w == 'an' else w for w in mw]
ops = P4.P_ops(hint['kinds'], hint['sw'])
ph0 = P4.solve_phases(ops, S, comps, cent, hint['sign'], hint['odd'])
path = P4.held_karp(list(terms))
t0 = time.time()
gs = build_gates(ops, ph0, path, terms, wl, ctx.theta)
t1 = time.time(); g2 = merge_diag(gs); t2 = time.time(); g3, L = schedule(g2); t3 = time.time()
print(t1 - t0, t2 - t1, t3 - t2, L)
t0 = time.time(); tab = hk_table(list(terms)); print('hk', time.time() - t0)
rng = random.Random(0)
t0 = time.time(); p, c = sample_cycle(tab, rng); print('sample', time.time() - t0, c)
