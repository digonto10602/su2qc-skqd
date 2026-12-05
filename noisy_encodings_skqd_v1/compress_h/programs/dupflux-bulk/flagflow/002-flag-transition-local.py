"""F7 flagflow, second move: the round-1 flag transition (001) with a per-path choice of the outer literals.

SUMMARY: pass over the parent circuit: every adjacent pair "uncompute relative-phase 3-control AND on flag wire t, CX/X-only middle avoiding t, recompute a different AND on t" is rebuilt with both ANDs' outer literal (the control of their H-T-CX-Tdg-H halves) chosen so that the halves commute through the middle and cancel, the two diagonal cores and the middle re-synthesised as one exact CX+phase circuit (cached per region, angle-independent), the literal choices minimised exactly by dynamic programming along each chain of transitions on one flag wire instead of 001's product over all pairs of the case; then pp2.
WHY: a 3-control relative-phase AND is X_t^f times a phase diagonal on its own wires, so re-choosing its outer literal multiplies compute and uncompute by the same diagonal, which commutes with everything between them (checked structurally) and cancels (relphase_cancel); in a transition A(o) A(o) = 1 once the constant middle commutes with A(o), and the remaining CX+phase circuit is replaced by one with the same phase polynomial and affine map, each replacement checked as an exact identity on its local wires (global phase emitted as gphase), so the pass is the same operator at every angle.
DISCOVERY: the round-1 timeout of 001 was its literal selection, a product over 3^(pairs in transitions): 3^12 (3.6 s per build) in one 2x3 or 2x4 layer and 3^24 in a 2x4 two-layer case, which never finishes; the transitions form disjoint paths (one per flag chain), so a dynamic program per path gives the same optimum in milliseconds.
DISCOVERY: on the round-1 best circuits the transition still saves exactly 5 two-qubit gates per cb1 hop (2x3 hop0, hop4, hop5; 2x4 hop0, hop3, hop4, hop5, hop7, hop8): the frameshare carry and the diagfold placement leave the 18-gate AND blocks and their CX-only middles intact.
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


def _between_ok(between, S):
    """Every gate commutes with all phases diagonal on S, except X gates on S wires, which come in pairs per wire:
    then the middle is a product of X-string conjugates of S-diagonal-commuting gates times the identity X-string."""
    cnt = {}
    for g in between:
        if g[0] == "x" and int(g[1][0]) in S:
            cnt[int(g[1][0])] = cnt.get(int(g[1][0]), 0) + 1
        elif not _commutes_with_diag_on(g, S):
            return False
    return all(v % 2 == 0 for v in cnt.values())


def _lits(b):
    return (b["c"], b["a"], b["b"])


def _plan(ir):
    blocks = find_blocks(ir)
    # compute/uncompute pairs: a compute block and the next block on the same flag wire, its exact inverse up to the
    # literal set, with everything between commuting with phases diagonal on the AND's wires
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
        if not _between_ok(between, S):
            continue
        owner[i] = owner[j] = len(pairs)
        pairs.append((i, j))
    # transitions: uncompute block of one pair, CX/X-only middle avoiding t, compute block of the next pair
    trans = []
    for p, (i, j) in enumerate(pairs):
        u = blocks[j]
        nxt = [k for k in range(j + 1, len(blocks)) if blocks[k]["t"] == u["t"]]
        if not nxt or nxt[0] not in owner:
            continue
        k = nxt[0]
        q = owner[k]
        if pairs[q][0] != k:
            continue
        mid = ir[u["pos"] + 18:blocks[k]["pos"]]
        if not all(g[0] in ("cx", "x") for g in mid):
            continue
        if any(int(u["t"]) in [int(x) for x in g[1]] for g in mid):
            continue
        if len(set(wires_of(mid)) | set(_lits(u)) | set(_lits(blocks[k])) | {u["t"]}) > MAXW:
            continue
        rkey = (u["t"], _lits(u), _lits(blocks[k]),
                tuple((g[0], tuple(int(q) for q in g[1])) for g in mid))
        if rkey not in _REG:
            _REG[rkey] = {(ou, oc): gates for ou, oc, gates in region_options(u, blocks[k], mid)}
        opts = _REG[rkey]
        trans.append(dict(p=p, q=q, j=j, k=k, mid=mid, opts=opts, base=12 + n2q(mid)))
    if not trans:
        return None
    # choose one outer literal per pair, minimising the total.  The transitions link a pair to the next pair on the
    # same flag wire, so they form disjoint directed paths over pairs; each path is minimised exactly by dynamic
    # programming over its pairs' literal choices (cost linear in the path length, never a product over all pairs)
    # and applied only if it beats the unchanged path.
    nxt = {}
    prv = {}
    for k, tr in enumerate(trans):
        if tr["p"] in nxt or tr["q"] in prv:
            raise ValueError("transition graph is not a union of paths")
        nxt[tr["p"]] = k
        prv[tr["q"]] = k
    o = {}
    keep = []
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
        o.update(zip(prs, seq))
        keep += path
    if not keep:
        return None
    trans = [trans[k] for k in sorted(keep)]
    return blocks, pairs, trans, o


def _apply(ir, plan):
    blocks, pairs, trans, o = plan
    repl = {}                                   # start index -> (end index, gates)
    newblock = {}
    for p, (i, j) in enumerate(pairs):
        if p not in o:
            continue
        b = blocks[i]
        oo = o[p]
        inner = [w for w in _lits(b) if w != oo]
        newblock[i] = block(oo, inner[0], inner[1], b["t"], inv=False)
        newblock[j] = block(oo, inner[0], inner[1], b["t"], inv=True)
    done = set()
    for tr in trans:
        j, k = tr["j"], tr["k"]
        gates = tr["opts"][(o[tr["p"]], o[tr["q"]])]
        repl[blocks[j]["pos"]] = (blocks[k]["pos"] + 18, gates)
        done.update((j, k))
    for i, g in newblock.items():
        if i not in done:
            repl[blocks[i]["pos"]] = (blocks[i]["pos"] + 18, g)
    out = []
    pos = 0
    n = len(ir)
    while pos < n:
        if pos in repl:
            end, g = repl[pos]
            out.extend((nm, list(qs), p) for nm, qs, p in g)
            pos = end
        else:
            out.append(ir[pos])
            pos += 1
    return out


def rewrite(ir, ctx):
    ir = [(g[0], list(g[1]), g[2]) for g in ir]
    plan = _plan(ir)
    if plan is not None:
        ir = _apply(ir, plan)
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(ir))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return g
