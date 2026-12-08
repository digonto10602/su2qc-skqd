"""F7 flagflow, third move: 002's flag transition on the round-2 best circuits, whose AND blocks the finishing passes had hidden.

SUMMARY: pass over the parent circuit: every relative-phase 3-control AND block on a flag wire t is found by its CX skeleton on t (cx(c,t) . cx(a,t) cx(b,t) cx(a,t) cx(b,t) . cx(c,t), an h on t in both outer gaps), its window is rewritten as (gates moved before) + p(-pi/4) h + the canonical 18-gate block + h p(pi/4) + (gates moved after) when that is the same operator on the window's wires, the pairs and the uncompute/recompute transitions are then found with constant one-qubit runs on t taken by their product (diagonal in a pair middle, a phase in a transition middle) and middle gates off the flag and literal wires moved out of the region, 002's per-chain dynamic program picks the outer literals and re-synthesises each merged core, every changed chain window is checked old == new on seeded random states of its wires, then pp2; the parent is returned unchanged where no two-qubit gate is saved.
WHY: the canonical form only inserts h h and p(-pi/4) p(pi/4) and moves gates across gates on disjoint wires or past skeleton CX they do not control, and is accepted only as an exact local identity; the transition is 002's exact rewrite (a relative-phase AND is X_t^f times a diagonal, so changing the outer literal multiplies compute and uncompute by one diagonal that commutes with the structurally checked pair middle, and halves cancel through a middle that commutes with them); every changed chain window is additionally compared with the original operator, so the circuit is the same operator at every angle.
DISCOVERY: the round-2 transition matched only untouched 18-gate blocks, so on the best circuits (after finish 002's one-qubit fusion, e.g. p(-pi/4) h h p(pi/4) -> rz(0), and literal X gates slid into the block windows) it found 0-2 of the 6 blocks per cb1 hop; matching the CX skeleton on the flag wire recovers all of them and the 5 two-qubit gates per cb1 hop again: 2x3 hop0/hop4/hop5 -5, HD layer 652 -> 637, HPD layer 820 -> 805, two-layer HPD 1627 -> 1597, HD 1301 -> 1271; 2x4 layers 1044 -> 1014, 1055 -> 1025, 1365 -> 1335, two-layer 2725 -> 2665, 2107 -> 2047.
DISCOVERY: in 2x3 hop5 the classical transition middle holds a constant one-qubit gate on wire 12 right after cx(12,19); it touches neither the flag nor a literal and no later middle gate, so it moves behind the region, which makes the middle CX/X-only and the transition applicable.
DISCOVERY: the second transition of each chain (middle = the constant multiplexed Ry on a literal, 2x3 hop4: Ry on wire 9 controlled by 8, 10, 13) commutes with exactly one outer literal (10 in hop4, 18 in hop5), which saves 2 but forces the shared pair off the outer (9 / 13) that the classical transition needs for its 5; with the X on that literal the cancelled halves leave a non-diagonal (Z - Y)/sqrt2 on the flag between the two cores (11 instead of 8), so one transition per chain stays the optimum of this construction.
"""
FAMILY = "flagflow"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["relphase_cancel", "ucr_comm_ctrl_phase", "ht_mul_ht", "cx_involutive", "cx_comm_cx", "kron_disjoint_comm",
         "cx_comm_diagonal_of_indep", "perm_conj_diagonal", "zz_on_parity_wire", "diag_cx_invariant", "perm_eq_of_fun_eq"]

import itertools
import numpy as np

Q4 = np.pi / 4
TWOQ = ("cx", "cz", "cp", "rzz")


def n2q(ir):
    return sum(1 for g in ir if g[0] in TWOQ)


# ------------------------------------------------------------------ dense local simulator
def _g1(nm, p):
    if nm == "x":
        return np.array([[0, 1], [1, 0]], complex)
    if nm == "h":
        return np.array([[1, 1], [1, -1]], complex) / np.sqrt(2)
    if nm == "p":
        return np.diag([1, np.exp(1j * p)])
    if nm == "rz":
        return np.diag([np.exp(-0.5j * p), np.exp(0.5j * p)])
    if nm == "ry":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -s], [s, c]], complex)
    if nm == "rx":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -1j * s], [-1j * s, c]])
    if nm == "unitary":
        return np.asarray(p, complex)
    raise ValueError(nm)


def local_unitary(gates, wires):
    pos = {w: i for i, w in enumerate(wires)}
    n = len(wires)
    U = np.eye(2 ** n, dtype=complex).reshape([2] * n + [2 ** n])
    for nm, qs, p in gates:
        if nm == "gphase":
            U = U * np.exp(1j * p)
            continue
        if nm in ("cx", "cz", "cp"):
            c, t = pos[qs[0]], pos[qs[1]]
            U = np.moveaxis(U, (c, t), (0, 1)).copy()
            if nm == "cx":
                U[1] = U[1][::-1].copy()
            elif nm == "cz":
                U[1, 1] *= -1
            else:
                U[1, 1] *= np.exp(1j * p)
            U = np.moveaxis(U, (0, 1), (c, t))
            continue
        a = pos[qs[0]]
        M = _g1(nm, p)
        U = np.moveaxis(np.tensordot(M, U, axes=([1], [a])), 0, a)
    # axis k of the tensor = wire k; flatten with wire 0 as most significant
    return U.reshape(2 ** n, 2 ** n)


