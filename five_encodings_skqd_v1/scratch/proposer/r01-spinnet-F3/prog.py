"""SUMMARY: canon-gadget: per-link transcoder (V3 parity CX, sqrt3 intertwiner fix, Q=Px^Py) to a canonical (L,vx,vy,Px,Q) register, then one Clifford+CH frame per Q-sector with a Walsh-sparse X_L pivot rotation; verified at emission time, seed fallback
"""
import itertools
import math

import numpy as np

FAMILY = "F3"
PARENT = None

# ----------------------------------------------------------------------------------------------
# tiny state-vector simulator on a set of columns (qubit w = bit w of the basis index)
# ----------------------------------------------------------------------------------------------
_H = np.array([[1, 1], [1, -1]], dtype=complex) / math.sqrt(2)
_X = np.array([[0, 1], [1, 0]], dtype=complex)
_Z = np.diag([1, -1]).astype(complex)
_S = np.diag([1, 1j])
_SDG = np.diag([1, -1j])


def _ry(a):
    c, s = math.cos(a / 2), math.sin(a / 2)
    return np.array([[c, -s], [s, c]], dtype=complex)


def _rz(a):
    return np.diag([np.exp(-0.5j * a), np.exp(0.5j * a)])


# relative-phase Toffoli (qiskit RCCXGate), index bits (c1, c2, t) = bits (0, 1, 2)
def _rccx_mat():
    # RCCX = H(t) T(t) CX(c2,t) Tdg(t) CX(c1,t) T(t) CX(c2,t) Tdg(t) H(t)
    seq = [("h", 2), ("t", 2), ("cx", 1, 2), ("tdg", 2), ("cx", 0, 2), ("t", 2), ("cx", 1, 2), ("tdg", 2), ("h", 2)]
    U = np.eye(8, dtype=complex)
    T = np.diag([1, np.exp(0.25j * math.pi)])
    TD = np.diag([1, np.exp(-0.25j * math.pi)])
    for op in seq:
        M = np.zeros((8, 8), dtype=complex)
        for i in range(8):
            if op[0] in ("h", "t", "tdg"):
                q = op[1]
                g = {"h": _H, "t": T, "tdg": TD}[op[0]]
                b = (i >> q) & 1
                for nb in (0, 1):
                    M[(i & ~(1 << q)) | (nb << q), i] += g[nb, b]
            else:
                c, t = op[1], op[2]
                j = i ^ (1 << t) if (i >> c) & 1 else i
                M[j, i] = 1
        U = M @ U
    return U


_RCCX = _rccx_mat()


def _one(state, n, U, q):
    psi = state.reshape([2] * n + [-1])
    ax = n - 1 - q
    psi = np.moveaxis(np.tensordot(U, psi, axes=([1], [ax])), 0, ax)
    return psi.reshape(2 ** n, -1)


def _ctrl(state, n, U, c, t):
    psi = state.reshape([2] * n + [-1]).copy()
    ac, at = n - 1 - c, n - 1 - t
    idx = [slice(None)] * psi.ndim
    idx[ac] = 1
    idx = tuple(idx)
    sub = psi[idx]
    tax = at - (1 if at > ac else 0)
    sub = np.moveaxis(np.tensordot(U, sub, axes=([1], [tax])), 0, tax)
    psi[idx] = sub
    return psi.reshape(2 ** n, -1)


def _mat3(state, n, M, q):
    k = len(q)
    psi = state.reshape([2] * n + [-1])
    ax = [n - 1 - w for w in q]
    T = M.reshape([2] * (2 * k))
    in_axes = [2 * k - 1 - i for i in range(k)]
    psi = np.tensordot(T, psi, axes=(in_axes, ax))
    rem = [a for a in range(n + 1) if a not in ax]
    perm = [None] * (n + 1)
    for i in range(k):
        perm[ax[i]] = k - 1 - i
    for j, a in enumerate(rem):
        perm[a] = k + j
    psi = np.transpose(psi, perm)
    return psi.reshape(2 ** n, -1)


def _apply(state, n, op):
    nm = op[0]
    if nm == "h":
        return _one(state, n, _H, op[1])
    if nm == "x":
        return _one(state, n, _X, op[1])
    if nm == "z":
        return _one(state, n, _Z, op[1])
    if nm == "s":
        return _one(state, n, _S, op[1])
    if nm == "sdg":
        return _one(state, n, _SDG, op[1])
    if nm == "ry":
        return _one(state, n, _ry(op[2]), op[1])
    if nm == "rz":
        return _one(state, n, _rz(op[2]), op[1])
    if nm == "cx":
        return _ctrl(state, n, _X, op[1], op[2])
    if nm == "cz":
        return _ctrl(state, n, _Z, op[1], op[2])
    if nm == "ch":
        return _ctrl(state, n, _H, op[1], op[2])
    if nm == "rccx":
        return _mat3(state, n, _RCCX, [op[1], op[2], op[3]])
    if nm == "rccxdg":
        return _mat3(state, n, _RCCX.conj().T, [op[1], op[2], op[3]])
    raise ValueError(nm)


