"""SUMMARY: corner 6 CX (was 7): numerically found CX skeleton (b,c),(a,c),(a,b) x2 with general U(2) layers, snapped to Clifford+T (T = 4) and verified exactly from ctx; interior 16 CX (r01 plan, 3 H-frame blocks + 6 CX) with every T/Tdg pattern and S/Z/Sdg repair solved over Z/4 into idle out-of-frame slots: key (22, 16, 22, 6)
DISCOVERY: corner is 6 CX, not 7: k CX on undirected pairs + arbitrary U(2) layers (environment sweeps, 60 restarts per placement) reaches max fidelity 0.8727 at k = 4 and 0.9326 at k = 5, but 1 at k = 6 for (1,2),(0,2),(0,1),(1,2),(0,2),(0,1); angle snapping to pi/4 gives an exact Clifford+T circuit with T = 4 that is not a permutation on the 2 don't-care inputs (outside the H-frame gadget model)
DISCOVERY: interior in the H-frame block model (one target per block, any 4-T walk <= 5 CX, T/Tdg/S on every visited parity so any parity of the walked wires is added for free): complete MITM finds nothing below 16 CX, and no 2-block circuit exists even with arbitrary quadratic flips (T >= 12); the corner result shows this model is not tight, so 16 is not a proven bound
DISCOVERY: interior depth of the 16-CX plans: core 21 + 1 fix layer = 22 at best (26 in r01); placing S/Z/Sdg only in idle out-of-frame slots is what removes the fix layers; the last 3-CX block leaves (-1)^(t_out p_L), which only the final value of its own target repairs
"""
import itertools
import cmath
import numpy as np

FAMILY = "F1"
PARENT = "001"

# Hints (search order only; every one is verified exactly against ctx at build time, the T/Tdg pattern of each
# block is searched, the phase repair is solved from ctx; fallback ctx.baseline()).
#   ('cx', c, t)
#   ('blk', t, walk): H-frame block on target t: h(t), then CX(w, t) for w in walk with one T/Tdg (or nothing) on
#                     each distinct visited parity, h(t).  Exactly 4 T/Tdg per block.
# ('gates', [...]): a fixed core gate list (no trailing phase gates); verified exactly on ctx, the trailing S/Z/Sdg
#                   phase repair is solved from ctx.  The corner core below: CX skeleton (1,2),(0,2),(0,1),(1,2),(0,2),
#                   (0,1) found numerically (scratch/proposer/r02-lsh-transcoder-F1/lb2.py, psnap.py, segopt.py).
_CORNER6 = [("h", 1), ("sdg", 2), ("h", 2), ("cx", 1, 2), ("h", 0), ("s", 0), ("h", 0), ("h", 2), ("cx", 0, 2),
            ("h", 0), ("tdg", 0), ("h", 0), ("sdg", 0), ("cx", 0, 1), ("h", 1), ("s", 2), ("h", 2), ("sdg", 2),
            ("tdg", 2), ("cx", 1, 2), ("s", 0), ("h", 0), ("t", 0), ("h", 0), ("s", 0), ("z", 1), ("tdg", 2),
            ("h", 2), ("s", 2), ("cx", 0, 2), ("h", 0), ("cx", 0, 1), ("s", 0), ("sdg", 2), ("x", 2)]
HINTS = {
    "corner": [("gates", _CORNER6), [("cx", 0, 1), ("cx", 2, 0), ("blk", 2, (0, 1, 0)), ("cx", 2, 1), ("cx", 2, 0)]],
    # 3 blocks (walk costs 4, 3, 3) + 6 CX = 16 CX; the r01 MITM plan, block walks re-ordered for depth
    "interior": [[("cx", 1, 2), ("cx", 0, 1), ("blk", 0, (2, 3, 1, 2)), ("cx", 4, 5), ("blk", 3, (5, 4, 5)),
                  ("blk", 4, (2, 3, 2)), ("cx", 2, 5), ("cx", 1, 2), ("cx", 3, 5)]],
}

_W8 = [cmath.exp(1j * np.pi * k / 4) for k in range(8)]
_GN = {1: "t", 7: "tdg"}
_DIAG = {"t", "tdg", "s", "sdg", "z"}


