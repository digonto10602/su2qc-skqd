"""SUMMARY: canon-gadget v3: the round-2 class frame (flags, Clebsch C2Ry, statics, Bell CX.CH, real Margolus, CZ.CH tail) widened by L paths through o1, o2, o1^o2 (flagless intertwiner-free ends), M accumulated on the L-end parity wire, JW CZ(j, L) options and free flag polarities; Z/8 phases on every classical wire-time of W and W^dag are solved as ONE mod-8 linear system on the exact circuit matrix, which rephases the generator (sparsest reachable sign pattern of the X_L Walsh rotation) and cancels the CZ(s0, L) / CZ(e0, L) of parity walks that start / stop at any representable mask; per-case hints verified exactly at build time, round-2 frame search as fallback
DISCOVERY: an open parity walk may start or stop at any mask r, not only at a Walsh term, whenever 4 L' r lies in the Z/8 span of the frame's classical wire-times; the walk then begins next to the JW wire, so 2x2-hop0/hop2 (25), 2x3-hop5 (36) and 2x3-hop0 (46) need no JW CZ(j, L) in the frame
DISCOVERY: equal-cost choices of the frame's linear coordinates change the walk: accumulating M = q_x xor q_y on the L-end parity wire instead of the far end's link (same CX count) gives 2x3-hop0 47 -> 46, 2x3-hop2 49 -> 48, 2x3-hop3 51 -> 50; 2x4-hop3 reaches 71 only with the JW pair CZ(1, L) CZ(3, L) (72 without)
DISCOVERY: with complex pair form plus Z/8 rephasing, no 3-valent tail cheaper than CZ(L, v).CH is a valid pivot frame (CH alone, CZ(q, v).CH, CX(L, v).CH all fail), and the 2-valent link stays at 23 CX over all 96 cores, 8 sign patterns, multi-support Walsh fits and L' = L^M / Q coordinate variants
"""
import itertools
import math

import numpy as np

FAMILY = "F3"
PARENT = "002"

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
_CCX = np.eye(8, dtype=complex)
_CCX[[3, 7]] = _CCX[[7, 3]]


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
    if nm == "cs":
        return _ctrl(state, n, _S, op[1], op[2])
    if nm == "csdg":
        return _ctrl(state, n, _SDG, op[1], op[2])
    if nm == "rccx":
        return _mat3(state, n, _RCCX, [op[1], op[2], op[3]])
    if nm == "ccx":
        return _mat3(state, n, _CCX, [op[1], op[2], op[3]])
    if nm == "rccxdg":
        return _mat3(state, n, _RCCX.conj().T, [op[1], op[2], op[3]])
    if nm == "mg":
        return _mat3(state, n, _MGM, [op[1], op[2], op[3]])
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
        elif nm == "cs":
            out.append(("csdg", op[1], op[2]))
        elif nm == "csdg":
            out.append(("cs", op[1], op[2]))
        elif nm == "rccx":
            out.append(("rccxdg",) + tuple(op[1:]))
        elif nm == "p":
            q = wires[op[1]]
            for g in _PGATES[op[2] % 8]:
                getattr(b, g)(q)
        elif nm == "rccxdg":
            out.append(("rccx",) + tuple(op[1:]))
        else:
            out.append(op)
    return out


def _qubits(op):
    nm = op[0]
    if nm in ("h", "x", "z", "s", "sdg", "ry", "rz"):
        return (op[1],)
    if nm in ("cx", "cz", "ch", "cs", "csdg"):
        return (op[1], op[2])
    return (op[1], op[2], op[3])


_SELFINV = ("h", "x", "z", "cx", "cz", "ch", "ccx", "mg")


def _is_inverse(a, b):
    if a[0] in _SELFINV and a == b:
        return True
    pairs = {("s", "sdg"), ("sdg", "s"), ("rccx", "rccxdg"), ("rccxdg", "rccx"), ("cs", "csdg"), ("csdg", "cs")}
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
        elif op[0] in ("rccx", "rccxdg", "mg"):
            c += 3
        elif op[0] in ("cs", "csdg"):
            c += 2
        elif op[0] == "ccx":
            c += 6
    return c


def _rot_count(ops):
    return sum(1 for op in ops if op[0] in ("ry", "rz"))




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
    rows = np.nonzero(np.abs(WC).max(1) > 1e-12)[0]
    WCr = WC[rows]
    WChr = _apply_h(WCr, hs)
    base = np.unique(rows & ~(1 << L))
    m = WC.shape[1]

    def take(M, ids):
        pos = np.searchsorted(rows, ids)
        pos = np.minimum(pos, len(rows) - 1)
        hit = rows[pos] == ids
        out = np.zeros((len(ids), m), dtype=complex)
        out[hit] = M[pos[hit]]
        return out

    i0, i1 = base, base | (1 << L)
    A0, A1, B0, B1 = take(WCr, i0), take(WCr, i1), take(WChr, i0), take(WChr, i1)
    den = (np.abs(A0) ** 2).sum(1) + (np.abs(A1) ** 2).sum(1)
    num = (np.conj(A1) * B0).sum(1) + (np.conj(A0) * B1).sum(1)
    gv = num / den
    res = np.abs(gv[:, None] * A1 - B0).sum(1) + np.abs(gv[:, None] * A0 - B1).sum(1)
    if res.max() > tol or np.abs(gv.imag).max() > tol:
        return None
    rest = [w for w in range(ntot) if w != L]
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
    # essential bits: two defined points differing only in bit b with different values
    pos = {int(k): i for i, k in enumerate(idx.tolist())}
    ess = set()
    var = []
    for b in range(nb):
        col = (idx >> b) & 1
        if col.min() != col.max():
            var.append(b)
        for k, i in pos.items():
            j = pos.get(k ^ (1 << b))
            if j is not None and abs(vals[i] - vals[j]) > 1e-9:
                ess.add(b)
                break
    others = [b for b in var if b not in ess]
    ess = sorted(ess)
    for size in range(len(ess), min(nb, maxS) + 1):
        if best is not None and best[0] <= 2 * size - 2:
            break
        for extra in itertools.combinations(others, size - len(ess)):
            S = tuple(sorted(ess + list(extra)))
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
        for size in range(len(ess), nb + 1):
            for extra in itertools.combinations(others, size - len(ess)):
                S = tuple(sorted(ess + list(extra)))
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
    cost, c0, terms, order = fit
    rem = lambda ws: [flag if w == -1 else w for w in ws]
    fit = (cost, c0, [(rem(w), cf) for w, cf in terms], [frozenset(rem(list(o))) for o in order])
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
        pre = [("cx", px, L)]
        f1.append(pre + [("cx", b, a), ("rccx", L, a, b), ("cs", L, a)])
        f1.append(pre + [("cx", b, a), ("rccx", L, a, b), ("csdg", L, a)])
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