def _run(ops, n, state):
    for op in ops:
        state = _apply(state, n, op)
    return state


def _inv(ops):
    out = []
    for op in reversed(ops):
        nm = op[0]
        if nm == "s":
            out.append(("sdg", op[1]))
        elif nm == "sdg":
            out.append(("s", op[1]))
        elif nm in ("ry", "rz"):
            out.append((nm, op[1], -op[2]))
        elif nm == "rccx":
            out.append(("rccxdg",) + tuple(op[1:]))
        elif nm == "rccxdg":
            out.append(("rccx",) + tuple(op[1:]))
        else:
            out.append(op)
    return out


def _qubits(op):
    nm = op[0]
    if nm in ("h", "x", "z", "s", "sdg", "ry", "rz"):
        return (op[1],)
    if nm in ("cx", "cz", "ch"):
        return (op[1], op[2])
    return (op[1], op[2], op[3])


_SELFINV = ("h", "x", "z", "cx", "cz", "ch")


def _is_inverse(a, b):
    if a[0] in _SELFINV and a == b:
        return True
    pairs = {("s", "sdg"), ("sdg", "s"), ("rccx", "rccxdg"), ("rccxdg", "rccx")}
    if (a[0], b[0]) in pairs and a[1:] == b[1:]:
        return True
    if a[0] in ("cz",) and b[0] == "cz" and set(a[1:]) == set(b[1:]):
        return True
    return False


def _peephole(ops):
    ops = list(ops)
    changed = True
    while changed:
        changed = False
        i = 0
        while i < len(ops):
            qa = set(_qubits(ops[i]))
            j = i + 1
            while j < len(ops):
                qb = set(_qubits(ops[j]))
                if qb & qa:
                    if _is_inverse(ops[i], ops[j]):
                        del ops[j]
                        del ops[i]
                        changed = True
                    break
                j += 1
            if changed:
                break
            i += 1
    return ops


def _cx_cost(ops):
    c = 0
    for op in ops:
        if op[0] in ("cx", "cz", "ch"):
            c += 1
        elif op[0] in ("rccx", "rccxdg"):
            c += 3
    return c


def _rot_count(ops):
    return sum(1 for op in ops if op[0] in ("ry", "rz"))


# ----------------------------------------------------------------------------------------------
# pivot analysis: W h W^dag = X_L (x) diag(g) on the image of the code space
# ----------------------------------------------------------------------------------------------
def _pivot_g(WC, hp, L, ntot, tol=1e-8):
    rest = [w for w in range(ntot) if w != L]
    nr = len(rest)
    r = np.arange(2 ** nr)
    i0 = np.zeros(2 ** nr, dtype=np.int64)
    for k, w in enumerate(rest):
        i0 |= ((r >> k) & 1) << w
    i1 = i0 | (1 << L)
    WCh = WC @ hp
    A0, A1, B0, B1 = WC[i0], WC[i1], WCh[i0], WCh[i1]
    den = (np.abs(A0) ** 2).sum(1) + (np.abs(A1) ** 2).sum(1)
    num = (np.conj(A1) * B0).sum(1) + (np.conj(A0) * B1).sum(1)
    defined = den > 1e-12
    gv = np.where(defined, num / np.where(defined, den, 1.0), 0.0)
    res = np.abs(gv[:, None] * A1 - B0).sum(1) + np.abs(gv[:, None] * A0 - B1).sum(1)
    if res.max() > tol or np.abs(gv.imag).max() > tol:
        return None
    idx = np.nonzero(defined)[0]
    return rest, idx, gv[idx].real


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