def wires_of(gates):
    s = set()
    for g in gates:
        s.update(int(q) for q in g[1])
    return sorted(s)


def same_op(g1, g2, extra=()):
    w = sorted(set(wires_of(g1)) | set(wires_of(g2)) | set(extra))
    if len(w) > 11:
        raise ValueError("too many wires for the local check")
    return np.allclose(local_unitary(g1, w), local_unitary(g2, w), atol=1e-10, rtol=0)


# ------------------------------------------------------------------ relative-phase AND blocks
def atil(c, t):
    return [("h", [t], None), ("p", [t], Q4), ("cx", [c, t], None), ("p", [t], -Q4), ("h", [t], None)]


def dpart(a, b, t, inv=False):
    g = [("cx", [a, t], None), ("p", [t], Q4), ("cx", [b, t], None), ("p", [t], -Q4),
         ("cx", [a, t], None), ("p", [t], Q4), ("cx", [b, t], None), ("p", [t], -Q4)]
    if inv:
        g = [(nm, qs, (-p if p is not None else None)) for nm, qs, p in reversed(g)]
    return g


def block(c, a, b, t, inv=False):
    return atil(c, t) + dpart(a, b, t, inv) + atil(c, t)


def find_blocks(ir):
    """Exact 18-gate relative-phase 3-control AND blocks: atil(c) D(a,b) atil(c) or its inverse."""
    out = []
    i = 0
    n = len(ir)
    while i + 18 <= n:
        g = ir[i]
        if g[0] == "h":
            t = int(g[1][0])
            seg = ir[i:i + 18]
            if all(int(x[1][-1]) == t for x in seg) and seg[2][0] == "cx":
                c = int(seg[2][1][0])
                cx_in = [int(x[1][0]) for x in seg[5:13] if x[0] == "cx"]
                if len(cx_in) == 4 and len(set(cx_in)) == 2:
                    for inv in (False, True):
                        if inv:
                            b_, a_ = cx_in[0], cx_in[1]
                        else:
                            a_, b_ = cx_in[0], cx_in[1]
                        cand = block(c, a_, b_, t, inv)
                        if _eq_list(cand, seg):
                            out.append(dict(pos=i, t=t, c=c, a=a_, b=b_, inv=inv))
                            break
                    else:
                        i += 1
                        continue
                    i += 18
                    continue
        i += 1
    return out


def _eq_list(x, y):
    if len(x) != len(y):
        return False
    for a, b in zip(x, y):
        if a[0] != b[0] or [int(q) for q in a[1]] != [int(q) for q in b[1]]:
            return False
        if (a[2] is None) != (b[2] is None):
            return False
        if a[2] is not None and abs(complex(a[2]) - complex(b[2])) > 1e-12:
            return False
    return True


# ------------------------------------------------------------------ phase polynomials
def is_classical_pp(g):
    return g[0] in ("cx", "x", "p", "rz", "cz", "cp", "gphase")


def phase_poly(gates, wires):
    """gates of cx/x/p/rz/cz/cp/gphase on `wires`; returns (terms {(mask, const): angle}, affine map, gphase).
    A wire's state is (mask over input wires, constant bit)."""
    idx = {w: k for k, w in enumerate(wires)}
    st = {w: (1 << idx[w], 0) for w in wires}
    terms = {}
    gph = 0.0

    def add(m, c, ang):
        # phase ang * (parity m xor c)  ; parity xor 1 = 1 - parity
        nonlocal gph
        if m == 0:
            gph += ang * c
            return
        if c:
            gph += ang
            ang = -ang
        terms[m] = terms.get(m, 0.0) + ang

    for nm, qs, p in gates:
        if nm == "cx":
            a, b = int(qs[0]), int(qs[1])
            st[b] = (st[b][0] ^ st[a][0], st[b][1] ^ st[a][1])
        elif nm == "x":
            a = int(qs[0])
            st[a] = (st[a][0], st[a][1] ^ 1)
        elif nm == "p":
            add(*st[int(qs[0])], p)
        elif nm == "rz":
            gph -= p / 2
            add(*st[int(qs[0])], p)
        elif nm == "gphase":
            gph += p
        elif nm in ("cz", "cp"):
            ang = np.pi if nm == "cz" else p
            (ma, ca), (mb, cb) = st[int(qs[0])], st[int(qs[1])]
            # ang * x*y = ang/2 (x + y - (x xor y))
            add(ma, ca, ang / 2)
            add(mb, cb, ang / 2)
            add(ma ^ mb, ca ^ cb, -ang / 2)
        else:
            raise ValueError(nm)
    return terms, st, gph


