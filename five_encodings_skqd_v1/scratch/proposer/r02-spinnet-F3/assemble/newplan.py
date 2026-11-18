

# ==============================================================================================
# round-2 planner: one theta-free frame W for the whole link (canonical gadget on all classes)
#   W = [3-valent flags] [Clebsch C2Ry(f, L)] [statics: p = parity of the other links per end,
#       L ^= p_Ls, q ^= p_Ls] [z] [Bell CX.CH on (vx, vy)] [real Margolus (L', q -> v)] [CZ(L', v).CH]
#   R = H_L . Walsh phase polynomial . H_L  (sparse fit over virtual parity bits, sign multipliers)
# ==============================================================================================
_MGM = np.eye(8, dtype=complex)
_MGM[[3, 7]] = _MGM[[7, 3]]
_MGM[5, 5] = -1.0


def _par_arr(x):
    x = np.asarray(x, dtype=np.int64)
    p = np.zeros_like(x)
    while x.any():
        p ^= x & 1
        x = x >> 1
    return p


def _pc(x):
    return bin(x).count("1")


def _tour2(terms, exact_max=10):
    terms = [t for t in dict.fromkeys(terms) if t]
    k = len(terms)
    if k == 0:
        return 0, []
    if k <= exact_max:
        INF = 10 ** 9
        dp = [[INF] * k for _ in range(1 << k)]
        pr = [[-1] * k for _ in range(1 << k)]
        for i, t in enumerate(terms):
            dp[1 << i][i] = _pc(t)
        D = [[_pc(a ^ b) for b in terms] for a in terms]
        for S in range(1, 1 << k):
            row = dp[S]
            for i in range(k):
                ci = row[i]
                if ci >= INF:
                    continue
                Di = D[i]
                for j in range(k):
                    if (S >> j) & 1:
                        continue
                    c = ci + Di[j]
                    T = S | (1 << j)
                    if c < dp[T][j]:
                        dp[T][j] = c
                        pr[T][j] = i
        full = (1 << k) - 1
        best, bi = min((dp[full][i] + _pc(terms[i]), i) for i in range(k))
        order = []
        S, i = full, bi
        while i != -1:
            order.append(terms[i])
            pi = pr[S][i]
            S ^= 1 << i
            i = pi
        return best, order[::-1]

    def cost(o):
        c, cur = 0, 0
        for t in o:
            c += _pc(cur ^ t)
            cur = t
        return c + _pc(cur)
    best = None
    for st in range(k):
        rem = terms[:]
        o = [rem.pop(st)]
        while rem:
            j = min(range(len(rem)), key=lambda j: _pc(o[-1] ^ rem[j]))
            o.append(rem.pop(j))
        improved = True
        while improved:
            improved = False
            for i in range(len(o) - 1):
                for j in range(i + 1, len(o)):
                    o2 = o[:i] + o[i:j + 1][::-1] + o[j + 1:]
                    if cost(o2) < cost(o):
                        o, improved = o2, True
        c = cost(o)
        if best is None or c < best[0]:
            best = (c, o)
    return best


def _charmat(pts, nb):
    masks = np.arange(1 << nb)
    return 1.0 - 2.0 * _par_arr(np.asarray(pts)[:, None] & masks[None, :])


def _vfun(idx, vals, vmasks, tol=1e-9):
    key = np.zeros(len(idx), dtype=np.int64)
    for i, m in enumerate(vmasks):
        key |= _par_arr(idx & m) << i
    o = np.argsort(key, kind="stable")
    k2, v2 = key[o], vals[o]
    same = k2[1:] == k2[:-1]
    if np.any(same & (np.abs(v2[1:] - v2[:-1]) > tol)):
        return None
    d = {}
    for kk, vv in zip(k2.tolist(), v2.tolist()):
        d[kk] = vv
    return d