def _walsh_fit(rest, idx, vals, maxS=4, maxterms=4):
    """Sparsest Walsh expansion g = c0 + sum_T c_T Z_T over a small support, on the defined points.
    Returns (cx_cost, c0, [(wires, coef)], order) or None."""
    nb = len(rest)
    best = None
    for size in range(0, min(nb, maxS) + 1):
        if best is not None and size > 0 and best[0] <= 2:
            break
        for S in itertools.combinations(range(nb), size):
            key = np.zeros(len(idx), dtype=np.int64)
            for i, b in enumerate(S):
                key |= ((idx >> b) & 1) << i
            f = {}
            good = True
            for kk, v in zip(key.tolist(), vals.tolist()):
                if kk in f and abs(f[kk] - v) > 1e-9:
                    good = False
                    break
                f[kk] = v
            if not good:
                continue
            pts = sorted(f)
            fv = np.array([f[p] for p in pts])
            if len(pts) == 2 ** size:
                terms = []
                c0 = 0.0
                for T in range(2 ** size):
                    chv = np.array([(-1) ** bin(p & T).count("1") for p in pts], dtype=float)
                    cc = float(chv @ fv) / 2 ** size
                    if abs(cc) < 1e-12:
                        continue
                    if T == 0:
                        c0 = cc
                    else:
                        terms.append(([rest[S[i]] for i in range(size) if (T >> i) & 1], cc))
                if len(terms) <= 6:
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
                        wires = [[rest[S[i]] for i in T] for T in Ts]
                        cost, order = _tour(wires)
                        if found is None or cost < found[0]:
                            found = (cost, float(c[0]), [(w, float(cf)) for w, cf in zip(wires, c[1:])], order)
                if found is not None:
                    if best is None or found[0] < best[0]:
                        best = found
                    break
    if best is None:
        # dense fallback: smallest functional support, undefined points filled with 0
        for size in range(0, nb + 1):
            for S in itertools.combinations(range(nb), size):
                key = np.zeros(len(idx), dtype=np.int64)
                for i, b in enumerate(S):
                    key |= ((idx >> b) & 1) << i
                f = np.zeros(2 ** size)
                seen = {}
                good = True
                for kk, v in zip(key.tolist(), vals.tolist()):
                    if kk in seen and abs(seen[kk] - v) > 1e-9:
                        good = False
                        break
                    seen[kk] = v
                    f[kk] = v
                if not good:
                    continue
                pts = np.arange(2 ** size)
                terms = []
                c0 = 0.0
                for T in range(2 ** size):
                    ch = np.array([(-1) ** bin(p & T).count("1") for p in pts], dtype=float)
                    c = float(ch @ f) / 2 ** size
                    if abs(c) < 1e-12:
                        continue
                    if T == 0:
                        c0 = c
                    else:
                        terms.append(([rest[S[i]] for i in range(size) if (T >> i) & 1], c))
                cost, order = _tour([w for w, _ in terms])
                return (cost, c0, terms, order)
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


# ----------------------------------------------------------------------------------------------
# the canonical gadget library (frames per Q sector on the canonical register L, vx, vy, Px, Q)
# ----------------------------------------------------------------------------------------------
def _frames(L, vx, vy, px, q):
    f1 = []
    f0 = []
    for a, b in ((vx, vy), (vy, vx)):
        for xs in ([], [("x", a)]):
            f1.append([("cx", a, b)] + xs + [("ch", b, a)])
            f0.append([("cx", a, b)] + xs + [("ch", b, a), ("cx", L, b)])
            f0.append([("cx", px, L), ("cx", a, b)] + xs + [("ch", b, a), ("cx", L, b)])
        for pre in ([("cx", px, L)], [("cx", px, L), ("cx", q, L)]):
            for zs in ([], [("z", a)], [("z", b)]):
                f1.append(pre + zs + [("cx", b, a), ("rccx", L, a, b)])
    return {1: f1, 0: f0}


# ----------------------------------------------------------------------------------------------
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