# ------------------------------------------------------------------ walk synthesis of t-parity phases
def _norm(a):
    a = (a + np.pi) % (2 * np.pi) - np.pi
    return a


def synth_tphases(terms, wires, t):
    """terms {mask: angle} (masks over `wires`, every mask contains t's bit).  Returns a gate list (cx into t, p on t,
    p/cz for pi and pi/2 terms) implementing exp(i sum angle * parity) exactly (no global phase)."""
    tb = 1 << wires.index(t)
    free, walk, half = [], {}, {}
    out1 = []
    for m, a in terms.items():
        assert m & tb, "term without t"
        a = _norm(a)
        if abs(a) < 1e-12:
            continue
        S = m ^ tb
        if abs(abs(a) - np.pi) < 1e-12:
            # (-1)^(t xor S) = product of Z
            for k, w in enumerate(wires):
                if (m >> k) & 1:
                    out1.append(("p", [w], np.pi))
            continue
        if S == 0:
            out1.append(("p", [t], a))
            continue
        if abs(abs(a) - np.pi / 2) < 1e-12:
            half[S] = a
        walk[S] = a
    best = None
    halfkeys = list(half)
    for r in range(len(halfkeys) + 1):
        for sub in itertools.combinations(halfkeys, r):
            # sub: realised with cz (pairwise), rest walked
            czcost = 0
            for S in sub:
                k = bin(S | tb).count("1")
                czcost += k * (k - 1) // 2
            nodes = [S for S in walk if S not in sub]
            wc, order = _tour(nodes)
            cost = czcost + wc
            if best is None or cost < best[0]:
                best = (cost, sub, order)
    cost, sub, order = best
    g = list(out1)
    cur = 0
    for S in order + [0]:
        d = cur ^ S
        for k, w in enumerate(wires):
            if (d >> k) & 1:
                g.append(("cx", [w, t], None))
        cur = S
        if S:
            g.append(("p", [t], walk[S]))
    for S in sub:
        a = walk[S]
        bits = [w for k, w in enumerate(wires) if ((S | tb) >> k) & 1]
        # a * parity(bits) with a = +-pi/2: a*sum x_i - 2a*sum_{i<j} x_i x_j (+ higher terms multiples of 2pi... )
        # for k bits: parity = sum x - 2 sum_{i<j} x_i x_j + 4 sum_{i<j<l} - ...; a*4*(...) = +-2pi -> trivial
        for w in bits:
            g.append(("p", [w], a))
        for i in range(len(bits)):
            for j in range(i + 1, len(bits)):
                g.append(("cz", [bits[i], bits[j]], None))   # -2a x_i x_j = -+pi x_i x_j : a cz (sign irrelevant)
    return g


def _tour(nodes):
    if not nodes:
        return 0, []
    best = None
    if len(nodes) <= 7:
        perms = itertools.permutations(nodes)
    else:
        perms = [nodes]
    for p in perms:
        c = 0
        cur = 0
        for S in p:
            c += bin(cur ^ S).count("1")
            cur = S
        c += bin(cur).count("1")
        if best is None or c < best[0]:
            best = (c, list(p))
    return best


# ------------------------------------------------------------------ transitions
def inv_classical(gates):
    out = []
    for nm, qs, p in reversed(gates):
        if nm in ("cx", "x", "cz"):
            out.append((nm, list(qs), None))
        elif nm in ("p", "rz", "cp", "gphase"):
            out.append((nm, list(qs), -p))
        else:
            raise ValueError(nm)
    return out


def walk_region(pre, mid, post, t):
    """pre, post: phase-polynomial gates on t (D parts); mid: gates not touching t.  Returns the cheapest exact
    replacement list or None."""
    best = None
    allc = all(is_classical_pp(g) for g in mid)
    cands = []
    if allc:
        W = wires_of(pre + mid + post)
        terms, st, gph = phase_poly(pre + mid + post, W)
        mterms, mst, mg = phase_poly(mid, W)
        tb = 1 << W.index(t)
        if all(m & tb for m in terms if m not in mterms or abs(_norm(terms[m] - mterms[m])) > 1e-12) or True:
            tt = {m: a for m, a in terms.items() if m & tb}
            cands.append(synth_tphases(tt, W, t) + list(mid))
        cands.append(_bfs_region(terms, st, W, len(mid) and n2q(cands[0])))
        mi = inv_classical(mid)
        terms2, st2, g2 = phase_poly(mi + pre + mid + post, W)
        tt2 = {m: a for m, a in terms2.items() if m & tb}
        cands.append(list(mid) + synth_tphases(tt2, W, t))
    else:
        if same_op(pre + mid, mid + pre):
            W = wires_of(pre + post)
            terms, st, gph = phase_poly(pre + post, W)
            cands.append(list(mid) + synth_tphases(terms, W, t))
        if same_op(mid + post, post + mid):
            W = wires_of(pre + post)
            terms, st, gph = phase_poly(pre + post, W)
            cands.append(synth_tphases(terms, W, t) + list(mid))
    ref = pre + mid + post
    cands.append(list(ref))
    for c in cands:
        if c is None:
            continue
        if not same_op(c, ref):
            # allow a global phase: fix it
            W = sorted(set(wires_of(c)) | set(wires_of(ref)))
            A, B = local_unitary(c, W), local_unitary(ref, W)
            k = np.argmax(abs(B[:, 0]))
            ph = B[k, 0] / A[k, 0]
            if abs(abs(ph) - 1) > 1e-9 or not np.allclose(A * ph, B, atol=1e-10):
                continue
            c = c + [("gphase", [], float(np.angle(ph)))]
        if best is None or n2q(c) < n2q(best):
            best = c
    return best


