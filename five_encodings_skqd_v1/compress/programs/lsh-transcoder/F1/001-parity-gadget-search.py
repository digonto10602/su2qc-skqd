"""SUMMARY: care-state search with generalized relative-phase Toffoli gadgets (parity controls in the Hadamard frame, polarity by T/Tdg signs) + Z/4 S/Z phase repair: corner 7 CX, interior 16 CX (3 gadgets + 6 CX)
DISCOVERY: with plain relative-phase Toffolis (3 CX each) the interior optimum is 17 CX (3 Toffolis + 8 CX); a level-restricted meet-in-the-middle over care tuples, complete to 8 linear CX, finds no 7
DISCOVERY: a relative-phase Toffoli whose inner control is a 2-wire parity costs 4 CX (h t cx(f,t) tdg cx(g1,t) cx(g2,t) t cx(f,t) tdg h), not 3+2; it gives the interior 16 CX, optimal in the gadget model (gadget CX <= 5): 3 gadgets need >= 7 extra, 4 need >= 4, 5 plain Toffolis without CX fail
DISCOVERY: control polarities cost no X gates: each (pf, pg) has a T/Tdg sign pattern of the 4-T gadget with quarter-turn relative phases, and every phase is repaired by S/Z/Sdg from a Z/4 linear solve
"""
import itertools
import numpy as np

FAMILY = "F1"
PARENT = None

# Hints: classical reversible gate lists over the data wires (bit w = wire w), found offline by the care-state
# searches in scratch/proposer/r01-lsh-transcoder-F1/ and verified exactly against ctx at build time.
#   ('cx', c, t)
#   ('x', w)
#   ('gad', fmask, pf, gmask, pg, t): t ^= Lf * Lg with Lf = parity(wires in fmask) (negated if pf == 0), same for g;
#        lowered as a relative-phase Toffoli in the Hadamard frame of t:
#        h(t) P1 [cx(w,t) for w in f] P2 [cx(w,t) for w in g] P3 [cx(w,t) for w in f] P4 h(t), Pi in {t, tdg};
#        CX cost 2|f| + |g| (f = the outer parity), T count 4.
HINTS = {
    # 1 gadget + 4 CX = 7 CX (model optimum: exhaustive Dijkstra, ideation search.py)
    "corner": [[("cx", 0, 1), ("cx", 2, 0), ("gad", 1, 1, 2, 0, 2), ("cx", 2, 1), ("cx", 2, 0)]],
    # 3 gadgets (one with a 2-wire parity control, cost 4) + 6 CX = 16 CX.  Optimal in the gadget model: no 3-gadget
    # circuit of budget <= 6 (mitm4.py 4 3 2), no 4-gadget circuit of budget <= 3 (mitm5.py 3 1 2), no 5-Toffoli
    # circuit without CX (tof5.py)
    "interior": [
        [("cx", 1, 2), ("cx", 0, 1), ("cx", 4, 5), ("gad", 4, 0, 10, 1, 0), ("gad", 16, 1, 32, 1, 3), ("cx", 3, 5),
         ("cx", 2, 5), ("gad", 4, 0, 8, 1, 4), ("cx", 1, 2)],
        [("cx", 2, 1), ("cx", 0, 2), ("cx", 4, 5), ("gad", 2, 0, 12, 1, 0), ("gad", 16, 1, 32, 1, 3), ("cx", 3, 5),
         ("cx", 1, 5), ("gad", 2, 0, 8, 1, 4), ("cx", 2, 1)],
    ],
}


def _par(x):
    return bin(x).count("1") & 1


def _classical(gl, v):
    for g in gl:
        if g[0] == "cx":
            v ^= ((v >> g[1]) & 1) << g[2]
        elif g[0] == "x":
            v ^= 1 << g[1]
        else:
            _, f, pf, gm, pg, t = g
            if (_par(v & f) ^ pf ^ 1) & (_par(v & gm) ^ pg ^ 1):
                v ^= 1 << t
    return v


