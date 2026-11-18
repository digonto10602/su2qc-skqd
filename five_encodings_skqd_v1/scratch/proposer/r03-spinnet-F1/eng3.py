"""round-3 engine: wire-time phase functions, Z/4 module algebra, free signs, open walks."""
import itertools
import numpy as np
from p2 import *  # noqa


# ---------------------------------------------------------------- Z/2^k Howell form
class Howell:
    def __init__(self, gens, mod):
        self.mod = mod
        k = 0
        while (1 << k) < mod:
            k += 1
        self.k = k
        rows = [np.array(g, dtype=np.int64) % mod for g in gens]
        self.piv = []  # (col, val, row)
        n = len(rows[0]) if rows else 0
        self.n = n
        pending = [r for r in rows if r.any()]
        # standard: process column by column
        cur = pending
        for c in range(n):
            if not cur:
                break
            vals = [int(r[c]) for r in cur]
            best = None
            bv = 99
            for i, v in enumerate(vals):
                if v % mod:
                    vv = (v & -v).bit_length() - 1
                    if vv < bv:
                        bv, best = vv, i
            if best is None:
                continue
            pr = cur.pop(best)
            v = int(pr[c])
            u = v >> bv  # odd
            uinv = pow(u, -1, mod)
            pr = (pr * uinv) % mod
            pv = 1 << bv
            nxt = []
            for r in cur:
                if r[c] % mod:
                    q = int(r[c]) >> bv
                    r = (r - q * pr) % mod
                if r.any():
                    nxt.append(r)
            if bv > 0:
                extra = (pr * (mod >> bv)) % mod
                if extra.any():
                    nxt.append(extra)
            self.piv.append((c, pv, pr))
            cur = nxt

    def reduce(self, t):
        t = np.array(t, dtype=np.int64) % self.mod
        for c, pv, pr in self.piv:
            x = int(t[c])
            if x % pv == 0 and x:
                t = (t - (x // pv) * pr) % self.mod
        return t

    def member(self, t):
        return not self.reduce(t).any()


# ---------------------------------------------------------------- wire-time functions
def wire_functions(S, ops, nq):
    """S: int array of boundary patterns. ops: W (applied first->last).  Walk W^dag from the boundary;
    return list of (pos, wire, vec) where Z_wire inserted in W just before op index pos (i.e. after op pos-1)
    acts on |y> (y in S) as (-1)^vec[y].  pos = len(ops) is the boundary itself."""
    m = len(S)
    st = (np.array(S, dtype=np.int64), np.arange(m, dtype=np.int64), np.ones(m, complex), m)
    out = []
    seen = {}
    pos = len(ops)

    def harvest(st, pos):
        idx, col = st[0], st[1]
        for q in range(nq):
            b = (idx >> q) & 1
            # per column: all equal?
            mn = np.full(m, 2, dtype=np.int64)
            mx = np.full(m, -1, dtype=np.int64)
            np.minimum.at(mn, col, b)
            np.maximum.at(mx, col, b)
            if np.all(mn == mx):
                key = mn.tobytes()
                if key not in seen:
                    seen[key] = (pos, q)
                    out.append((pos, q, mn.copy()))
    harvest(st, pos)
    for i in range(len(ops) - 1, -1, -1):
        st = sp_apply(st, inv(ops[i]))
        harvest(st, i)
    return out


# ---------------------------------------------------------------- frame analysis
def frame_info(ctx, ops, nanc, st=None, hz=None):
    L = ctx.roles['link']
    if st is None:
        st = [int(s) for s in ctx.states]
    if hz is None:
        hz = hnz(np.asarray(ctx.h))
    ntot = ctx.n_data + nanc
    state = run(start(st), ops)
    pf = pivot_fixed(state, L, ntot, hz, len(st))
    if pf is None:
        return None
    fixed, rest, imag = pf
    idx = state[0]
    S = np.unique(np.concatenate([idx, idx ^ (1 << L)]))
    return dict(fixed=fixed, rest=rest, imag=imag, S=S, L=L, ntot=ntot)


def sign_space(info, funcs, mod=4):
    """GF(2) basis of sign patterns (over the pair list) reachable by symmetric phases i^{sum a f}."""
    fixed, rest, S, L = info['fixed'], info['rest'], info['S'], info['L']
    pos = {int(s): i for i, s in enumerate(S)}
    pairs = []
    for key, v in fixed.items():
        if abs(v) < 1e-12:
            continue
        y0 = 0
        for b, w in zip(key, rest):
            if b:
                y0 |= 1 << w
        pairs.append((key, pos[y0], pos[y0 | (1 << L)]))
    P = len(pairs)
    deltas = []
    for (_, _, vec) in funcs:
        d = np.array([int(vec[i1]) - int(vec[i0]) for _, i0, i1 in pairs], dtype=np.int64)
        deltas.append(d)
    if not deltas:
        return pairs, []
    D = np.array(deltas)  # K x P
    D2 = D % 2
    # GF(2) basis of row space of D2 -> part 1
    basis = gf2_basis([r for r in D2])
    # kernel of D2^T mapping a -> a.D2 : vectors a (len K) with a.D2 = 0 mod 2
    ker = gf2_left_kernel(D2)
    extra = []
    for a in ker:
        s = (a @ D) % 4
        assert np.all(s % 2 == 0)
        extra.append((s // 2) % 2)
    basis = gf2_basis(basis + extra)
    return pairs, basis


def gf2_basis(vecs):
    rows = []
    for v in vecs:
        v = np.array(v, dtype=np.int64) % 2
        for r in rows:
            p = int(np.argmax(r))
            if v[p]:
                v = v ^ r
        if v.any():
            # keep reduced
            p = int(np.argmax(v))
            rows = [r ^ v if r[p] else r for r in rows]
            rows.append(v)
    return rows


def gf2_left_kernel(M):
    """vectors a with a M = 0 mod 2 (M is K x P)."""
    K, P = M.shape
    A = np.concatenate([M % 2, np.eye(K, dtype=np.int64)], axis=1)
    r = 0
    for c in range(P):
        piv = None
        for i in range(r, K):
            if A[i, c]:
                piv = i
                break
        if piv is None:
            continue
        A[[r, piv]] = A[[piv, r]]
        for i in range(K):
            if i != r and A[i, c]:
                A[i] ^= A[r]
        r += 1
    return [A[i, P:] for i in range(r, K)]


def stray_space(info, funcs, mod=4):
    """masks e (over all wires, bit w) such that (-1)^{L (e.y)} is a free phase on S (Z/mod span of funcs + const)."""
    S, L, rest = info['S'], info['L'], info['rest']
    gens = [f[2] for f in funcs] + [np.ones(len(S), dtype=np.int64)]
    H = Howell(gens, mod)
    Lb = (S >> L) & 1
    half = mod // 2
    rem = {}
    for w in rest:
        u = (half * Lb * ((S >> w) & 1)) % mod
        rem[w] = u
    E = []
    for r in range(1, len(rest) + 1):
        pass
    # GF(2) subspace: enumerate via basis search
    # the map e -> reduce(sum e_w u_w) is linear mod span; find kernel by enumerating combos of small weight
    vecs = {w: H.reduce(rem[w]) for w in rest}
    # Gaussian elimination over GF(2)? entries live in {0, half} after reduction? not necessarily -> brute force
    n = len(rest)
    good = []
    for e in range(1, 1 << n):
        tot = np.zeros(len(S), dtype=np.int64)
        mm = 0
        for j in range(n):
            if (e >> j) & 1:
                tot = tot + rem[rest[j]]
                mm |= 1 << rest[j]
        if H.member(tot % mod):
            good.append(mm)
    return good, H


def open_walk(masks, Eset):
    """min cost path from 0 through all masks ending anywhere, plus terminal dist to Eset (incl. 0)."""
    masks = [m for m in masks if m]
    pc = lambda x: bin(x).count('1')
    Es = [0] + list(Eset)

    def dE(m):
        return min(pc(m ^ e) for e in Es)
    k = len(masks)
    if k == 0:
        return 0, [], 0
    if k > 13:
        c, seq = greedy_walk(masks)
        # greedy closed; open variant: drop return and add dE
        cc = c - pc(seq[-1]) + dE(seq[-1])
        return cc, seq, None
    INF = 10 ** 9
    dp = {}
    for i in range(k):
        dp[(1 << i, i)] = (pc(masks[i]), None)
    for size in range(2, k + 1):
        for sub in itertools.combinations(range(k), size):
            sm = 0
            for i in sub:
                sm |= 1 << i
            for j in sub:
                prev = sm ^ (1 << j)
                best = (INF, None)
                for i in sub:
                    if i == j:
                        continue
                    v = dp[(prev, i)][0] + pc(masks[i] ^ masks[j])
                    if v < best[0]:
                        best = (v, i)
                dp[(sm, j)] = best
    full = (1 << k) - 1
    best = min(range(k), key=lambda j: dp[(full, j)][0] + dE(masks[j]))
    cost = dp[(full, best)][0] + dE(masks[best])
    order = []
    sm, j = full, best
    while j is not None:
        order.append(j)
        pj = dp[(sm, j)][1]
        sm ^= 1 << j
        j = pj
    return cost, [masks[i] for i in reversed(order)], None
