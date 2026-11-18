import sys, time, itertools
sys.path.insert(0, '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-spinnet-F1')
import numpy as np
from eng import *
from fenc.compress import tasks


def analyse(ctx):
    r = ctx.roles
    L = r['link']; vx = r['x']['vertex']; vy = r['y']['vertex']
    xo = [w for w in r['x']['links'] if w != L]
    yo = [w for w in r['y']['links'] if w != L]
    used = {L, vx, vy, *xo, *yo}
    btw = [w for w in range(ctx.n_data) if w not in used]
    return L, vx, vy, xo, yo, btw


def intertwiner_vecs(ctx):
    L, vx, vy, xo, yo, btw = analyse(ctx)
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h)
    idx = {s: i for i, s in enumerate(st)}
    out = {}
    for v, oth in ((vx, xo), (vy, yo)):
        if len(oth) < 2:
            continue
        vec = None
        for i, s in enumerate(st):
            if (s >> L) & 1 and all((s >> w) & 1 for w in oth) and not (s >> v) & 1:
                s1 = s | (1 << v)
                if s1 not in idx:
                    continue
                j = idx[s1]
                for k in range(len(st)):
                    a, bb = h[i, k], h[j, k]
                    if abs(a) > 1e-12 or abs(bb) > 1e-12:
                        vec = (a, bb)
                        break
                if vec is not None:
                    break
        out[v] = vec
    return out


def mc_ry(target, controls, phi):
    m = len(controls)
    terms = []
    for r in range(m + 1):
        for S in itertools.combinations(controls, r):
            mm = 0
            for q in S:
                mm |= 1 << q
            terms.append((mm, (-1) ** r / 2 ** m))
    pre = [('sdg', target), ('h', target)]
    return pre + walk_ops(target, terms, phi / 2) + [inv(o) for o in reversed(pre)]


def mc_ry_res(target, controls, phi, rr):
    """multi-controlled Ry as a Gray walk in the Y basis; rr = index of the control whose final CX is dropped
    (leaves a CZ(control, target) residual) or None."""
    if rr is None:
        return mc_ry(target, controls, phi)
    m = len(controls)
    c = list(controls)
    last = c.pop(rr)
    c.append(last)
    # gray code over controls with the last toggled control = c[-1]
    seq = [0]
    for i in range(1, 2 ** m):
        g = i ^ (i >> 1)
        seq.append(g)
    # standard reflected gray code ends at 1 << (m-1): last toggled bit is the top control -> c[-1]
    ops = [('sdg', target), ('h', target)]
    cur = 0
    for g in seq:
        d = g ^ cur
        j = 0
        while d:
            if d & 1:
                ops.append(('cx', c[j], target))
            d >>= 1
            j += 1
        cur = g
        r = bin(g).count('1')
        ops.append(('rz', 2 * (phi / 2) * ((-1) ** r / 2 ** m), target))
    # cur == 1 << (m-1): closing CX(c[-1]) dropped
    ops += [('h', target), ('s', target)]
    return ops


def space(ctx):
    L, vx, vy, xo, yo, btw = analyse(ctx)
    vecs = intertwiner_vecs(ctx)
    ends = [(v, oth) for v, oth in ((vx, xo), (vy, yo)) if len(oth) >= 2]
    flagopts = []
    for v, oth in ends:
        vec = vecs[v]
        rot = vec is not None and abs(vec[1]) > 1e-12
        o = [('anc',), ('none',)]
        if not rot:
            for n1, n2 in ((0, 1), (1, 0), (1, 1)):
                o.append(('anc', n1, n2))
            for w in [q for q in range(ctx.n_data) if q not in oth and q not in (v,)]:
                for n1, n2 in ((0, 0), (0, 1), (1, 0), (1, 1)):
                    o.append(('xor', w, n1, n2) if (n1 or n2) else ('xor', w))
        flagopts.append(o)
    nrot = sum(1 for v, oth in ends if vecs[v] is not None and abs(vecs[v][1]) > 1e-12)
    dims = dict(
        fl=list(itertools.product(*flagopts)),
        flips=list(itertools.product((0, 1), repeat=nrot)),
        rres=list(itertools.product((None, 0, 1), repeat=nrot)),
        ryp=list(itertools.product((0, 1), repeat=nrot)),
        oq=[0, 1, 2],
        zs=[(), (vx,), (vy,), (vx, vy)],
        pf=[0, 1],
        mt=[('x', q) for q in xo] + [('y', q) for q in yo],
        vo=[0, 1],
        cz=[None, (vx, 0), (vx, 1), (vy, 0), (vy, 1)],
        nL=[0, 1], nM=[0, 1], t=[vx, vy], sw=[0, 1], kc=[0, 1])
    return dims


