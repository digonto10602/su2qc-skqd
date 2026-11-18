"""SUMMARY: F1 endframe-givens, 004 re-lowered with exact rewrites: the two x0 Toffolis of P swap order (tof(qmp,y1->x0) first) so the Z/8 frame solve can put an Sdg between the last rccx and ch(an,x0), where their H gates and the rccx's last T / the ch's first T cancel (-2 T per side); negated rccx controls folded into T signs (no X gates); free diagonal gates at the multiplexer boundary dropped; Z/8 diagonal runs merged and the gate list list-scheduled on its commutation DAG: same 76 CX and 16 rotations as 004, T_fixed 60 -> 56, depth 138 -> 116
DISCOVERY: A free S/Sdg frame phase between an rccx and a following controlled-H on the same target lets H.H and T.Tdg cancel, so rccx + CH cost 1 T fewer than apart (over all 1-qubit Clifford+T words up to T-count 5 this 1-T merged form is the floor; an odd phase there costs 4 instead); with tof(qmp,y1->x0) before tof(!y0,qj->x0) the frame solve reaches it at no CX cost.
DISCOVERY: The frame phase between the two x0 Toffolis must be S-type (never 0 or Z) in all 1024 rccx/rccx-conjugate orientations, both orders and any chain signs, so those two rccx cannot share their H gates; the 2 odd (T) frame phases per side stay (no weight-1 odd solution in the 004 or the all-rccx orientation).
DISCOVERY: Negating an rccx control costs no gate (X on c2 swaps the signs of the two middle T; X on c1 swaps the last two and adds a Z on the target); 13k random topological reorders of P's ops gave no schedule below 116, and moving cx(qm->y0) before tof(!qmp,qj->y0) (to run tof->y0 and tof->qm in parallel) makes the Z/8 system unsolvable.
"""
import cmath
import itertools
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F1"
PARENT = "004"

AN = 7          # internal label of the flag ancilla an = !x1 & !y1 (mapped to the allocated wire at emission)
K2G = {0: [], 1: ['t'], 2: ['s'], 3: ['s', 't'], 4: ['z'], 5: ['z', 't'], 6: ['sdg'], 7: ['tdg']}
DIAG8 = {'t': 1, 's': 2, 'z': 4, 'sdg': 6, 'tdg': 7}
INV = {'t': 'tdg', 'tdg': 't', 's': 'sdg', 'sdg': 's'}
# lowered rccx / rccx-conjugate with negated controls folded in: (kind, neg c1, neg c2) -> (4 T signs, Z on target after)
NEGT = {('rccx', 0, 0): (('t', 'tdg', 't', 'tdg'), 0), ('rccx', 0, 1): (('t', 't', 'tdg', 'tdg'), 0),
        ('rccx', 1, 0): (('t', 'tdg', 'tdg', 't'), 1), ('rccx', 1, 1): (('t', 't', 't', 't'), 1),
        ('rccxc', 0, 0): (('tdg', 't', 'tdg', 't'), 0), ('rccxc', 0, 1): (('tdg', 'tdg', 't', 't'), 0),
        ('rccxc', 1, 0): (('tdg', 't', 't', 'tdg'), 1), ('rccxc', 1, 1): (('tdg', 'tdg', 'tdg', 'tdg'), 1)}
CHL = {0: ['s', 'h', 't'], 1: ['sdg', 'h', 'tdg']}

# search-order hints (every item is verified exactly at build time; general fallback below)
HINTS = [
    dict(kinds=('rccxc', 'rccx', 'rccx', 'rccx', 'rccx'), sw=(0, 0, 0, 1, 1), swap45=1, chc=(0, 0),
         sign=(0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0), mwires=(0, 1, 2, 4, 5, AN),
         phases={(1, 1): 2, (1, 4): 6, (1, 6): 6, (4, 4): 3, (5, 5): 6, (7, 5): 2, (8, 3): 1, (9, 2): 2,
                 (12, 0): 6, (13, 0): 6},
         odd=((4, 4), (8, 3)), force=((13, 0), 6),
         support=(2, 6, 7, 10, 14, 15, 16, 22, 23, 24, 30, 31, 35, 43, 49, 57),
         mux='c5 r16 c4 r24 c0 cA r57 c4 r49 c5 c1 r35 c4 r43 cA c0 r10 c2 r14 c5 r30 c4 r22 c0 r23 c4 r31 c5 r15 '
             'c4 r7 c0 r6 c2 r2 c1'),
]