_PLAN_CACHE = {}


def _plan(ctx, verify_max=10):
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

    flag, scratch = ntot, ntot + 1

    def assemble(pre0, pieces, theta):
        ops = list(pre0)
        for c, fi, W, syn in pieces:
            ops += W + _rot_ops(L, theta, syn, flag, scratch) + _inv(W)
        ops += _inv(pre0)
        return _peephole(ops)

    ckey = (str(ctx.case), n, tuple(st), np.round(h, 12).tobytes())
    best = _PLAN_CACHE.get(ckey)
    cache = {}
    for choice in (itertools.product(*opts) if opts else [()]) if best is None else []:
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
        base = [("cz", w, L) for w in fitbits] + trans + mid
        tail = [("cx", px, pq)] + phase
        Cpre = _run(base + tail, ntot, C)
        WCs = {}
        for ex in extra_sets:
            pre0 = base + [("cz", w, L) for w in ex] + tail
            if best is not None and 2 * _cx_cost(pre0) >= best[0]:
                continue
            # Z_L^{P} conjugation = sign flip of h on the L=1 rows/cols with odd P
            sg = np.ones(m)
            for i, s in enumerate(st):
                if (s >> L) & 1:
                    par = 0
                    for w in ex:
                        side = "x" if w == px else "y"
                        par += sum((s >> u) & 1 for u in oth[side])
                    if par % 2:
                        sg[i] = -1
            hx = (sg[:, None] * h) * sg[None, :]
            pieces = []
            ok = True
            for qv in (1, 0):
                mask = (qlab == qv).astype(float)
                hp = hx * np.outer(mask, mask)
                if np.abs(hp).max() < 1e-14:
                    continue
                hs = _Hs(hp)
                cands = []
                for fi, W in enumerate(frames[qv]):
                    if (qv, fi) not in WCs:
                        WCs[(qv, fi)] = _run(W, ntot, Cpre)
                    WC = WCs[(qv, fi)]
                    out = _pivot_g(WC, hs, L, ntot)
                    if out is None:
                        continue
                    key = (tuple(out[1].tolist()), tuple(np.round(out[2], 9).tolist()))
                    if key not in cache:
                        cache[key] = _rot_synth(out[0], out[1], out[2], -1)
                    syn = cache[key]
                    c = 2 * _cx_cost(W) + syn[0]
                    cands.append((c, fi, W, syn))
                if not cands:
                    ok = False
                    break
                cands.sort(key=lambda x: x[0])
                lim = cands[0][0] + 4
                pieces.append([x for x in cands if x[0] <= lim][:3])
            if not ok:
                continue
            # joint choice of frames and piece order, scored after cancellation
            for combo in itertools.product(*pieces):
                for order in itertools.permutations(range(len(combo))):
                    ops = assemble(pre0, [combo[i] for i in order], 0.37)
                    c = _cx_cost(ops)
                    if best is None or c < best[0]:
                        best = (c, pre0, [combo[i] for i in order])
    if best is None:
        return None
    _PLAN_CACHE[ckey] = best
    total, pre0, pieces = best
    theta = ctx.theta
    ops = assemble(pre0, pieces, theta)
    nflag = 0
    for c, fi, W, syn in pieces:
        if syn[1] == "flag":
            nflag = max(nflag, 2 if len(syn[2][0]) == 3 else 1)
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
        elif nm in ("cs", "csdg"):
            c, t = wires[op[1]], wires[op[2]]
            if nm == "cs":
                b.t(c)
                b.t(t)
                b.cx(c, t)
                b.tdg(t)
                b.cx(c, t)
            else:
                b.cx(c, t)
                b.t(t)
                b.cx(c, t)
                b.tdg(t)
                b.tdg(c)
        elif nm == "mg":
            c1, c2, t = wires[op[1]], wires[op[2]], wires[op[3]]
            for kind, a in (("ry", 1), ("cx", c2), ("ry", 1), ("cx", c1), ("ry", -1), ("cx", c2), ("ry", -1)):
                if kind == "cx":
                    b.cx(a, t)
                else:
                    b.sdg(t)
                    b.h(t)
                    if a > 0:
                        b.t(t)
                    else:
                        b.tdg(t)
                    b.h(t)
                    b.s(t)
        elif nm == "mg":
            c1, c2, t = wires[op[1]], wires[op[2]], wires[op[3]]
            for kind, a in (("ry", 1), ("cx", c2), ("ry", 1), ("cx", c1), ("ry", -1), ("cx", c2), ("ry", -1)):
                if kind == "cx":
                    b.cx(a, t)
                else:
                    b.sdg(t)
                    b.h(t)
                    if a > 0:
                        b.t(t)
                    else:
                        b.tdg(t)
                    b.h(t)
                    b.s(t)
        elif nm == "p":
            q = wires[op[1]]
            for g in _PGATES[op[2] % 8]:
                getattr(b, g)(q)
        elif nm == "rccxdg":
            # RCCX is an involution (its phase pattern is i / -i on the swapped pair, -1 elsewhere)
            b.rccx(wires[op[1]], wires[op[2]], wires[op[3]])
        else:
            raise ValueError(nm)




# ==============================================================================================
# round-2 planner: one theta-free frame W for the whole link (canonical gadget on all classes)
#   W = [3-valent flags] [Clebsch C2Ry(f, L)] [statics: p = parity of the other links per end,
#       L ^= p_Ls, q ^= p_Ls] [z] [Bell CX.CH on (vx, vy)] [real Margolus (L', q -> v)] [CZ(L', v).CH]
#   R = H_L . Walsh phase polynomial . H_L  (sparse fit over virtual parity bits, sign multipliers)
# ==============================================================================================
_MGM = np.eye(8, dtype=complex)
_MGM[[3, 7]] = _MGM[[7, 3]]
_MGM[5, 5] = -1.0


def _make_partab(nbits=16):
    t = np.zeros(1, dtype=np.int64)
    for _ in range(nbits):
        t = np.concatenate([t, t ^ 1])
    return t


