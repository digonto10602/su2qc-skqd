from search import *
def mux_r(path, terms, wl, theta, rng):
    g = [('h', 6)]; cur = 0; done = set()
    for m in path:
        dm = m ^ cur; bits = [k for k in range(len(wl)) if (dm >> k) & 1]
        rng.shuffle(bits)
        for k in bits: g.append(('cx', wl[k], 6))
        cur = m
        if m in terms and m not in done:
            g.append(('rz', 6, theta * terms[m])); done.add(m)
    g.append(('h', 6)); return g
res = P4.try_config(ctx, h1, S, comps, cent, hint['kinds'], hint['sw'], hint['sign'], hint['mwires'], hint['support'], (), hint['odd'])
_, terms, mw = res
wl = [AN if w == 'an' else w for w in mw]
tab = hk_table(list(terms))
ops = P4.P_ops(hint['kinds'], hint['sw'])
rng = random.Random(1)
ph0 = P4.solve_phases(ops, S, comps, cent, hint['sign'], hint['odd'])
phs = solve_sparse(ops, hint['sign'], [(4, 4), (8, 3)])
print('phases 004', len(ph0), ph0); print('sparse', len(phs), phs)
t0 = time.time()
best = None
for an_after in (None, 2, 8, 9, 10, 11):
    for phases in (ph0, phs):
        for it in range(30):
            path, c = sample_cycle(tab, rng)
            fr = frame(ops, phases, an_after); fr = drop_tail_diag(fr)
            mx = mux_r(path, terms, wl, ctx.theta, rng)
            gs = eta_gates(PHI, -1) + fr + mx + inverse(fr) + eta_gates(PHI, 1)
            L, g3 = evaluate(gs)
            if best is None or L < best[0]:
                best = (L, an_after, phases is phs, path)
                print(L, an_after, phases is phs, 'T', sum(g[0] in ('t', 'tdg') for g in g3), 'cx', sum(g[0] == 'cx' for g in g3), check(ctx, g3), round(time.time() - t0, 1), flush=True)