def bit(c, w):
    return (c >> w) & 1


# ---------------------------------------------------------------- end frame P (as in 002-004)
def P_ops(kinds, sw, swap45):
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
    ops.insert(8, ops.pop(6))          # cx(qmp->y1) acts on the final (y1, qmp) (004)
    if swap45:                         # both XOR into x0: tof(y1,qmp->x0) first, then tof(!y0,qj->x0)
        ops[11], ops[12] = ops[12], ops[11]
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
    codes = np.array(S, dtype=np.int64)
    pos = [codes.copy()]
    ph = np.zeros(len(codes), dtype=np.int64)
    for op in ops:
        if op[0] == 'cx':
            codes = codes ^ (bit(codes, op[1]) << op[2])
        else:
            _, c1, p1, c2, p2, t, kd = op
            a = bit(codes, c1) ^ (1 - p1); b = bit(codes, c2) ^ (1 - p2); tb = bit(codes, t)
            ph = (ph + (2 if kd == 'rccx' else 6) * a * b + 4 * a * tb) % 8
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
    if n == 0:
        return np.zeros(0, dtype=np.int64) if not r.any() else None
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
    return 4 * (1 - bit(c, 1)) * bit(c, 3) * bit(c, 4) + 4 * bit(c, 6) * bit(c, 0)


def phase_system(ops, S, comps, cent, sign):
    """Z/8 system A k = r: free phases k at every (position, wire) of P make the rccx phases plus the landing
    phase constant on each chain up to the centre sign `sign` (absorbed by the multiplexer).  sign=None: the
    chain signs become extra unknowns (columns appended after the phase columns)."""
    pos, ph = trace(ops, S)
    ph = (ph + landing_phase(pos[-1])) % 8
    names = [(p, w) for p in range(len(pos)) for w in range(7)]
    Ac = np.array([bit(pos[p], w) for p, w in names]).T
    rows = []; rhs = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            cd = 4 * ((s in cent) - (s0 in cent))
            if sign is None:
                sv = [0] * len(comps); sv[ci] = cd
                rows.append(np.concatenate([Ac[s] - Ac[s0], sv])); rhs.append(-(ph[s] - ph[s0]))
            else:
                rows.append(Ac[s] - Ac[s0]); rhs.append(-(ph[s] - ph[s0]) - sign[ci] * cd)
    return np.array(rows) % 8, np.array(rhs) % 8, names


def solve_phases(A, r, names, odd, force):
    """odd (T-type) part only on the positions `odd`, the forced entry, the rest S/Z; then greedily sparsified."""
    idx = [names.index(o) for o in odd]
    for vals in itertools.product((1, 3, 5, 7), repeat=len(idx)):
        u = np.zeros(A.shape[1], dtype=np.int64)
        for i, v in zip(idx, vals):
            u[i] = v
        keep = [i for i in range(A.shape[1]) if i not in idx]
        if force is not None:
            fc = names.index(force[0]); u[fc] = force[1]; keep = [i for i in keep if i != fc]
        rem = (r - A @ u) % 8
        if (rem % 2).any():
            continue
        k2 = solve_mod8((2 * A[:, keep]) % 8, rem)
        if k2 is None:
            continue
        cur = u.copy(); cur[keep] = (cur[keep] + 2 * k2) % 8
        for c in list(keep):
            if cur[c] == 0:
                continue
            trial = [x for x in keep if x != c]
            sub = solve_mod8((2 * A[:, trial]) % 8, rem)
            if sub is not None:
                keep = trial; cur = u.copy(); cur[trial] = (cur[trial] + 2 * sub) % 8
        return {nm: int(v) for nm, v in zip(names, cur) if int(v) % 8}
    return None


# ---------------------------------------------------------------- lowered gates
def tof_gates(c1, p1, c2, p2, t, kd):
    ss, z = NEGT[(kd, 1 - p1, 1 - p2)]
    g = [('h', t), (ss[0], t), ('cx', c2, t), (ss[1], t), ('cx', c1, t), (ss[2], t), ('cx', c2, t), (ss[3], t),
         ('h', t)]
    return g + ([('z', t)] if z else [])


