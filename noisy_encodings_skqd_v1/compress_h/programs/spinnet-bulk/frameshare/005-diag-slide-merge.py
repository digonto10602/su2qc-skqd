"""F3 frameshare, fifth move: share one phase frame per wire across term seams -- every one-qubit Z-diagonal gate slides
back through the Z-diagonal uses of its wire (cx controls, cz / cp / rzz, other phases) and through x gates, and merges
into the earliest phase gate it reaches; then the support-safe commutation schedule of finish-004 for two-qubit depth.

SUMMARY: a pass on the best circuit of each case: (i) on each wire, every one-qubit Z-diagonal gate (p, rz, s, sdg) slides back to the earliest Z-diagonal one-qubit gate it reaches through gates that act on that wire through {I, Z} only (cx controls, cz, cp, rzz, phases) or as x (angle sign flipped, phase e^{i a} to the global phase) and merges into it as one p (rz(a) = e^{-i a/2} p(a)); (ii) two cz / cp or two rzz on one pair whose wires see only {I, Z} uses in between merge (cz cz cancels); (iii) x . x on one wire with only {I, X} uses in between cancels; (iv) the list is re-ordered by finish-004's list schedule on the commutation DAG with the non-monomial one-qubit gates (h, ry, rx, unitary) kept in parent order (code copied from compress_h/programs/spinnet-bulk/finish/004-commute-depth-schedule.py, names prefixed _f4_), kept only if the key falls, and gphase(0) pads put every matched non-monomial gate back at its parent list index; all decisions read gate names and wires only.
WHY: every step is an operator identity on all inputs for all angles up to a global phase -- a phase on a wire commutes with every gate that is diagonal on that wire (cx_comm_diagonal_of_indep, RZZ_comm, kron_disjoint_comm), X p(a) = e^{i a} p(-a) X (xt_zd_anticomm), cz cz = 1 and rzz(a) rzz(b) = rzz(a + b) (CZ_mul_CZ, RZZ_mul_RZZ), x commutes with a cx target (cx_comm_flip_target, xt_mul_xt), and the schedule only exchanges gates whose actions on every shared wire lie both in {I, Z} or both in {I, X}; merged parameters are sums of the parent's affine parameters, so the list is one gate list for all angle sets and affine in them.
DISCOVERY: the best spinnet circuits after round 4 still hold adjacent rz . p pairs on one wire in every 3-valent vertex cone of the continued H3 hops (rz(-+pi/12) next to p(+-pi/4) on the vertex bit; 8 per flagged hop, 16 in 2x4 hop3) that the finish passes' same-name merges leave, since rz(a) = e^{-i a/2} p(a): 2x3 hop0 90 -> 82, HD layer 485 -> 444 (36 of the 41 merges are such pairs, 5 slide through cx controls, one 581 list positions back on wire 7), HPD 660 -> 629, two-layer HD 970 -> 881, HPD 1320 -> 1251; 2x4 HD 784 -> 715, HPD 1164 -> 1101, two-layer HD 1568 -> 1424, HPD 2328 -> 2194; no two-qubit gate changes and the simulated support cannot change (diagonal moves only); hop1 / hop6 (2x3), hop1 / hop9 (2x4), hop5 / hop8 and the plaquette circuits hold none.
DISCOVERY: no 3-wire window at the hop seams of 2x3 hop0>hop1 (rccx flag compute on (3,4,13), the v7-v9 and v7-v8 vertex Givens on (0,7,9), (1,2,8), (2,7,8); reachable local input support of dimension 4-7 of 8) has a circuit with one CX fewer on that support (best residual 0.30-0.76 over every 2-CX skeleton with free one-qubit gates, BFGS, 4 restarts), so the H3 hop seams are tight at three wires and a seam gain needs 4+ wires.
DISCOVERY: finish-004's support-safe schedule had never run on termresynth-004's circuits; with it their two-qubit depth falls at equal counts (2x3 HD layer 183 -> 174, HPD 258 -> 246, two-layer HD 365 -> 346, HPD 516 -> 491; 2x4 HPD 427 -> 401, two-layer HPD 853 -> 798).
"""
FAMILY = "frameshare"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["cx_comm_diagonal_of_indep", "RZZ_comm", "kron_disjoint_comm", "xt_zd_anticomm", "CZ_mul_CZ", "RZZ_mul_RZZ",
         "cx_comm_flip_target", "xt_mul_xt", "cx_comm_cx", "diag_comm_xt", "xt_comm_zd", "exp_phase_unit"]

