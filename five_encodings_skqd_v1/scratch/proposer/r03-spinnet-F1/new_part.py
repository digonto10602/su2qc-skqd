

# ------------------------------------------------------------------ Z/4 module algebra (Howell form over Z/2^k)
class Howell:
    """row echelon (Howell) form over Z/mod (mod a power of 2); rows carry tag columns that record the
    combination of the generators, so a member's coefficients can be read off."""

    def __init__(self, gens, mod):
        self.mod = mod
        K = len(gens)
        n = len(gens[0]) if gens else 0
        self.n, self.K = n, K
        cur = []
        for k, g in enumerate(gens):
            r = np.zeros(n + K, dtype=np.int64)
            r[:n] = np.asarray(g, dtype=np.int64) % mod
            r[n + k] = 1
            cur.append(r)
        self.piv = []
        for c in range(n):
            best, bv = None, 99
            for i, r in enumerate(cur):
                v = int(r[c]) % mod
                if v:
                    vv = (v & -v).bit_length() - 1
                    if vv < bv:
                        bv, best = vv, i
            if best is None:
                continue
            pr = cur.pop(best)
            u = int(pr[c]) >> bv
            pr = (pr * pow(u, -1, mod)) % mod
            nxt = []
            for r in cur:
                if int(r[c]) % mod:
                    r = (r - (int(r[c]) >> bv) * pr) % mod
                if r[:n].any():
                    nxt.append(r)
            if bv > 0:
                ex = (pr * (mod >> bv)) % mod
                if ex[:n].any():
                    nxt.append(ex)
            self.piv.append((c, 1 << bv, pr))
            cur = nxt

    def solve(self, t):
        """coefficients a (len K) with sum a_k gen_k = t (mod), or None."""
        n = self.n
        r = np.zeros(n + self.K, dtype=np.int64)
        r[:n] = np.asarray(t, dtype=np.int64) % self.mod
        for c, pv, pr in self.piv:
            x = int(r[c])
            if x and x % pv == 0:
                r = (r - (x // pv) * pr) % self.mod
        if r[:n].any():
            return None
        return (-r[n:]) % self.mod


# ------------------------------------------------------------------ wire-time phase functions of a frame
def wire_functions(S, ops, nq):
    """Walk W^dag from the frame boundary over the boundary patterns S.  A Z on wire q in the gap before ops[pos]
    of W (equivalently right after inv(ops[pos]) in W^dag) acts on boundary pattern y as (-1)^vec[y] whenever
    every pattern of W_suffix^dag|y> has the same bit q.  Returns [(pos, q, vec)] with distinct vecs."""
    m = len(S)
    st = (np.asarray(S, dtype=np.int64), np.arange(m, dtype=np.int64), np.ones(m, complex), m)
    out, seen = [], set()

    def harvest(st, pos):
        idx, col = st[0], st[1]
        for q in range(nq):
            b = (idx >> q) & 1
            mn = np.full(m, 2, dtype=np.int64)
            mx = np.full(m, -1, dtype=np.int64)
            np.minimum.at(mn, col, b)
            np.maximum.at(mx, col, b)
            if np.all(mn == mx):
                key = mn.tobytes()
                if key not in seen:
                    seen.add(key)
                    out.append((pos, q, mn.copy()))
    harvest(st, len(ops))
    for i in range(len(ops) - 1, -1, -1):
        st = sp_apply(st, inv(ops[i]))
        harvest(st, i)
    return out


PHG = {1: ('t',), 2: ('s',), 3: ('s', 't'), 4: ('z',), 5: ('z', 't'), 6: ('sdg',), 7: ('tdg',)}


def phg(q, k):
    return [(g, q) for g in PHG[k % 8]] if k % 8 else []


def frame_with_phases(ops, aph):
    """W' = W with diagonal gates S^k inserted before ops[pos]; aph: list of (pos, q, k)."""
    out = []
    for i in range(len(ops) + 1):
        for pos, q, k in aph:
            if pos == i:
                out += phg(q, k)
        if i < len(ops):
            out.append(ops[i])
    return out


def frame_inverse(ops, aph, bph):
    """W'^dag with the extra output-side phases bph (pos, q, k) inserted at their W^dag gaps."""
    out = []
    for i in range(len(ops), -1, -1):
        for pos, q, k in aph:
            if pos == i:
                out += phg(q, -k)
        for pos, q, k in bph:
            if pos == i:
                out += phg(q, k)
        if i > 0:
            out.append(inv(ops[i - 1]))
    return out


def boundary_set(ctx, ops, nanc, st):
    L = ctx.roles['link']
    state = run(start(st), ops)
    idx = state[0]
    return np.unique(np.concatenate([idx, idx ^ (1 << L)]))


def howell_kernel(M, mod):
    """generators (over Z/mod) of {a : a M = 0 mod mod}; M is K x P."""
    K, P = M.shape
    rows = [np.concatenate([M[k] % mod, np.eye(K, dtype=np.int64)[k]]) for k in range(K)]
    cur = rows
    out = []
    n = P + K
    for c in range(n):
        best, bv = None, 99
        for i, r in enumerate(cur):
            v = int(r[c]) % mod
            if v:
                vv = (v & -v).bit_length() - 1
                if vv < bv:
                    bv, best = vv, i
        if best is None:
            continue
        pr = cur.pop(best)
        u = int(pr[c]) >> bv
        pr = (pr * pow(u, -1, mod)) % mod
        nxt = []
        for r in cur:
            if int(r[c]) % mod:
                r = (r - (int(r[c]) >> bv) * pr) % mod
            if r.any():
                nxt.append(r)
        if bv > 0:
            ex = (pr * (mod >> bv)) % mod
            if ex.any():
                nxt.append(ex)
        if c >= P:
            out.append(pr[P:].copy())
        cur = nxt
    return out


def sign_options(ctx, ops, nanc, st, hz, funcs, maxdim=7, use_t=True):
    """symmetric phase sets aph (lists of (pos,q,k), S^(k/2) / T^k gates) giving distinct real sign patterns of
    the pivot diagonal; Clifford (Z/4) options first, then the ones that need T gates.  First option: none."""
    L = ctx.roles['link']
    ntot = ctx.n_data + nanc
    pf = pivot_fixed(run(start(st), ops), L, ntot, hz, len(st))
    if pf is None:
        return []
    fixed, rest, imag = pf
    S = boundary_set(ctx, ops, nanc, st)
    pos = {int(s): i for i, s in enumerate(S)}
    pairs = []
    for key, v in fixed.items():
        if abs(v) < 1e-12:
            continue
        y0 = 0
        for b, w in zip(key, rest):
            if b:
                y0 |= 1 << w
        if y0 in pos and (y0 | (1 << L)) in pos:
            pairs.append((pos[y0], pos[y0 | (1 << L)]))
    if not funcs or not pairs:
        return [[]]
    D = np.array([[int(f[2][i1]) - int(f[2][i0]) for i0, i1 in pairs] for f in funcs], dtype=np.int64)
    K = len(funcs)
    gens = []
    for k in range(K):
        a = np.zeros(K, dtype=np.int64)
        a[k] = 4
        gens.append(a)
    for kv in howell_kernel(D % 2, 2):
        gens.append(2 * np.asarray(kv, dtype=np.int64))
    if use_t:
        for kv in howell_kernel(D % 4, 4):
            gens.append(np.asarray(kv, dtype=np.int64))
    basis = []
    for a in gens:
        e = (a @ D) % 8
        if np.any(e % 4):
            continue
        v = (e // 4) % 2
        aa = a.copy()
        for (bv, ba, p) in basis:
            if v[p]:
                v = v ^ bv
                aa = (aa + ba) % 8
        if v.any():
            basis.append((v, aa, int(np.argmax(v))))
        if len(basis) >= maxdim:
            break
    opts = []
    seen = set()
    for bits in itertools.product((0, 1), repeat=len(basis)):
        a = np.zeros(K, dtype=np.int64)
        for bt, (bv, ba, p) in zip(bits, basis):
            if bt:
                a = (a + ba) % 8
        e = (a @ D) % 8
        if np.any(e % 4):
            continue
        key = ((e // 4) % 2).tobytes()
        if key in seen:
            continue
        seen.add(key)
        opts.append([(funcs[k][0], funcs[k][1], int(a[k])) for k in range(K) if a[k] % 8])
    opts.sort(key=lambda o: (sum(k % 2 for _, _, k in o), len(o)))
    return opts


def gf2_left_kernel(M):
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


def stray_solver(S, L, funcs):
    gens = [f[2] for f in funcs] + [np.ones(len(S), dtype=np.int64)]
    return (Howell(gens, 4), Howell(gens, 8))


def stray_phases(H, S, L, funcs, e):
    """output-side phases (pos,q,k) realising (-1)^{L (e.y)} up to a constant on S, or None."""
    Lb = (S >> L) & 1
    eb = np.zeros(len(S), dtype=np.int64)
    w = 0
    m = e
    while m:
        if m & 1:
            eb ^= (S >> w) & 1
        m >>= 1
        w += 1
    a = H[0].solve((2 * Lb * eb) % 4)
    if a is not None:
        a = 2 * a
    else:
        a = H[1].solve((4 * Lb * eb) % 8)
    if a is None:
        return None
    return [(funcs[k][0], funcs[k][1], int(a[k])) for k in range(len(funcs)) if a[k] % 8]


def stray_space(H, S, L, rest):
    """all masks e over rest wires whose stray is absorbable (a GF(2) subspace, closed under xor)."""
    Lb = (S >> L) & 1
    basis = []
    good = [0]
    # the set is a subspace: grow it by trying every wire combination of weight <= 3 not already inside
    cand = []
    for r in (1, 2, 3):
        for comb in itertools.combinations(rest, r):
            cand.append(sum(1 << w for w in comb))
    gs = set(good)
    for e in cand:
        if e in gs:
            continue
        eb = np.zeros(len(S), dtype=np.int64)
        for w in rest:
            if (e >> w) & 1:
                eb ^= (S >> w) & 1
        if H[1].solve((4 * Lb * eb) % 8) is not None:
            new = [g ^ e for g in good]
            good = good + new
            gs = set(good)
    return good


# ------------------------------------------------------------------ open parity walks
_pc = int.bit_count


def hk_open(masks, ends):
    """exact min path 0 -> all masks -> (nearest of ends), numpy Held-Karp; returns (cost, order, end)."""
    masks = list(masks)
    k = len(masks)
    if k == 0:
        return 0, [], 0
    d = np.array([[_pc(a ^ b) for b in masks] for a in masks], dtype=np.int64)
    d0 = np.array([_pc(a) for a in masks], dtype=np.int64)
    dEv = []
    for a in masks:
        best = min(ends, key=lambda e: (_pc(a ^ e), e))
        dEv.append((_pc(a ^ best), best))
    N = 1 << k
    INF = 10 ** 6
    dp = np.full((N, k), INF, dtype=np.int64)
    par = np.full((N, k), -1, dtype=np.int64)
    for i in range(k):
        dp[1 << i, i] = d0[i]
    pcs = np.array([_pc(x) for x in range(N)])
    for s in range(1, k):
        M = np.nonzero(pcs == s)[0]
        cur = dp[M]  # |M| x k
        tot = cur[:, :, None] + d[None, :, :]  # |M| x i x j
        arg = np.argmin(tot, axis=1)
        val = np.take_along_axis(tot, arg[:, None, :], axis=1)[:, 0, :]
        for j in range(k):
            sel = ((M >> j) & 1) == 0
            if not sel.any():
                continue
            tgt = M[sel] | (1 << j)
            v = val[sel, j]
            better = v < dp[tgt, j]
            dp[tgt[better], j] = v[better]
            par[tgt[better], j] = arg[sel, j][better]
    full = N - 1
    tails = [dp[full, j] + dEv[j][0] for j in range(k)]
    j = int(np.argmin(tails))
    cost = int(tails[j])
    end = dEv[j][1]
    order = []
    sm = full
    while j >= 0:
        order.append(j)
        pj = int(par[sm, j])
        sm ^= 1 << j
        j = pj
    return cost, [masks[i] for i in reversed(order)], end


def greedy_open(masks, ends, seed=0):
    masks = list(masks)
    if not masks:
        return 0, [], 0

    def dE(a):
        return min((_pc(a ^ e), e) for e in ends)

    def cost(seq):
        c = _pc(seq[0])
        for x, y in zip(seq, seq[1:]):
            c += _pc(x ^ y)
        return c + dE(seq[-1])[0]
    best = None
    rng = np.random.RandomState(seed)
    starts = [None] + [int(i) for i in rng.permutation(len(masks))[:3]]
    for s0 in starts:
        rem = list(masks)
        cur = 0
        seq = []
        if s0 is not None:
            seq.append(rem.pop(s0))
            cur = seq[-1]
        while rem:
            j = min(range(len(rem)), key=lambda i: (_pc(rem[i] ^ cur), rem[i]))
            seq.append(rem.pop(j))
            cur = seq[-1]
        c = cost(seq)
        improved = True
        while improved:
            improved = False
            n = len(seq)
            for i in range(n):
                for j in range(i + 1, n + 1):
                    t = seq[:i] + seq[i:j][::-1] + seq[j:]
                    ct = cost(t)
                    if ct < c:
                        seq, c, improved = t, ct, True
                        break
                if improved:
                    break
        if best is None or c < best[0]:
            best = (c, seq)
    return best[0], best[1], dE(best[1][-1])[1]


def open_walk(masks, ends):
    nz = [m for m in masks if m]
    if len(nz) <= 15:
        return hk_open(nz, ends)
    return greedy_open(nz, ends)


def walk_ops_open(L, terms, scale, order, end):
    """parity walk over the support in the given order, ending at mask end (no return to 0)."""
    cmap = {m: c for m, c in terms}
    ops = []
    if 0 in cmap:
        ops.append(('rz', 2 * scale * cmap[0], L))
    cur = 0
    for m in list(order) + [None]:
        tgt = end if m is None else m
        d = tgt ^ cur
        w = 0
        while d:
            if d & 1:
                ops.append(('cx', w, L))
            d >>= 1
            w += 1
        cur = tgt
        if m is not None:
            ops.append(('rz', 2 * scale * cmap[m], L))
    return ops


def r_ops_open(L, terms, imag, theta, order, end):
    pre = [('sdg', L), ('h', L)] if imag else [('h', L)]
    return pre + walk_ops_open(L, terms, theta, order, end) + [inv(o) for o in reversed(pre)]


# ------------------------------------------------------------------ Walsh support search scored by the open walk
def walsh_open(fixed, rest, ends, effort=1, iters=3, seed=0):
    if all(abs(v) < 1e-12 for v in fixed.values()):
        return 0, [], [], 0
    nr = len(rest)
    V = list(range(nr))
    for i in list(V):
        trial = [x for x in V if x != i]
        if _consistent(fixed, trial) is not None:
            V = trial
    proj = _consistent(fixed, V)
    kk = list(proj)
    nv = len(V)
    K = np.array(kk, int).reshape(len(kk), nv)
    vals = np.array([proj[k] for k in kk], float)
    cols, sols = _cands(K, vals, nv, effort)
    M = 2 ** nv
    tomask = []
    for m in range(M):
        mm = 0
        for j in range(nv):
            if (m >> j) & 1:
                mm |= 1 << rest[V[j]]
        tomask.append(mm)

    def feas(sel):
        if not sel:
            return np.max(np.abs(vals)) < 1e-10
        c, res = _fit(cols, vals, list(sel))
        return res < 1e-10

    memo = {}

    def score(sel):
        key = tuple(sel)
        if key not in memo:
            ms = [tomask[m] for m in sel if tomask[m]]
            c, seq = greedy_walk(ms) if ms else (0, [])
            if seq:
                c = c + min(min(_pc(seq[-1] ^ e) for e in ends) - _pc(seq[-1]),
                            min(_pc(seq[0] ^ e) for e in ends) - _pc(seq[0]))
            memo[key] = (c, len(sel))
        return memo[key]

    cands = []
    rng = np.random.RandomState(seed)
    for sel0 in sols:
        sel = sorted(set(sel0))
        if not feas(sel):
            continue
        cur = score(sel)
        for it in range(iters):
            improved = False
            for j in list(sel):
                tr = [x for x in sel if x != j]
                if feas(tr):
                    sc = score(tr)
                    if sc <= cur:
                        sel, cur, improved = tr, sc, True
            order = list(sel)
            rng.shuffle(order)
            for j in order:
                if j not in sel:
                    continue
                for m in range(M):
                    if m in sel:
                        continue
                    tr = sorted([x for x in sel if x != j] + [m])
                    sc = score(tr)
                    if sc < cur and feas(tr):
                        sel, cur, improved = tr, sc, True
                        break
            if not improved:
                break
        cands.append((cur, tuple(sel)))
    cands = sorted(set(cands))[:4]
    best = None
    for _, sel in cands:
        c, res = _fit(cols, vals, list(sel))
        terms = [(tomask[m], float(cc)) for m, cc in zip(sel, c) if abs(cc) > 1e-12]
        cost, order, end = open_walk([m for m, _ in terms], ends)
        if best is None or (cost, len(terms)) < best[0]:
            best = ((cost, len(terms)), terms, order, end)
    return best[0][0], best[1], best[2], best[3]


def fit_support(fixed, rest, masks):
    """least-squares coefficients of a given support (masks over wires); None if not exact."""
    keys = list(fixed)
    if not keys:
        return []
    A = np.zeros((len(keys), len(masks)))
    for i, k in enumerate(keys):
        y = 0
        for b, w in zip(k, rest):
            if b:
                y |= 1 << w
        for j, m in enumerate(masks):
            A[i, j] = 1.0 - 2.0 * (_pc(y & m) & 1)
    vals = np.array([fixed[k] for k in keys])
    c, *_ = np.linalg.lstsq(A, vals, rcond=None)
    if np.max(np.abs(A @ c - vals)) > 1e-10:
        return None
    return [(m, float(cc)) for m, cc in zip(masks, c) if abs(cc) > 1e-12]


# ------------------------------------------------------------------ exactness check at emission time
def exact_ok(ctx, all_ops_fn, nanc, st):
    h = np.asarray(ctx.h)
    ev, U = np.linalg.eigh(h)
    for th in (0.37, -1.3):
        V = (U * np.exp(-1j * th * ev)) @ U.conj().T
        ops = all_ops_fn(th)
        idx, col, amp, m = run(start(st), ops)
        pos = {s: i for i, s in enumerate(st)}
        A = np.zeros((len(st), len(st)), complex)
        for i, c, a in zip(idx, col, amp):
            i = int(i)
            if i not in pos:
                if abs(a) > 1e-11:
                    return False
                continue
            A[pos[i], int(c)] += a
        ph = np.vdot(V.ravel(), A.ravel())
        if abs(ph) < 1e-9:
            return False
        ph /= abs(ph)
        if np.max(np.abs(A - ph * V)) > 1e-9:
            return False
    return True
