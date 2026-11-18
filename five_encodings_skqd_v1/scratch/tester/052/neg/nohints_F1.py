"""SUMMARY: F1 endframe-givens, 003 with a free CS and an exact multiplexer cycle: cx(qmp->y1) of P is commuted behind tof(!qmp&qj->y0) and cx(y0->y1) so it acts on the final (y1, qmp), where two T-type (odd Z/8) phases around it supply the i^(y1 qmp) term and the CS(y1,qmp) of 003 (2 CX per side) is dropped; same 5-rccx P, an flag and two ch; 16-term Rz multiplexer on (x0,x1,y0,qmp,qm,an) toured by an exact Held-Karp cycle (20 CX instead of 22): 2 x (23 + 3 + 2) + 20 = 76 CX
DISCOVERY: A CS on the pair of an existing CX is free with odd (T-type) single-qubit phases, because a xor b = a + b - 2ab; moving cx(qmp->y1) of P after tof(!qmp&qj->y0) and cx(y0->y1) (they commute) makes it act on the final (y1, qmp), and then all 512 Z/8-solvable rccx/rccxc orientations need no CS (T phases on qmp after the first Toffoli and on y1 before the moved CX; 2 T instead of the CS's 3).
DISCOVERY: The 003 multiplexer's best cycle is 20 CX (exact Held-Karp DP), and 20 is the floor here: over all 4096 chain-sign vectors the minimal Walsh support on (x0,x1,y0,y1,qmp,qm,an) is 16 (512 vectors), their exact cycles are >= 20, a CX frame switch inside the multiplexer (all 42 single CX, 45 tested CX pairs) only ties, and of the open-walk strays that commute with the two ch only CZ(y0,qj) is absorbable, which never shortens the walk.
DISCOVERY: The control an = !x1 & !y1 of ch(x0) is irreducible for this P: no XOR of <= 3 wire-time functions of P, and no Toffoli control product of P (alone or xor one wire-time function), gives pivot form, so the an rccx (3 CX per side) stays; copying one wire-time function as a second multiplexer feature does not lower the 16-term support either.
"""
import cmath
import itertools
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F1"
PARENT = "003"

AN = 'an'
PH = {2: ['s'], 4: ['z'], 6: ['sdg'], 1: ['t'], 3: ['s', 't'], 5: ['z', 't'], 7: ['tdg']}
INV = {'t': 'tdg', 'tdg': 't', 's': 'sdg', 'sdg': 's'}

# search-order hints (verified exactly at build time; general fallback below).  odd = ((position, wire, k), ...)
# is the T-type (odd Z/8) part of the phase solution; the even rest is solved at build time.
HINTS = []
_UNUSED = [
    dict(kinds=('rccxc', 'rccxc', 'rccxc', 'rccxc', 'rccx'), sw=(0, 0, 0, 0, 0), odd=((4, 4, 5), (8, 3, 1)),
         sign=(0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0), mwires=(0, 1, 2, 4, 5, AN),
         support=(2, 6, 7, 10, 14, 15, 16, 22, 23, 24, 30, 31, 35, 43, 49, 57)),
]
FALLBACK_KINDS = [('rccxc', 'rccxc', 'rccxc', 'rccxc', 'rccx'), ('rccx',) * 5]


def bit(c, w):
    return (c >> w) & 1


def P_ops(kinds, sw, extra=()):
    """end frame P (wires x0=0 x1=1 y0=2 y1=3 qmp=4 qm=5 qj=6) of 002/003 with selectable Toffoli kinds;
    extra = ((position, ('cs', a, b, t)), ...) inserts CS^t(a, b) gates."""
    k = iter(kinds)
    ops = [('cx', 6, 0), ('cx', 0, 1), ('cx', 4, 5), ('tof', 0, 1, 6, 1, 4, next(k)), ('cx', 4, 5), ('cx', 0, 5),
           ('cx', 4, 3), ('tof', 4, 0, 6, 1, 2, next(k)), ('cx', 2, 3), ('cx', 5, 2),
           ('tof', 0, 1, 1, 0, 5, next(k)), ('tof', 2, 0, 6, 1, 0, next(k)), ('tof', 3, 1, 4, 1, 0, next(k))]
    j = 0
    for i, o in enumerate(ops):
        if o[0] == 'tof':
            if sw[j]:
                _, c1, p1, c2, p2, t, kd = o
                ops[i] = ('tof', c2, p2, c1, p1, t, kd)
            j += 1
    # cx(qmp->y1) commutes with tof(!qmp & qj -> y0) and cx(y0->y1): move it behind them, where it acts on the
    # final (y1, qmp) and its T-type phases supply the i^(y1 qmp) term that 003 paid a CS for
    ops.insert(8, ops.pop(6))
    for p, op in sorted(extra, key=lambda e: -e[0]):
        ops.insert(p, op)
    return ops