import math

import numpy as np

PI = math.pi
TWO_Q = ("cx", "cz", "cp", "rzz")
_ZD = {"p": None, "rz": None, "s": PI / 2, "sdg": -PI / 2, "z": PI}
_D2 = ("cz", "cp", "rzz")


# ================================================================================================ slide merges (new in 005)
def _use(g):
    """How a gate acts on each of its wires: 'd' through {I, Z}, 'x' through {I, X}, 'f' otherwise."""
    n, qs, _ = g
    if n == "cx":
        return {qs[0]: "d", qs[1]: "x"}
    if n in _D2 or n in _ZD:
        return {q: "d" for q in qs}
    if n in ("x", "rx"):
        return {q: "x" for q in qs}
    return {q: "f" for q in qs}


def _za(g):
    c = _ZD[g[0]]
    return float(g[2]) if c is None else float(c)


def _pad():
    return ["gphase", [], 0.0]


def _diag1(out):
    """In place on a list of [name, wires, param]; removed gates become gphase pads (list indices kept)."""
    gph = 0.0
    pend = {}                                       # wire -> (index of the anchor phase gate, sign)
    changed = False
    for j in range(len(out)):
        n, qs, _ = out[j]
        if not qs:
            continue
        if len(qs) == 1 and n in _ZD:
            w = qs[0]
            if w in pend:
                i, s = pend[w]
                if out[i][0] == "rz":
                    gph -= float(out[i][2]) / 2
                if out[i][0] != "p":
                    out[i] = ["p", [w], _za(out[i])]
                a = _za(out[j])
                if n == "rz":
                    gph -= a / 2
                out[i][2] = float(out[i][2]) + s * a
                if s < 0:
                    gph += a                        # p(a) after x = e^{i a} p(-a) before x
                out[j] = _pad()
                changed = True
            else:
                pend[w] = (j, 1)
            continue
        if len(qs) == 1 and n == "x":
            w = qs[0]
            if w in pend:
                pend[w] = (pend[w][0], -pend[w][1])
            continue
        for w, u in _use(out[j]).items():
            if u != "d":
                pend.pop(w, None)
    return gph, changed


def _diag2(out):
    last, on = {}, {}
    changed = False
    for j in range(len(out)):
        n, qs, _ = out[j]
        if not qs:
            continue
        if n in _D2:
            pr = tuple(sorted(qs))
            i = last.get(pr)
            if i is not None:
                na = out[i][0]
                if na == "cz" and n == "cz":
                    out[i], out[j] = _pad(), _pad()
                    del last[pr]
                    changed = True
                    continue
                if na in ("cz", "cp") and n in ("cz", "cp"):
                    va = PI if na == "cz" else float(out[i][2])
                    vb = PI if n == "cz" else float(out[j][2])
                    out[i] = ["cp", list(out[i][1]), va + vb]
                    out[j] = _pad()
                    changed = True
                    continue
                if na == "rzz" and n == "rzz":
                    out[i] = ["rzz", list(out[i][1]), float(out[i][2]) + float(out[j][2])]
                    out[j] = _pad()
                    changed = True
                    continue
            last[pr] = j
            for q in qs:
                on.setdefault(q, set()).add(pr)
            continue
        for w, u in _use(out[j]).items():
            if u != "d":
                for pr in on.pop(w, set()):
                    last.pop(pr, None)
    return changed