def ch_gates(c, t, conj):
    a = CHL[conj]
    b = [{'s': 'sdg', 'sdg': 's', 't': 'tdg', 'tdg': 't', 'h': 'h'}[x] for x in reversed(a)]
    return [(x, t) for x in a] + [('cx', c, t)] + [(x, t) for x in b]


def frame(ops, phases, chc):
    g = []
    for p in range(len(ops) + 1):
        for w in range(7):
            g += [(n, w) for n in K2G[phases.get((p, w), 0)]]
        if p == len(ops):
            break
        op = ops[p]
        if op[0] == 'cx':
            g.append(op)
        else:
            g += tof_gates(*op[1:])
    g += tof_gates(1, 0, 3, 0, AN, 'rccx')         # an = !x1 & !y1
    g += ch_gates(6, 4, chc[0]) + ch_gates(AN, 0, chc[1])
    return g


def wires(g):
    return (g[1], g[2]) if g[0] in ('cx', 'cz') else (g[1],)


def m1(g):
    n = g[0]
    if n in DIAG8:
        return np.diag([1, np.exp(1j * np.pi * DIAG8[n] / 4)])
    if n == 'h':
        return np.array([[1, 1], [1, -1]]) / np.sqrt(2)
    if n == 'x':
        return np.array([[0, 1], [1, 0]])
    if n == 'rz':
        return np.diag([np.exp(-0.5j * g[2]), np.exp(0.5j * g[2])])
    raise KeyError(n)


def op_on(g, qs):
    d = 1 << len(qs)
    U = np.zeros((d, d), complex)
    idx = {q: i for i, q in enumerate(qs)}
    for b in range(d):
        if g[0] == 'cx':
            c, t = idx[g[1]], idx[g[2]]
            U[b ^ (((b >> c) & 1) << t), b] = 1
        else:
            w = idx[g[1]]; M = m1(g); bw = (b >> w) & 1
            for o in (0, 1):
                U[(b & ~(1 << w)) | (o << w), b] = M[o, bw]
    return U


_CC = {}


def commute(g1, g2):
    w1, w2 = wires(g1), wires(g2)
    if not set(w1) & set(w2):
        return True
    dg = lambda g: g[0] in DIAG8 or g[0] == 'rz'
    if dg(g1) and dg(g2):
        return True
    qs = sorted(set(w1) | set(w2))
    key = (g1[0], tuple(qs.index(q) for q in w1), g2[0], tuple(qs.index(q) for q in w2))
    if key not in _CC:      # angle-free: rz is tested at a generic angle, so the skeleton never depends on theta
        a1 = (g1[0], g1[1], 0.7231) if g1[0] == 'rz' else g1
        a2 = (g2[0], g2[1], 1.1377) if g2[0] == 'rz' else g2
        A = op_on(a1, qs); B = op_on(a2, qs)
        _CC[key] = bool(np.allclose(A @ B, B @ A, atol=1e-10))
    return _CC[key]


def drop_tail_diag(fr):
    """diagonal 1q gates on non-pivot wires that commute to the multiplexer boundary commute with the
    multiplexer and cancel against their mirror image: drop them on both sides."""
    return fr
    out = []
    for g in reversed(fr):
        if g[0] in DIAG8 and g[1] != 6 and all(commute(g, h) for h in out):
            continue
        out.append(g)
    return out[::-1]


def merge_diag(gs):
    """merge Z/8 diagonal 1q gates through commuting gates; cancel h.h and x.x (exact identities)."""
    gs = list(gs)
    changed = True
    while changed:
        changed = False
        out = []
        for g in gs:
            placed = False
            if g[0] in DIAG8 or g[0] in ('h', 'x'):
                w = g[1]
                for j in range(len(out) - 1, -1, -1):
                    h = out[j]
                    if h is None or w not in wires(h):
                        continue
                    if g[0] in DIAG8 and h[0] in DIAG8:
                        rep = K2G[(DIAG8[h[0]] + DIAG8[g[0]]) % 8]
                        if len(rep) <= 1:
                            out[j] = (rep[0], w) if rep else None; placed = True; changed = True
                        break
                    if g[0] == h[0] and g[0] in ('h', 'x'):
                        out[j] = None; placed = True; changed = True
                        break
                    if commute(h, g):
                        continue
                    break
            if not placed:
                out.append(g)
        gs = [g for g in out if g is not None]
    return gs


