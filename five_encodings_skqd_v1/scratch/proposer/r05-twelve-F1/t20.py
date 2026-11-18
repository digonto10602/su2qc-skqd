from lib import *
import pickle
best = pickle.load(open('best_2.pkl', 'rb'))
(T, L), cp, swap45, kinds, sw, phases, an_after, chc, path, g3 = best
print(dict(T=T, L=L, swap45=swap45, kinds=kinds, sw=sw, an_after=an_after, chc=chc))
print('phases', dict(sorted(phases.items())))
print('path', path)
print('terms', sorted(terms))
ops = P4.P_ops(kinds, sw)
if swap45: ops[11], ops[12] = ops[12], ops[11]
for c in ctxs():
    Sx, h1x, compsx, centx = prep(c)
    pos, ph = P4.trace(ops, Sx)
    # verify the stored phases satisfy the system for this case
    A, rr, names = None, None, None
    # rebuild sysm for this case
    ph = (ph + P4.landing_phase(pos[-1])) % 8
    ok = True
    def val(code_idx):
        return sum(v * P4.bit(pos[p][code_idx], w) for (p, w), v in phases.items())
    for ci, comp in enumerate(compsx):
        s0 = comp[0]
        for s in comp[1:]:
            d = (val(s) - val(s0) + ph[s] - ph[s0] + 4 * hint['sign'][ci] * ((s in centx) - (s0 in centx))) % 8
            if d: ok = False
    print(c.case, 'phases valid', ok, len(compsx))
