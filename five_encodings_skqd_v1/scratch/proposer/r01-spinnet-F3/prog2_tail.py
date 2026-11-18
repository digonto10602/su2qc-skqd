

# ----------------------------------------------------------------------------------------------
# pivot analysis: W h W^dag = X_L (x) diag(g) on the image of the code space (sparse in rows)
# ----------------------------------------------------------------------------------------------
class _Hs:
    def __init__(self, h):
        I, J = np.nonzero(np.abs(h) > 1e-13)
        self.I, self.J, self.V, self.m = I, J, h[I, J], h.shape[0]


def _apply_h(WC, hs):
    out = np.zeros((hs.m, WC.shape[0]), dtype=complex)
    np.add.at(out, hs.J, (WC[:, hs.I] * hs.V).T)
    return out.T


def _pivot_g(WC, hs, L, ntot, tol=1e-8):
    rows = np.nonzero(np.abs(WC).sum(1) > 1e-12)[0]
    base = np.unique(rows & ~(1 << L))
    i0, i1 = base, base | (1 << L)
    WCh = _apply_h(WC, hs)
    A0, A1, B0, B1 = WC[i0], WC[i1], WCh[i0], WCh[i1]
    den = (np.abs(A0) ** 2).sum(1) + (np.abs(A1) ** 2).sum(1)
    num = (np.conj(A1) * B0).sum(1) + (np.conj(A0) * B1).sum(1)
    gv = num / den
    res = np.abs(gv[:, None] * A1 - B0).sum(1) + np.abs(gv[:, None] * A0 - B1).sum(1)
    # rows of WCh outside the support would also have to vanish
    if res.max() > tol or np.abs(gv.imag).max() > tol:
        return None
    other = np.ones(WC.shape[0], dtype=bool)
    other[i0] = False
    other[i1] = False
    if np.abs(WCh[other]).max(initial=0.0) > tol:
        return None
    rest = [w for w in range(ntot) if w != L]
    # compress the index to rest-bit numbering
    idx = np.zeros(len(base), dtype=np.int64)
    for k, w in enumerate(rest):
        idx |= ((base >> w) & 1) << k
    return rest, idx, gv.real


def _tour(terms):
    terms = [frozenset(t) for t in terms if len(t) > 0]
    if not terms:
        return 0, []
    if len(terms) > 6:
        cur, rem, c, order = frozenset(), list(terms), 0, []
        while rem:
            nx = min(rem, key=lambda t: len(cur ^ t))
            c += len(cur ^ nx)
            cur = nx
            rem.remove(nx)
            order.append(nx)
        return c + len(cur), order
    best = None
    for perm in itertools.permutations(terms):
        c, cur = 0, frozenset()
        for t in perm:
            c += len(cur ^ t)
            cur = t
        c += len(cur)
        if best is None or c < best[0]:
            best = (c, list(perm))
    return best


def _functional(idx, vals, S):
    key = np.zeros(len(idx), dtype=np.int64)
    for i, b in enumerate(S):
        key |= ((idx >> b) & 1) << i
    order = np.argsort(key, kind="stable")
    k2, v2 = key[order], vals[order]
    same = k2[1:] == k2[:-1]
    if np.any(same & (np.abs(v2[1:] - v2[:-1]) > 1e-9)):
        return None
    f = {}
    for kk, vv in zip(k2.tolist(), v2.tolist()):
        f[kk] = vv
    return f


