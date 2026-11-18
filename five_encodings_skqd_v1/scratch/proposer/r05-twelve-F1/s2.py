from search import *
import collections, pickle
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
def solve_odd_sparse(A, rr, names, rng, odd_pos=((4, 4), (8, 3)), force=None):
    idx = [names.index(op) for op in odd_pos]
    for vals in itertools.product((1, 3, 5, 7), repeat=len(idx)):
        u = np.zeros(A.shape[1], dtype=np.int64)
        for i, v in zip(idx, vals): u[i] = v
        rem = (rr - A @ u) % 8
        base_keep = list(range(A.shape[1]))
        if force is not None:
            fc, fv = names.index(force[0]), force[1]
            u[fc] = fv; rem = (rr - A @ u) % 8; base_keep = [i for i in base_keep if i != fc]
        if (rem % 2).any(): continue
        k2 = P4.solve_mod8((2 * A[:, base_keep]) % 8, rem)
        if k2 is not None:
            kk = np.zeros(A.shape[1], dtype=np.int64); kk[base_keep] = k2; k2 = kk
        if k2 is None: continue
        keep = list(base_keep); order = list(base_keep); rng.shuffle(order)
        cur = (u + 2 * k2) % 8
        for c in order:
            if cur[c] % 2 or cur[c] == 0: continue
            trial = [x for x in keep if x != c]
            sub = P4.solve_mod8((2 * A[:, trial]) % 8, rem)
            if sub is not None:
                keep = trial; k = np.zeros(A.shape[1], dtype=np.int64); k[trial] = sub; cur = (u + 2 * k) % 8
        return {nm: int(v) for nm, v in zip(names, cur) if int(v) % 8}
    return None
res = P4.try_config(ctx, h1, S, comps, cent, hint['kinds'], hint['sw'], hint['sign'], hint['mwires'], hint['support'], (), hint['odd'])
_, terms, mw = res
wl = [AN if w == 'an' else w for w in mw]
tab = hk_table(list(terms))
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
tlimit = float(sys.argv[2]) if len(sys.argv) > 2 else 80
cfgs = []
for swap45 in (0, 1):
    for kinds in itertools.product(('rccx', 'rccxc'), repeat=5):
        for sw in itertools.product((0, 1), repeat=5):
            cfgs.append((swap45, kinds, sw))
rng.shuffle(cfgs)
t0 = time.time(); best = None; nev = 0
for swap45, kinds, sw in cfgs:
    if time.time() - t0 > tlimit: break
    ops = P4.P_ops(kinds, sw)
    if swap45: ops[11], ops[12] = ops[12], ops[11]
    A, rr, names = sysm(ops, hint['sign'])
    if P4.solve_mod8(A, rr) is None: continue
    for rep in range(4):
        force = [None, ((13, 0), 6), ((13, 0), 2), ((13, 0), 6)][rep]
        phases = solve_odd_sparse(A, rr, names, rng, force=force)
        if phases is None: continue
        v13 = phases.get((13, 0), 0)
        for an_after in (None, 8, 10):
            for it in range(4):
                chc = (rng.randrange(2), it % 2)
                path, c = sample_cycle(tab, rng)
                fr = drop_tail_diag(frame(ops, phases, an_after, chc))
                gs = eta_gates(PHI, -1) + fr + mux_r(path, terms, wl, ctx.theta, rng) + inverse(fr) + eta_gates(PHI, 1)
                g2 = merge_diag(gs)
                cp, _ = critical(g2)
                T = sum(g[0] in ('t', 'tdg') for g in g2)
                if best is not None and (T, cp) >= (best[0][0], best[0][1]): continue
                g3, L = schedule(g2); nev += 1
                if best is None or (T, L) < best[0]:
                    e = check(ctx, g3)
                    cx = sum(g[0] == 'cx' for g in g3)
                    if e[0] > 1e-9 or T > 60 or cx > 76: print('BAD', e, T, cx); continue
                    best = ((T, L), cp, swap45, kinds, sw, phases, an_after, chc, path, g3)
                    print(L, cp, swap45, kinds, sw, an_after, chc, 'T', T, round(time.time() - t0, 1), flush=True)
print('evals', nev)
pickle.dump(best, open('best_%s.pkl' % (sys.argv[1] if len(sys.argv) > 1 else '0'), 'wb'))
