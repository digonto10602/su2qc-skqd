from lib import *
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
tlimit = float(sys.argv[2]) if len(sys.argv) > 2 else 80
t0 = time.time(); best = None; nev = 0; nsolv = 0; ntry = 0
while time.time() - t0 < tlimit:
    kinds = tuple(rng.choice(('rccx', 'rccxc')) for _ in range(5)); sw = tuple(rng.randrange(2) for _ in range(5))
    base = P4.P_ops(kinds, sw)
    ops = rand_topo(base, dag(base), rng); ntry += 1
    A, rr, names = sysm(ops, hint['sign'])
    if P4.solve_mod8(A, rr) is None: continue
    nsolv += 1
    for rep in range(3):
        force = [None, ((len(ops), 0), 6), ((len(ops), 0), 2)][rep]
        try:
            phases = solve_odd_sparse(A, rr, names, rng, force=force)
        except ValueError:
            phases = None
        if phases is None: continue
        for an_after in (None, rng.randrange(len(ops))):
            for it in range(4):
                chc = (rng.randrange(2), it % 2)
                path, c = sample_cycle(tab, rng)
                try:
                    fr = drop_tail_diag(frame(ops, phases, an_after, chc))
                except Exception:
                    continue
                gs = eta_gates(PHI, -1) + fr + mux_r(path, terms, wl, ctx.theta, rng) + inverse(fr) + eta_gates(PHI, 1)
                g2 = merge_diag(gs)
                T = sum(g[0] in ('t', 'tdg') for g in g2)
                cp, _ = critical(g2)
                if best is not None and (T, cp) >= (best[0][0], best[1]) and (T, cp - 4) >= best[0]: continue
                g3, L = schedule_r(g2, rng, 1.0, 6); nev += 1
                if best is None or (T, L) < best[0]:
                    e = check(ctx, g3)
                    cx = sum(g[0] == 'cx' for g in g3)
                    if e[0] > 1e-9 or T > 60 or cx > 76: continue
                    best = ((T, L), cp, ops, phases, an_after, chc, path, g3)
                    print(T, L, cp, kinds, sw, an_after, chc, round(time.time() - t0, 1), flush=True)
print('tries', ntry, 'solvable', nsolv, 'evals', nev)
pickle.dump(best, open('b3_%s.pkl' % (sys.argv[1] if len(sys.argv) > 1 else '0'), 'wb'))