def _walsh_fit(names, idx, vals, maxS=4, maxterms=4):
    """Sparsest Walsh expansion g = c0 + sum_T c_T Z_T on the defined points (names: wire of each bit).
    Returns (cx_cost, c0, [(wires, coef)], order)."""
    nb = len(names)
    best = None
    if np.abs(vals).max(initial=0.0) < 1e-12:
        return (0, 0.0, [], [])
    for size in range(0, min(nb, maxS) + 1):
        if best is not None and best[0] <= 2 * size - 2:
            break
        for S in itertools.combinations(range(nb), size):
            f = _functional(idx, vals, S)
            if f is None:
                continue
            pts = sorted(f)
            fv = np.array([f[p] for p in pts])
            if len(pts) == 2 ** size:
                terms, c0 = [], 0.0
                for T in range(2 ** size):
                    chv = np.array([(-1) ** bin(p & T).count("1") for p in pts], dtype=float)
                    cc = float(chv @ fv) / 2 ** size
                    if abs(cc) < 1e-12:
                        continue
                    if T == 0:
                        c0 = cc
                    else:
                        terms.append(([names[S[i]] for i in range(size) if (T >> i) & 1], cc))
                cost, order = _tour([w for w, _ in terms])
                if best is None or cost < best[0]:
                    best = (cost, c0, terms, order)
                continue
            allT = [T for k in range(1, size + 1) for T in itertools.combinations(range(size), k)]
            chars = {T: np.array([(-1) ** sum((p >> i) & 1 for i in T) for p in pts], dtype=float) for T in allT}
            for nt in range(0, min(len(allT), maxterms) + 1):
                found = None
                for Ts in itertools.combinations(allT, nt):
                    A = np.column_stack([np.ones(len(pts))] + [chars[T] for T in Ts])
                    c = np.linalg.lstsq(A, fv, rcond=None)[0]
                    if np.abs(A @ c - fv).max() < 1e-10:
                        wires = [[names[S[i]] for i in T] for T in Ts]
                        cost, order = _tour(wires)
                        if found is None or cost < found[0]:
                            found = (cost, float(c[0]), [(w, float(cf)) for w, cf in zip(wires, c[1:])], order)
                if found is not None:
                    if best is None or found[0] < best[0]:
                        best = found
                    break
    if best is None:
        # dense: smallest functional support, undefined points filled with 0
        for size in range(0, nb + 1):
            for S in itertools.combinations(range(nb), size):
                f = _functional(idx, vals, S)
                if f is None:
                    continue
                fv = np.zeros(2 ** size)
                for p, v in f.items():
                    fv[p] = v
                terms, c0 = [], 0.0
                for T in range(2 ** size):
                    chv = np.array([(-1) ** bin(p & T).count("1") for p in range(2 ** size)], dtype=float)
                    cc = float(chv @ fv) / 2 ** size
                    if abs(cc) < 1e-12:
                        continue
                    if T == 0:
                        c0 = cc
                    else:
                        terms.append(([names[S[i]] for i in range(size) if (T >> i) & 1], cc))
                cost, order = _tour([w for w, _ in terms])
                return (cost, c0, terms, order)
    return best


def _rot_synth(rest, idx, vals, flagw):
    """Cheapest of: direct Walsh rotation, or a flag (AND of literals computed into clean ancillas)
    times a small Walsh rotation.  Returns (cost, kind, data)."""
    direct = _walsh_fit(rest, idx, vals)
    best = (direct[0], "direct", direct)
    nz = np.abs(vals) > 1e-12
    if not nz.any():
        return best
    nb = len(rest)
    const_bits = []
    for b in range(nb):
        col = (idx[nz] >> b) & 1
        if col.min() == col.max():
            const_bits.append((b, int(col[0])))
    for k in range(1, min(3, len(const_bits)) + 1):
        fcost = {1: 2, 2: 6, 3: 12}[k]
        if fcost + 2 >= best[0]:
            break
        for lits in itertools.combinations(const_bits, k):
            inside = np.ones(len(idx), dtype=bool)
            for b, v in lits:
                inside &= ((idx >> b) & 1) == v
            fbit = nb
            idx2 = idx | (inside.astype(np.int64) << fbit)
            names2 = list(rest) + [flagw]
            fit = _walsh_fit(names2, idx2, vals, maxS=3, maxterms=3)
            if fit is None:
                continue
            c = fcost + fit[0]
            if c < best[0]:
                best = (c, "flag", ([(rest[b], v) for b, v in lits], fit))
    return best