def components(h):
    n = len(h)
    seen = [-1] * n
    comps = []
    for i in range(n):
        if seen[i] >= 0:
            continue
        st = [i]; seen[i] = len(comps); comp = []
        while st:
            a = st.pop(); comp.append(a)
            for j in np.nonzero(np.abs(h[a]) > 1e-12)[0]:
                if seen[j] < 0:
                    seen[j] = len(comps); st.append(int(j))
        comps.append(sorted(comp))
    comps = [c for c in comps if len(c) > 1]
    cent = set(s for c in comps for s in c if np.sum(np.abs(h[s, c]) > 1e-12) == 2)
    return comps, cent


def trace(ops, S):
    """classical images of the codes at every position of P and the Z8 relative phase of rccx gates."""
    codes = np.array(S, dtype=np.int64)
    pos = [codes.copy()]
    ph = np.zeros(len(codes), dtype=np.int64)
    for op in ops:
        if op[0] == 'cx':
            codes = codes ^ (bit(codes, op[1]) << op[2])
        elif op[0] == 'cs':
            ph = (ph + 2 * op[3] * bit(codes, op[1]) * bit(codes, op[2])) % 8
        else:
            _, c1, p1, c2, p2, t, kd = op
            a = bit(codes, c1) ^ (1 - p1); b = bit(codes, c2) ^ (1 - p2); tb = bit(codes, t)
            if kd == 'rccx':           # qiskit RCCX: i^{c1 c2} (-1)^{c1 t}
                ph = (ph + 2 * a * b + 4 * a * tb) % 8
            elif kd == 'rccxc':        # complex conjugate of RCCX: (-i)^{c1 c2} (-1)^{c1 t}
                ph = (ph + 6 * a * b + 4 * a * tb) % 8
            codes = codes ^ ((a & b) << t)
        pos.append(codes.copy())
    return pos, ph


def v2(x):
    x %= 8
    if x == 0:
        return 3
    v = 0
    while x % 2 == 0:
        x //= 2; v += 1
    return v


def solve_mod8(A, r):
    """one solution k of A k = r (mod 8), or None (Smith-type elimination over Z/8)."""
    A = np.array(A, dtype=np.int64) % 8; r = np.array(r, dtype=np.int64) % 8
    m, n = A.shape
    M = np.concatenate([A, r[:, None]], axis=1)
    C = np.eye(n, dtype=np.int64)
    row = 0
    while row < min(m, n):
        sub = M[row:, row:n]
        if not sub.any():
            break
        vals = np.where(sub % 8 == 0, 3, np.where(sub % 2, 0, np.where(sub % 4, 1, 2)))
        i, j = np.unravel_index(np.argmin(vals), vals.shape); i += row; j += row
        M[[row, i]] = M[[i, row]]; M[:, [row, j]] = M[:, [j, row]]; C[:, [row, j]] = C[:, [j, row]]
        a = int(M[row, row]); va = v2(a); ui = pow(a >> va, -1, 8)
        f = ((M[:, row] >> va) * ui) % 8; f[row] = 0
        M = (M - np.outer(f, M[row])) % 8
        g = ((M[row, :n] >> va) * ui) % 8; g[:row + 1] = 0
        M[:, :n] = (M[:, :n] - np.outer(M[:, row], g)) % 8
        C = (C - np.outer(C[:, row], g)) % 8
        row += 1
    y = np.zeros(n, dtype=np.int64)
    for i in range(m):
        rhs = int(M[i, n])
        if i < row:
            d = int(M[i, i]); vd = v2(d)
            if v2(rhs) < vd:
                return None
            y[i] = ((rhs >> vd) * pow(d >> vd, -1, 8)) % 8 if rhs else 0
        elif rhs:
            return None
    k = (C @ y) % 8
    if ((A @ k - r) % 8).any():
        return None
    return k


def landing_phase(c):
    """sign fixes of 002 after P: (-1)^(!w1 w3 w4) (-1)^(w6 w0); absorbed into the free phases."""
    return 4 * (1 - bit(c, 1)) * bit(c, 3) * bit(c, 4) + 4 * bit(c, 6) * bit(c, 0)