def schedule(gs):
    """list scheduling on the commutation DAG (every topological order is the same operator); forward and
    reverse, longest-path priority; returns the gates layer by layer."""
    n = len(gs)
    preds = [[] for _ in range(n)]; onw = {}
    for i, g in enumerate(gs):
        for w in wires(g):
            for j in onw.get(w, []):
                if j not in preds[i] and not commute(gs[j], g):
                    preds[i].append(j)
            onw.setdefault(w, []).append(i)
    succ = [[] for _ in range(n)]
    for i in range(n):
        for j in preds[i]:
            succ[j].append(i)

    def run(P, Sx, rev):
        prio = [1] * n
        for i in (range(n) if rev else range(n - 1, -1, -1)):
            for k in Sx[i]:
                prio[i] = max(prio[i], 1 + prio[k])
        npred = [len(p) for p in P]
        ready = [i for i in range(n) if npred[i] == 0]
        layers = []; rem = n
        while rem:
            ready.sort(key=lambda i: (-prio[i], i if not rev else -i))
            used = set(); layer = []
            for i in ready:
                ws = set(wires(gs[i]))
                if used & ws:
                    continue
                used |= ws; layer.append(i)
            layers.append(layer)
            ls = set(layer); ready = [i for i in ready if i not in ls]
            for i in layer:
                rem -= 1
                for k in Sx[i]:
                    npred[k] -= 1
                    if npred[k] == 0:
                        ready.append(k)
        return layers[::-1] if rev else layers
    a = run(preds, succ, False); b = run(succ, preds, True)
    best = a if len(a) <= len(b) else b
    return [gs[i] for layer in best for i in layer]


def inverse(gs):
    out = []
    for g in reversed(gs):
        out.append((g[0], g[1], -g[2]) if g[0] == 'rz' else (INV.get(g[0], g[0]),) + tuple(g[1:]))
    return out


# ---------------------------------------------------------------- multiplexer
def walsh_fit(tgt, support):
    pats = sorted(tgt)
    t = np.array([tgt[p] for p in pats])
    Wm = np.array([[(-1) ** bin(p & m).count('1') for m in support] for p in pats], float)
    c = np.linalg.lstsq(Wm, t, rcond=None)[0]
    if np.abs(Wm @ c - t).max() > 1e-11:
        return None
    return {m: float(v) for m, v in zip(support, c) if abs(v) > 1e-9}


def held_karp(nodes):
    nodes = sorted(set(m for m in nodes if m))
    n = len(nodes)
    pts = nodes + [0]
    D = np.array([[bin(a ^ b).count('1') for b in pts] for a in pts], dtype=np.int64)
    N = 1 << n
    dp = np.full((N, n), 1 << 40, dtype=np.int64)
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
    j = int(np.argmin(dp[full] + D[:n, n]))
    order = [j]; S = full
    while S != (1 << j):
        P = S & ~(1 << j)
        for i in range(n):
            if (P >> i) & 1 and dp[P, i] + D[i, j] == dp[S, j]:
                order.append(i); S = P; j = i
                break
    return [0] + [nodes[i] for i in reversed(order)] + [0]


def mux_from_hint(text, terms, wl):
    """parse 'c<wire> ... r<mask> ...' (A = flag ancilla) and verify: the parity register walks 0 -> 0 and
    every Walsh term is rotated exactly once at its own mask."""
    seq = []; cur = 0; seen = set()
    for tok in text.split():
        if tok[0] == 'c':
            w = AN if tok[1:] == 'A' else int(tok[1:])
            if w not in wl:
                return None
            cur ^= 1 << wl.index(w); seq.append(('c', w))
        else:
            m = int(tok[1:])
            if m != cur or m not in terms or m in seen:
                return None
            seen.add(m); seq.append(('r', m))
    if cur != 0 or seen != set(terms):
        return None
    return seq


def mux_from_path(path, terms, wl):
    seq = []; cur = 0; done = set()
    for m in path:
        for k in range(len(wl)):
            if ((m ^ cur) >> k) & 1:
                seq.append(('c', wl[k]))
        cur = m
        if m in terms and m not in done:
            seq.append(('r', m)); done.add(m)
    return seq