# ---------------------------------------------------------------- block lowering with all T/Tdg patterns
def _block_variants(n, m, rows, t, walk):
    """rows: wire values over the care states (bit k = state k). Returns [(gates, newrow, phase_vec mod 8)]
    for every T/Tdg/none pattern with 4 odd terms that maps every care state to a basis state with a
    quarter-turn phase."""
    vis = [0]
    p = 0
    for w in walk:
        p ^= 1 << w
        vis.append(p)

    def val(mask):
        v = 0
        for w in range(n):
            if (mask >> w) & 1:
                v ^= rows[w]
        return v

    dm = sorted(set(vis))
    first = {mk: vis.index(mk) for mk in dm}
    vv = {mk: val(mk) for mk in dm}
    pL = vv[vis[-1]]
    H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
    Xm = np.array([[0, 1], [1, 0]])
    out = []
    for cs in itertools.product((0, 1, 7), repeat=len(dm)):
        if sum(1 for c in cs if c) != 4:
            continue
        newrow, ph, ok = 0, [], True
        for k in range(m):
            a0 = sum(c * ((vv[mk] >> k) & 1) for c, mk in zip(cs, dm))
            a1 = sum(c * (1 - ((vv[mk] >> k) & 1)) for c, mk in zip(cs, dm))
            M = H @ (Xm if (pL >> k) & 1 else np.eye(2)) @ np.diag([_W8[a0 % 8], _W8[a1 % 8]]) @ H
            col = M[:, (rows[t] >> k) & 1]
            ob = int(np.argmax(np.abs(col)))
            if abs(abs(col[ob]) - 1) > 1e-9:
                ok = False
                break
            q = cmath.phase(col[ob]) / (np.pi / 4)
            qi = int(round(q)) % 8
            if abs(q - round(q)) > 1e-9 or qi % 2:
                ok = False
                break
            ph.append(qi)
            newrow |= ob << k
        if not ok:
            continue
        cpos = {first[mk]: c for c, mk in zip(cs, dm) if c}
        g = [("h", t)]
        for j in range(len(vis)):
            if j:
                g.append(("cx", walk[j - 1], t))
            if j in cpos:
                g.append((_GN[cpos[j]], t))
        g.append(("h", t))
        out.append((g, newrow, ph))
    return out


# ---------------------------------------------------------------- commutation-aware layering
def _role(g, w):
    if g[0] == "cx":
        return "z" if g[1] == w else "x"
    if g[0] in _DIAG:
        return "z"
    if g[0] == "x":
        return "x"
    return "h"


def _commute(a, b):
    sh = set(a[1:]) & set(b[1:])
    for w in sh:
        ra, rb = _role(a, w), _role(b, w)
        if ra == "h" or rb == "h" or ra != rb:
            return False
    return True


def _layer(tg):
    """tg: list of (gate, tag). ASAP with commutation: a gate goes to the first free layer after the last
    layer holding a gate it does not commute with."""
    L = []
    for item in tg:
        g = item[0]
        q = set(g[1:])
        lo = 0
        for i in range(len(L) - 1, -1, -1):
            if any(set(h[0][1:]) & q and not _commute(g, h[0]) for h in L[i]):
                lo = i + 1
                break
        pos = None
        for i in range(lo, len(L)):
            if not any(set(h[0][1:]) & q for h in L[i]):
                pos = i
                break
        if pos is None:
            L.append([item])
        else:
            L[pos].append(item)
    return L


# ---------------------------------------------------------------- Z/4 linear solve
def _solve_z4(A, y):
    A = np.array(A, dtype=np.int64) % 4
    y = np.array(y, dtype=np.int64) % 4
    m, k = A.shape
    Q = np.eye(k, dtype=np.int64)
    r, piv = 0, []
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


