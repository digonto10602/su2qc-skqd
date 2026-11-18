"""SUMMARY: interior depth 24 -> 22 at 16 CX / 12 T: exact depth ILP (layers over the commutation DAG; in-frame pi/4 values and S/Z/Sdg repairs in idle classical slots solved jointly mod 8) emitted as a full hint verified exactly on ctx.codes; corner 6 CX / 4 T (r02 snap, phases solved from ctx) phase-merged and list-scheduled to depth 20; key (22, 16, 22, 6)
DISCOVERY: Depth 22 is optimal for 16-CX H-frame block circuits at T = 12: an exact ILP (in-frame values v_j free under the same-flip condition sum_j v_j (1 - 2 P_j(x)) = 4 f(x) mod 8 on every care state, block phase sum_j v_j P_j(x) + 4 P_k(x) t_out(x), even repairs in classical intervals) finds all 40 depth-21 candidates infeasible over the 33 r01 sequences x every 2-4 CX walk per block; without the T bound depth 21 exists (T = 15).
DISCOVERY: No 15-CX interior from general one-qubit gates in the 4-wire windows: window 0-3 (6 CX) at 5 CX, all 2376 skeletons up to commuting adjacent disjoint pairs x 2-3 restarts, best infidelity 0.126; window 2-5 (8 CX) at 7 CX, 1259 systematic skeletons (delete one + change <= 2 pairs; delete two + insert one) x 2-6 restarts, best 0.061.
DISCOVERY: Overlapping frames as a move do not fit: moving a frame-opening H before the last read of its wire (H0 before cx(0,1), H3 before cx(3,0), H4 before cx(4,3) or cx(4,5)) with a free rz on every wire after every gate gives best infidelity 0.284 (12 restarts); the window searches contain every overlapping-frame circuit on those wires at those CX counts.
"""
import itertools
import numpy as np

FAMILY = "F2"
PARENT = "002"

# Search-order hints, each verified exactly on ctx.codes at build time.
# 'gl' hints: a Clifford+T gate list found by a numeric search with general one-qubit gates on a fixed CX skeleton,
# snapped to the pi/4 grid offline; its leading and trailing diagonal gates are not stored: the relative phases are
# solved mod 8 from ctx (single-wire S/Z/T on the input bits and on the output bits).
# 'hb' hints: the r01 H-frame block sequences (fallback).
GL_HINTS = {
    "corner": [[('sdg', 1), ('cx', 0, 1), ('h', 0), ('s', 0), ('sdg', 2), ('cx', 0, 2), ('z', 1), ('x', 1), ('s', 2), ('h', 2), ('t', 2), ('h', 2), ('sdg', 2), ('cx', 1, 2), ('h', 0), ('t', 0), ('h', 0), ('s', 0), ('cx', 1, 0), ('s', 2), ('h', 2), ('sdg', 2), ('tdg', 2), ('h', 2), ('s', 0), ('h', 0), ('t', 0), ('cx', 2, 0), ('sdg', 2), ('h', 2), ('z', 2), ('s', 1), ('x', 1), ('cx', 2, 1), ('s', 0), ('h', 0), ('z', 1), ('sdg', 2)]],
}
FULL_HINTS = {
    "interior": [[('cx', 1, 2), ('p', 0, 6), ('cx', 0, 1), ('h', 0), ('p', 3, 2), ('p', 0, 7), ('cx', 2, 0), ('p', 0, 7), ('cx', 3, 0), ('h', 3), ('cx', 4, 5), ('p', 3, 1), ('cx', 5, 3), ('p', 4, 2), ('cx', 1, 0), ('p', 3, 7), ('cx', 4, 3), ('p', 0, 1), ('h', 4), ('p', 3, 1), ('cx', 5, 3), ('p', 4, 1), ('cx', 2, 4), ('p', 3, 7), ('h', 3), ('p', 4, 1), ('cx', 3, 4), ('p', 4, 7), ('cx', 2, 4), ('p', 3, 6), ('cx', 2, 0), ('p', 4, 7), ('h', 4), ('cx', 2, 5), ('p', 0, 1), ('h', 0), ('cx', 3, 5), ('cx', 1, 2), ('p', 4, 6)]],
}
HB_HINTS = {
    "corner": [('cx', 0, 1), ('cx', 0, 2), ('hb', 0, (1, 2, 1), (1, 1, 7, 7)), ('cx', 0, 2), ('cx', 2, 1)],
    "interior": [('cx', 1, 2), ('cx', 0, 1), ('cx', 4, 5), ('hb', 0, (2, 1, 3, 2), (1, 1, 0, 7, 7)),
         ('hb', 3, (5, 4, 5), (1, 7, 1, 7)), ('hb', 4, (2, 3, 2), (1, 1, 7, 7)), ('cx', 3, 5), ('cx', 2, 5),
         ('cx', 1, 2)],
}