def _vbases(idx, vals, nb, rng, ntries=6):
    allb = [1 << b for b in range(nb) if ((idx >> b) & 1).min() != ((idx >> b) & 1).max()]
    out = set()
    for t in range(ntries):
        cur = list(allb) if t == 0 else [allb[i] for i in rng.permutation(len(allb))]
        changed = True
        while changed:
            changed = False
            for i in range(len(cur)):
                t2 = cur[:i] + cur[i + 1:]
                if _vfun(idx, vals, t2) is not None:
                    cur, changed = t2, True
                    break
            if changed:
                continue
            pairs = [(i, j) for i in range(len(cur)) for j in range(len(cur)) if i != j]
            if t:
                pairs = [pairs[i] for i in rng.permutation(len(pairs))]
            for i, j in pairs:
                t2 = [m for k, m in enumerate(cur) if k not in (i, j)] + [cur[i] ^ cur[j]]
                if _vfun(idx, vals, t2) is not None:
                    cur, changed = t2, True
                    break
        out.add(tuple(sorted(cur)))
    return sorted(out, key=len)


def _sparse_sols(A, f, ncols, rng, tries=5):
    sols = []
    c0 = np.linalg.lstsq(A, f, rcond=None)[0]
    if np.abs(A @ c0 - f).max() > 1e-8:
        return sols
    u, s, vt = np.linalg.svd(A)
    r = int((s > 1e-9).sum())
    N = vt[r:].T
    d = N.shape[1]
    if d == 0:
        cands = [c0]
    elif d <= 3 and ncols <= 64:
        cands = [c0]
        for comb in itertools.combinations(range(ncols), d):
            M = N[list(comb)]
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            cands.append(c0 + N @ np.linalg.solve(M, -c0[list(comb)]))
    else:
        cands = [c0]
        for tr in range(tries):
            w = np.ones(ncols) if tr == 0 else rng.uniform(0.5, 2.0, ncols)
            c = c0.copy()
            for it in range(40):
                Wi = 1.0 / w
                AW = A * Wi[None, :]
                try:
                    c = Wi * (A.T @ np.linalg.solve(AW @ A.T + 1e-12 * np.eye(A.shape[0]), f))
                except np.linalg.LinAlgError:
                    break
                w = 1.0 / (np.abs(c) + 1e-3 * (0.5 ** min(it, 10)))
            cands.append(c)
    seen = set()
    for c in cands:
        sup = [int(j) for j in np.nonzero(np.abs(c) > 1e-7)[0]]
        key = tuple(sup)
        if key in seen:
            continue
        seen.add(key)

        def fit(sp):
            B = A[:, sp]
            x = np.linalg.lstsq(B, f, rcond=None)[0]
            return x if np.abs(B @ x - f).max() < 1e-8 else None
        x = fit(sup)
        if x is None:
            continue
        changed = True
        while changed:
            changed = False
            for j in sorted(sup, key=lambda j: abs(x[sup.index(j)])):
                sp2 = [k for k in sup if k != j]
                x2 = fit(sp2)
                if x2 is not None:
                    sup, x, changed = sp2, x2, True
                    break
        full = np.zeros(ncols)
        full[sup] = x
        sols.append(full)
    return sols


def _walsh2(idx, vals, nb, max_bits=7, seed=3):
    """sparse Walsh expansion of vals on the defined patterns idx (bits over the rest wires), over virtual
    parity bits and with one sign-character multiplier; cost = CX of the parity walk on the pivot.
    Returns (cost, const, [(mask, coef)], order) or None."""
    idx = np.asarray(idx, dtype=np.int64)
    vals = np.asarray(vals, dtype=float)
    if np.abs(vals).max(initial=0) < 1e-12:
        return (0, 0.0, [], [])
    rng = np.random.default_rng(seed)
    best = None
    for chi in [0] + [1 << b for b in range(nb)]:
        v2 = vals * (1.0 - 2.0 * _par_arr(idx & chi))
        for vm in _vbases(idx, v2, nb, rng):
            if len(vm) > max_bits:
                continue
            d = _vfun(idx, v2, list(vm))
            pts = sorted(d)
            fv = np.array([d[p] for p in pts])
            A = _charmat(pts, len(vm))
            for c in _sparse_sols(A, fv, 1 << len(vm), rng):
                terms = {}
                for m in np.nonzero(np.abs(c) > 1e-9)[0]:
                    mm = 0
                    for i, vmask in enumerate(vm):
                        if (m >> i) & 1:
                            mm ^= vmask
                    mm ^= chi
                    terms[mm] = terms.get(mm, 0.0) + float(c[m])
                terms = {k: v for k, v in terms.items() if abs(v) > 1e-12}
                const = terms.pop(0, 0.0)
                if len(terms) > 16:
                    continue
                cost, order = _tour2(list(terms))
                if best is None or cost < best[0]:
                    best = (cost, const, sorted(terms.items()), order)
    return best