def _holes_solve(n, m, ALL, rows0, steps, ph, L0, pre, post):
    """phase repair (S/Z/Sdg) placed only in idle, out-of-frame slots of the layered core circuit
    (+ optional empty first / last layer)."""
    L = ([[]] if pre else []) + [list(l) for l in L0] + ([[]] if post else [])
    rows = list(rows0)
    inframe = [False] * n
    cols, lab, seen = [], [], set()
    for li, lay in enumerate(L):
        busy = set()
        for g, _ in lay:
            busy |= set(g[1:])
        for w in range(n):
            if w in busy or inframe[w]:
                continue
            col = rows[w]
            if col and (col, w) not in seen:
                seen.add((col, w))
                cols.append(col)
                lab.append((li, w))
        for g, si in lay:
            if g[0] == "cx":
                if not inframe[g[2]]:
                    rows[g[2]] ^= rows[g[1]]
            elif g[0] == "h":
                w = g[1]
                if inframe[w]:
                    inframe[w] = False
                    rows[w] = steps[si][1][w]
                else:
                    inframe[w] = True
            elif g[0] == "x":
                rows[g[1]] ^= ALL
    if not cols:
        cols, lab = [], []
    A = np.array([[(c >> k) & 1 for c in cols] + [1] for k in range(m)])
    y = [(-(p // 2)) % 4 for p in ph]
    x, gens = _solve_z4(A, y)
    if x is None:
        return None
    nfix = lambda x: int(sum(1 for c in x[:-1] if c % 4))
    imp = True
    while imp:
        imp = False
        for v in gens:
            for mult in (1, 2, 3):
                x2 = (x + mult * v) % 4
                if nfix(x2) < nfix(x):
                    x, imp = x2, True
    out = [[g for g, _ in lay] for lay in L]
    for j, c in enumerate(x[:-1]):
        if c % 4:
            li, w = lab[j]
            out[li].append(({1: "s", 2: "z", 3: "sdg"}[int(c) % 4], w))
    out = [l for l in out if l]
    return len(out), [g for lay in out for g in lay]


def _finalize(n, m, ALL, rows0, steps, ph):
    tg = [(g, i) for i, (gs, _) in enumerate(steps) for g in gs]
    best = None
    for L in (_layer(tg), _layer(tg[::-1])[::-1]):
        for pre, post in ((0, 0), (0, 1), (1, 0), (1, 1)):
            r = _holes_solve(n, m, ALL, rows0, steps, ph, L, pre, post)
            if r and (best is None or r[0] < best[0]):
                best = r
    return best


# ---------------------------------------------------------------- exact check (statevector on the care states)
_SQ = {
    "h": np.array([[1, 1], [1, -1]], complex) / np.sqrt(2),
    "x": np.array([[0, 1], [1, 0]], complex),
    "t": np.diag([1, np.exp(1j * np.pi / 4)]),
    "tdg": np.diag([1, np.exp(-1j * np.pi / 4)]),
    "s": np.diag([1, 1j]),
    "sdg": np.diag([1, -1j]),
    "z": np.diag([1, -1]).astype(complex),
}


def _amps(n, gates, ins, outs):
    K = len(ins)
    psi = np.zeros((K, 2 ** n), complex)
    for k, v in enumerate(ins):
        psi[k, v] = 1
    for g in gates:
        a = psi.reshape((K,) + (2,) * n)
        if g[0] == "cx":
            c, t = g[1], g[2]
            idx = [slice(None)] * (n + 1)
            idx[n - c] = 1
            sub = a[tuple(idx)]
            tt = (n - t) - (1 if (n - t) > (n - c) else 0)
            a = a.copy()
            a[tuple(idx)] = np.flip(sub, axis=tt)
        else:
            w = g[1]
            a = np.moveaxis(np.tensordot(_SQ[g[0]], a, axes=([1], [n - w])), 0, n - w)
        psi = a.reshape(K, -1)
    return np.array([psi[k, o] for k, o in enumerate(outs)])


def _exact(n, gates, ins, outs):
    amp = _amps(n, gates, ins, outs)
    if not np.all(np.abs(np.abs(amp) - 1) < 1e-12):
        return False
    return bool(np.max(np.abs(amp / amp[0] - 1)) < 1e-12)


# ---------------------------------------------------------------- search over the patterns of one hint plan
def _synthesize(n, plan, ins, outs):
    m = len(ins)
    ALL = (1 << m) - 1
    X = tuple(sum(((v >> w) & 1) << k for k, v in enumerate(ins)) for w in range(n))
    Y = tuple(sum(((v >> w) & 1) << k for k, v in enumerate(outs)) for w in range(n))
    leaves = []

    def dfs(i, rows, steps, ph):
        if i == len(plan):
            fx = [w for w in range(n) if rows[w] != Y[w]]
            if any(rows[w] ^ ALL != Y[w] for w in fx):
                return
            st = list(steps)
            if fx:
                st.append(([("x", w) for w in fx], Y))
            leaves.append((st, ph))
            return
        g = plan[i]
        if g[0] == "cx":
            R = list(rows)
            R[g[2]] ^= R[g[1]]
            dfs(i + 1, tuple(R), steps + [([g], tuple(R))], ph)
            return
        _, t, walk = g
        for gates, newrow, bp in _block_variants(n, m, rows, t, list(walk)):
            R = list(rows)
            R[t] = newrow
            dfs(i + 1, tuple(R), steps + [(gates, tuple(R))], [(a + b) % 8 for a, b in zip(ph, bp)])

    dfs(0, X, [], [0] * m)
    best = None
    for st, ph in leaves:
        r = _finalize(n, m, ALL, X, st, ph)
        if r is None or not _exact(n, r[1], ins, outs):
            continue
        key = (sum(1 for g in r[1] if g[0] == "cx"), sum(1 for g in r[1] if g[0] in ("t", "tdg")), r[0])
        if best is None or key < best[0]:
            best = (key, r[1])
    return best


def _from_gates(n, core, ins, outs):
    """verify a fixed core gate list on the care states (basis state to basis state) and solve the trailing
    S/Z/Sdg phase repair over Z/4 on the final wire values; None if anything fails."""
    gates = list(core)
    # strip trailing phase gates: they are re-solved from ctx
    closed, keep = set(), []
    for g in reversed(gates):
        ws = set(g[1:])
        if g[0] in ("s", "sdg", "z", "t", "tdg") and not (ws & closed):
            continue
        closed |= ws
        keep.append(g)
    gates = keep[::-1]
    if any(w >= n for g in gates for w in g[1:]):
        return None
    amp = _amps(n, gates, ins, outs)
    if not np.all(np.abs(np.abs(amp) - 1) < 1e-9):
        return None
    q = np.angle(amp / amp[0]) / (np.pi / 2)
    if not np.all(np.abs(q - np.round(q)) < 1e-9):
        return None
    m = len(ins)
    A = np.array([[(o >> w) & 1 for w in range(n)] + [1] for o in outs])
    x, _ = _solve_z4(A, (-np.round(q).astype(np.int64)) % 4)
    if x is None:
        return None
    gates = gates + [({1: "s", 2: "z", 3: "sdg"}[int(c) % 4], w) for w, c in enumerate(x[:n]) if c % 4]
    if not _exact(n, gates, ins, outs):
        return None
    tg = [(g, 0) for g in gates]
    L = _layer(tg)
    gates = [g for lay in L for g, _ in lay]
    key = (sum(1 for g in gates if g[0] == "cx"), sum(1 for g in gates if g[0] in ("t", "tdg")), len(L))
    return key, gates


def build(ctx):
    b = ctx.new_builder()
    n = ctx.n_data
    ins = [int(s) for s, _ in ctx.codes]
    outs = [int(o) for _, o in ctx.codes]
    if [int(s) for s in ctx.states] != ins or [int(o) for o in ctx.outputs] != outs or any(abs(a - 1) > 1e-12 for a in ctx.amps):
        ins, outs = [], []
    res = None
    if ins:
        for plan in HINTS.get(ctx.kind, []):
            if plan[0] == "gates":
                r = _from_gates(n, plan[1], ins, outs)
                if r is not None and (res is None or r[0] < res[0]):
                    res = r
                continue
            if any(w >= n for g in plan for w in (g[1:] if g[0] == "cx" else (g[1],) + tuple(g[2]))):
                continue
            r = _synthesize(n, plan, ins, outs)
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