def _rotation_ops(L, theta, fit):
    """exp(-i theta (c0 + sum c_T Z_T) X_L) as H_L . parity network . H_L"""
    cost, c0, terms, order = fit
    coef = {frozenset(w): cf for w, cf in terms}
    ops = [("h", L)]
    if abs(c0) > 1e-12:
        ops.append(("rz", L, 2 * theta * c0))
    cur = frozenset()
    for t in order:
        for b in sorted(cur ^ t):
            ops.append(("cx", b, L))
        cur = t
        ops.append(("rz", L, 2 * theta * coef[t]))
    for b in sorted(cur):
        ops.append(("cx", b, L))
    ops.append(("h", L))
    return ops


def _flag_ops(lits, flag, scratch):
    """compute AND of literals into clean ancilla `flag` (scratch: one more clean ancilla for 3 literals)"""
    pre = [("x", w) for w, v in lits if v == 0]
    ws = [w for w, _ in lits]
    if len(ws) == 1:
        core = [("cx", ws[0], flag)]
    elif len(ws) == 2:
        core = [("rccx", ws[0], ws[1], flag)]
    else:
        core = [("rccx", ws[0], ws[1], scratch), ("rccx", scratch, ws[2], flag)]
    comp = pre + core + pre
    return comp, _inv(comp)


def _rot_ops(L, theta, syn, flag, scratch):
    cost, kind, data = syn
    if kind == "direct":
        return _rotation_ops(L, theta, data)
    lits, fit = data
    comp, unc = _flag_ops(lits, flag, scratch)
    return comp + _rotation_ops(L, theta, fit) + unc


# ----------------------------------------------------------------------------------------------
# the canonical gadget library: frames per Q sector on the canonical register (L, vx, vy, Px, Q)
# ----------------------------------------------------------------------------------------------
def _frames(L, vx, vy, px, q):
    f1, f0 = [], []
    for a, b in ((vx, vy), (vy, vx)):
        for xs in ([], [("x", a)]):
            f1.append([("cx", a, b)] + xs + [("ch", b, a)])
            f0.append([("cx", a, b)] + xs + [("ch", b, a), ("cx", L, b)])
            f0.append([("cx", px, L), ("cx", a, b)] + xs + [("ch", b, a), ("cx", L, b)])
        for pre in ([("cx", px, L)], [("cx", px, L), ("cx", q, L)]):
            f1.append(pre + [("cx", b, a), ("ccx", L, a, b)])
    return {1: f1, 0: f0}


def _sign_fit(st, h, L, vx, vy, oth):
    """smallest set B of control wires with h_c = (-1)^{B.c} * const(kx, ky) * H_class on every control config c"""
    tg = (L, vx, vy)
    n = max(max(st).bit_length(), max(tg) + 1)
    ctl = [w for w in range(n) if w not in tg]
    loc = lambda s: ((s >> L) & 1) | (((s >> vx) & 1) << 1) | (((s >> vy) & 1) << 2)
    groups = {}
    for i, s in enumerate(st):
        groups.setdefault(tuple((s >> w) & 1 for w in ctl), []).append(i)
    canon, rows = {}, []
    for cc, ids in sorted(groups.items()):
        M = np.zeros((8, 8), dtype=complex)
        for i in ids:
            for j in ids:
                M[loc(st[i]), loc(st[j])] = h[i, j]
        cd = dict(zip(ctl, cc))
        key = (sum(cd[w] for w in oth["x"]), sum(cd[w] for w in oth["y"]))
        if key not in canon:
            canon[key] = M
        M0 = canon[key]
        nz = np.argwhere(np.abs(M0) > 1e-12)
        if len(nz) == 0:
            continue
        a, b = nz[0]
        sc = M[a, b] / M0[a, b]
        if not np.allclose(M, sc * M0, atol=1e-9):
            return None
        rows.append((cc, key, sc))
    nc = len(ctl)
    for size in range(0, min(nc, 4) + 1):
        for B in itertools.combinations(range(nc), size):
            consts = {}
            good = True
            for cc, key, sc in rows:
                v = sc * (-1) ** sum(cc[i] for i in B)
                if key in consts and abs(consts[key] - v) > 1e-9:
                    good = False
                    break
                consts[key] = v
            if good:
                return [ctl[i] for i in B]
    return None


