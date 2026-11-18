"""local search over block lists starting from template optima."""
import sys, time, itertools, random
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *

def blocks_of(ctx, opt):
    """same as gen_ops but returning blocks"""
    L, vx, vy, xo, yo, btw = analyse(ctx)
    n = ctx.n_data
    vecs = intertwiner_vecs(ctx)
    ends = [(v, oth) for v, oth in ((vx, xo), (vy, yo)) if len(oth) >= 2]
    nanc = 0; B = []; flags = {}
    for (v, oth), f in zip(ends, opt['fl']):
        if f[0] == 'anc':
            a = n + nanc; nanc += 1
            B.append(('marg', (oth[0], oth[1], a, 0, 0)))
            flags[v] = a
        elif f[0] == 'xor':
            B.append(('marg', (oth[0], oth[1], f[1], 0, 0)))
    rots = [(v, oth) for v, oth in ends if vecs[v] is not None and abs(vecs[v][1]) > 1e-12]
    for (v, oth), fp in zip(rots, opt['flips']):
        vec = vecs[v]
        ang = np.arctan2((vec[1] / vec[0]).real, 1.0)
        ctl = [L, flags[v]] if v in flags else [L] + list(oth)
        B.append(('ops', tuple(mc_ry(v, ctl, -2 * ang + (2 * np.pi if fp else 0.0)))))
    for q in opt['zs']: B.append(('g', ('z', q)))
    if opt['pf']:
        for o in xo: B.append(('g', ('cx', o, L)))
    mt = opt['mt']
    for o in xo + yo:
        if o != mt: B.append(('g', ('cx', o, mt)))
    a_, b_ = (vx, vy) if opt['vo'] == 0 else (vy, vx)
    B += [('g', ('cx', a_, b_)), ('g', ('ch', b_, a_))]
    cz = opt['cz']
    if cz is not None:
        if cz[1]: B.append(('g', ('x', L)))
        B.append(('g', ('cz', L, cz[0])))
        if cz[1]: B.append(('g', ('x', L)))
    nL, nM, t = opt['nL'], opt['nM'], opt['t']
    B.append(('marg', (L, mt, t, 1 - nL, 1 - nM) if opt['sw'] == 0 else (mt, L, t, 1 - nM, 1 - nL)))
    if opt['kc']: B.append(('g', ('ch', b_, a_)))
    return B, nanc

def ops_of(B):
    out = []
    for kind, x in B:
        if kind == 'g': out.append(x)
        elif kind == 'ops': out += list(x)
        elif kind == 'marg': out += margolus(*x)
    return out

class Ev:
    def __init__(self, ctx):
        self.ctx = ctx
        self.st = [int(s) for s in ctx.states]
        self.hz = hnz(np.asarray(ctx.h))
        self.L = ctx.roles['link']
        self.cache = {}
    def __call__(self, B, nanc, effort=0):
        key = (tuple(B), effort)
        if key in self.cache: return self.cache[key]
        ops = ops_of(B)
        pf = pivot_fixed(run(start(self.st), ops), self.L, self.ctx.n_data + nanc, self.hz, len(self.st))
        if pf is None:
            r = None
        else:
            fixed, rest, imag = pf
            wc, terms = walsh_solve(fixed, rest, effort)
            r = (2 * cx_cost(ops) + wc, wc, len(terms))
        self.cache[key] = r
        return r

def moves(B, wires, L):
    lib = []
    for i in wires:
        for j in wires:
            if i == j: continue
            lib.append(('g', ('cx', i, j))); lib.append(('g', ('ch', i, j)))
            if i < j: lib.append(('g', ('cz', i, j)))
    for k in range(len(B)):
        if B[k][0] in ('g', 'marg'):
            yield B[:k] + B[k + 1:]
    for k in range(len(B) + 1):
        for g in lib:
            yield B[:k] + [g] + B[k:]
    for k in range(len(B)):
        if B[k][0] == 'marg':
            a, b, t, na, nb = B[k][1]
            for alt in [(b, a, t, nb, na), (a, b, t, 1 - na, nb), (a, b, t, na, 1 - nb)]:
                yield B[:k] + [('marg', alt)] + B[k + 1:]
        if B[k][0] == 'g' and B[k][1][0] in ('cx','ch','cz'):
            for g in lib:
                yield B[:k] + [g] + B[k + 1:]

def climb(ctx, B, nanc, ev, rounds=6, tlimit=300):
    wires = list(range(ctx.n_data + nanc))
    cur = ev(B, nanc)
    t0 = time.time()
    seen = {tuple(B)}
    frontier = [(cur, B)]
    best = (cur, B)
    for r in range(rounds):
        nxt = []
        for c0, B0 in frontier:
            for B1 in moves(B0, wires, ctx.roles['link']):
                tb = tuple(B1)
                if tb in seen: continue
                seen.add(tb)
                c1 = ev(B1, nanc)
                if c1 is None: continue
                if c1[0] <= c0[0]:
                    nxt.append((c1, B1))
                if time.time() - t0 > tlimit: break
        if not nxt: break
        nxt.sort(key=lambda x: x[0])
        frontier = nxt[:4]
        if frontier[0][0] < best[0]:
            best = frontier[0]
        print("  round", r, "best", best[0], "frontier", [f[0] for f in frontier], "%.0fs" % (time.time() - t0), flush=True)
        if time.time() - t0 > tlimit: break
    return best

if __name__ == '__main__':
    t = tasks.get("spinnet-hop")
    key = sys.argv[1]; tl = float(sys.argv[2]) if len(sys.argv) > 2 else 300
    c = [c for c in t.cases("full") if c.key == key][0]
    ctx = c.context(0.37)
    cnt, nv, out = evaluate(ctx, top=4)
    ev = Ev(ctx)
    for o in out[:2]:
        opt = o[5]
        B, nanc = blocks_of(ctx, opt)
        print(key, "start", o[:4], ev(B, nanc), flush=True)
        best = climb(ctx, B, nanc, ev, tlimit=tl)
        r2 = ev(best[1], nanc, effort=2)
        print(key, "RESULT", best[0], "refined", r2)
        for b in best[1]: print("    ", b if b[0] != 'ops' else ('ops', len(b[1])))