def _xcancel(out):
    pend = {}
    changed = False
    for j in range(len(out)):
        n, qs, _ = out[j]
        if not qs:
            continue
        if n == "x":
            w = qs[0]
            if w in pend:
                out[pend.pop(w)] = _pad()
                out[j] = _pad()
                changed = True
            else:
                pend[w] = j
            continue
        for w, u in _use(out[j]).items():
            if u != "x":
                pend.pop(w, None)
    return changed


def slide_merge(ir):
    """Same list length as ir (removed gates are gphase pads); the collected global phase sits in one pad at the end."""
    out = [[n, list(q), p] for n, q, p in ir]
    gph = 0.0
    for _ in range(12):
        ch = _xcancel(out)
        ch |= _diag2(out)
        ph, c1 = _diag1(out)
        gph += ph
        if not (ch or c1):
            break
    res = [(n, q, p) for n, q, p in out]
    if gph != 0.0:
        res.append(("gphase", [], gph))
    return res


# ================================================================================================ finish-004 depth schedule
# (copied from compress_h/programs/spinnet-bulk/finish/004-commute-depth-schedule.py, names prefixed _f4_)
def _f4_key(g):
    level, d2, n1, n2 = {}, 0, 0, 0
    for nm, qs, _ in g:
        if nm in TWO_Q:
            n2 += 1
            lv = max(level.get(qs[0], 0), level.get(qs[1], 0)) + 1
            level[qs[0]] = level[qs[1]] = lv
            d2 = max(d2, lv)
        elif len(qs) == 1 and nm != "gphase":
            n1 += 1
    return (n2, d2, n1)


def _f4_tok(g):
    return (g[0], tuple(int(q) for q in g[1]))


def _f4_lcs_run(a, b):
    n, m = len(a), len(b)
    L = np.zeros((n + 1, m + 1), dtype=np.int32)
    for i in range(n - 1, -1, -1):
        ai = a[i]
        Li, Li1 = L[i], L[i + 1]
        for j in range(m - 1, -1, -1):
            Li[j] = Li1[j + 1] + 1 if ai == b[j] else max(Li1[j], Li[j + 1])
    out, i, j = [], 0, 0
    while i < n and j < m:
        if a[i] == b[j]:
            out.append((i, j))
            i += 1
            j += 1
        elif L[i + 1][j] >= L[i][j + 1]:
            i += 1
        else:
            j += 1
    return out


def _f4_align_pad(parent, out, kinds):
    """Free gphase(0) gates so that every gate of `out` of the given kinds matched (LCS on (name, wires)) to one of
    the parent sits at the parent's list index when it would otherwise come earlier (prune alignment of the X1
    simulator, finish-003 / finish-004)."""
    pi = [i for i, g in enumerate(parent) if g[0] in kinds]
    oi = [i for i, g in enumerate(out) if g[0] in kinds]
    pairs = _f4_lcs_run([_f4_tok(parent[i]) for i in pi], [_f4_tok(out[i]) for i in oi])
    target = {oi[j]: pi[i] for i, j in pairs}
    res = []
    for k, g in enumerate(out):
        if k in target:
            while len(res) < target[k]:
                res.append(("gphase", [], 0.0))
        res.append(g)
    return res


_F4_ZT1 = ("rz", "p", "s", "sdg")
_F4_XT1 = ("x", "rx")
_F4_BRANCH = ("h", "ry", "rx", "unitary")       # one-qubit gates that are not monomial (support guard)


def _f4_wire_types(g):
    nm, qs, _ = g
    if nm == "cx":
        return ((qs[0], "Z"), (qs[1], "X"))
    if nm in ("cz", "cp", "rzz"):
        return ((qs[0], "Z"), (qs[1], "Z"))
    if len(qs) == 1:
        return ((qs[0], "Z" if nm in _F4_ZT1 else ("X" if nm in _F4_XT1 else "O")),)
    return tuple((q, "O") for q in qs)