_PARTAB = _make_partab()


def _par_arr(x):
    return _PARTAB[np.asarray(x, dtype=np.int64)]


def _pc(x):
    return bin(x).count("1")


def _tour2(terms, exact_max=7):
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

    nodes = [0] + terms
    D = [[_pc(a ^ b) for b in nodes] for a in nodes]
    best = None
    for st in range(min(k, 4)):
        rem = list(range(1, k + 1))
        o = [rem.pop(st)]
        while rem:
            j = min(range(len(rem)), key=lambda j: D[o[-1]][rem[j]])
            o.append(rem.pop(j))
        t = [0] + o + [0]
        improved = True
        while improved:
            improved = False
            for i in range(1, len(t) - 2):
                for j in range(i + 1, len(t) - 1):
                    a, oi, oj, b = t[i - 1], t[i], t[j], t[j + 1]
                    if D[a][oj] + D[oi][b] < D[a][oi] + D[oj][b]:
                        t[i:j + 1] = t[i:j + 1][::-1]
                        improved = True
        c = sum(D[t[i]][t[i + 1]] for i in range(len(t) - 1))
        if best is None or c < best[0]:
            best = (c, [nodes[x] for x in t[1:-1]])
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
    elif (d <= 3 and ncols <= 16) or (d <= 2 and ncols <= 64):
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
        while changed and len(sup) <= 40:
            changed = False
            for j in sorted(sup, key=lambda j: abs(x[sup.index(j)]))[:6]:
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
    sizes = {}
    for chi in [0] + [1 << b for b in range(nb)]:
        v2 = vals * (1.0 - 2.0 * _par_arr(idx & chi))
        sizes[chi] = len(_vbases(idx, v2, nb, rng, ntries=1)[0])
    smin = min(sizes.values())
    chis = [c for c in sizes if sizes[c] <= smin + 1]
    seen_vm = set()
    for chi in chis:
        v2 = vals * (1.0 - 2.0 * _par_arr(idx & chi))
        for vm in _vbases(idx, v2, nb, rng, ntries=4 if sizes[chi] == smin else 2):
            if (chi, vm) in seen_vm:
                continue
            seen_vm.add((chi, vm))
            if len(vm) > max_bits:
                continue
            d = _vfun(idx, v2, list(vm))
            pts = sorted(d)
            fv = np.array([d[p] for p in pts])
            A = _charmat(pts, len(vm))
            for c in _sparse_sols(A, fv, 1 << len(vm), rng):
                if best is not None and int((np.abs(c) > 1e-9).sum()) > best[0] + 1:
                    continue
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
            oth = "y" if s == "x" else "x"
            for w in pure:
                opts.append(("data", w))
        fopts[s] = opts
    out = []
    for fl in itertools.product(*[fopts[s] for s in three]):
        flags, pre = {}, []
        a = n
        for s, (k, w) in zip(three, fl):
            if k == "anc":
                o1, o2 = ends[s]["o"]
                flags[s] = a
                pre.append(("rccx", o1, o2, a))
                a += 1
        for s in three:
            if ends[s]["sq"] is not None:
                pre += _ccry(flags[s], L, ends[s]["v"], -2 * ends[s]["sq"])
        used = set()
        ok = True
        for s, (k, w) in zip(three, fl):
            if k == "data":
                o1, o2 = ends[s]["o"]
                if w == "oflag":
                    oth = "y" if s == "x" else "x"
                    w = flags.get(oth)
                    if w is None:
                        ok = False
                        break
                if w in used:
                    ok = False
                    break
                pre += _mg(o1, o2, w)
                used.add(w)
        if not ok:
            continue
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


# search-order hints (indices into _core_family) that were valid on the round-2 study cases; every hint is
# re-verified exactly by the pivot test, and the whole family is scanned when no hint is valid
_HINT2 = (10, 11, 14, 15, 18, 19, 22, 23, 42, 43, 46, 47, 50, 51, 54, 55, 74, 75, 78, 79, 82, 83, 86, 87)
_HINT3 = (43, 46, 67, 70, 139, 142, 163, 166, 235, 238, 259, 262)