# ---------------------------------------------------------------- tiny statevector simulator (data wires only)
_SQ = {
    "h": np.array([[1, 1], [1, -1]], complex) / np.sqrt(2),
    "x": np.array([[0, 1], [1, 0]], complex),
    "t": np.diag([1, np.exp(1j * np.pi / 4)]),
    "tdg": np.diag([1, np.exp(-1j * np.pi / 4)]),
    "s": np.diag([1, 1j]),
    "sdg": np.diag([1, -1j]),
    "z": np.diag([1, -1]).astype(complex),
}


def _apply(psi, n, g):
    """psi: array (K, 2**n) of K statevectors; little-endian (bit w of the index = wire w)."""
    K = psi.shape[0]
    a = psi.reshape((K,) + (2,) * n)  # axis 1 = wire n-1, axis n = wire 0
    ax = lambda w: n - w
    if g[0] == "cx":
        c, t = g[1], g[2]
        idx = [slice(None)] * (n + 1)
        idx[ax(c)] = 1
        sub = a[tuple(idx)]
        tt = ax(t) - (1 if ax(t) > ax(c) else 0)
        sub = np.flip(sub, axis=tt)
        a = a.copy()
        a[tuple(idx)] = sub
        return a.reshape(K, -1)
    M = _SQ[g[0]]
    w = g[1]
    a = np.moveaxis(np.tensordot(M, a, axes=([1], [ax(w)])), 0, ax(w))
    return a.reshape(K, -1)


def _amps(n, gates, ins, outs):
    psi = np.zeros((len(ins), 2 ** n), complex)
    for k, v in enumerate(ins):
        psi[k, v] = 1
    for g in gates:
        psi = _apply(psi, n, g)
    return np.array([psi[k, o] for k, o in enumerate(outs)]), psi


# ---------------------------------------------------------------- gadget lowering with sign patterns
def _gadget_gates(f, gm, t, signs):
    fw = [w for w in range(8) if (f >> w) & 1]
    gw = [w for w in range(8) if (gm >> w) & 1]
    P = lambda s: ("t" if s > 0 else "tdg", t)
    out = [("h", t), P(signs[0])]
    out += [("cx", w, t) for w in fw]
    out.append(P(signs[1]))
    out += [("cx", w, t) for w in gw]
    out.append(P(signs[2]))
    out += [("cx", w, t) for w in fw]
    out += [P(signs[3]), ("h", t)]
    return out


def _sign_table():
    """for each (pf, pg): sign patterns whose 3-wire gadget (f=wire0, g=wire1, t=wire2) maps every basis state
    to the right basis state with a quarter-turn phase."""
    tab = {}
    ins = list(range(8))
    for pf in (0, 1):
        for pg in (0, 1):
            outs = [v ^ (((((v & 1) ^ pf ^ 1) & (((v >> 1) & 1) ^ pg ^ 1))) << 2) for v in ins]
            ok = []
            for signs in itertools.product((1, -1), repeat=4):
                a, _ = _amps(3, _gadget_gates(1, 2, 2, signs), ins, outs)
                if np.all(np.abs(np.abs(a) - 1) < 1e-9):
                    q = np.angle(a) / (np.pi / 2)
                    if np.all(np.abs(q - np.round(q)) < 1e-9):
                        ok.append(signs)
            tab[(pf, pg)] = ok
    return tab