def _f4_dag(ir):
    preds = [set() for _ in ir]
    runs = {}
    for i, g in enumerate(ir):
        for w, t in _f4_wire_types(g):
            r = runs.get(w)
            if r is None:
                runs[w] = [t, [i], []]
                continue
            rt, cur, prev = r
            if t != "O" and rt == t:
                cur.append(i)
                preds[i].update(prev)
            else:
                preds[i].update(cur)
                runs[w] = [t, [i], cur]
    return preds


def _f4_schedule(ir, mode):
    n = len(ir)
    preds = _f4_dag(ir)
    last = None
    for i, g in enumerate(ir):
        if g[0] in _F4_BRANCH:
            if last is not None:
                preds[i].add(last)
            last = i
    is2 = [g[0] in TWO_Q for g in ir]
    succs = [[] for _ in range(n)]
    for i in range(n):
        for p in preds[i]:
            succs[p].append(i)
    tail = [0] * n
    for i in range(n - 1, -1, -1):
        m = 0
        for s in succs[i]:
            if tail[s] > m:
                m = tail[s]
        tail[i] = m + (1 if is2[i] else 0)
    near2 = [None] * n
    for i in range(n):
        s = set()
        for p in preds[i]:
            if is2[p]:
                s.add(p)
            else:
                s |= near2[p]
        near2[i] = s
    wait = [len(near2[i]) if is2[i] else 0 for i in range(n)]
    users = [[] for _ in range(n)]
    for i in range(n):
        if is2[i]:
            for p in near2[i]:
                users[p].append(i)
    done = [False] * n
    out = []
    level = {}

    def emit(i):
        stack = [(i, False)]
        while stack:
            j, ready = stack.pop()
            if done[j]:
                continue
            if ready:
                done[j] = True
                out.append(ir[j])
                continue
            stack.append((j, True))
            for p in sorted(preds[j], reverse=True):
                if not done[p]:
                    stack.append((p, False))

    avail = [i for i in range(n) if is2[i] and wait[i] == 0]
    while avail:
        best, bk = None, None
        for i in avail:
            a, b = ir[i][1]
            st = max(level.get(a, 0), level.get(b, 0)) + 1
            k = (st, -tail[i], i) if mode == "asap" else (st - tail[i], st, i)
            if bk is None or k < bk:
                best, bk = i, k
        avail.remove(best)
        emit(best)
        a, b = ir[best][1]
        lv = max(level.get(a, 0), level.get(b, 0)) + 1
        level[a] = level[b] = lv
        for u in users[best]:
            wait[u] -= 1
            if wait[u] == 0:
                avail.append(u)
    for i in range(n):
        if not done[i]:
            emit(i)
    if len(out) != n or not all(done):
        return list(ir)
    return out


def _f4_depth_schedule(ir):
    best = list(ir)
    for _ in range(6):
        cands = [best]
        for mode in ("asap", "crit"):
            cands.append(_f4_schedule(best, mode))
            cands.append(_f4_schedule(best[::-1], mode)[::-1])
        nxt = min(cands, key=_f4_key)
        if _f4_key(nxt) >= _f4_key(best):
            break
        best = nxt
    return best


# ================================================================================================ the pass
def _strip_gphase(g):
    out, ph, n = [], 0.0, 0
    for x in g:
        if x[0] == "gphase" or len(x[1]) == 0:
            ph += float(x[2]) if x[2] is not None else 0.0
            n += 1
        else:
            out.append(x)
    return out, ph, n


def rewrite(ir, ctx):
    g0 = [(nm, [int(q) for q in qs], p) for nm, qs, p in ir]
    g1 = slide_merge(g0)                              # same indices as g0 (+ one trailing gphase)
    b1, ph1, _ = _strip_gphase(g1)
    s1 = _f4_depth_schedule(b1)
    if _f4_key(s1) < _f4_key(b1):
        out = _f4_align_pad(g0, s1, _F4_BRANCH)
        out.append(("gphase", [], ph1))
    else:
        out = g1
    if _f4_key(out) >= _f4_key(g0):
        return g0
    return out
