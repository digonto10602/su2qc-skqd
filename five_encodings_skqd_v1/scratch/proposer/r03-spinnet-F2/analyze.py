import sys, itertools, numpy as np
import harness, p002 as P, z8, tsp

def snapshots(st, N, ops):
    C = len(st)
    psi = np.zeros((2 ** N, C), complex)
    psi[np.asarray(st), np.arange(C)] = 1
    idx = np.arange(2 ** N)
    snaps = [psi.copy()]
    for op in ops:
        P._continue(psi, idx, [op])
        snaps.append(psi.copy())
    return snaps

def classical(psi, N, w):
    idx = np.arange(psi.shape[0])
    b = (idx >> w) & 1
    p1 = np.einsum('ij,ij->j', psi.conj() * b[:, None], psi).real
    if np.all((p1 < 1e-12) | (p1 > 1 - 1e-12)):
        return (p1 > 0.5).astype(np.int64)
    return None

def catalog(snaps, N):
    funcs = {}
    for t, psi in enumerate(snaps):
        for w in range(N):
            v = classical(psi, N, w)
            if v is not None:
                funcs.setdefault(tuple(v), (t, w))
    return funcs

def absorbable(g, funcs):
    F = list(funcs)
    A = np.array([list(f) for f in F] + [[1] * len(g)]).T
    for mult, tgt in ((4, 1), (2, 2), (1, 4)):
        # coefficients restricted to multiples of mult
        c = z8.solve_mod8(A * mult % 8, (4 * g) % 8)
        if c is not None:
            return mult, c
    return None

def run(keys=None):
    tot0 = tot1 = tot2 = 0
    for ctx in harness.ctxs(0.37, keys):
        W, typ, sup, order, others, nanc = P.plan(ctx)
        st = [int(s) for s in ctx.states]
        N = ctx.n_data + nanc
        L = ctx.roles['link']
        snaps = snapshots(st, N, W)
        funcs = catalog(snaps, N)
        mid = snaps[-1]
        Lm = classical(mid, N, L)
        midv = {w: classical(mid, N, w) for w in others}
        cls = [i for i, w in enumerate(others) if midv[w] is not None]
        terms = [S for S in sup]
        # closed cost
        c0 = tsp.path_cost(0, [S for S in terms if S != 0], 0)[0]
        # absorbable strays
        ok = {}
        for r in range(0, len(cls) + 1):
            for comb in itertools.combinations(cls, r):
                s = sum(1 << i for i in comb)
                par = np.zeros(len(st), np.int64)
                for i in comb:
                    par ^= midv[others[i]]
                g = Lm & par
                a = absorbable(g, funcs)
                if a is not None:
                    ok[s] = a[0]
        pts = list(terms)
        best1 = min(tsp.path_cost(0, [S for S in pts if S != 0], a)[0] for a in ok)
        best2 = None
        oks = sorted(ok, key=lambda s: bin(s).count('1'))
        for a in oks:
            for b in oks:
                c = tsp.path_cost(b, [S for S in pts if S != b], a)[0] if len(pts) <= 13 else None
                if c is not None and (best2 is None or c < best2):
                    best2 = c
        fr = P.cx_cost(P.peephole(W + P.rotation_ops(L, typ, sup, order, others, 0.37) + P.inverse(W)))
        print(ctx.case, 'tot', fr, 'walk closed', c0, 'open1', best1, 'open2', best2, 'n_ok', len(ok), 'nterms', len(sup), {bin(s): m for s, m in list(ok.items())[:8]}, flush=True)

if __name__ == '__main__':
    run(sys.argv[1:] or None)