PH = {1: ("t",), 2: ("s",), 3: ("s", "t"), 4: ("z",), 5: ("z", "t"), 6: ("sdg",), 7: ("tdg",)}
PK = {"t": 1, "s": 2, "z": 4, "sdg": 6, "tdg": 7}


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
        if l is not None and x[j] % 8: fixes.setdefault(l[0], []).append(("pr", l[1], int(x[j] % 8)))
    out = []
    for i in range(len(gl) + 1):
        out += fixes.get(i, [])
        if i < len(gl): out.append(gl[i])
    psi = _sim(n, out, ins)
    amps = np.array([psi[k, o] for k, o in enumerate(outs)])
    if np.max(abs(amps - amps[0])) > 1e-12 or abs(abs(amps[0]) - 1) > 1e-12: return None
    return out



def _tok(gl):
    out = []
    for g in gl:
        if g[0] in PK: out.append(("p", g[1], PK[g[0]]))
        else: out.append(g)
    return out


def _strip_ends(n, gl):
    """drop, per wire, the diagonal gates that act on the input bit (before the first H/X/CX-target on that wire)
    or on the output bit (after the last one): those phases are re-solved from ctx."""
    first = {}; last = {}
    for i, g in enumerate(gl):
        ws = [g[2]] if g[0] == "cx" else ([g[1]] if g[0] in ("h", "x") else [])
        for w in ws:
            first.setdefault(w, i); last[w] = i
    out = []
    for i, g in enumerate(gl):
        if g[0] == "p":
            w = g[1]
            if w not in first or i < first[w] or i > last[w]: continue
        out.append(g)
    return out


def _realise_gl(n, gl, ins, outs):
    """strip the input/output phases, simulate on ctx.codes, solve them back mod 8 (S/Z/T on input and output bits)."""
    core = _strip_ends(n, _tok(gl))
    psi = _sim(n, core, ins)
    amps = np.array([psi[k, o] for k, o in enumerate(outs)])
    if np.max(abs(abs(amps) - 1)) > 1e-9: return None
    q = -np.angle(amps) / (np.pi / 4)
    if np.max(abs(q - np.round(q))) > 1e-6: return None
    y = np.round(q).astype(np.int64) % 8
    cols = []; labels = []
    for side, vals in ((0, ins), (1, outs)):
        for w in range(n):
            col = tuple((v >> w) & 1 for v in vals)
            if any(col) and col not in cols: cols.append(col); labels.append((side, w))
    cols.append(tuple([1] * len(ins))); labels.append(None)
    A = np.array(cols, np.int64).T
    cost = np.array([0 if l is None else 1 for l in labels], np.int64)
    x = _solve8(A, y, cost)
    if x is None: return None
    pre = []; post = []
    for j, l in enumerate(labels):
        if l is not None and x[j] % 8:
            (pre if l[0] == 0 else post).append(("pr", l[1], int(x[j] % 8)))
    out = pre + core + post
    psi = _sim(n, out, ins)
    amps = np.array([psi[k, o] for k, o in enumerate(outs)])
    if np.max(abs(amps - amps[0])) > 1e-12 or abs(abs(amps[0]) - 1) > 1e-12: return None
    return out


def _depth(n, gl):
    lv = [0] * n
    for g in gl:
        ws = [g[1], g[2]] if g[0] == "cx" else [g[1]]
        k = len(PH[g[2] % 8]) if g[0] in ("p", "pr") else 1
        if g[0] in ("p", "pr") and g[2] % 8 == 0: k = 0
        d = max(lv[w] for w in ws) + k
        for w in ws: lv[w] = d
    return max(lv)


def _modifies(g, w):
    return (g[0] == "cx" and g[2] == w) or (g[0] in ("h", "x") and g[1] == w)


def _schedule(n, gl):
    """move every repair phase ('pr') to the position, inside the stretch where its wire keeps the same classical
    value, that gives the smallest depth; the phase it applies is unchanged."""
    cur = []; reps = []
    for g in gl:
        if g[0] == "pr": reps.append((len(cur), g))
        else: cur.append(g)
    anchors = list(range(len(cur)))       # anchors[i] = position in cur of core gate i
    tag = [None] * len(cur)
    cur = [(g, i) for i, g in enumerate(cur)]
    for k, g in reps:
        w = g[1]
        pos_k = next((p for p, (h, ci) in enumerate(cur) if ci is not None and ci >= k), len(cur))
        lo = pos_k
        while lo > 0 and not _modifies(cur[lo - 1][0], w): lo -= 1
        hi = pos_k
        while hi < len(cur) and not _modifies(cur[hi][0], w): hi += 1
        best = None
        for p in range(lo, hi + 1):
            trial = [h for h, _ in cur[:p]] + [g] + [h for h, _ in cur[p:]]
            d = _depth(n, trial)
            if best is None or d < best[0]: best = (d, p)
        cur.insert(best[1], (g, None))
    return [("p",) + h[1:] if h[0] == "pr" else h for h, _ in cur]