_BFS = {}
BFS_STATES = 400000


def _bfs_region(terms, st, W, bound):
    """Exact CX+phase synthesis of a phase polynomial `terms` with affine output map `st` on wires W: breadth-first
    search over CX circuits (any wire may carry a phase), pi terms as Z strings, a chosen subset of the pi/2 terms as
    CZ pairs; returns the cheapest gate list with fewer than `bound` two-qubit gates, or None."""
    key = (tuple(W), tuple(sorted((m, round(float(_norm(a)), 9)) for m, a in terms.items())),
           tuple(st[w] for w in W), bound)
    if key in _BFS:
        return _BFS[key]
    n = len(W)
    zs, half, req = [], [], []
    for m, a in terms.items():
        a = _norm(a)
        if abs(a) < 1e-12:
            continue
        if abs(abs(a) - np.pi) < 1e-12:
            zs.append(m)
        elif abs(abs(a) - np.pi / 2) < 1e-12:
            half.append(m)
        else:
            req.append(m)
    target = tuple(st[w][0] for w in W)
    best = None
    for r in range(len(half) + 1):
        for sub in itertools.combinations(half, r):
            czc = sum(bin(m).count("1") * (bin(m).count("1") - 1) // 2 for m in sub)
            lim = (bound if best is None else n2q(best)) - 1 - czc
            if lim < 0:
                continue
            need = req + [m for m in half if m not in sub]
            path = _bfs(n, need, target, lim)
            if path is None:
                continue
            g = []
            for m in zs:
                g += [("p", [W[k]], np.pi) for k in range(n) if (m >> k) & 1]
            for m in sub:
                bits = [W[k] for k in range(n) if (m >> k) & 1]
                a = _norm(terms[m])
                g += [("p", [w], a) for w in bits]
                g += [("cz", [bits[i], bits[j]], None) for i in range(len(bits)) for j in range(i + 1, len(bits))]
            masks = [1 << k for k in range(n)]
            done = set()

            def emit():
                for k in range(n):
                    if masks[k] in need and masks[k] not in done:
                        done.add(masks[k])
                        g.append(("p", [W[k]], _norm(terms[masks[k]])))
            emit()
            for c, t in path:
                masks[t] ^= masks[c]
                g.append(("cx", [W[c], W[t]], None))
                emit()
            g += [("x", [w], None) for w in W if st[w][1]]
            if best is None or n2q(g) < n2q(best):
                best = g
    _BFS[key] = best
    return best


def _bfs(n, need, target, maxd):
    idx = {m: i for i, m in enumerate(need)}
    full = (1 << len(need)) - 1

    def vis(masks):
        v = 0
        for m in masks:
            if m in idx:
                v |= 1 << idx[m]
        return v
    start = tuple(1 << k for k in range(n))
    s0 = (start, vis(start))
    seen = {s0: None}
    front = [s0]
    for d in range(maxd + 1):
        for s in front:
            if s[0] == target and s[1] == full:
                path = []
                cur = s
                while seen[cur] is not None:
                    prev, mv = seen[cur]
                    path.append(mv)
                    cur = prev
                return path[::-1]
        if d == maxd or len(seen) > BFS_STATES:
            return None
        nf = []
        for (masks, v) in front:
            for c in range(n):
                for t in range(n):
                    if c == t:
                        continue
                    nm = list(masks)
                    nm[t] ^= masks[c]
                    nm = tuple(nm)
                    ns = (nm, v | vis(nm))
                    if ns not in seen:
                        seen[ns] = ((masks, v), (c, t))
                        nf.append(ns)
        front = nf
    return None


def region_options(bu, bc, mid):
    """bu: uncompute block dict, bc: compute block dict.  Yields (ou, oc, gates) for every outer choice."""
    t = bu["t"]
    for ou in (bu["c"], bu["a"], bu["b"]):
        iu = [w for w in (bu["c"], bu["a"], bu["b"]) if w != ou]
        for oc in (bc["c"], bc["a"], bc["b"]):
            ic = [w for w in (bc["c"], bc["a"], bc["b"]) if w != oc]
            Du = dpart(iu[0], iu[1], t, inv=True)
            Dc = dpart(ic[0], ic[1], t, inv=False)
            full = atil(ou, t) + Du + atil(ou, t) + list(mid) + atil(oc, t) + Dc + atil(oc, t)
            best = full
            if same_op(atil(ou, t) + list(mid), list(mid) + atil(oc, t)):
                w = walk_region(Du, list(mid), Dc, t)
                if w is not None:
                    cand = atil(ou, t) + w + atil(oc, t)
                    if n2q(cand) < n2q(best):
                        best = cand
            yield ou, oc, best


# ------------------------------------------------------------------ the pass
DIAG = ("p", "rz", "cz", "cp", "rzz", "gphase")
MAXW = 10
_REG = {}


def _commutes_with_diag_on(g, S):
    """Structural: g commutes with every phase diagonal in the computational basis of the wires S."""
    nm, qs, _ = g
    qs = [int(q) for q in qs]
    if not (set(qs) & S):
        return True
    if nm in DIAG:
        return True
    if nm == "cx" and qs[1] not in S:
        return True
    return False


def _lits(b):
    return (b["c"], b["a"], b["b"])


# ------------------------------------------------------------------ loose block detection and canonical form
ONEQ = ("x", "h", "p", "rz", "ry", "rx", "unitary")


def _wires_n(ir):
    m = -1
    for g in ir:
        for q in g[1]:
            m = max(m, int(q))
    return m + 1


def blocks_loose(ir):
    """AND blocks by their CX skeleton on t: cx(c,t) cx(a,t) cx(b,t) cx(a,t) cx(b,t) cx(c,t) as consecutive two-qubit
    gates on t (one-qubit gates on t between them), an h on t inside both outer gaps.  Non-overlapping, in order."""
    n = _wires_n(ir)
    on = [[] for _ in range(n)]
    for i, g in enumerate(ir):
        for q in g[1]:
            on[int(q)].append(i)
    out = []
    for t in range(n):
        idx = on[t]
        two = [i for i in idx if ir[i][0] in TWOQ]
        k = 0
        while k + 6 <= len(two):
            seq = two[k:k + 6]
            gs = [ir[i] for i in seq]
            ok = all(g[0] == "cx" and int(g[1][1]) == t for g in gs)
            if ok:
                c = [int(g[1][0]) for g in gs]
                ok = c[0] == c[5] and c[1] == c[3] and c[2] == c[4] and len({c[0], c[1], c[2]}) == 3
            if ok:
                g1 = [ir[i][0] for i in idx if seq[0] < i < seq[1]]
                g5 = [ir[i][0] for i in idx if seq[4] < i < seq[5]]
                ok = "h" in g1 and "h" in g5
            if ok:
                out.append(dict(t=t, c=c[0], a=c[1], b=c[2], first=seq[0], last=seq[5]))
                k += 6
            else:
                k += 1
    out.sort(key=lambda b: b["first"])
    res = []
    end = -1
    for b in out:
        if b["first"] > end:
            res.append(b)
            end = b["last"]
    return res


def _phase_match(A, B):
    k = int(np.argmax(abs(B[:, 0])))
    if abs(A[k, 0]) < 1e-9:
        return None
    ph = B[k, 0] / A[k, 0]
    if abs(abs(ph) - 1) > 1e-9 or not np.allclose(A * ph, B, atol=1e-10, rtol=0):
        return None
    return float(np.angle(ph))


CANON_MAXW = 10


def _split_window(ir, b):
    """Split the window of loose block b into (block gates, before, after): the block gates are the gates on t (the
    six skeleton CX and one-qubit gates on t); every other gate goes before the block if no skeleton CX controlled by
    one of its wires precedes it in the window, else after it if none follows it; None if neither or if the order of
    two moved gates on a common wire would change."""
    t = b["t"]
    lo, hi = b["first"], b["last"]
    skel = []
    others = []
    for i in range(lo, hi + 1):
        g = ir[i]
        qs = [int(q) for q in g[1]]
        if t in qs:
            if len(qs) == 2 and not (g[0] == "cx" and qs[1] == t):
                return None
            if len(qs) == 1 and g[0] not in ("h", "p", "rz", "x", "unitary"):
                return None
            skel.append(i)
        else:
            others.append(i)
    ctrl = [(i, int(ir[i][1][0])) for i in skel if len(ir[i][1]) == 2]
    side = {}
    for i in others:
        ws = set(int(q) for q in ir[i][1])
        pre = any(j < i and c in ws for j, c in ctrl)
        post = any(j > i and c in ws for j, c in ctrl)
        if not pre:
            side[i] = "b"
        elif not post:
            side[i] = "a"
        else:
            return None
    changed = True
    while changed:
        changed = False
        for i in others:
            if side[i] != "a":
                continue
            wi = set(int(q) for q in ir[i][1])
            for j in others:
                if j > i and side[j] == "b" and wi & set(int(q) for q in ir[j][1]):
                    ws = set(int(q) for q in ir[j][1])
                    if any(k > j and c in ws for k, c in ctrl):
                        return None
                    side[j] = "a"
                    changed = True
    before = [ir[i] for i in others if side[i] == "b"]
    after = [ir[i] for i in others if side[i] == "a"]
    return before, after


def canonicalise(ir):
    """Rewrite every loose block window as (gates moved before) + p(-pi/4) h + canonical 18-gate block + h p(pi/4) +
    (gates moved after) (+ gphase), when the whole window is exactly that operator (local check on the window's
    wires, at most CANON_MAXW).  Returns (ir, count)."""
    bl = blocks_loose(ir)
    repl = {}
    for b in bl:
        t = b["t"]
        sp = _split_window(ir, b)
        if sp is None:
            continue
        before, after = sp
        win = ir[b["first"]:b["last"] + 1]
        W = wires_of(win)
        if len(W) > CANON_MAXW:
            continue
        A = local_unitary(win, W)
        for inv in (False, True):
            canon = [("p", [t], -Q4), ("h", [t], None)] + block(b["c"], b["a"], b["b"], t, inv) + \
                    [("h", [t], None), ("p", [t], Q4)]
            new = list(before) + canon + list(after)
            ph = _phase_match(local_unitary(new, W), A)
            if ph is not None:
                if abs(ph) > 1e-12:
                    new.append(("gphase", [], ph))
                repl[b["first"]] = (b["last"] + 1, new)
                break
    out, pos = [], 0
    while pos < len(ir):
        if pos in repl:
            end, g = repl[pos]
            out.extend(g)
            pos = end
        else:
            out.append(ir[pos])
            pos += 1
    return out, len(repl)


def _is_const_cliffT(g):
    nm, qs, p = g
    if nm in ("h", "x"):
        return True
    if nm in ("p", "rz"):
        r = float(p) / Q4
        return abs(r - round(r)) < 1e-12
    return False


def _reduce_run(gates):
    """Delete contiguous sub-runs whose product is a global phase, shortest first, until none is left.  Returns
    (kept positions, phase)."""
    keep = list(range(len(gates)))
    gph = 0.0
    changed = True
    while changed:
        changed = False
        for L in range(2, len(keep) + 1):
            for s in range(0, len(keep) - L + 1):
                M = np.eye(2, dtype=complex)
                for i in keep[s:s + L]:
                    M = _g1(gates[i][0], gates[i][2]) @ M
                if abs(abs(M[0, 0]) - 1) < 1e-12 and abs(M[0, 1]) < 1e-12 and abs(M[1, 0]) < 1e-12 and \
                        abs(M[1, 1] - M[0, 0]) < 1e-12:
                    gph += float(np.angle(M[0, 0]))
                    keep = keep[:s] + keep[s + L:]
                    changed = True
                    break
            if changed:
                break
    return keep, gph


def drop_phase_runs(ir, wires):
    """On each wire of `wires`, inside every maximal run of consecutive one-qubit gates (h, x, p and rz by multiples
    of pi/4), delete the contiguous sub-runs whose product is a global phase; the phase goes into one gphase."""
    drop = set()
    gph = 0.0
    for t in wires:
        run = []

        def close(run):
            nonlocal gph
            if len(run) < 2:
                return
            keep, ph = _reduce_run([ir[i] for i in run])
            ks = set(keep)
            drop.update(i for k, i in enumerate(run) if k not in ks)
            gph += ph
        for i, g in enumerate(ir):
            if t not in [int(q) for q in g[1]]:
                continue
            if len(g[1]) == 1 and _is_const_cliffT(g):
                run.append(i)
            else:
                close(run)
                run = []
        close(run)
    out = [g for i, g in enumerate(ir) if i not in drop]
    if abs(gph) > 1e-12:
        out.append(("gphase", [], gph))
    return out


def _t_runs_product(gates, t):
    """Product (2x2, in circuit order) of the gates of `gates` on wire t, all of which must be constant one-qubit
    gates (h, x, p, rz by multiples of pi/4); None otherwise."""
    M = np.eye(2, dtype=complex)
    for g in gates:
        if t in [int(q) for q in g[1]]:
            if len(g[1]) != 1 or not _is_const_cliffT(g):
                return None
            M = _g1(g[0], g[2]) @ M
    return M


def _between_ok2(between, S):
    """As _between_ok, with every maximal run of consecutive one-qubit gates on an S wire taken as one gate: a run
    whose product is diagonal commutes with the S-diagonal phases, a run whose product is antidiagonal counts as one
    X on that wire."""
    cnt = {}
    runs = {}

    def close(w):
        r = runs.pop(w, None)
        if r is None:
            return True
        M = np.eye(2, dtype=complex)
        for g in r:
            if g[0] in ("ry", "rx", "unitary") and not (g[0] == "unitary"):
                return False
            M = _g1(g[0], g[2]) @ M
        if abs(M[0, 1]) < 1e-12 and abs(M[1, 0]) < 1e-12:
            return True
        if abs(M[0, 0]) < 1e-12 and abs(M[1, 1]) < 1e-12:
            cnt[w] = cnt.get(w, 0) + 1
            return True
        return False
    for g in between:
        qs = [int(q) for q in g[1]]
        if len(qs) == 1 and qs[0] in S and g[0] in ONEQ:
            runs.setdefault(qs[0], []).append(g)
            continue
        for w in qs:
            if w in S and not close(w):
                return False
        if g[0] == "gphase":
            continue
        if not _commutes_with_diag_on(g, S):
            return False
    for w in list(runs):
        if not close(w):
            return False
    return all(v % 2 == 0 for v in cnt.values())


def _split_mid(mid, CW):
    """Split a transition middle (gates off the flag wire) into (pre, core, post): a gate that touches no wire of CW
    moves in front of the region if no earlier core gate shares a wire with it, else behind it if no later core gate
    does; the moved gates keep their order and no two of them on a common wire swap.  None if that fails."""
    n = len(mid)
    ws = [set(int(q) for q in g[1]) for g in mid]
    core = [bool(ws[i] & CW) for i in range(n)]
    changed = True
    side = [None] * n
    while changed:
        changed = False
        for i in range(n):
            if core[i]:
                continue
            early = any(core[j] and ws[j] & ws[i] for j in range(i))
            late = any(core[j] and ws[j] & ws[i] for j in range(i + 1, n))
            if not early:
                sd = "b"
            elif not late:
                sd = "a"
            else:
                core[i] = True
                changed = True
                break
            side[i] = sd
        if changed:
            continue
        for i in range(n):
            if core[i] or side[i] != "a":
                continue
            for j in range(i + 1, n):
                if not core[j] and side[j] == "b" and ws[i] & ws[j]:
                    core[j] = True
                    changed = True
                    break
            if changed:
                break
    pre = [mid[i] for i in range(n) if not core[i] and side[i] == "b"]
    post = [mid[i] for i in range(n) if not core[i] and side[i] == "a"]
    cm = [mid[i] for i in range(n) if core[i]]
    return pre, cm, post


def _plan2(ir):
    blocks = find_blocks(ir)
    pairs = []
    owner = {}
    for i, b in enumerate(blocks):
        if b["inv"] or i in owner:
            continue
        nxt = [j for j in range(i + 1, len(blocks)) if blocks[j]["t"] == b["t"]]
        if not nxt:
            continue
        j = nxt[0]
        u = blocks[j]
        if not u["inv"] or set(_lits(u)) != set(_lits(b)) or u["c"] != b["c"]:
            continue
        S = set(_lits(b)) | {b["t"]}
        between = ir[b["pos"] + 18:u["pos"]]
        if not _between_ok2(between, S):
            continue
        owner[i] = owner[j] = len(pairs)
        pairs.append((i, j))
    trans = []
    for p, (i, j) in enumerate(pairs):
        u = blocks[j]
        t = int(u["t"])
        nxt = [k for k in range(j + 1, len(blocks)) if blocks[k]["t"] == u["t"]]
        if not nxt or nxt[0] not in owner:
            continue
        k = nxt[0]
        q = owner[k]
        if pairs[q][0] != k:
            continue
        between = ir[u["pos"] + 18:blocks[k]["pos"]]
        M = _t_runs_product(between, t)
        if M is None or abs(M[0, 1]) > 1e-12 or abs(M[1, 0]) > 1e-12 or abs(M[1, 1] - M[0, 0]) > 1e-12:
            continue
        tph = float(np.angle(M[0, 0]))
        mid = [g for g in between if t not in [int(x) for x in g[1]]]
        sp = _split_mid(mid, set(_lits(u)) | set(_lits(blocks[k])) | {t})
        if sp is None:
            continue
        pre, mid, post = sp
        if not all(g[0] in ("cx", "x") for g in mid):
            continue
        if len(set(wires_of(mid)) | set(_lits(u)) | set(_lits(blocks[k])) | {t}) > MAXW:
            continue
        rkey = (u["t"], _lits(u), _lits(blocks[k]),
                tuple((g[0], tuple(int(q) for q in g[1])) for g in mid))
        if rkey not in _REG:
            _REG[rkey] = {(ou, oc): gates for ou, oc, gates in region_options(u, blocks[k], mid)}
        opts = _REG[rkey]
        trans.append(dict(p=p, q=q, j=j, k=k, mid=mid, pre=pre, post=post, tph=tph, opts=opts,
                          base=12 + n2q(mid)))
    if not trans:
        return None
    nxt = {}
    prv = {}
    for k, tr in enumerate(trans):
        if tr["p"] in nxt or tr["q"] in prv:
            raise ValueError("transition graph is not a union of paths")
        nxt[tr["p"]] = k
        prv[tr["q"]] = k
    paths = []
    for start in sorted(set(nxt) - set(prv)):
        path = []
        p = start
        while p in nxt:
            path.append(nxt[p])
            p = trans[nxt[p]]["q"]
        f = {x: (0, [x]) for x in _lits(blocks[pairs[start][0]])}
        for k in path:
            tr = trans[k]
            nf = {}
            for y in _lits(blocks[pairs[tr["q"]][0]]):
                nf[y] = min(((f[x][0] + n2q(tr["opts"][(x, y)]), f[x][1] + [y]) for x in f), key=lambda c: c[0])
            f = nf
        cost, seq = min(f.values(), key=lambda c: c[0])
        if cost >= sum(trans[k]["base"] for k in path):
            continue
        prs = [start] + [trans[k]["q"] for k in path]
        paths.append((prs, [trans[k] for k in path], dict(zip(prs, seq))))
    if not paths:
        return None
    return blocks, pairs, paths


def _path_repl(blocks, pairs, path):
    prs, trans, o = path
    repl = {}
    newblock = {}
    for p in prs:
        i, j = pairs[p]
        b = blocks[i]
        oo = o[p]
        inner = [w for w in _lits(b) if w != oo]
        newblock[i] = block(oo, inner[0], inner[1], b["t"], inv=False)
        newblock[j] = block(oo, inner[0], inner[1], b["t"], inv=True)
    done = set()
    for tr in trans:
        j, k = tr["j"], tr["k"]
        gates = list(tr["pre"]) + list(tr["opts"][(o[tr["p"]], o[tr["q"]])]) + list(tr["post"])
        if abs(tr["tph"]) > 1e-12:
            gates.append(("gphase", [], tr["tph"]))
        repl[blocks[j]["pos"]] = (blocks[k]["pos"] + 18, gates)
        done.update((j, k))
    for i, g in newblock.items():
        if i not in done:
            repl[blocks[i]["pos"]] = (blocks[i]["pos"] + 18, g)
    lo = blocks[pairs[prs[0]][0]]["pos"]
    hi = blocks[pairs[prs[-1]][1]]["pos"] + 18
    return repl, lo, hi


def _splice(ir, repl, lo=0, hi=None):
    hi = len(ir) if hi is None else hi
    out = []
    pos = lo
    while pos < hi:
        if pos in repl:
            end, g = repl[pos]
            out.extend((nm, list(qs), p) for nm, qs, p in g)
            pos = end
        else:
            out.append(ir[pos])
            pos += 1
    return out


VER_MAXW = 16


def _apply_state(psi, gates, pos):
    n = psi.ndim
    for nm, qs, p in gates:
        if nm == "gphase":
            psi = psi * np.exp(1j * p)
            continue
        if len(qs) == 2:
            c, t = pos[int(qs[0])], pos[int(qs[1])]
            psi = np.moveaxis(psi, (c, t), (0, 1)).copy()
            if nm == "cx":
                psi[1] = psi[1][::-1].copy()
            elif nm == "cz":
                psi[1, 1] *= -1
            elif nm == "cp":
                psi[1, 1] *= np.exp(1j * p)
            elif nm == "rzz":
                psi[0, 0] *= np.exp(-0.5j * p)
                psi[1, 1] *= np.exp(-0.5j * p)
                psi[0, 1] *= np.exp(0.5j * p)
                psi[1, 0] *= np.exp(0.5j * p)
            else:
                raise ValueError(nm)
            psi = np.moveaxis(psi, (0, 1), (c, t))
            continue
        a = pos[int(qs[0])]
        psi = np.moveaxis(np.tensordot(_g1(nm, p), psi, axes=([1], [a])), 0, a)
    return psi


def same_on_random_states(old, new, nvec=2):
    """old and new act identically up to one global phase (checked on nvec seeded random states of their wires)."""
    W = sorted(set(wires_of(old)) | set(wires_of(new)))
    if len(W) > VER_MAXW:
        return False
    pos = {w: k for k, w in enumerate(W)}
    rng = np.random.default_rng(20261206)
    ph = None
    for _ in range(nvec):
        v = rng.normal(size=[2] * len(W)) + 1j * rng.normal(size=[2] * len(W))
        v /= np.linalg.norm(v)
        x = _apply_state(v, old, pos)
        y = _apply_state(v, new, pos)
        ov = np.vdot(y, x)
        if abs(abs(ov) - 1) > 1e-9:
            return False
        if ph is None:
            ph = ov
        elif abs(ov - ph) > 1e-9:
            return False
        if np.linalg.norm(x - ov * y) > 1e-9:
            return False
    return True


def _apply2(ir, plan):
    """Apply every path whose window (first to last block of its pairs) is verified old == new on random states of
    the window's wires; returns (ir, number of paths applied)."""
    blocks, pairs, paths = plan
    repl = {}
    napp = 0
    for path in paths:
        r, lo, hi = _path_repl(blocks, pairs, path)
        if same_on_random_states(ir[lo:hi], _splice(ir, r, lo, hi)):
            repl.update(r)
            napp += 1
    return _splice(ir, repl), napp


def rewrite(ir, ctx):
    ir = [(g[0], list(g[1]), g[2]) for g in ir]
    base = n2q(ir)
    cir, nb = canonicalise(ir)
    if nb == 0:
        return ir
    plan = _plan2(cir)
    if plan is None:
        return ir
    new, napp = _apply2(cir, plan)
    if napp == 0:
        return ir
    flags = sorted(set(b["t"] for b in plan[0]))
    new = drop_phase_runs(new, flags)
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(new))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    if n2q(g) >= base:
        return ir
    return g