def gen_ops(ctx, opt):
    L, vx, vy, xo, yo, btw = analyse(ctx)
    n = ctx.n_data
    vecs = intertwiner_vecs(ctx)
    ends = [(v, oth) for v, oth in ((vx, xo), (vy, yo)) if len(oth) >= 2]
    nanc = 0
    pre = []
    flags = {}
    for (v, oth), f in zip(ends, opt['fl']):
        if f[0] == 'anc':
            a = n + nanc
            nanc += 1
            lit = f[1:] if len(f) == 3 else (0, 0)
            pre += margolus(oth[0], oth[1], a, lit[0], lit[1])
            if lit == (0, 0):
                flags[v] = a
        elif f[0] == 'xor':
            lit = f[2:] if len(f) == 4 else (0, 0)
            pre += margolus(oth[0], oth[1], f[1], lit[0], lit[1])
    rots = [(v, oth) for v, oth in ends if vecs[v] is not None and abs(vecs[v][1]) > 1e-12]
    s1 = []
    late = []
    for (v, oth), fp, rr, yp in zip(rots, opt['flips'], opt.get('rres', (None,) * len(rots)), opt.get('ryp', (0,) * len(rots))):
        vec = vecs[v]
        ang = np.arctan2((vec[1] / vec[0]).real, 1.0)
        if yp:
            late += mc_ry(v, [L], -2 * ang + (2 * np.pi if fp else 0.0))
            continue
        ctl = [L, flags[v]] if v in flags else [L] + list(oth)
        s1 += mc_ry_res(v, ctl, -2 * ang + (2 * np.pi if fp else 0.0), rr)
    s2 = [('z', q) for q in opt['zs']]
    side, mt = opt['mt']
    so, oo = (xo, yo) if side == 'x' else (yo, xo)
    s3 = [('cx', o, mt) for o in so if o != mt]
    s3 += [('cx', mt, L)] if opt['pf'] else []
    s3 += late
    oq = opt.get('oq', 0)
    if oq and len(oo) == 2:
        qa, qb = (oo[0], oo[1]) if oq == 1 else (oo[1], oo[0])
        s3 += [('cx', qb, qa), ('cx', qa, mt)]
    else:
        s3 += [('cx', o, mt) for o in oo]
    a_, b_ = (vx, vy) if opt['vo'] == 0 else (vy, vx)
    s4 = [('cx', a_, b_), ('ch', b_, a_)]
    cz = opt['cz']
    if cz is not None:
        s4 += ([('x', L)] if cz[1] else []) + [('cz', L, cz[0])] + ([('x', L)] if cz[1] else [])
    nL, nM, t = opt['nL'], opt['nM'], opt['t']
    s5 = margolus(L, mt, t, 1 - nL, 1 - nM) if opt['sw'] == 0 else margolus(mt, L, t, 1 - nM, 1 - nL)
    s6 = [('ch', b_, a_)] if opt['kc'] else []
    return pre + s1 + s2 + s3 + s4 + s5 + s6, nanc


def variants(ctx, fix=None):
    dims = space(ctx)
    if fix:
        for k, v in fix.items():
            dims[k] = [v]
    keys = list(dims)
    for combo in itertools.product(*[dims[k] for k in keys]):
        opt = dict(zip(keys, combo))
        ops, nanc = gen_ops(ctx, opt)
        yield opt, ops, nanc


def evaluate(ctx, maxv=None, top=8):
    st = [int(s) for s in ctx.states]
    hz = hnz(np.asarray(ctx.h))
    L = ctx.roles['link']
    res = []
    cnt = 0
    for opt, ops, nanc in variants(ctx):
        cnt += 1
        ntot = ctx.n_data + nanc
        psi = run(start(st), ops)
        pf = pivot_fixed(psi, L, ntot, hz, len(st))
        if pf is None:
            continue
        fixed, rest, imag = pf
        wc, terms = walsh_solve(fixed, rest, effort=0)
        res.append((2 * cx_cost(ops) + wc, cx_cost(ops), wc, nanc, opt, ops, fixed, rest, imag))
    res.sort(key=lambda r: (r[0], r[3]))
    out = []
    for r in res[:top]:
        wc, terms = walsh_solve(r[6], r[7], effort=2)
        out.append((2 * r[1] + wc, r[1], wc, len(terms), r[3], r[4]))
    out.sort(key=lambda r: (r[0], r[4]))
    return cnt, len(res), out


if __name__ == '__main__':
    t = tasks.get("spinnet-hop")
    keys = sys.argv[1:]
    for c in t.cases("full"):
        if keys and c.key not in keys:
            continue
        ctx = c.context(0.37)
        t0 = time.time()
        cnt, nv, out = evaluate(ctx)
        print(c.key, "variants", cnt, "valid", nv, "%.1fs" % (time.time() - t0))
        import json
        with open('scratch/proposer/r02-spinnet-F1/res_%s.json' % c.key, 'w') as fh:
            json.dump([[o[0], o[1], o[2], o[3], o[4], repr(o[5])] for o in out], fh)
        for o in out[:3]:
            print("   ", o)