# ---------------------------------------------------------------- Z/4 linear solve (Smith-type elimination)
def _solve_z4(A, y):
    A = np.array(A, dtype=np.int64) % 4
    y = np.array(y, dtype=np.int64) % 4
    m, k = A.shape
    Q = np.eye(k, dtype=np.int64)
    r = 0
    piv = []
    for _ in range(min(m, k)):
        best = None
        for i in range(r, m):
            for j in range(r, k):
                v = A[i, j]
                if v % 2 == 1:
                    best = (i, j)
                    break
                if v == 2 and best is None:
                    best = (i, j)
            if best is not None and A[best] % 2 == 1:
                break
        if best is None:
            break
        i, j = best
        A[[r, i]] = A[[i, r]]
        y[[r, i]] = y[[i, r]]
        A[:, [r, j]] = A[:, [j, r]]
        Q[:, [r, j]] = Q[:, [j, r]]
        d = A[r, r]
        if d % 2 == 1:
            inv = 1 if d == 1 else 3
            A[r] = (A[r] * inv) % 4
            y[r] = (y[r] * inv) % 4
            d = 1
        for i2 in range(m):
            if i2 != r and A[i2, r]:
                c = A[i2, r] // d
                A[i2] = (A[i2] - c * A[r]) % 4
                y[i2] = (y[i2] - c * y[r]) % 4
        for j2 in range(r + 1, k):
            if A[r, j2]:
                c = A[r, j2] // d
                A[:, j2] = (A[:, j2] - c * A[:, r]) % 4
                Q[:, j2] = (Q[:, j2] - c * Q[:, r]) % 4
        piv.append(d)
        r += 1
    if np.any(y[r:] % 4):
        return None, None
    xp = np.zeros(k, dtype=np.int64)
    for i, d in enumerate(piv):
        if y[i] % d:
            return None, None
        xp[i] = y[i] // d
    x = (Q @ xp) % 4
    gens = [Q[:, i] % 4 for i in range(r, k)] + [(2 * Q[:, i]) % 4 for i, d in enumerate(piv) if d == 2]
    return x, gens


# ---------------------------------------------------------------- assemble one candidate
def _lower(n, gl, ins, outs, choice, signtab):
    """gl classical list -> (quantum gate list without fixes, slot positions); choice: per gadget (outer swap, sign idx)."""
    q = []
    slots = [0]
    vals = [list(ins)]
    cur = list(ins)
    gi = 0
    for g in gl:
        if g[0] in ("cx", "x"):
            q.append(g)
        else:
            _, f, pf, gm, pg, t = g
            sw, si = choice[gi]
            gi += 1
            if sw:
                f, pf, gm, pg = gm, pg, f, pf
            pats = signtab[(pf, pg)]
            if not pats:
                return None
            q += _gadget_gates(f, gm, t, pats[si % len(pats)])
        cur = [_classical([g], v) for v in cur]
        vals.append(cur)
        slots.append(len(q))
    return q, slots, vals


def _phase_fix(n, q, slots, vals, ins, outs, climb=True):
    a, _ = _amps(n, q, ins, outs)
    if not np.all(np.abs(np.abs(a) - 1) < 1e-9):
        return None
    ph = np.angle(a / a[0]) / (np.pi / 2)
    if not np.all(np.abs(ph - np.round(ph)) < 1e-9):
        return None
    y = (-np.round(ph).astype(np.int64)) % 4
    cols, labels = [], []
    for si, vs in enumerate(vals):
        for w in range(n):
            col = tuple((v >> w) & 1 for v in vs)
            if any(col) and (col, w) not in [(c, l[1]) for c, l in zip(cols, labels) if l is not None and l[0] == si - 1]:
                cols.append(col)
                labels.append((si, w))
    cols.append(tuple([1] * len(ins)))
    labels.append(None)
    x, gens = _solve_z4(np.array(cols).T, y)
    if x is None:
        return None

    def emit(x):
        items = [(slots[labels[j][0]], labels[j][1], {1: "s", 2: "z", 3: "sdg"}[int(c)])
                 for j, c in enumerate(x) if c and labels[j] is not None]
        g = _place(n, q, items)
        return (_depth(n, g), len(items)), g

    best = emit(x)
    improved = climb
    while improved:
        improved = False
        for v in gens:
            for mult in (1, 2, 3):
                x2 = (x + mult * v) % 4
                cand = emit(x2)
                if cand[0] < best[0]:
                    best, x, improved = cand, x2, True
    return best[1]


def _blocks(g, w):
    """True if g does not commute with a diagonal gate on wire w."""
    if g[0] == "cx":
        return g[2] == w
    if g[0] in ("h", "x"):
        return g[1] == w
    return False


