"""SUMMARY: H-frame blocks (H_t, CX walk into t with pi/4 phases fixed only on care patterns, H_t) from a class-path-guided care-set search; corner 7 CX, interior 16 CX; S/Z/T phase repair solved mod 8 from ctx at build time
DISCOVERY: The ideation int17 has no CX into a Toffoli target next to that Toffoli, so peephole H-frame merging of it gains nothing; walks as search moves do: a 4-CX walk (H_t; CX 2,1,3,2 into t; H_t) is a Toffoli on (q2, q1^q3) without computing the XOR (17 -> 16 CX).
DISCOVERY: H-frame blocks with up to 5 pi/4 parity terms reach exactly the Toffoli affine classes of the interior (3055 forward, 141 backward), so 3 blocks are needed; with walks <= 5 CX and linear runs <= 3 CX the bidirectional search (meeting across block 2) finds no interior circuit below 16 CX.
DISCOVERY: Shifting two parity coefficients of one block by pi each leaves its flip function unchanged; used to turn every 3pi/4 phase (S T) into Tdg, interior depth 34 -> 24 at equal CX and T.
"""
import itertools
import numpy as np

FAMILY = "F2"
PARENT = None

# Hints from the offline search: ('cx', c, t) | ('x', w) | ('hb', t, walk, n) with
# hb = H_t ; p(n0 pi/4)_t ; for each w in walk: CX(w -> t) ; p(n_i pi/4)_t ; H_t.
HINTS = {
    "corner": [('cx', 0, 1), ('cx', 0, 2), ('hb', 0, (1, 2, 1), (1, 1, 7, 7)), ('cx', 0, 2), ('cx', 2, 1)],
    "interior": [('cx', 1, 2), ('cx', 0, 1), ('cx', 4, 5), ('hb', 0, (2, 1, 3, 2), (1, 1, 0, 7, 7)),
         ('hb', 3, (5, 4, 5), (1, 7, 1, 7)), ('hb', 4, (2, 3, 2), (1, 1, 7, 7)), ('cx', 3, 5), ('cx', 2, 5),
         ('cx', 1, 2)],
}

PH = {1: ("t",), 2: ("s",), 3: ("s", "t"), 4: ("z",), 5: ("z", "t"), 6: ("sdg",), 7: ("tdg",)}