def _plan(ctx):
    n = ctx.n_data
    roles = ctx.roles
    L = roles["link"]
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h, dtype=complex)
    m = len(st)
    vx, vy = roles["x"]["vertex"], roles["y"]["vertex"]
    oth = {s: [w for w in roles[s]["links"] if w != L] for s in ("x", "y")}

    # sqrt3 detection: at L=1 with both other links on, couplings reach both vertex values
    def is_sqrt3(side):
        o = oth[side]
        if len(o) < 2:
            return False
        v = roles[side]["vertex"]
        seen = set()
        for i, s in enumerate(st):
            if (s >> L) & 1 and all((s >> w) & 1 for w in o):
                if np.abs(h[i]).max() > 1e-12:
                    seen.add((s >> v) & 1)
        return len(seen) > 1

    sq = {s: is_sqrt3(s) for s in ("x", "y")}
    nanc = sum(1 for s in ("x", "y") if sq[s])
    ntot = n + nanc
    anc = {}
    k = n
    for s in ("x", "y"):
        if sq[s]:
            anc[s] = k
            k += 1

    # piece labels: Q = parity of the other links of both ends
    qlab = np.array([sum((s >> w) & 1 for w in oth["x"] + oth["y"]) % 2 for s in st])

    C = np.zeros((2 ** ntot, m), dtype=complex)
    for i, s in enumerate(st):
        C[s, i] = 1.0

    # transcoder: sqrt3 flag t = a AND b, parity b <- a ^ b
    pwire = {}
    trans = []
    for s in ("x", "y"):
        o = oth[s]
        if len(o) == 2:
            a, b = o
            if sq[s]:
                trans.append(("rccx", a, b, anc[s]))
            trans.append(("cx", a, b))
            pwire[s] = b
        else:
            pwire[s] = o[0]
    px, pq = pwire["x"], pwire["y"]

    # sqrt3 fix angles: bright L=1 intertwiner vector of v in the class t=1
    def fix_angle(side):
        v = roles[side]["vertex"]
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
                        if abs(w1) > 1e-12:
                            ph = w0 / abs(w0)
                            return math.atan2((w1 / ph).real, (w0 / ph).real)
        return None

    fixes = {}
    for s in ("x", "y"):
        if sq[s]:
            al = fix_angle(s)
            if al is None:
                return None
            fixes[s] = al

    def ccry(t, c, v, phi):
        a = phi / 4
        return [("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v),
                ("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v)]

    # sign-bit candidates (CZ sandwich with the link wire)
    sign_sets = [()]
    fitbits = _sign_fit(st, h, L, roles["x"]["vertex"], roles["y"]["vertex"], oth)
    if fitbits:
        sign_sets.append(tuple(fitbits))

    best = None
    frames = _frames(L, vx, vy, px, pq)
    fix_variants = list(itertools.product(*[[0, 1] for _ in fixes]))
    imag = np.abs(h.imag).max() > np.abs(h.real).max()
    phase = [("s", L)] if imag else []
    for fv in fix_variants:
        fixops = []
        for (s, al), sgn in zip(sorted(fixes.items()), fv):
            phi = -2 * al + (2 * math.pi if sgn else 0.0)
            fixops += ccry(anc[s], L, roles[s]["vertex"], phi)
        pre0 = trans + fixops + [("cx", px, pq)] + phase
        Cpre = _run(pre0, ntot, C)
        for sset in sign_sets:
            # sign flips act on the code basis directly: Z_L^{b} conjugation flips h entries
            sg = np.ones(m)
            for i, s in enumerate(st):
                if (s >> L) & 1 and sum((s >> w) & 1 for w in sset) % 2:
                    sg[i] = -1
            hs = (sg[:, None] * h) * sg[None, :]
            pieces = []
            ok = True
            total = 2 * _cx_cost(pre0) + 4 * len(sset)
            for qv in (1, 0):
                mask = (qlab == qv).astype(float)
                hp = hs * np.outer(mask, mask)
                if np.abs(hp).max() < 1e-14:
                    continue
                bestp = None
                for W in frames[qv]:
                    WC = _run(W, ntot, Cpre)
                    out = _pivot_g(WC, hp, L, ntot)
                    if out is None:
                        continue
                    fit = _walsh_fit(*out)
                    if fit is None:
                        continue
                    c = 2 * _cx_cost(W) + fit[0]
                    if bestp is None or c < bestp[0]:
                        bestp = (c, W, fit)
                if bestp is None:
                    ok = False
                    break
                pieces.append(bestp)
                total += bestp[0]
            if not ok:
                continue
            if best is None or total < best[0]:
                best = (total, sset, pre0, pieces)
    if best is None:
        return None
    total, sset, pre0, pieces = best
    theta = ctx.theta
    ops = [("cz", w, L) for w in sset] + pre0
    for c, W, fit in pieces:
        ops += W + _rotation_ops(L, theta, fit) + _inv(W)
    ops += _inv(pre0) + [("cz", w, L) for w in sset]
    ops = _peephole(ops)
    # emission-time verification on every code state
    out = _run(ops, ntot, C)
    tgt = C @ _target(h, theta)
    ph = np.vdot(tgt.ravel(), out.ravel())
    ph = ph / abs(ph) if abs(ph) > 1e-12 else 1.0
    err = np.abs(out - ph * tgt).max()
    if err > 1e-9:
        return None
    return ops, nanc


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
        elif nm == "rccxdg":
            # RCCX^dagger: reversed sequence of the RCCX decomposition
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
    plan = None
    try:
        plan = _plan(ctx)
    except (ValueError, IndexError, np.linalg.LinAlgError):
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