def _walsh_rot(L, theta, rest, fit):
    """exp(-i theta (c0 + sum c_T Z_T) X_L) = H_L . parity walk . H_L; masks are over `rest`"""
    cost, c0, terms, order = fit
    coef = dict(terms)
    wires = lambda m: [rest[i] for i in range(len(rest)) if (m >> i) & 1]
    ops = [("h", L)]
    if abs(c0) > 1e-12:
        ops.append(("rz", L, 2 * theta * c0))
    cur = 0
    for t in order:
        for w in wires(cur ^ t):
            ops.append(("cx", w, L))
        cur = t
        ops.append(("rz", L, 2 * theta * coef[t]))
    for w in wires(cur):
        ops.append(("cx", w, L))
    ops.append(("h", L))
    return ops


def _ccry(t, c, v, phi):
    a = phi / 4
    return [("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v),
            ("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v)]


def _mg(c1, c2, t, p1=0, p2=0, pt=0):
    xs = ([("x", c1)] if p1 else []) + ([("x", c2)] if p2 else []) + ([("x", t)] if pt else [])
    return xs + [("mg", c1, c2, t)] + xs


def _ends(ctx):
    r = ctx.roles
    L = r["link"]
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h, dtype=complex)
    pos = {s: i for i, s in enumerate(st)}
    ends = {}
    for side in ("x", "y"):
        o = [w for w in r[side]["links"] if w != L]
        ends[side] = {"v": r[side]["vertex"], "o": o, "sq": None}
    for side in ("x", "y"):
        e = ends[side]
        if len(e["o"]) != 2:
            continue
        v, o = e["v"], e["o"]
        found = None
        for j, sj in enumerate(st):
            if (sj >> L) & 1 or not all((sj >> w) & 1 for w in o):
                continue
            col = h[:, j]
            for i in np.nonzero(np.abs(col) > 1e-12)[0]:
                si = st[i]
                if (si >> L) & 1 and not (si >> v) & 1:
                    p = si | (1 << v)
                    if p in pos and abs(col[pos[p]]) > 1e-12:
                        w0, w1 = col[i], col[pos[p]]
                        ph = w0 / abs(w0)
                        found = math.atan2((w1 / ph).real, (w0 / ph).real)
                        break
            if found is not None:
                break
        e["sq"] = found
    btw = [w for grp in r["between"] for w in grp]
    allo = set(ends["x"]["o"]) | set(ends["y"]["o"])
    pure = [w for w in btw if w not in allo and w != L]
    return L, ends, pure


def _frame_family(ctx):
    """yields (prefix_ops, core_ops, n_anc, tag); prefix depends on flag/statics choices, core on the
    Bell/Margolus/CZ.CH choices"""
    L, ends, pure = _ends(ctx)
    n = ctx.n_data
    vx, vy = ends["x"]["v"], ends["y"]["v"]
    imag = np.abs(np.asarray(ctx.h).imag).max() > np.abs(np.asarray(ctx.h).real).max()
    ph = [("s", L)] if imag else []
    three = [s for s in ("x", "y") if len(ends[s]["o"]) == 2]
    # flag options per 3-valent end
    fopts = {}
    for s in three:
        o1, o2 = ends[s]["o"]
        opts = [("anc", None)]
        if ends[s]["sq"] is None:
            for w in pure:
                opts.append(("data", w))
        fopts[s] = opts
    out = []
    for fl in itertools.product(*[fopts[s] for s in three]):
        nanc = sum(1 for k, _ in fl if k == "anc")
        flags, pre, post = {}, [], []
        a = n
        used = set()
        ok = True
        for s, (k, w) in zip(three, fl):
            o1, o2 = ends[s]["o"]
            if k == "anc":
                flags[s] = a
                pre.append(("rccx", o1, o2, a))
                a += 1
            else:
                if w in used:
                    ok = False
                pre += _mg(o1, o2, w)
                used.add(w)
                flags[s] = None
        if not ok:
            continue
        for s in three:
            if ends[s]["sq"] is not None:
                pre += _ccry(flags[s], L, ends[s]["v"], -2 * ends[s]["sq"])
        for porient in itertools.product((0, 1), repeat=len(three)):
            pw = {}
            stp = []
            for s in ("x", "y"):
                o = ends[s]["o"]
                if len(o) == 1:
                    pw[s] = o[0]
                else:
                    po = porient[three.index(s)]
                    src, dst = (o[0], o[1]) if po == 0 else (o[1], o[0])
                    stp.append(("cx", src, dst))
                    pw[s] = dst
            for Ls in ("x", "y"):
                oth = "y" if Ls == "x" else "x"
                q = pw[oth]
                stat = stp + [("cx", pw[Ls], L), ("cx", pw[Ls], q)]
                out.append((pre + stat, L, q, vx, vy, ph, a - n, (fl, porient, Ls)))
    return out


def _core_family(L, q, vx, vy, three):
    cores = []
    for zz in ([], [("z", vy)], [("z", vx)]):
        for vo in (0, 1):
            A, B = (vx, vy) if vo == 0 else (vy, vx)
            V = zz + [("cx", A, B), ("ch", B, A)]
            for tgt in (vx, vy):
                for pl, pq, pt in itertools.product((0, 1), repeat=3):
                    M = _mg(L, q, tgt, pl, pq, pt)
                    exs = [[]]
                    if three:
                        exs += [[("cz", L, A), ("ch", B, A)], [("cz", L, B), ("ch", A, B)]]
                    for ex in exs:
                        cores.append(V + M + ex)
    return cores


def _plan_frame(ctx, time_budget=20.0):
    import time
    t0 = time.time()
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h, dtype=complex)
    m = len(st)
    hs = _Hs(h)
    fam = _frame_family(ctx)
    if not fam:
        return None
    three = [s for s in ("x", "y") if len(_ends(ctx)[1][s]["o"]) == 2]
    # stage 1: validity of cores, on the first prefix of each (flag kind, Ls) class
    valid_cores = {}
    wcache = {}
    best = None
    fitcache = {}

    def frame_state(pre, nt):
        key = (tuple(pre), nt)
        if key not in wcache:
            C = np.zeros((2 ** nt, m), dtype=complex)
            for i, s in enumerate(st):
                C[s, i] = 1.0
            wcache[key] = _run(pre, nt, C)
        return wcache[key]

    order = sorted(range(len(fam)), key=lambda i: (fam[i][7][1], fam[i][7][2]))
    for fi in order:
        pre, L, q, vx, vy, ph, nanc, tag = fam[fi]
        nt = ctx.n_data + nanc
        ckey = (tag[2], tuple(k for k, _ in tag[0]))
        WC0 = frame_state(pre, nt)
        if ckey not in valid_cores:
            vc = []
            for core in _core_family(L, q, vx, vy, three):
                out = _pivot_g(_run(core + ph, nt, WC0), hs, L, nt)
                if out is not None:
                    vc.append(core)
                if time.time() - t0 > time_budget:
                    break
            valid_cores[ckey] = vc
        for core in valid_cores[ckey]:
            if time.time() - t0 > time_budget * 1.5:
                break
            ops = pre + core + ph
            fc = 2 * _cx_cost(ops)
            if best is not None and fc >= best[0]:
                continue
            out = _pivot_g(_run(core + ph, nt, WC0), hs, L, nt)
            if out is None:
                continue
            rest, idx, g = out
            k = (tuple(rest), tuple(idx.tolist()), tuple(np.round(g, 9).tolist()))
            if k not in fitcache:
                fitcache[k] = _walsh2(idx, g, len(rest))
            fit = fitcache[k]
            if fit is None:
                continue
            tot = fc + fit[0]
            if best is None or tot < best[0]:
                best = (tot, ops, rest, fit, nanc, L)
    if best is None:
        return None
    return best


def _assemble_frame(ctx, best):
    tot, W, rest, fit, nanc, L = best
    ops = W + _walsh_rot(L, ctx.theta, rest, fit) + _inv(W)
    return _peephole(ops), nanc