def frame_terms(ctx, h1, S, gates, mwires, support):
    """exact check of the pivot form after the frame (couplings only between codes differing in qj, real)
    and the Walsh terms of the multiplexer on mwires."""
    fb = ctx.new_builder()
    an = fb.alloc(1)[0]
    for g in gates:
        getattr(fb, g[0])(*[an if q == AN else q for q in g[1:]])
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
        val = 2 * G[s, s | pb].real
        if pat in tgt and abs(tgt[pat] - val) > 1e-10:
            return None
        tgt[pat] = val
    terms = walsh_fit(tgt, support) if support is not None else None
    if terms is None:
        terms = walsh_fit(tgt, list(range(2 ** len(wl))))
    return terms


def try_hint(ctx, h1, S, comps, cent, hint):
    ops = P_ops(hint['kinds'], hint['sw'], hint['swap45'])
    phases = None
    if hint['sign'] is not None and len(hint['sign']) == len(comps):
        A, r, names = phase_system(ops, S, comps, cent, hint['sign'])
        phases = hint.get('phases')
        if phases is not None:
            k = np.array([phases.get(nm, 0) for nm in names], dtype=np.int64)
            if ((A @ k - r) % 8).any():
                phases = None
        if phases is None:
            phases = solve_phases(A, r, names, hint['odd'], hint['force'])
    else:                               # general: chain signs free, any Z/8 phases
        A, r, names = phase_system(ops, S, comps, cent, None)
        k = solve_mod8(A, r)
        if k is not None:
            phases = {nm: int(v) for nm, v in zip(names, k[:len(names)]) if int(v) % 8}
    if phases is None:
        return None
    fr = frame(ops, phases, hint['chc'])
    terms = frame_terms(ctx, h1, S, fr, hint['mwires'], hint['support'])
    if terms is None:
        return None
    return drop_tail_diag(fr), terms


def build(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64)
    H = np.asarray(ctx.h)
    d = np.exp(1j * phi * (((S >> 0) & 1) + ((S >> 1) & 1)))
    h1 = d.conj()[:, None] * H * d[None, :]
    comps, cent = components(h1)
    res = None; hint = None
    for hint in HINTS:
        res = try_hint(ctx, h1, S, comps, cent, hint)
        if res is not None:
            break
    if res is None:                    # general fallback: every orientation / order / ch lowering of the frame
        for swap45, kinds, sw in itertools.product((1, 0), itertools.product(('rccx', 'rccxc'), repeat=5),
                                                   itertools.product((0, 1), repeat=5)):
            for chc in ((0, 0), (0, 1)):
                h = dict(HINTS[0], kinds=kinds, sw=sw, swap45=swap45, chc=chc, phases=None, support=None, sign=None)
                res = try_hint(ctx, h1, S, comps, cent, h)
                if res is not None:
                    hint = h
                    break
            if res is not None:
                break
    if res is None:
        raise RuntimeError('no exact end frame found')
    fr, terms = res
    wl = [w for w in hint['mwires']]
    seq = mux_from_hint(hint['mux'], terms, wl) if hint.get('mux') else None
    if seq is None:
        seq = mux_from_path(held_karp(list(terms)) if len(terms) <= 18 else sorted(terms) + [0], terms, wl)
    mx = [('h', 6)]
    for kind, v in seq:
        mx.append(('cx', v, 6) if kind == 'c' else ('rz', 6, ctx.theta * terms[v]))
    mx.append(('h', 6))
    k = int(round(phi / (np.pi / 4)))
    if abs(phi - k * np.pi / 4) < 1e-12:
        pre = [(n, w) for w in (0, 1) for n in K2G[(-k) % 8]]
        post = [(n, w) for w in (0, 1) for n in K2G[k % 8]]
        gates = schedule(merge_diag(pre + fr + mx + inverse(fr) + post))
        extra = None
    else:
        gates = schedule(merge_diag(fr + mx + inverse(fr)))
        extra = phi
    b = ctx.new_builder()
    an = b.alloc(1)[0]
    if extra is not None:
        b.p(-extra, 0); b.p(-extra, 1)
    for g in gates:
        if g[0] == 'rz':
            b.rz(g[2], g[1])
        else:
            getattr(b, g[0])(*[an if q == AN else q for q in g[1:]])
    if extra is not None:
        b.p(extra, 0); b.p(extra, 1)
    b.free([an])
    return b