def _merge(q, extra):
    extra = sorted(extra)
    out, j = [], 0
    for i in range(len(q) + 1):
        while j < len(extra) and extra[j][0] == i:
            out.append(extra[j][2])
            j += 1
        if i < len(q):
            out.append(q[i])
    return out


def _place(n, q, items):
    """slide every diagonal fix along its wire (it commutes with CX controls and other wires) to the
    position that keeps the depth lowest (greedy)."""
    chosen = []
    for k, (p, w, nm) in enumerate(items):
        lo = p
        while lo > 0 and not _blocks(q[lo - 1], w):
            lo -= 1
        hi = p
        while hi < len(q) and not _blocks(q[hi], w):
            hi += 1
        best = None
        for pos in range(lo, hi + 1):
            d = _depth(n, _merge(q, chosen + [(pos, k, (nm, w))]))
            if best is None or d < best[0]:
                best = (d, pos)
        chosen.append((best[1], k, (nm, w)))
    return _merge(q, chosen)


def _exact(n, gates, ins, outs):
    a, psi = _amps(n, gates, ins, outs)
    if not np.all(np.abs(np.abs(a) - 1) < 1e-12):
        return False
    return bool(np.max(np.abs(a / a[0] - 1)) < 1e-12)


def _depth(n, gates):
    lvl = [0] * n
    for g in gates:
        ws = g[1:]
        d = max(lvl[w] for w in ws) + 1
        for w in ws:
            lvl[w] = d
    return max(lvl) if gates else 0


def _cost(gates):
    return (sum(1 for g in gates if g[0] == "cx"), sum(1 for g in gates if g[0] in ("t", "tdg")))


def synthesize(n, gl, ins, outs):
    """verify a classical hint on the care set, lower it, repair the phases; best (cx, t, depth) exact circuit or None."""
    if not ins or len(ins) != len(outs) or any(_classical(gl, v) != o for v, o in zip(ins, outs)):
        return None
    signtab = _sign_table()
    opts = []
    for g in gl:
        if g[0] == "gad":
            _, f, pf, gm, pg, t = g
            cf, cg = bin(f).count("1"), bin(gm).count("1")
            sws = [0, 1] if cf == cg else ([0] if cf < cg else [1])
            opts.append([(sw, si) for sw in sws for si in range(2)])
    first = []
    for choice in itertools.product(*opts):
        low = _lower(n, gl, ins, outs, choice, signtab)
        if low is None:
            continue
        gates = _phase_fix(n, *low, ins, outs, climb=False)
        if gates is None:
            continue
        first.append((_cost(gates) + (_depth(n, gates),), choice, low))
    first.sort(key=lambda e: e[0])
    best = None
    for _, choice, low in first[:4]:
        gates = _phase_fix(n, *low, ins, outs, climb=True)
        if gates is None or not _exact(n, gates, ins, outs):
            continue
        key = _cost(gates) + (_depth(n, gates),)
        if best is None or key < best[0]:
            best = (key, gates)
    return best


def build(ctx):
    b = ctx.new_builder()
    n = ctx.n_data
    ins = [int(s) for s, _ in ctx.codes]
    outs = [int(o) for _, o in ctx.codes]
    if [int(s) for s in ctx.states] != ins or [int(o) for o in ctx.outputs] != outs or any(abs(a - 1) > 1e-12 for a in ctx.amps):
        ins, outs = [], []  # unexpected target form: hints are not used (fallback below)
    res = None
    for gl in HINTS.get(ctx.kind, []):
        r = synthesize(n, gl, ins, outs)
        if r is not None and (res is None or r[0] < res[0]):
            res = r
    if res is None:
        qc = ctx.baseline()
        anc = b.alloc(qc.num_qubits - n) if qc.num_qubits > n else []
        b.append_qiskit(qc, list(range(n)) + anc)
        return b
    for g in res[1]:
        getattr(b, g[0])(*g[1:])
    return b
