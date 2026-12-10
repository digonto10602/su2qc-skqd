"""F1 finish, round 4: two-qubit depth by commutation-aware list scheduling with a short lookahead.

SUMMARY: a pass on the best circuit of each case that keeps every gate and re-orders them only: it builds the dependence graph of the gate list (two gates depend iff they share a wire on which their actions are not both Z-type, both X-type or both Y-type, cx = Z on the control and X on the target, cz / cp / rzz / p / rz = Z, x / rx = X, ry = Y, h and general constant unitaries depend on everything on their wire), lays the two-qubit gates out in layers by list scheduling (priority = longest remaining two-qubit path, a gate may run at most 4 two-qubit gates ahead of its original rank), places every one-qubit gate in the slot next to the two-qubit gate it sat beside on its wire, and keeps the result only if the two-qubit depth falls and an independent per-wire inversion check passes.
WHY: every pair of gates whose order changes shares no wire or acts on each shared wire through operators from one commuting family (functions of Z, of X or of Y on that wire), so the two gates commute and the re-ordered list is the same operator for every angle; the order is computed from gate names, wires and constant matrices only, never from an angle.
DISCOVERY: on the round-3 best circuits unrestricted commutation scheduling lowers the two-qubit depth of 44 of 61 cases with no count change (2x3 HPD layer 576 -> 554, 2x4 HPD layer 886 -> 868, 2x4 two-layer HPD 1769 -> 1727), but it raises the X1 simulator support 1.5x at 2x3 and 2.5x at 2x4 (2x4 HPD layer, 64 columns: 8.67M -> 21.65M amplitudes, 1.10 -> 2.43 GB), because hop blocks whose Ry walks ran one after the other start to overlap.
DISCOVERY: a lookahead of 4 two-qubit gates (a gate may not run ahead of the 4th not-yet-placed gate in original order) keeps most of the gain, 40 of 61 cases (2x3 HPD layer 555, 2x3 two-layer HPD 1149 -> 1120, 2x4 HPD layer 872, 2x4 two-layer HPD 1745), at the parent's peak support (2x4 HPD layer, 32 columns: 8.67M -> 6.95M) but about 1.7x the simulation time (36.5 -> 62.6 s); chaining all h/ry/rx gates in original order instead keeps the support too but gives only 886 -> 884.
"""
FAMILY = "finish"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["kron_disjoint_comm", "cx_comm_cx", "cx_comm_diagonal_of_indep", "cx_comm_flip_target",
         "cx_comm_lincomb_flip_target", "diag_cx_invariant", "RZZ_comm", "exp_comm_indep_angles"]

import heapq

import numpy as np

TWO_Q = ("cx", "cz", "cp", "rzz")
LOOKAHEAD = 4
_CACHE = {}


# ================================================================================================ wire actions
def _unitary_type(par):
    u = np.asarray(par, dtype=complex).reshape(2, 2)
    if u[0, 1] == 0 and u[1, 0] == 0:
        return "Z"
    if u[0, 0] == u[1, 1] and u[0, 1] == u[1, 0]:
        return "X"
    return "G"


def _wire_types(g):
    """{wire: action type} with type Z (function of Z), X (function of X), Y (function of Y) or G (general)."""
    nm, qs, par = g
    qs = list(qs)
    if nm == "cx":
        return {qs[0]: "Z", qs[1]: "X"}
    if nm in ("cz", "cp", "rzz"):
        return {qs[0]: "Z", qs[1]: "Z"}
    if nm in ("p", "rz", "s", "sdg"):
        return {qs[0]: "Z"}
    if nm in ("x", "rx"):
        return {qs[0]: "X"}
    if nm == "ry":
        return {qs[0]: "Y"}
    if nm == "unitary" and len(qs) == 1:
        return {qs[0]: _unitary_type(par)}
    return {q: "G" for q in qs}


def _commute(ta, tb):
    for w, t in ta.items():
        u = tb.get(w)
        if u is not None and (t != u or t == "G"):
            return False
    return True


# ================================================================================================ dependence graph
def _build_dag(types):
    """preds[j] = a set of earlier gates that j depends on, whose transitive closure is every dependent earlier gate."""
    n = len(types)
    perwire = {}
    preds = [set() for _ in range(n)]
    for j in range(n):
        tj = types[j]
        for w, t in tj.items():
            lst = perwire.setdefault(w, [])
            mode = None
            for i in reversed(lst):
                ti = types[i]
                u = ti[w]
                if mode is None:
                    if u == t and t != "G":
                        if not _commute(ti, tj):
                            preds[j].add(i)
                        continue
                    preds[j].add(i)
                    if u == "G":
                        break
                    mode = u
                else:
                    # every gate before the first dependent gate i (type mode on w) whose type differs from
                    # mode depends on i, so it precedes j transitively; gates of type mode differ from t (or t
                    # is G) and depend on j directly
                    if u == mode:
                        preds[j].add(i)
                        continue
                    break
            lst.append(j)
    return preds