def _target(h, theta):
    w, V = np.linalg.eigh(h)
    return (V * np.exp(-1j * theta * w)) @ V.conj().T


def _plan(ctx, verify_max=12):
    n = ctx.n_data
    roles = ctx.roles
    L = roles["link"]
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h, dtype=complex)
    m = len(st)
    vx, vy = roles["x"]["vertex"], roles["y"]["vertex"]
    vert = {"x": vx, "y": vy}
    oth = {s: [w for w in roles[s]["links"] if w != L] for s in ("x", "y")}

    def is_sqrt3(side):
        o = oth[side]
        if len(o) < 2:
            return False
        v = vert[side]
        seen = set()
        for i, s in enumerate(st):
            if (s >> L) & 1 and all((s >> w) & 1 for w in o) and np.abs(h[i]).max() > 1e-12:
                seen.add((s >> v) & 1)
        return len(seen) > 1

    v3 = [s for s in ("x", "y") if len(oth[s]) == 2]
    sq = {s: is_sqrt3(s) for s in v3}
    tw = {}
    k = n
    for s in v3:
        tw[s] = k
        k += 1
    ntot = k  # data + t flags (the rotation flags are not simulated in the analysis)

    qlab = np.array([sum((s >> w) & 1 for w in oth["x"] + oth["y"]) % 2 for s in st])
    C = np.zeros((2 ** ntot, m), dtype=complex)
    for i, s in enumerate(st):
        C[s, i] = 1.0

    pwire = {}
    for s in ("x", "y"):
        pwire[s] = oth[s][1] if len(oth[s]) == 2 else oth[s][0]
    px, pq = pwire["x"], pwire["y"]

    def fix_angle(side):
        v = vert[side]
        o = oth[side]
        for j, s in enumerate(st):
            if (s >> L) & 1:
                continue
            col = h[:, j]
            for i, s2 in enumerate(st):
                if abs(col[i]) > 1e-12 and all((s2 >> w) & 1 for w in o) and (s2 >> L) & 1 and not (s2 >> v) & 1:
                    partner = s2 | (1 << v)
                    if partner in st:
                        w0 = col[i]
                        w1 = col[st.index(partner)]
                        ph = w0 / abs(w0)
                        return math.atan2((w1 / ph).real, (w0 / ph).real)
        return None

    def ccry(t, c, v, phi):
        a = phi / 4
        return [("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v),
                ("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v)]

    # per-V3 options: sqrt3 -> fix angle phi or phi + 2 pi (sign); nice -> nothing or CZ(t, L)
    opts = []
    for s in v3:
        a, b = oth[s]
        if sq[s]:
            al = fix_angle(s)
            if al is None:
                return None
            phi = -2 * al
            opts.append([("fix", s, phi), ("fix", s, phi + 2 * math.pi)])
        else:
            opts.append([("none", s, 0.0), ("cz", s, 0.0)])
    fitbits = _sign_fit(st, h, L, vx, vy, oth) or []
    imag = np.abs(h.imag).max() > np.abs(h.real).max()
    phase = [("s", L)] if imag else []
    frames = _frames(L, vx, vy, px, pq)
    extra_sets = [(), (px,), (pq,), (px, pq)]

    best = None
    cache = {}
    for choice in itertools.product(*opts) if opts else [()]:
        trans = []
        mid = []
        for (kind, s, phi) in choice:
            a, b = oth[s]
            if kind in ("fix", "cz"):
                trans.append(("rccx", a, b, tw[s]))
            if kind == "fix":
                mid += ccry(tw[s], L, vert[s], phi)
            elif kind == "cz":
                mid.append(("cz", tw[s], L))
        for s in v3:
            a, b = oth[s]
            trans.append(("cx", a, b))
        for ex in extra_sets:
            pre0 = [("cz", w, L) for w in fitbits] + trans + mid + [("cz", w, L) for w in ex] + [("cx", px, pq)] + phase
            Cpre = _run(pre0, ntot, C)
            total = 2 * _cx_cost(pre0)
            if best is not None and total >= best[0]:
                continue
            pieces = []
            ok = True
            for qv in (1, 0):
                mask = (qlab == qv).astype(float)
                hp = h * np.outer(mask, mask)
                if np.abs(hp).max() < 1e-14:
                    continue
                hs = _Hs(hp)
                bestp = None
                for W in frames[qv]:
                    WC = _run(W, ntot, Cpre)
                    out = _pivot_g(WC, hs, L, ntot)
                    if out is None:
                        continue
                    key = (tuple(out[1].tolist()), tuple(np.round(out[2], 9).tolist()))
                    if key not in cache:
                        cache[key] = _rot_synth(out[0], out[1], out[2], -1)
                    syn = cache[key]
                    c = 2 * _cx_cost(W) + syn[0]
                    if bestp is None or c < bestp[0]:
                        bestp = (c, W, syn)
                if bestp is None:
                    ok = False
                    break
                pieces.append(bestp)
                total += bestp[0]
            if not ok:
                continue
            if best is None or total < best[0]:
                best = (total, pre0, pieces)
    if best is None:
        return None
    total, pre0, pieces = best
    theta = ctx.theta
    nflag = 0
    for c, W, syn in pieces:
        if syn[1] == "flag":
            nflag = max(nflag, 2 if len(syn[2][0]) == 3 else 1)
    flag, scratch = ntot, ntot + 1
    ops = list(pre0)
    for c, W, syn in pieces:
        ops += W + _rot_ops(L, theta, syn, flag, scratch) + _inv(W)
    ops += _inv(pre0)
    ops = _peephole(ops)
    nall = ntot + nflag
    if nall <= verify_max:
        Cf = np.zeros((2 ** nall, m), dtype=complex)
        for i, s in enumerate(st):
            Cf[s, i] = 1.0
        out = _run(ops, nall, Cf)
        tgt = Cf @ _target(h, theta)
        ph = np.vdot(tgt.ravel(), out.ravel())
        ph = ph / abs(ph) if abs(ph) > 1e-12 else 1.0
        if np.abs(out - ph * tgt).max() > 1e-9:
            return None
    return ops, nall - n


def _emit(b, ops, wires):
    for op in ops:
        nm = op[0]
        if nm in ("h", "x", "z", "s", "sdg"):
            getattr(b, nm)(wires[op[1]])
        elif nm == "rz":
            b.rz(op[2], wires[op[1]])
        elif nm == "ry":
            q = wires[op[1]]
            b.sdg(q)
            b.h(q)
            b.rz(op[2], q)
            b.h(q)
            b.s(q)
        elif nm in ("cx", "cz", "ch"):
            getattr(b, nm)(wires[op[1]], wires[op[2]])
        elif nm == "rccx":
            b.rccx(wires[op[1]], wires[op[2]], wires[op[3]])
        elif nm == "ccx":
            b.ccx(wires[op[1]], wires[op[2]], wires[op[3]])
        elif nm == "rccxdg":
            c1, c2, t = wires[op[1]], wires[op[2]], wires[op[3]]
            b.h(t)
            b.t(t)
            b.cx(c2, t)
            b.tdg(t)
            b.cx(c1, t)
            b.t(t)
            b.cx(c2, t)
            b.tdg(t)
            b.h(t)
        else:
            raise ValueError(nm)


def build(ctx):
    b = ctx.new_builder()
    try:
        plan = _plan(ctx)
    except (ValueError, IndexError, KeyError, np.linalg.LinAlgError):
        plan = None
    if plan is None:
        qc = ctx.baseline()
        anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
        b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
        return b
    ops, nanc = plan
    anc = b.alloc(nanc) if nanc else []
    wires = list(range(ctx.n_data)) + list(anc)
    _emit(b, ops, wires)
    if anc:
        b.free(anc)
    return b
