import sys, numpy as np, harness, dev, ast
def gf2_rank_rows(rows, k):
    basis = []
    for r in rows:
        for b in basis:
            r = min(r, r ^ b)
        if r:
            basis.append(r)
    return basis
def relations(pats, k):
    z0 = pats[0]
    basis = gf2_rank_rows([p ^ z0 for p in pats], k)
    # R = {r : popcount(r & b) even for all b in basis}
    R = [r for r in range(1 << k) if all(bin(r & b).count('1') % 2 == 0 for b in basis)]
    return R, z0
if __name__ == '__main__':
    case = sys.argv[1]; cfg = ast.literal_eval(sys.argv[2])
    ctx = harness.ctxs(0.37, [case])[0]
    st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
    p = dev.frame_eval(ctx, cfg, st, h, light=True)
    print(p['cost'])
    # recompute D patterns
    V = dev.simulate(st, p['N'], p['W'])
    typ, D = dev.pivot_D(V, h, ctx.roles['link'])
    others = p['others']
    pats = sorted(set(sum(((k_ >> w) & 1) << i for i, w in enumerate(others)) for k_ in D))
    R, z0 = relations(pats, len(others))
    print('k', len(others), 'npat', len(pats), 'dimR', len(R).bit_length() - 1, [bin(r) for r in R][:10])