def _acts(g):
    if g[0] == "cx": return {g[1]: "Z", g[2]: "X"}
    if g[0] == "x": return {g[1]: "X"}
    if g[0] == "h": return {g[1]: "H"}
    return {g[1]: "Z"}

def _merge_phases(n, gl):
    """sum the phases of each wire between two non-Z events on that wire (they commute); one token per segment."""
    out = []; open_ = {}
    for g in gl:
        if g[0] == "p":
            w = g[1]
            if w in open_: out[open_[w]] = ("p", w, (out[open_[w]][2] + g[2]) % 8)
            else: open_[w] = len(out); out.append(("p", w, g[2] % 8))
            continue
        for w, a in _acts(g).items():
            if a != "Z": open_.pop(w, None)
        out.append(g)
    res = []
    for g in out:
        if g[0] == "p":
            res += [("p", g[1], {"t": 1, "s": 2, "z": 4, "sdg": 6, "tdg": 7}[nm]) for nm in PH.get(g[2] % 8, ())]
        else: res.append(g)
    return res

def _list_schedule(n, gl):
    N = len(gl); pred = [set() for _ in range(N)]
    A = [_acts(g) for g in gl]
    for j in range(N):
        for i in range(j):
            for w in set(A[i]) & set(A[j]):
                if not (A[i][w] == A[j][w] and A[i][w] in "ZX"): pred[j].add(i); break
    succ = [set() for _ in range(N)]
    for j in range(N):
        for i in pred[j]: succ[i].add(j)
    prio = [1] * N
    for i in range(N - 1, -1, -1):
        for j in succ[i]: prio[i] = max(prio[i], prio[j] + 1)
    done = [False] * N; out = []; layer = 0
    while len(out) < N:
        busy = set(); pick = []
        ready = [i for i in range(N) if not done[i] and all(done[p] for p in pred[i])]
        ready.sort(key=lambda i: (-prio[i], i))
        for i in ready:
            ws = set(A[i])
            if ws & busy: continue
            busy |= ws; pick.append(i)
        for i in pick: done[i] = True; out.append(gl[i])
    return out


def _tok_lower(gl):
    out = []
    for g in gl:
        if g[0] == "p":
            out += [("p", g[1], PK[nm]) for nm in PH.get(g[2] % 8, ())]
        else: out.append(g)
    return out


def _verify_full(n, gl, ins, outs):
    """exact check of a complete Clifford+T hint on ctx.codes: every care amplitude equal, modulus 1."""
    psi = _sim(n, gl, ins)
    amps = np.array([psi[k, o] for k, o in enumerate(outs)])
    return bool(np.max(abs(amps - amps[0])) < 1e-12 and abs(abs(amps[0]) - 1) < 1e-12)


def build(ctx):
    b = ctx.new_builder()
    n = ctx.n_data
    ins = [a for a, _ in ctx.codes]; outs = [o for _, o in ctx.codes]
    gl = None
    # 1. complete scheduled hints (layer order from the depth ILP), verified exactly on ctx.codes
    for h in FULL_HINTS.get(ctx.kind, []):
        if _verify_full(n, h, ins, outs):
            gl = list(h); break
    # 2. Clifford+T skeleton hints with input/output phases solved mod 8 from ctx
    if gl is None:
        for h in GL_HINTS.get(ctx.kind, []):
            gl = _realise_gl(n, h, ins, outs)
            if gl is not None:
                gl = _schedule(n, gl)
                gl = [("p",) + g[1:] if g[0] == "pr" else g for g in gl]
                g2 = _list_schedule(n, _merge_phases(n, _tok_lower(gl)))
                if _verify_full(n, g2, ins, outs) and _depth(n, g2) <= _depth(n, gl): gl = g2
                break
    # 3. H-frame block sequences with all repair phases solved mod 8 from ctx
    if gl is None and HB_HINTS.get(ctx.kind):
        gl = _realise(n, HB_HINTS[ctx.kind], ins, outs)
        if gl is not None: gl = _schedule(n, gl)
    if gl is None:
        qc = ctx.baseline()
        anc = b.alloc(qc.num_qubits - n) if qc.num_qubits > n else []
        b.append_qiskit(qc, list(range(n)) + anc)
        return b
    for g in gl:
        if g[0] in ("p", "pr"):
            for name in PH[g[2] % 8]:
                getattr(b, name)(g[1])
        else:
            getattr(b, g[0])(*g[1:])
    return b
