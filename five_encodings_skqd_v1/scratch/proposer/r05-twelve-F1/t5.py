from common import *
import itertools, collections
ctx = ctxs()[0]
hint = P4.HINTS[0]
S, h1, comps, cent = prep(ctx)
def sysm(ops, sign):
    pos, ph = P4.trace(ops, S)
    ph = (ph + P4.landing_phase(pos[-1])) % 8
    names = [(p, w) for p in range(len(pos)) for w in range(7)]
    Ac = np.array([P4.bit(pos[p], w) for p, w in names]).T
    rows = []; rhs = []; srow = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            sv = [0] * len(comps); sv[ci] = 4 * ((s in cent) - (s0 in cent))
            rows.append(Ac[s] - Ac[s0]); srow.append(sv); rhs.append(-(ph[s] - ph[s0]))
    A = np.array(rows) % 8; Sg = np.array(srow); r = np.array(rhs) % 8
    return A, Sg, r, names
cnt = collections.Counter()
for kinds in itertools.product(('rccx', 'rccxc'), repeat=5):
    for sw in itertools.product((0, 1), repeat=5):
        ops = P4.P_ops(kinds, sw)
        A, Sg, r, names = sysm(ops, hint['sign'])
        rr = (r - Sg @ np.array(hint['sign'])) % 8
        ev = P4.solve_mod8((2 * A) % 8, rr) is not None if not (rr % 2).any() else False
        anyk = P4.solve_mod8(A, rr) is not None
        # any sign, even only
        evs = P4.solve_mod8(np.concatenate([(2 * A) % 8, Sg], axis=1), r) is not None
        cnt[(anyk, ev, evs)] += 1
print(cnt)
