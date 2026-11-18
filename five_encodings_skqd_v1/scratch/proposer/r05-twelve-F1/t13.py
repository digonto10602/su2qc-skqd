from search import *
import collections
def sysr(ops):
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
    return np.array(rows) % 8, np.array(srow) % 8, np.array(rhs) % 8, names
cnt = collections.Counter()
for swap45 in (0, 1):
    for kinds in itertools.product(('rccx', 'rccxc'), repeat=5):
        for sw in itertools.product((0, 1), repeat=5):
            ops = P4.P_ops(kinds, sw)
            if swap45: ops[11], ops[12] = ops[12], ops[11]
            A, Sg, r, names = sysr(ops)
            M = np.concatenate([A, Sg], axis=1)
            if P4.solve_mod8(M, r) is None: continue
            c12 = names.index((12, 0)); keep = [i for i in range(M.shape[1]) if i != c12]
            ok0 = P4.solve_mod8(M[:, keep], r) is not None
            ok4 = P4.solve_mod8(M[:, keep], (r - 4 * A[:, c12]) % 8) is not None
            cnt[(swap45, ok0, ok4)] += 1
print(cnt)
