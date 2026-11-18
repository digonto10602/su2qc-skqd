import sys, time, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import prog_draft as G, numpy as np
import fenc.compress.tasks as T

def prefix_t(ctx, cfg, tgt):
    """like G.prefix but norot flags may target a between wire (tgt[tag] = wire) instead of an ancilla."""
    lm, orient, pol = cfg
    L, vx, vy, ox, oy = G.roles(ctx)
    ends = G.ends_info(ctx)
    n = ctx.n_data
    # reassign ancilla indices: only ends without a data target get ancillas
    fw = {}; na = 0
    for tag, v, o, beta, f in ends:
        if beta == 0.0 and tgt.get(tag) is not None: fw[tag] = tgt[tag]
        else: fw[tag] = n + na; na += 1
    ops = []
    for tag, v, o, beta, f in ends:
        p0, p1 = pol.get(tag, (0, 0)) if beta == 0.0 else (0, 0)
        xs = [('x', o[0])] * p0 + [('x', o[1])] * p1
        ops += xs + G.marg(o[0], o[1], fw[tag]) + xs
    for tag, v, o, beta, f in ends:
        if beta != 0.0: ops += G.c2ry(fw[tag], L, v, -2 * beta)
    q = {'x': ox[0] if len(ox) == 1 else None, 'y': oy[0] if len(oy) == 1 else None}
    for tag, v, o, beta, f in ends:
        a, b = (o[0], o[1]) if orient.get(tag, 0) == 0 else (o[1], o[0])
        ops.append(('cx', a, b)); q[tag] = b
    ls = q[lm[0]]; mt = q[lm[1]]; ms = q['x'] if lm[1] == 'y' else q['y']
    ops += [('cx', ls, L), ('cx', ms, mt)]
    return ops, na, mt

def evaluate(ctx, cfg, tgt, vi, st, h):
    n = ctx.n_data; L = ctx.roles['link']
    pre, nanc, mt = prefix_t(ctx, cfg, tgt)
    N = n + nanc
    W0 = pre + G.core_variants(ctx, mt)[vi]
    r = G.pivot_D(G.simulate(st, N, W0), h, L)
    if r is None: return None
    typ, D = r
    others = [w for w in range(N) if w != L]
    Dr = {}
    for k, val in D.items(): Dr[sum(((k >> w) & 1) << i for i, w in enumerate(others))] = val
    (wc, nt), sup, order = G.sparse_walsh(Dr, N - 1)
    extras, sup2 = G.basis_opt(sup, N - 1)
    wc2, order2 = G.walk(list(sup2))
    W = W0 + [('cx', others[a], others[b]) for a, b in extras]
    ops = G.peephole(W + G.rotation_ops(L, typ, sup2, order2, others, 0.37) + G.inverse(W))
    return (G.cx_cost(ops), len(sup2), N)

t = T.get('spinnet-hop')
for c in t.cases('full'):
    if c.key not in sys.argv[1:]: continue
    ctx = c.context(0.37); t0 = time.time()
    st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
    ends = G.ends_info(ctx); L, vx, vy, ox, oy = G.roles(ctx)
    tags3 = [e[0] for e in ends]; norot = [e[0] for e in ends if e[3] == 0.0]
    used = {L, vx, vy, *ox, *oy}
    btw = [w for w in range(ctx.n_data) if w not in used]
    res = []
    for pols in itertools.product(((0,0),(0,1),(1,0),(1,1)), repeat=len(norot)):
        for tg in itertools.product([None] + btw, repeat=len(norot)):
            tgt = dict(zip(norot, tg)); cfg = (('x','y'), {x: 0 for x in tags3}, dict(zip(norot, pols)))
            for vi in G.VARIANTS_3:
                r = evaluate(ctx, cfg, tgt, vi, st, h)
                if r: res.append((r, pols, tg, vi))
    res.sort()
    print(c.key, res[:3], '%.0fs' % (time.time() - t0), flush=True)