def _plan_frame(ctx, max_valid=3, top=6):
    st = [int(s) for s in ctx.states]
    m = len(st)
    hs = _Hs(np.asarray(ctx.h, dtype=complex))
    fam = _frame_family(ctx)
    if not fam:
        return None
    three = [s for s in ("x", "y") if len(_ends(ctx)[1][s]["o"]) == 2]
    hints = _HINT3 if three else _HINT2
    valid_cores = {}
    fitcache = {}
    results = []
    for pre, L, q, vx, vy, ph, nanc, tag in fam:
        nt = ctx.n_data + nanc
        C = np.zeros((2 ** nt, m), dtype=complex)
        for i, s in enumerate(st):
            C[s, i] = 1.0
        WC0 = _run(pre, nt, C)
        cores = _core_family(L, q, vx, vy, three)
        ckey = (tag[2], tuple(k for k, _ in tag[0]))
        if ckey not in valid_cores:
            order = [i for i in hints if i < len(cores)]
            vc = [i for i in order if _pivot_g(_run(cores[i] + ph, nt, WC0), hs, L, nt) is not None]
            if not vc:
                rest_idx = [i for i in range(len(cores)) if i not in set(order)]
                vc = [i for i in rest_idx if _pivot_g(_run(cores[i] + ph, nt, WC0), hs, L, nt) is not None]
            valid_cores[ckey] = vc
        vcl = valid_cores[ckey]
        if nt > 7 and len(vcl) > max_valid:
            vcl = vcl[::max(1, len(vcl) // max_valid)][:max_valid]
        for ci in vcl:
            core = cores[ci]
            ops = pre + core + ph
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
            results.append((2 * _cx_cost(ops) + fit[0], ops, rest, fit, nanc, L))
    if not results:
        return None
    results.sort(key=lambda r: r[0])
    best = None
    for tot, ops, rest, fit, nanc, L in results[:top]:
        if len(fit[2]) <= 13:
            c2, order2 = _tour2([mk for mk, _ in fit[2]], exact_max=13)
            if c2 < fit[0]:
                tot = tot - (fit[0] - c2)
                fit = (c2, fit[1], fit[2], order2)
        if best is None or tot < best[0]:
            best = (tot, ops, rest, fit, nanc, L)
    return best


def _assemble_frame(ctx, best):
    tot, W, rest, fit, nanc, L = best
    ops = W + _walsh_rot(L, ctx.theta, rest, fit) + _inv(W)
    return _peephole(ops), nanc


def _verify(ctx, ops, nall, theta):
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h, dtype=complex)
    m = len(st)
    C = np.zeros((2 ** nall, m), dtype=complex)
    for i, s in enumerate(st):
        C[s, i] = 1.0
    out = _run(ops, nall, C)
    tgt = C @ _target(h, theta)
    ph = np.vdot(tgt.ravel(), out.ravel())
    ph = ph / abs(ph) if abs(ph) > 1e-12 else 1.0
    return np.abs(out - ph * tgt).max() < 1e-9



# ==============================================================================================
# round-3: Z/8 phase slots.  Every wire-time of the frame W at which a wire is classical on all code
# columns carries a free phase p(k pi/4) (a diagonal on the input code basis, and its mirror in W^dag a
# diagonal on the output basis).  They (1) rephase the generator, so the frame only needs the complex
# pair form |<r0| W h W^dag |r1>| and any achievable sign pattern of the pivot rotation may be chosen,
# and (2) cancel the CZ(e, L) / CZ(s, L) left by an open-ended parity walk.  One mod-8 linear system on
# the exact matrix of the circuit decides both.
# ==============================================================================================
_PHK = {k: np.diag([1, np.exp(0.25j * math.pi * k)]) for k in range(8)}
_apply_base = _apply


def _apply(state, n, op):  # noqa: F811  (extends the simulator by the Z/8 phase gate)
    if op[0] == "p":
        return _one(state, n, _PHK[op[2] % 8], op[1])
    return _apply_base(state, n, op)


_inv_base = _inv


def _inv(ops):  # noqa: F811
    out = []
    for op in reversed(ops):
        if op[0] == "p":
            out.append(("p", op[1], (-op[2]) % 8))
        else:
            out += _inv_base([op])
    return out


_COST3 = {"cx": 1, "cz": 1, "ch": 1, "mg": 3, "rccx": 3, "rccxdg": 3, "ccx": 6, "cs": 2, "csdg": 2}


def _cx3(ops):
    return sum(_COST3.get(o[0], 0) for o in ops)


def _solve_mod8(A, b):
    """x with A x = b (mod 8), A integer matrix, or None (Smith-type elimination over Z/8)"""
    A = np.array(A, dtype=np.int64) % 8
    b = np.array(b, dtype=np.int64) % 8
    r, n = A.shape
    Cc = np.eye(n, dtype=np.int64)
    p = 0
    diag = []
    while p < min(r, n):
        sub = A[p:, p:]
        if not sub.any():
            break
        vv = np.full(sub.shape, 3)
        vv[sub % 2 == 1] = 0
        vv[sub % 4 == 2] = 1
        vv[sub % 8 == 4] = 2
        i, j = np.unravel_index(np.argmin(vv), vv.shape)
        v = int(vv[i, j])
        i += p
        j += p
        A[[p, i]] = A[[i, p]]
        b[[p, i]] = b[[i, p]]
        A[:, [p, j]] = A[:, [j, p]]
        Cc[:, [p, j]] = Cc[:, [j, p]]
        u = int(A[p, p]) >> v
        A[p] = (A[p] * u) % 8
        b[p] = (b[p] * u) % 8
        d = 1 << v
        col = A[:, p].copy()
        col[p] = 0
        k = (col // d) % 8
        nz = np.nonzero(k)[0]
        if len(nz):
            A[nz] = (A[nz] - np.outer(k[nz], A[p])) % 8
            b[nz] = (b[nz] - k[nz] * b[p]) % 8
        row = A[p].copy()
        row[p] = 0
        k = (row // d) % 8
        nz = np.nonzero(k)[0]
        if len(nz):
            A[:, nz] = (A[:, nz] - np.outer(A[:, p], k[nz])) % 8
            Cc[:, nz] = (Cc[:, nz] - np.outer(Cc[:, p], k[nz])) % 8
        diag.append(d)
        p += 1
    if b[p:].any():
        return None
    y = np.zeros(n, dtype=np.int64)
    for q in range(p):
        if b[q] % diag[q]:
            return None
        y[q] = b[q] // diag[q]
    return (Cc @ y) % 8


def _prune8(A, b, x):
    n = A.shape[1]
    zero = set(int(v) for v in np.nonzero(x == 0)[0])
    for u in sorted(np.nonzero(x)[0].tolist(), key=lambda u: (x[u] % 2 == 0, u)):
        z2 = zero | {u}
        cols = [v for v in range(n) if v not in z2]
        if cols:
            y = _solve_mod8(A[:, cols], b)
        else:
            y = None if b.any() else np.zeros(0, dtype=np.int64)
        if y is not None:
            zero = z2
            x = np.zeros(n, dtype=np.int64)
            x[cols] = y
    return x


def _code_cols(ctx, ntot):
    st = [int(s) for s in ctx.states]
    C = np.zeros((2 ** ntot, len(st)), dtype=complex)
    for i, s in enumerate(st):
        C[s, i] = 1.0
    return C


def _slots(ops, ntot, C):
    """distinct classical wire-time functions of the code columns: [(position, wire, y)]"""
    out, seen = [], set()
    WC = C
    bits = np.arange(2 ** ntot)
    for pos in range(len(ops) + 1):
        if pos > 0:
            op = ops[pos - 1]
            WC = _apply(WC, ntot, op)
            touched = () if op[0] == "p" else _qubits(op)
        else:
            touched = range(ntot)
        if not touched:
            continue
        nzm = np.abs(WC) > 1e-12
        for w in touched:
            bit = ((bits >> w) & 1)[:, None]
            has1 = (nzm & (bit == 1)).any(0)
            has0 = (nzm & (bit == 0)).any(0)
            if np.any(has1 & has0):
                continue
            y = has1.astype(np.int64)
            k1, k2 = y.tobytes(), (1 - y).tobytes()
            if k1 in seen or k2 in seen or not y.any() or y.all():
                continue
            seen.add(k1)
            out.append((pos, w, y))
    return out


def _pair_form(WC, hs, L, ntot, tol=1e-8):
    rows = np.nonzero(np.abs(WC).max(1) > 1e-12)[0]
    WCr = WC[rows]
    WChr = _apply_h(WCr, hs)
    base = np.unique(rows & ~(1 << L))
    m = WC.shape[1]

    def take(M, ids):
        pos = np.minimum(np.searchsorted(rows, ids), len(rows) - 1)
        hit = rows[pos] == ids
        out = np.zeros((len(ids), m), dtype=complex)
        out[hit] = M[pos[hit]]
        return out
    i0, i1 = base, base | (1 << L)
    A0, A1, B0, B1 = take(WCr, i0), take(WCr, i1), take(WChr, i0), take(WChr, i1)
    n1 = (np.abs(A1) ** 2).sum(1)
    n0 = (np.abs(A0) ** 2).sum(1)
    k0 = np.where(n1 > 1e-12, (np.conj(A1) * B0).sum(1) / np.maximum(n1, 1e-300), 0)
    k1 = np.where(n0 > 1e-12, (np.conj(A0) * B1).sum(1) / np.maximum(n0, 1e-300), 0)
    res = np.abs(k0[:, None] * A1 - B0).sum(1) + np.abs(k1[:, None] * A0 - B1).sum(1)
    if res.max() > tol or np.abs(k1 - np.conj(k0)).max() > tol:
        return None
    rest = [w for w in range(ntot) if w != L]
    idx = np.zeros(len(base), dtype=np.int64)
    for k, w in enumerate(rest):
        idx |= ((base >> w) & 1) << k
    return rest, idx, k0, base


def _sign_patterns(kappa, base, L, sl, WC, maxK=5):
    """sign patterns of the pivot rotation reachable by image-diagonal Z/8 slot conjugations:
    {bits over the bright pairs: slot assignment}"""
    bright = np.nonzero(np.abs(kappa) > 1e-12)[0]
    ph = np.angle(kappa[bright]) / (math.pi / 4)
    phr = np.round(ph)
    if np.abs(ph - phr).max() > 1e-7:
        return {}
    phr = phr.astype(np.int64) % 8
    rows = np.nonzero(np.abs(WC).max(1) > 1e-12)[0]
    nz = np.abs(WC[rows]) > 1e-12
    Y = np.array([y for _, _, y in sl]) if sl else np.zeros((0, WC.shape[1]), dtype=np.int64)
    val = {}
    okk = np.ones(len(sl), dtype=bool)
    for r, msk in zip(rows.tolist(), nz):
        sub = Y[:, msk]
        mn, mx = sub.min(1), sub.max(1)
        okk &= mn == mx
        val[r] = mn
    dys = {}
    for k in np.nonzero(okk)[0]:
        dy = np.array([val[int(base[b] | (1 << L))][k] - val[int(base[b])][k] for b in bright])
        if not dy.any():
            continue
        if dy.tobytes() not in dys and (-dy).tobytes() not in dys:
            dys[dy.tobytes()] = (int(k), dy)
    D = list(dys.values())[:maxK]
    pats = {}
    if D:
        Dm = np.array([dy for _, dy in D], dtype=np.int64)
        combos = np.array(list(itertools.product(range(8), repeat=len(D))), dtype=np.int64)
        tot = (phr[None, :] - combos @ Dm) % 8
        okc = np.all(tot % 4 == 0, axis=1)
        tcs = (combos % 2).sum(1)
        for ii in np.nonzero(okc)[0][np.argsort(tcs[okc], kind="stable")]:
            key = tuple((tot[ii] // 4).tolist())
            if key not in pats:
                pats[key] = [(D[i][0], int(combos[ii][i])) for i in range(len(D)) if combos[ii][i]]
    elif np.all(phr % 4 == 0):
        pats[tuple((phr // 4).tolist())] = []
    return pats


def _rot_ops3(L, rest, theta, c0, coef, path, s0, e0):
    """exp(-i theta (c0 + sum c_T Z_T) X_L) = H_L . parity walk . H_L, the walk starting at mask s0 and
    ending at mask e0 (0 = closed; otherwise a CZ(s0, L) / CZ(e0, L) is left for the phase slots)"""
    wires = lambda mk: [rest[i] for i in range(len(rest)) if (mk >> i) & 1]
    ops = [("h", L)]
    cur = s0
    for t in path:
        for w in wires(cur ^ t):
            ops.append(("cx", w, L))
        cur = t
        c = coef.get(t, 0.0) if t else c0
        if abs(c) > 1e-12:
            ops.append(("rz", L, 2 * theta * c))
    for w in wires(cur ^ e0):
        ops.append(("cx", w, L))
    ops.append(("h", L))
    return ops


def _solve_phases(ctx, W0, Rf, ntot, sl, thetas=(0.37, -0.91)):
    """Z/8 phases on the slots of W0 (prefix) and of W0^dag (suffix) making W0^dag R' W0 exact on the
    code columns at two generic angles; [(side, pos, wire, k)] or None"""
    st = [int(s) for s in ctx.states]
    m = len(st)
    h = np.asarray(ctx.h, dtype=complex)
    C = _code_cols(ctx, ntot)
    Winv = _inv(W0)
    Y = np.array([y for _, _, y in sl]) if sl else np.zeros((0, m), dtype=np.int64)
    K = len(sl)
    rowsA, rhs = [], []
    g = None
    for th in thetas:
        out = _run(W0 + Rf(th) + Winv, ntot, C)
        Mc = out[st]
        leak = (np.abs(out) ** 2).sum(0) - (np.abs(Mc) ** 2).sum(0)
        if np.abs(leak).max() > 1e-9:
            return None
        T = _target(h, th)
        if np.abs(np.abs(Mc) - np.abs(T)).max() > 1e-8:
            return None
        I, J = np.nonzero(np.abs(T) > 1e-9)
        ratio = T[I, J] / Mc[I, J]
        if g is None:
            g = np.angle(ratio[np.argmax(np.abs(T[I, J]))])
        d = (np.angle(ratio) - g) / (math.pi / 4)
        dr = np.round(d)
        if np.abs(d - dr).max() > 1e-6:
            return None
        rowsA.append(np.concatenate([Y[:, J].T, Y[:, I].T], 1))
        rhs.append(dr.astype(np.int64) % 8)
    Ab = np.unique(np.concatenate([np.concatenate(rowsA, 0), np.concatenate(rhs)[:, None]], 1), axis=0)
    A, b = Ab[:, :-1], Ab[:, -1]
    x = _solve_mod8(A, b)
    if x is None:
        return None
    x = _prune8(A, b, x)
    res = []
    for v in np.nonzero(x)[0]:
        pos, w, _ = sl[v % K]
        res.append((0 if v < K else 1, pos, w, int(x[v])))
    return res


def _place(W0, phases):
    nW = len(W0)
    Wi = _inv(W0)
    ins_p, ins_s = {}, {}
    for side, pos, w, c in phases:
        if side == 0:
            ins_p.setdefault(pos, []).append(("p", w, c))
        else:
            ins_s.setdefault(nW - pos, []).append(("p", w, c))
    pre, suf = [], []
    for i in range(nW + 1):
        pre += ins_p.get(i, [])
        suf += ins_s.get(i, [])
        if i < nW:
            pre.append(W0[i])
            suf.append(Wi[i])
    return pre, suf


# ---------------------------------------------------------------- commutation-aware peephole
_D1 = ("z", "s", "sdg", "p", "rz")
_PHN = {"z": 4, "s": 2, "sdg": 6}


def _q3(op):
    if op[0] in ("h", "x", "z", "s", "sdg", "ry", "rz", "p"):
        return (op[1],)
    if op[0] in ("cx", "cz", "ch", "cs", "csdg"):
        return (op[1], op[2])
    return (op[1], op[2], op[3])


def _commute(a, b):
    qa, qb = set(_q3(a)), set(_q3(b))
    if not (qa & qb):
        return True
    da = a[0] in _D1 or a[0] == "cz"
    db = b[0] in _D1 or b[0] == "cz"
    if da and db:
        return True
    for u, v in ((a, b), (b, a)):
        if v[0] == "cx":
            c, t = v[1], v[2]
            if u[0] in _D1 and u[1] == c:
                return True
            if u[0] == "x" and u[1] == t:
                return True
            if u[0] == "cz" and t not in (u[1], u[2]):
                return True
            if u[0] == "cx" and u[1] != t and c != u[2]:
                return True
            if u[0] in ("mg", "rccx", "ccx") and t not in _q3(u) and c in u[1:3]:
                return True
    return False


def _cancel(a, b):
    if a[0] in ("cx", "ch", "h", "x", "mg", "ccx") and b == a:
        return []
    if a[0] == "cz" and b[0] == "cz" and set(a[1:]) == set(b[1:]):
        return []
    if (a[0], b[0]) in (("rccx", "rccxdg"), ("rccxdg", "rccx")) and a[1:] == b[1:]:
        return []
    pa = a[2] if a[0] == "p" else _PHN.get(a[0])
    pb = b[2] if b[0] == "p" else _PHN.get(b[0])
    if pa is not None and pb is not None and a[1] == b[1]:
        k = (pa + pb) % 8
        return [] if k == 0 else [("p", a[1], k)]
    return None


def _peep3(ops):
    ops = [("p", o[1], _PHN[o[0]]) if o[0] in _PHN else o for o in ops]
    ops = [o for o in ops if not (o[0] == "p" and o[2] % 8 == 0)]
    changed = True
    while changed:
        changed = False
        for i in range(len(ops)):
            a = ops[i]
            for j in range(i + 1, len(ops)):
                b = ops[j]
                r = _cancel(a, b)
                if r is not None:
                    ops = ops[:i] + r + ops[i + 1:j] + ops[j + 1:]
                    changed = True
                    break
                if not _commute(a, b):
                    break
            if changed:
                break
    return ops


# ---------------------------------------------------------------- frame family v3
def _rcpol(o1, o2, t, p1, p2, kind):
    xs = ([("x", o1)] if p1 else []) + ([("x", o2)] if p2 else [])
    return xs + [(kind, o1, o2, t)] + xs


def _frame_family3(ctx, sel=None):
    """frames W = [JW CZ(j, L)] [flags] [Clebsch C2Ry] [data-XOR flags] [statics with an L path] + core;
    sel: optional tag to generate only that frame.  Yields (pre, L, q, vx, vy, ph, nanc, tag)"""
    L, ends, pure = _ends(ctx)
    n = ctx.n_data
    vx, vy = ends["x"]["v"], ends["y"]["v"]
    h = np.asarray(ctx.h)
    ph = [("s", L)] if np.abs(h.imag).max() > np.abs(h.real).max() else []
    three = [s for s in ("x", "y") if len(ends[s]["o"]) == 2]
    btw = [w for grp in ctx.roles["between"] for w in grp if w != L]
    fopts = {}
    for s in three:
        if ends[s]["sq"] is not None:
            fopts[s] = [("anc", None, (0, 0), sg) for sg in (0, 1)]
        else:
            pols = [(0, 0), (1, 0), (0, 1), (1, 1)]
            fl = [("anc", None, p, 0) for p in pols] + [("data", w, p, 0) for w in pure for p in pols]
            fopts[s] = fl + [("none", None, (0, 0), 0)]
    jl = [()] + [(w,) for w in btw] + list(itertools.combinations(btw, 2)) + [("c", a, b) for a in btw for b in btw if a != b and b in pure]
    out = []
    for fl in itertools.product(*[fopts[s] for s in three]):
        if sel is not None and tuple(fl) != sel[0]:
            continue
        pre, a, flags = [], n, {}
        for s, (k, w, pol, sg) in zip(three, fl):
            if k == "anc":
                flags[s] = a
                pre += _rcpol(ends[s]["o"][0], ends[s]["o"][1], a, pol[0], pol[1], "rccx")
                a += 1
        for s, (k, w, pol, sg) in zip(three, fl):
            if ends[s]["sq"] is not None:
                pre += _ccry(flags[s], L, ends[s]["v"], -2 * ends[s]["sq"] + 2 * math.pi * sg)
        for s, (k, w, pol, sg) in zip(three, fl):
            if k == "data":
                pre += _rcpol(ends[s]["o"][0], ends[s]["o"][1], w, pol[0], pol[1], "mg")
        for porient in itertools.product((0, 1), repeat=len(three)):
            if sel is not None and tuple(porient) != tuple(sel[1]):
                continue
            pw, par = {}, {}
            for s in ("x", "y"):
                oo = ends[s]["o"]
                if len(oo) == 1:
                    pw[s], par[s] = oo[0], None
                else:
                    src, dst = (oo[0], oo[1]) if porient[three.index(s)] == 0 else (oo[1], oo[0])
                    par[s], pw[s] = (src, dst), dst
            for Ls in ("x", "y"):
                if sel is not None and Ls != sel[2]:
                    continue
                oth = "y" if Ls == "x" else "x"
                q = pw[oth]
                for lv in (["direct", "B"] if par[Ls] is not None else ["direct"]) + ["M", "M2", "Q"] + (["QB"] if par[Ls] is not None else []):
                    if sel is not None and lv != sel[3]:
                        continue
                    q = pw[oth]
                    stat = [("cx",) + par[oth]] if par[oth] is not None else []
                    if lv == "M":
                        stat += ([("cx",) + par[Ls]] if par[Ls] is not None else []) + [("cx", pw[Ls], q), ("cx", q, L)]
                    elif lv == "M2":
                        stat += ([("cx",) + par[Ls]] if par[Ls] is not None else []) + [("cx", pw[Ls], L), ("cx", pw[Ls], q), ("cx", q, L)]
                    elif lv == "Q":
                        stat += ([("cx",) + par[Ls]] if par[Ls] is not None else []) + [("cx", pw[Ls], L), ("cx", pw[oth], pw[Ls])]
                        q = pw[Ls]
                    elif lv == "QB":
                        sa, sb = par[Ls]
                        stat += [("cx", sa, L), ("cx", sa, sb), ("cx", sb, L), ("cx", sa, L), ("cx", pw[oth], sb)]
                        q = sb
                    elif lv == "direct":
                        stat += ([("cx",) + par[Ls]] if par[Ls] is not None else []) + [("cx", pw[Ls], L)]
                    else:
                        sa, sb = par[Ls]
                        stat += [("cx", sa, L), ("cx", sa, sb), ("cx", sb, L), ("cx", sa, L)]
                    if lv not in ("M", "M2", "Q", "QB"):
                        stat.append(("cx", pw[Ls], q))
                    for jw in jl:
                        if sel is not None and tuple(jw) != tuple(sel[4]):
                            continue
                        if jw and jw[0] == "c":
                            jz = [("cx", jw[1], jw[2]), ("cz", jw[2], L)]
                        else:
                            jz = [("cz", w, L) for w in jw]
                        out.append((jz + pre + stat, L, q, vx, vy, ph, a - n, (tuple(fl), tuple(porient), Ls, lv, tuple(jw))))
    return out, three


def _fit_support(idx, vals, nb, masks):
    """least-squares Walsh coefficients on a given support (masks over the rest bits); exact or None"""
    masks = [0] + [m for m in masks if m]
    A = 1.0 - 2.0 * _par_arr(np.asarray(idx)[:, None] & np.asarray(masks)[None, :])
    c = np.linalg.lstsq(A, vals, rcond=None)[0]
    if np.abs(A @ c - vals).max() > 1e-9:
        return None
    coef = {m: float(cc) for m, cc in zip(masks[1:], c[1:]) if abs(cc) > 1e-12}
    return float(c[0]), coef


def _from_hint(ctx, hint):
    """rebuild the hinted frame, sign pattern, Walsh support and walk, verify every step exactly"""
    tag, ci, bits, masks, path, s0, e0 = hint
    fam, three = _frame_family3(ctx, sel=tag)
    if len(fam) != 1:
        return None
    pre, L, q, vx, vy, ph, nanc, _ = fam[0]
    cores = _core_family(L, q, vx, vy, three)
    if ci >= len(cores):
        return None
    W0 = pre + cores[ci] + ph
    ntot = ctx.n_data + nanc
    if ntot > 14:
        return None
    hs = _Hs(np.asarray(ctx.h, dtype=complex))
    C = _code_cols(ctx, ntot)
    WC = _run(W0, ntot, C)
    pf = _pair_form(WC, hs, L, ntot)
    if pf is None:
        return None
    rest, idx, kappa, base = pf
    sl = _slots(W0, ntot, C)
    pats = _sign_patterns(kappa, base, L, sl, WC)
    if tuple(bits) not in pats:
        return None
    bright = np.abs(kappa) > 1e-12
    sg = np.zeros(len(kappa))
    sg[bright] = np.abs(kappa[bright]) * (1 - 2 * np.array(bits))
    fs = _fit_support(idx, sg, len(rest), masks)
    if fs is None:
        return None
    c0, coef = fs
    need = set(coef) | ({0} if abs(c0) > 1e-12 else set())
    if set(path) != need or len(path) != len(need):
        return None
    Rf = lambda th: _rot_ops3(L, rest, th, c0, coef, path, s0, e0)
    phs = _solve_phases(ctx, W0, Rf, ntot, sl)
    if phs is None:
        return None
    return (W0, nanc, L, rest, c0, coef, path, s0, e0, phs)


def _assemble3(ctx, plan, theta):
    W0, nanc, L, rest, c0, coef, path, s0, e0, phs = plan
    pre, suf = _place(W0, phs)
    return _peep3(pre + _rot_ops3(L, rest, theta, c0, coef, path, s0, e0) + suf), nanc

_HINTS3 = {
    '2x2-hop0': (((), (), 'x', 'direct', ()), 46, (1, 1, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 1, 0, 0, 1), [2, 3, 11, 14, 15, 18, 19, 30, 31], [3, 11, 15, 14, 30, 31, 19, 18, 2], 1, 0),
    '2x2-hop1': (((), (), 'x', 'direct', ()), 14, (1, 1, 1, 0, 1, 0, 0, 1), [1, 5, 6, 7, 8, 9, 14, 15], [0, 8, 9, 15, 14, 6, 7, 5, 1], 0, 1),
    '2x3-hop1': (((), (), 'x', 'direct', ()), 14, (1, 1, 1, 0, 1, 0, 0, 1), [1, 5, 6, 7, 8, 9, 14, 15], [0, 8, 9, 15, 14, 6, 7, 5, 1], 0, 1),
    '2x4-hop1': (((), (), 'x', 'direct', ()), 14, (1, 1, 1, 0, 1, 0, 0, 1), [1, 5, 6, 7, 8, 9, 14, 15], [0, 8, 9, 15, 14, 6, 7, 5, 1], 0, 1),
    '2x2-hop2': (((), (), 'x', 'direct', ()), 46, (1, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 0, 1, 0), [1, 3, 9, 13, 15, 17, 19, 29, 31], [3, 19, 17, 29, 31, 15, 13, 9, 1], 2, 0),
    '2x2-hop3': (((), (), 'x', 'direct', ()), 14, (0, 1, 0, 0, 0, 0, 1, 1), [1, 4, 6, 7, 8, 9, 14, 15], [0, 4, 6, 7, 15, 14, 8, 9, 1], 0, 1),
    '2x4-hop9': (((), (), 'x', 'direct', ()), 14, (0, 1, 0, 0, 0, 0, 1, 1), [1, 4, 6, 7, 8, 9, 14, 15], [0, 4, 6, 7, 15, 14, 8, 9, 1], 0, 1),
    '2x3-hop0': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', ()), 142, (1, 0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1), [2, 10, 11, 19, 26, 27, 34, 42, 43, 51, 59], [11, 43, 59, 51, 19, 27, 26, 10, 42, 34, 2], 9, 0),
    '2x4-hop0': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', ()), 142, (1, 0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1), [2, 10, 11, 19, 26, 27, 34, 42, 43, 51, 59], [11, 43, 59, 51, 19, 27, 26, 10, 42, 34, 2], 9, 0),
    '2x3-hop2': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', (0,)), 142, (0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0), [4, 20, 22, 38, 52, 54, 68, 84, 86, 102, 118], [22, 86, 118, 102, 38, 54, 52, 20, 84, 68, 4], 18, 0),
    '2x4-hop2': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', (0,)), 142, (0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0), [4, 20, 22, 38, 52, 54, 68, 84, 86, 102, 118], [22, 86, 118, 102, 38, 54, 52, 20, 84, 68, 4], 18, 0),
    '2x3-hop3': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', (1, 3)), 142, (1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0), [8, 28, 44, 56, 60, 72, 88, 92, 104, 108, 120], [28, 92, 88, 120, 56, 60, 44, 108, 104, 72, 8], 20, 0),
    '2x4-hop6': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', (1, 3)), 142, (1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0), [8, 28, 44, 56, 60, 72, 88, 92, 104, 108, 120], [28, 92, 88, 120, 56, 60, 44, 108, 104, 72, 8], 20, 0),
    '2x3-hop4': (((('none', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'B', ()), 43, (0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), [4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60], [4, 12, 8, 24, 16, 20, 28, 60, 44, 36, 52, 48, 56, 40, 32, 0], 4, 0),
    '2x4-hop4': (((('none', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'B', ()), 43, (0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), [4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60], [4, 12, 8, 24, 16, 20, 28, 60, 44, 36, 52, 48, 56, 40, 32, 0], 4, 0),
    '2x4-hop7': (((('none', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'B', ()), 43, (0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), [4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60], [4, 12, 8, 24, 16, 20, 28, 60, 44, 36, 52, 48, 56, 40, 32, 0], 4, 0),
    '2x3-hop5': (((('none', None, (0, 0), 0),), (0,), 'x', 'B', ()), 142, (0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0), [6, 10, 14, 22, 26, 30, 34, 38, 46, 50, 54], [10, 26, 30, 22, 54, 50, 34, 38, 46, 14, 6], 8, 4),
    '2x4-hop8': (((('none', None, (0, 0), 0),), (0,), 'x', 'B', ()), 142, (0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0), [6, 10, 14, 22, 26, 30, 34, 38, 46, 50, 54], [10, 26, 30, 22, 54, 50, 34, 38, 46, 14, 6], 8, 4),
    '2x3-hop6': (((), (), 'x', 'direct', ()), 14, (1, 0, 1, 1, 1, 1, 0, 0), [1, 4, 6, 7, 8, 9, 14, 15], [0, 4, 6, 7, 15, 14, 8, 9, 1], 0, 1),
    '2x4-hop3': (((('anc', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'direct', (1, 3)), 139, (1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0), [8, 12, 40, 44, 72, 76, 104, 108, 136, 140, 168, 172, 200, 204, 232, 236], [12, 44, 40, 104, 72, 76, 108, 236, 172, 140, 204, 200, 232, 168, 136, 8], 4, 0),
    '2x4-hop5': (((('none', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'B', (1,)), 139, (0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1), [8, 12, 40, 44, 72, 76, 104, 108, 136, 140, 168, 172, 200, 204, 232, 236], [12, 44, 40, 104, 72, 76, 108, 236, 172, 140, 204, 200, 232, 168, 136, 8], 4, 0),
}


_PGATES = {0: (), 1: ("t",), 2: ("s",), 3: ("s", "t"), 4: ("z",), 5: ("z", "t"), 6: ("sdg",), 7: ("tdg",)}
_FRAME_CACHE = {}
_PLAN3_CACHE = {}
_USE_HINTS = True


def build(ctx):
    b = ctx.new_builder()
    n = ctx.n_data
    cands = []
    hint = _HINTS3.get(str(ctx.case)) if _USE_HINTS else None
    if hint is not None:
        key = (str(ctx.case), n, tuple(int(s) for s in ctx.states))
        if key not in _PLAN3_CACHE:
            _PLAN3_CACHE[key] = _from_hint(ctx, hint)
        plan = _PLAN3_CACHE[key]
        if plan is not None:
            ops, nanc = _assemble3(ctx, plan, ctx.theta)
            if _verify(ctx, ops, n + nanc, ctx.theta):
                cands.append((_cx3(ops), ops, nanc))
    if not cands:
        key = (str(ctx.case), n, tuple(int(s) for s in ctx.states), np.round(np.asarray(ctx.h), 12).tobytes())
        if key not in _FRAME_CACHE:
            _FRAME_CACHE[key] = _plan_frame(ctx)
        best = _FRAME_CACHE[key]
        if best is not None:
            ops, nanc = _assemble_frame(ctx, best)
            if _verify(ctx, ops, n + nanc, ctx.theta):
                cands.append((_cx3(ops), ops, nanc))
    if not cands:
        plan = _plan(ctx)
        if plan is not None:
            ops, nanc = plan
            cands.append((_cx3(ops), ops, nanc))
    if not cands:
        qc = ctx.baseline()
        anc = b.alloc(qc.num_qubits - n) if qc.num_qubits > n else []
        b.append_qiskit(qc, list(range(n)) + anc)
        return b
    cands.sort(key=lambda c: c[0])
    _, ops, nanc = cands[0]
    anc = b.alloc(nanc) if nanc else []
    wires = list(range(n)) + list(anc)
    _emit(b, ops, wires)
    if anc:
        b.free(anc)
    return b
