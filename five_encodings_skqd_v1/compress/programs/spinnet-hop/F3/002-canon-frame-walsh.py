"""SUMMARY: canon-gadget v2: one theta-free frame for every link class (3-valent flag f = o1 AND o2 as clean rccx, or as a real Margolus XOR into a pure between wire at last ends; Clebsch C2Ry(f,L); one parity wire per end, L ^= p, q ^= p; z.CX.CH Bell basis; class-controlled real Margolus on (L', q); CZ(L',v).CH at 3-valent ends) and one X_L Walsh rotation fitted over virtual parity bits with a sign-character multiplier; exact check at build time, round-1 sector plan and seed as fallbacks
DISCOVERY: the Walsh fit must run over virtual parity bits (e.g. a1 xor a2) with one sign-character multiplier (flag or JW wire): minimal real-bit supports miss the sparse solution (2x3-hop5, same frame: walk 26 -> 18 CX)
DISCOVERY: a layout bound for the 2-valent rotation: with the 6 dark states on distinct patterns any exact Walsh g needs 3 independent characters (walk >= 6 CX, values 0.5(n0-1)); a search over statics+Bell+Margolus plus 1-2 extra CX/CH/CZ/Margolus found no 7-CX frame with walk < 10, so 24 CX per 5-wire link looks tight for one-pivot frames
DISCOVERY: at a last 3-valent end the data-XOR flag validates only into a pure between wire; XOR into L, a vertex bit, the other end's links or its clean flag either breaks the pivot form or makes the fit dense (2x3-hop4/hop5, all 4 literal polarities)
"""
import itertools
import math

import numpy as np

FAMILY = "F3"
PARENT = "001"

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


_FRAME_CACHE = {}


def build(ctx):
    b = ctx.new_builder()
    n = ctx.n_data
    cands = []
    key = (str(ctx.case), n, tuple(int(s) for s in ctx.states), np.round(np.asarray(ctx.h), 12).tobytes())
    if key not in _FRAME_CACHE:
        _FRAME_CACHE[key] = _plan_frame(ctx)
    best = _FRAME_CACHE[key]
    if best is not None:
        ops, nanc = _assemble_frame(ctx, best)
        if _verify(ctx, ops, n + nanc, ctx.theta):
            cands.append((_cx_cost(ops), ops, nanc))
    if not cands:
        plan = _plan(ctx)
        if plan is not None:
            ops, nanc = plan
            cands.append((_cx_cost(ops), ops, nanc))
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