# ================================================================================================ schedule
def _schedule(ir, types, D):
    n = len(ir)
    preds = _build_dag(types)
    succs = [[] for _ in range(n)]
    for j in range(n):
        for i in preds[j]:
            succs[i].append(j)
    is2 = [ir[k][0] in TWO_Q for k in range(n)]
    cp = [0] * n
    for k in range(n - 1, -1, -1):
        m = 0
        for s in succs[k]:
            if cp[s] > m:
                m = cp[s]
        cp[k] = m + (1 if is2[k] else 0)
    rank2, c2 = [0] * n, 0
    for k in range(n):
        if is2[k]:
            rank2[k] = c2
            c2 += 1
    npred = [len(p) for p in preds]
    layer_of = [-1] * n
    ready2, stack1 = [], []

    def release(k):
        for s in succs[k]:
            npred[s] -= 1
            if npred[s] == 0:
                if is2[s]:
                    heapq.heappush(ready2, (-cp[s], s))
                else:
                    stack1.append(s)

    for k in range(n):
        if npred[k] == 0:
            if is2[k]:
                heapq.heappush(ready2, (-cp[k], k))
            else:
                stack1.append(k)
    t, ndone, n2done = 0, 0, 0
    while ndone < n:
        while stack1:
            ndone += 1
            release(stack1.pop())
        if not ready2:
            if ndone < n and not stack1:
                return None                      # cannot happen for an acyclic graph
            continue
        used, layer, skipped = set(), [], []
        while ready2:
            item = heapq.heappop(ready2)
            k = item[1]
            a, b = ir[k][1]
            if a in used or b in used or (layer and rank2[k] > n2done + D):
                skipped.append(item)
                continue
            used.add(a)
            used.add(b)
            layer.append(k)
        for it in skipped:
            heapq.heappush(ready2, it)
        n2done += len(layer)
        for k in layer:
            layer_of[k] = t
            ndone += 1
        for k in layer:
            release(k)
        t += 1
    L = t
    # one-qubit gates: slot s = after the two-qubit layer s-1, before layer s; nearest original two-qubit neighbour
    latest = [L] * n
    for k in range(n - 1, -1, -1):
        if is2[k]:
            continue
        lt = L
        for s in succs[k]:
            lt = min(lt, layer_of[s] if is2[s] else latest[s])
        latest[k] = lt
    prev2, nxt2, last = [None] * n, [None] * n, {}
    for k in range(n):
        if is2[k]:
            for q in ir[k][1]:
                last[q] = k
        else:
            prev2[k] = last.get(ir[k][1][0])
    last = {}
    for k in range(n - 1, -1, -1):
        if is2[k]:
            for q in ir[k][1]:
                last[q] = k
        else:
            nxt2[k] = last.get(ir[k][1][0])
    slot = [0] * n
    for k in range(n):
        if is2[k]:
            continue
        e = 0
        for p in preds[k]:
            e = max(e, layer_of[p] + 1 if is2[p] else slot[p])
        a, b = prev2[k], nxt2[k]
        if a is None and b is None:
            want = e
        elif b is None or (a is not None and (k - a) <= (b - k)):
            want = layer_of[a] + 1
        else:
            want = layer_of[b]
        slot[k] = min(max(want, e), latest[k])
    return sorted(range(n), key=lambda k: ((layer_of[k], 1, k) if is2[k] else (slot[k], 0, k)))


def _depth2(ir):
    level, d = {}, 0
    for nm, qs, _ in ir:
        if nm in TWO_Q:
            a, b = qs
            lv = max(level.get(a, 0), level.get(b, 0)) + 1
            level[a] = level[b] = lv
            d = max(d, lv)
    return d


def _check(order, types):
    """Independent check: a permutation, and every same-wire pair whose order flipped commutes."""
    n = len(types)
    if sorted(order) != list(range(n)):
        return False
    pos = np.empty(n, dtype=np.int64)
    pos[np.asarray(order, dtype=np.int64)] = np.arange(n)
    perwire = {}
    for k in range(n):
        for w in types[k]:
            perwire.setdefault(w, []).append(k)
    for w, lst in perwire.items():
        idx = np.asarray(lst, dtype=np.int64)
        p = pos[idx]
        inv = np.argwhere(np.triu(p[:, None] > p[None, :], 1))
        for a, b in inv:
            if not _commute(types[lst[a]], types[lst[b]]):
                return False
    return True


# ================================================================================================ pass
def rewrite(ir, ctx):
    ir = [(g[0], list(g[1]), g[2]) for g in ir]
    body = [g for g in ir if len(g[1]) > 0]
    zero = [g for g in ir if len(g[1]) == 0]          # gphase: a scalar, carried to the end unchanged
    if not body:
        return ir
    types = [_wire_types(g) for g in body]
    key = tuple((g[0], tuple(g[1]), "".join(types[k][q] for q in g[1])) for k, g in enumerate(body))
    if key not in _CACHE:
        order = None
        try:
            cand = _schedule(body, types, LOOKAHEAD)
        except (ValueError, IndexError, KeyError):
            cand = None
        if cand is not None and _check(cand, types):
            if _depth2([body[k] for k in cand]) < _depth2(body):
                order = cand
        _CACHE[key] = order
    order = _CACHE[key]
    if order is None:
        return ir
    return [body[k] for k in order] + zero