def _block_flip(v, t, walk, nv):
    m = 0; val = nv[0]
    for w, ni in zip(walk, nv[1:]):
        m ^= 1 << w
        val += ni * (1 - 2 * (bin(v & m).count("1") & 1))
    val %= 8
    if val not in (0, 4):
        return None
    return v ^ ((val // 4) << t)


def _classical(seq, ins):
    cur = list(ins); vals = [list(cur)]
    for g in seq:
        new = []
        for v in cur:
            if g[0] == "cx":
                v ^= ((v >> g[1]) & 1) << g[2]
            elif g[0] == "x":
                v ^= 1 << g[1]
            else:
                v = _block_flip(v, g[1], g[2], g[3])
                if v is None:
                    return None
            new.append(v)
        cur = new; vals.append(list(cur))
    return vals


def _expand(seq):
    gl = []; slots = [0]
    for g in seq:
        if g[0] == "hb":
            _, t, walk, nv = g
            gl.append(("h", t))
            if nv[0] % 8: gl.append(("p", t, nv[0] % 8))
            for w, ni in zip(walk, nv[1:]):
                gl.append(("cx", w, t))
                if ni % 8: gl.append(("p", t, ni % 8))
            gl.append(("h", t))
        else:
            gl.append(g)
        slots.append(len(gl))
    return gl, slots


def _sim(n, gl, ins):
    D = 1 << n; idx = np.arange(D)
    psi = np.zeros((len(ins), D), complex)
    for k, a in enumerate(ins): psi[k, a] = 1
    for g in gl:
        if g[0] == "cx":
            psi = psi[:, idx ^ (((idx >> g[1]) & 1) << g[2])]
        elif g[0] == "x":
            psi = psi[:, idx ^ (1 << g[1])]
        elif g[0] == "h":
            w = g[1]; b = (idx >> w) & 1; other = psi[:, idx ^ (1 << w)]
            psi = np.where(b == 0, psi + other, other - psi) / np.sqrt(2)
        else:
            psi = psi * np.exp(1j * np.pi / 4 * g[2] * ((idx >> g[1]) & 1))
    return psi


def _val(v):
    v = int(v) % 8
    if v == 0: return 3
    return (v & -v).bit_length() - 1

def _solve8(A, y, cost):
    A = np.array(A, np.int64) % 8; y = np.array(y, np.int64) % 8
    m, k = A.shape
    M = A.copy(); Q = np.eye(k, dtype=np.int64); yy = y.copy()
    rank = 0; d = []
    for r in range(min(m, k)):
        best = None
        for i in range(r, m):
            for j in range(r, k):
                if M[i, j] % 8:
                    v = _val(M[i, j])
                    if best is None or v < best[0]: best = (v, i, j)
        if best is None: break
        v, i, j = best
        M[[r, i]] = M[[i, r]]; yy[[r, i]] = yy[[i, r]]
        M[:, [r, j]] = M[:, [j, r]]; Q[:, [r, j]] = Q[:, [j, r]]
        u = int(M[r, r]) >> v
        ui = pow(u, -1, 8)
        M[r] = (M[r] * ui) % 8; yy[r] = (yy[r] * ui) % 8
        p = 1 << v
        for i2 in range(m):
            if i2 != r and M[i2, r] % 8:
                f = (int(M[i2, r]) // p) % 8
                M[i2] = (M[i2] - f * M[r]) % 8; yy[i2] = (yy[i2] - f * yy[r]) % 8
        for j2 in range(k):
            if j2 != r and M[r, j2] % 8:
                f = (int(M[r, j2]) // p) % 8
                M[:, j2] = (M[:, j2] - f * M[:, r]) % 8; Q[:, j2] = (Q[:, j2] - f * Q[:, r]) % 8
        d.append(p); rank += 1
    z = np.zeros(k, np.int64)
    for r in range(rank):
        if yy[r] % d[r]: return None
        z[r] = (yy[r] // d[r]) % 8
    for i in range(rank, m):
        if yy[i] % 8: return None
    x0 = (Q @ z) % 8
    # parity freedom: free columns r >= rank (any z), and nothing else changes parity
    gens = [Q[:, j] % 2 for j in range(rank, k)]
    w = np.array(cost, np.int64)
    def wt(x): return int(w @ (x % 2))
    bestx = x0.copy(); bw = wt(bestx)
    G = [Q[:, j] for j in range(rank, k)]
    if len(G) <= 16:
        for sel in itertools.product((0, 1), repeat=len(G)):
            x = x0.copy()
            for s, g in zip(sel, G):
                if s: x = (x + g) % 8
            if wt(x) < bw: bw = wt(x); bestx = x
    else:
        rng = np.random.default_rng(0)
        for start in range(200):
            x = x0.copy()
            if start:
                for g in G:
                    if rng.random() < 0.5: x = (x + g) % 8
            improved = True
            while improved:
                improved = False
                for g in G:
                    for c in (1, 7):
                        xn = (x + c * g) % 8
                        if wt(xn) < wt(x): x = xn; improved = True
                for g1, g2 in itertools.combinations(G, 2):
                    xn = (x + g1 + g2) % 8
                    if wt(xn) < wt(x): x = xn; improved = True
            if wt(x) < bw: bw = wt(x); bestx = x
    if np.any((A @ bestx - y) % 8):
        return None
    return bestx


def _realise(n, seq, ins, outs):
    """verified gate list for this case, or None."""
    vals = _classical(seq, ins)
    if vals is None or vals[-1] != list(outs): return None
    gl, slots = _expand(seq)
    psi = _sim(n, gl, ins)
    amps = np.array([psi[k, o] for k, o in enumerate(outs)])
    if np.max(abs(abs(amps) - 1)) > 1e-9: return None
    q = -np.angle(amps) / (np.pi / 4)
    if np.max(abs(q - np.round(q))) > 1e-6: return None
    y = np.round(q).astype(np.int64) % 8
    cols = []; labels = []
    for s_i, s in enumerate(slots):
        for w in range(n):
            col = tuple((v >> w) & 1 for v in vals[s_i])
            if any(col) and col not in cols: cols.append(col); labels.append((s, w))
    cols.append(tuple([1] * len(ins))); labels.append(None)
    A = np.array(cols, np.int64).T
    cost = np.array([0 if l is None else 1 for l in labels], np.int64)
    x = _solve8(A, y, cost)
    if x is None: return None
    fixes = {}
    for j, l in enumerate(labels):
        if l is not None and x[j] % 8: fixes.setdefault(l[0], []).append(("p", l[1], int(x[j] % 8)))
    out = []
    for i in range(len(gl) + 1):
        out += fixes.get(i, [])
        if i < len(gl): out.append(gl[i])
    psi = _sim(n, out, ins)
    amps = np.array([psi[k, o] for k, o in enumerate(outs)])
    if np.max(abs(amps - amps[0])) > 1e-12 or abs(abs(amps[0]) - 1) > 1e-12: return None
    return out


def build(ctx):
    b = ctx.new_builder()
    n = ctx.n_data
    ins = [a for a, _ in ctx.codes]; outs = [o for _, o in ctx.codes]
    gl = _realise(n, HINTS.get(ctx.kind, []), ins, outs) if HINTS.get(ctx.kind) else None
    if gl is None:
        qc = ctx.baseline()
        anc = b.alloc(qc.num_qubits - n) if qc.num_qubits > n else []
        b.append_qiskit(qc, list(range(n)) + anc)
        return b
    for g in gl:
        if g[0] == "p":
            for name in PH[g[2] % 8]:
                getattr(b, name)(g[1])
        else:
            getattr(b, g[0])(*g[1:])
    return b