def solve_phases(ops, S, comps, cent, sign, odd=None):
    """Z/8 phases (T-type allowed) at every (position, wire) of P so that the rccx phases plus the landing phase
    are constant on each chain up to a sign of the centre (chain sign absorbed by the multiplexer).
    odd: hint for the odd (T) part ((position, wire, k), ...); the rest is solved with S/Z only."""
    pos, ph = trace(ops, S)
    ph = (ph + landing_phase(pos[-1])) % 8
    names = [(p, w) for p in range(len(pos)) for w in range(7)]
    Ac = np.array([bit(pos[p], w) for p, w in names]).T
    rows = []; rhs = []; srow = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            sv = [0] * len(comps); sv[ci] = 4 * ((s in cent) - (s0 in cent))
            rows.append(Ac[s] - Ac[s0]); srow.append(sv); rhs.append(-(ph[s] - ph[s0]))
    A = np.array(rows) % 8; Sg = np.array(srow); r = np.array(rhs) % 8
    k = None
    if sign is not None:
        rr = (r - Sg @ np.array(sign)) % 8
        if odd is not None:
            u = np.zeros(len(names), dtype=np.int64)
            for p, w, v in odd:
                u[names.index((p, w))] = v
            rem = (rr - A @ u) % 8
            if not (rem % 2).any():
                k2 = solve_mod8((2 * A) % 8, rem)
                if k2 is not None:
                    k = (u + 2 * k2) % 8
        if k is None:
            k = solve_mod8(A, rr)
    else:
        k = solve_mod8(np.concatenate([A, Sg], axis=1), r)
        k = None if k is None else k[:len(names)]
    if k is None:
        return None
    return {nm: int(v) % 8 for nm, v in zip(names, k) if int(v) % 8}


def frame_gates(ops, phases):
    g = []
    for p in range(len(ops) + 1):
        for w in range(7):
            v = phases.get((p, w), 0)
            g += [(n, w) for n in PH.get(v, [])]
        if p == len(ops):
            break
        op = ops[p]
        if op[0] == 'cx':
            g.append(op)
        elif op[0] == 'cs':
            _, a, bq, t = op
            if t % 4 == 1:
                g += [('t', a), ('t', bq), ('cx', a, bq), ('tdg', bq), ('cx', a, bq)]
            elif t % 4 == 3:
                g += [('tdg', a), ('tdg', bq), ('cx', a, bq), ('t', bq), ('cx', a, bq)]
            elif t % 4 == 2:
                g += [('cz', a, bq)]
        else:
            _, c1, p1, c2, p2, t, kd = op
            pre = [('x', q) for q, pp in ((c1, p1), (c2, p2)) if not pp]
            if kd == 'rccxc':
                mid = [('h', t), ('tdg', t), ('cx', c2, t), ('t', t), ('cx', c1, t), ('tdg', t), ('cx', c2, t),
                       ('t', t), ('h', t)]
            else:
                mid = [(kd, c1, c2, t)]
            g += pre + mid + pre
    g += [('x', 1), ('x', 3), ('rccx', 1, 3, AN), ('x', 1), ('x', 3),    # an = !w1 & !w3
          ('ch', 6, 4), ('ch', AN, 0)]
    return g


def emit(b, gates, an, inverse=False):
    seq = reversed(gates) if inverse else gates
    for g in seq:
        n = g[0]
        if inverse:
            n = INV.get(n, n)
        getattr(b, n)(*[an if q == AN else q for q in g[1:]])


def held_karp(nodes):
    """exact minimum Hamming cycle 0 -> every mask in nodes -> 0 (Held-Karp DP over subsets);
    returns the cycle as a list starting and ending at 0."""
    nodes = sorted(set(m for m in nodes if m))
    n = len(nodes)
    pts = nodes + [0]
    D = np.array([[bin(a ^ b).count('1') for b in pts] for a in pts], dtype=np.int64)
    N = 1 << n
    INF = 1 << 40
    dp = np.full((N, n), INF, dtype=np.int64)
    for b in range(n):
        dp[1 << b, b] = D[n, b]
    pc = np.array([bin(s).count('1') for s in range(N)])
    for c in range(1, n):
        Ss = np.nonzero(pc == c)[0]
        for a in range(n):
            Sa = Ss[((Ss >> a) & 1) == 1]
            va = dp[Sa, a]
            for b in range(n):
                m = ((Sa >> b) & 1) == 0
                T = Sa[m] | (1 << b)
                dp[T, b] = np.minimum(dp[T, b], va[m] + D[a, b])
    full = N - 1
    tot = dp[full] + D[:n, n]
    j = int(np.argmin(tot))
    order = [j]
    S = full
    while S != (1 << j):
        P = S & ~(1 << j)
        for i in range(n):
            if (P >> i) & 1 and dp[P, i] + D[i, j] == dp[S, j]:
                order.append(i); S = P; j = i
                break
    return [0] + [nodes[i] for i in reversed(order)] + [0]


def gray_order(nodes):
    rest = [m for m in nodes if m]
    path = [0]; left = set(rest)
    while left:
        cur = path[-1]
        nxt = min(left, key=lambda m: (bin(m ^ cur).count('1'), m))
        path.append(nxt); left.remove(nxt)
    path.append(0)

    def cost(p): return sum(bin(p[i] ^ p[i + 1]).count('1') for i in range(len(p) - 1))
    improved = True
    while improved:
        improved = False
        for i in range(1, len(path) - 2):
            for j in range(i + 1, len(path) - 1):
                q = path[:i] + path[i:j + 1][::-1] + path[j + 1:]
                if cost(q) < cost(path):
                    path = q; improved = True
    return path


def walsh_fit(tgt, nb, support):
    pats = sorted(tgt)
    t = np.array([tgt[p] for p in pats])
    Wm = np.array([[(-1) ** bin(p & m).count('1') for m in support] for p in pats], float)
    c = np.linalg.lstsq(Wm, t, rcond=None)[0]
    if np.abs(Wm @ c - t).max() > 1e-11:
        return None
    return {m: float(v) for m, v in zip(support, c) if abs(v) > 1e-9}


def try_config(ctx, h1, S, comps, cent, kinds, sw, sign, mwires, support, extra=(), odd=None):
    ops = P_ops(kinds, sw, extra)
    phases = solve_phases(ops, S, comps, cent, sign, odd)
    if phases is None:
        return None
    gates = frame_gates(ops, phases)
    fb = ctx.new_builder()
    an = fb.alloc(1)[0]
    emit(fb, gates, an)
    V = Operator(fb.circuit()).data[:, S]
    G = V @ h1 @ V.conj().T
    pb = 1 << 6
    nz = np.argwhere(np.abs(G) > 1e-9)
    if any(int(a) ^ int(c) != pb for a, c in nz) or (len(nz) and np.abs(G[nz[:, 0], nz[:, 1]].imag).max() > 1e-9):
        return None
    wl = [an if w == AN else w for w in mwires]
    tgt = {}
    for a in np.nonzero(np.abs(V).sum(axis=1) > 1e-9)[0]:
        s = int(a) & ~pb
        pat = sum(((s >> w) & 1) << i for i, w in enumerate(wl))
        val = 2 * G[s, s | pb].real          # theta-free: the term set cannot depend on the angle
        if pat in tgt and abs(tgt[pat] - val) > 1e-10:
            return None
        tgt[pat] = val
    terms = walsh_fit(tgt, len(wl), support) if support is not None else None
    if terms is None:
        terms = walsh_fit(tgt, len(wl), list(range(2 ** len(wl))))
    if terms is None:
        return None
    return gates, terms, mwires


def build(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64)
    H = np.asarray(ctx.h)
    d = np.exp(1j * phi * (((S >> 0) & 1) + ((S >> 1) & 1)))
    h1 = d.conj()[:, None] * H * d[None, :]
    comps, cent = components(h1)
    res = None
    for hint in HINTS:
        if len(hint['sign']) != len(comps):
            continue
        res = try_config(ctx, h1, S, comps, cent, hint['kinds'], hint['sw'], hint['sign'], hint['mwires'],
                         hint['support'], hint.get('extra', ()), hint.get('odd'))
        if res is not None:
            break
    if res is None:
        for kinds in FALLBACK_KINDS:
            for sw in itertools.product([0, 1], repeat=5):
                res = try_config(ctx, h1, S, comps, cent, kinds, sw, None, (0, 1, 2, 3, 4, 5, AN), None)
                if res is not None:
                    break
            if res is not None:
                break
    if res is None:
        raise RuntimeError('no exact end frame found')
    gates, terms, mw = res
    b = ctx.new_builder()
    an = b.alloc(1)[0]
    b.p(-phi, 0); b.p(-phi, 1)
    emit(b, gates, an)
    b.h(6)
    wl = [an if w == AN else w for w in mw]
    # exact minimum cycle for small term sets, greedy + 2-opt otherwise (fallback only)
    path = held_karp(list(terms)) if len(terms) <= 18 else gray_order(list(terms) + [0])
    cur = 0; done = set()
    for m in path:
        dm = m ^ cur
        for k in range(len(wl)):
            if (dm >> k) & 1:
                b.cx(wl[k], 6)
        cur = m
        if m in terms and m not in done:
            b.rz(ctx.theta * terms[m], 6); done.add(m)
    b.h(6)
    emit(b, gates, an, inverse=True)
    b.p(phi, 0); b.p(phi, 1)
    b.free([an])
    return b
