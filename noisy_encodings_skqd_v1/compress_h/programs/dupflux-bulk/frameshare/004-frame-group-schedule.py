"""F3 frameshare, fourth move: share each wire's commuting frame -- cancel and merge inside it, then re-schedule for depth.

SUMMARY: a pass on the best circuit of each case that types every gate on every wire it touches (Z: cx control, p, rz, cz, cp, rzz, diagonal unitary; X: cx target, x, rx, X-type unitary; Y: ry, Y-type unitary; anything else opaque), splits each wire's gate sequence into maximal runs of one type (the wire's commuting frames), cancels cx / cz / x pairs and merges cp / rzz / p / rz / rx / ry gates of one kind that share a frame on every wire they touch, then lowers the two-qubit depth by a deterministic list scheduler over the commutation order (non-diagonal one-qubit gates kept in parent order, forward and backward sweeps, three priority rules) and writes the result in the parent's order wherever the new per-wire order allows, so that the X1 simulator's support stays near the parent's; the parent is kept when no lower depth is found.
WHY: two gates that share a wire with the same type there (both diagonal, both X-type, both Y-type) commute and gates on disjoint wires commute, so any list that keeps, on every wire, the same sequence of frames with the same members is the same operator for every angle (checked at build: the per-wire frame sequences of input and output are compared and the input is returned if they differ), and gates of one kind that share a frame on every wire they touch meet through commuting gates only, where cx cx = cz cz = x x = 1 and equal-axis rotations add their (affine) parameters.
DISCOVERY: commutation-aware re-scheduling lowers the two-qubit depth of the round-3 best circuits by 1-4% at equal n_2q (2x3 HPD layer 576 -> 565, HD|HD 891 -> 875, HPD|HPD 1149 -> 1128; 2x4 HD layer 781 -> 773, HPD layer 886 -> 883, HPD|HPD 1769 -> 1756, HD|HD 1244 -> 1233), and frameshare 003's two-layer HPD outputs still hold same-frame cx / cz pairs (5 at 2x3, 13 at 2x4) and mergeable one-qubit rotations: 1561 -> 1551 and 2604 -> 2578 two-qubit gates.
DISCOVERY: an unconstrained depth schedule (2x3 HPD|HPD 1107, 2x4 HPD layer 867) raises the X1 simulator's peak support 1.6-3.6x although the exactly-pruned support is identical (27160 = 27160 on 64 columns of the 2x3 hop layer): rounding leftovers of recombining ry gates survive to the next 32-gate prune point and are doubled by every opening ry in between; keeping the non-diagonal one-qubit gates in parent order and writing the list in parent order where the per-wire order allows gives 0.84-1.23x at 2x3 and 0.84-1.17x on the heavy 2x4 layer units (2x4 hop-only layers 2.3-3.7x, from 0.27M).
DISCOVERY: the two-qubit level of every gate is fixed by its per-wire predecessors alone, so any linear extension of the per-wire order has the same depth_2q; the list order can therefore be chosen for the simulator (parent order first) without giving back depth.
"""
FAMILY = "frameshare"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["kron_disjoint_comm", "cx_comm_cx", "cx_comm_diagonal_of_indep", "cx_comm_flip_target", "cx_involutive",
         "RZZ_mul_RZZ", "RZZ_comm", "CZ_mul_CZ", "xt_mul_xt", "xt_comm_zd", "diag_cx_invariant"]

import heapq

import numpy as np

TWOQ = ("cx", "cz", "cp", "rzz")
TOL = 1e-13
PAIR_CANCEL = ("cx", "cz", "x")
MERGE_ADD = ("cp", "rzz", "p", "rz", "rx", "ry")
ITERS = 3
MODES = (0, 1, 2)
LAZY = True
WINDOW = 10 ** 9      # no window: the one-qubit chain and the parent-order linearisation bound the support
CHAIN1Q = True
LINEARIZE = True


# ------------------------------------------------------------------ wire types
def _wtypes(g):
    nm, qs, p = g
    if nm == "cx":
        return ((qs[0], "Z"), (qs[1], "X"))
    if nm in ("cz", "cp", "rzz"):
        return ((qs[0], "Z"), (qs[1], "Z"))
    if nm in ("p", "rz"):
        return ((qs[0], "Z"),)
    if nm in ("x", "rx"):
        return ((qs[0], "X"),)
    if nm == "ry":
        return ((qs[0], "Y"),)
    if nm == "unitary" and len(qs) == 1:
        m = np.asarray(p, complex)
        if abs(m[0, 1]) < TOL and abs(m[1, 0]) < TOL:
            return ((qs[0], "Z"),)
        if abs(m[0, 0] - m[1, 1]) < TOL and abs(m[0, 1] - m[1, 0]) < TOL:
            return ((qs[0], "X"),)
        if abs(m[0, 0] - m[1, 1]) < TOL and abs(m[0, 1] + m[1, 0]) < TOL:
            return ((qs[0], "Y"),)
    return tuple((q, "O") for q in qs)


def _frames(ir, types):
    """per gate: {wire: frame id}; per wire: list of (type, [gate indices]) frames in order."""
    fid = [dict() for _ in ir]
    seq = {}
    for i in range(len(ir)):
        for w, T in types[i]:
            s = seq.setdefault(w, [])
            if s and s[-1][0] == T and T != "O":
                s[-1][1].append(i)
            else:
                s.append((T, [i]))
            fid[i][w] = len(s) - 1
    return fid, seq


# ------------------------------------------------------------------ cancel / merge inside shared frames
def _merge_once(ir):
    types = [_wtypes(g) for g in ir]
    fid, _ = _frames(ir, types)
    groups = {}
    for i, g in enumerate(ir):
        nm, qs, _ = g
        if nm not in PAIR_CANCEL and nm not in MERGE_ADD:
            continue
        wires = tuple(qs) if nm == "cx" else tuple(sorted(qs))
        key = (nm, wires, tuple(fid[i][w] for w in wires))
        groups.setdefault(key, []).append(i)
    drop, repl, changed = set(), {}, False
    for key, mem in groups.items():
        if len(mem) < 2:
            continue
        nm = key[0]
        changed = True
        if nm in PAIR_CANCEL:
            keep = mem[0] if len(mem) % 2 else None
            drop.update(m for m in mem if m != keep)
        else:
            tot = 0.0
            for m in mem:
                tot += float(ir[m][2])
            repl[mem[0]] = (nm, list(ir[mem[0]][1]), tot)
            drop.update(mem[1:])
    if not changed:
        return ir, False
    out = []
    for i, g in enumerate(ir):
        if i in drop:
            continue
        out.append(repl.get(i, g))
    return out, True


# ------------------------------------------------------------------ scheduling
def _depth(ir):
    level, d = {}, 0
    for nm, qs, _ in ir:
        if nm in TWOQ:
            lv = max(level.get(qs[0], 0), level.get(qs[1], 0)) + 1
            level[qs[0]] = level[qs[1]] = lv
            d = max(d, lv)
    return d


def _preds(types, n):
    state = {}
    preds = [set() for _ in range(n)]
    for i in range(n):
        for w, T in types[i]:
            st = state.get(w)
            if st is None:
                state[w] = [T, [i], []]
                continue
            if T == st[0] and T != "O":
                st[1].append(i)
                preds[i].update(st[2])
            else:
                st[2] = st[1]
                st[1] = [i]
                st[0] = T
                preds[i].update(st[2])
    return preds


def _schedule(ir, mode):
    n = len(ir)
    types = [_wtypes(g) for g in ir]
    pr = _preds(types, n)
    if CHAIN1Q:
        prev = None
        for i in range(n):
            if len(types[i]) == 1 and ir[i][0] not in TWOQ and types[i][0][1] != "Z":
                if prev is not None:
                    pr[i].add(prev)
                prev = i
    succ = [[] for _ in range(n)]
    for i, p in enumerate(pr):
        for j in p:
            succ[j].append(i)
    w2 = [1 if g[0] in TWOQ else 0 for g in ir]
    tail = [0] * n
    for i in range(n - 1, -1, -1):
        tail[i] = w2[i] + max((tail[s] for s in succ[i]), default=0)
    rem = {}
    for g in ir:
        if g[0] in TWOQ:
            for q in g[1]:
                rem[q] = rem.get(q, 0) + 1
    nsucc2 = [sum(w2[s] for s in succ[i]) for i in range(n)]
    # a non-diagonal one-qubit gate that sits nearer to the next gate on its wire than to the previous one (in the
    # input list) is written out only when that next gate is (it is "held"); the others as soon as they are ready.
    # This keeps basis-opening gates late and basis-closing gates early, as in the parent.
    lazy = [False] * n
    if LAZY:
        last, prevw, nextw = {}, [None] * n, [None] * n
        for i in range(n):
            for w, _ in types[i]:
                if w in last:
                    prevw[i] = last[w]
                    nextw[last[w]] = i
                last[w] = i
        for i in range(n):
            if not w2[i] and len(types[i]) == 1 and types[i][0][1] != "Z":
                p, s = prevw[i], nextw[i]
                if s is not None and (p is None or s - i < i - p):
                    lazy[i] = True
    npred = [len(p) for p in pr]
    out, ready1, ready2, held = [], [], set(), set()
    for i in range(n):
        if npred[i] == 0:
            (ready2.add(i) if w2[i] else ready1.append(i))

    def done(i):
        for s in succ[i]:
            npred[s] -= 1
            if npred[s] == 0:
                (ready2.add(s) if w2[s] else ready1.append(s))

    def write(i):
        stack, order = [i], []
        while stack:                                    # held predecessors first (depth-first, deterministic)
            j = stack.pop()
            order.append(j)
            for k in sorted(pr[j], reverse=True):
                if k in held:
                    held.discard(k)
                    stack.append(k)
        # 'order' lists i and its held ancestors parents-after-children; write them in a topological order
        sub = set(order)
        indeg = {j: sum(1 for k in pr[j] if k in sub) for j in sub}
        q = sorted(j for j in sub if indeg[j] == 0)
        while q:
            j = q.pop(0)
            out.append(ir[j])
            for s in succ[j]:
                if s in sub:
                    indeg[s] -= 1
                    if indeg[s] == 0:
                        q.append(s)
                        q.sort()

    def flush1():
        while ready1:
            ready1.sort()
            i = ready1.pop(0)
            if lazy[i]:
                held.add(i)
            else:
                write(i)
            done(i)

    if mode == 0:
        key = (lambda i: (-tail[i], i))
    elif mode == 1:
        key = (lambda i: (-tail[i], -max(rem[q] for q in ir[i][1]), i))
    else:
        key = (lambda i: (-tail[i], -nsucc2[i], i))
    rank, r = [0] * n, 0
    for i in range(n):
        rank[i] = r
        r += w2[i]
    left = sorted(i for i in range(n) if w2[i])
    lp = 0
    sched = [False] * n
    flush1()
    while ready2:
        while lp < len(left) and sched[left[lp]]:
            lp += 1
        lim = rank[left[lp]] + WINDOW
        used, layer = set(), []
        for i in sorted(ready2, key=key):
            if rank[i] >= lim:
                continue
            a, b = ir[i][1]
            if a in used or b in used:
                continue
            used.update((a, b))
            layer.append(i)
        for i in layer:
            sched[i] = True
            ready2.discard(i)
            for q in ir[i][1]:
                rem[q] -= 1
            write(i)
            done(i)
        flush1()
    while held:
        write_last = min(held)
        held.discard(write_last)
        write(write_last)
    if len(out) != n:
        return None
    return out


def _frame_signature(ir):
    """per wire: the sequence of (type, sorted gate identities) frames; identities are id() of the gate tuples."""
    types = [_wtypes(g) for g in ir]
    _, seq = _frames(ir, types)
    return {w: [(T, sorted(id(ir[i]) for i in mem)) for T, mem in s] for w, s in seq.items()}


def _reschedule(ir):
    best, bd = ir, _depth(ir)
    for mode in MODES:
        cur = ir
        for _ in range(ITERS):
            for rev in (False, True):
                src = list(reversed(cur)) if rev else cur
                s = _schedule(src, mode)
                if s is None:
                    break
                cur = list(reversed(s)) if rev else s
                d = _depth(cur)
                if d < bd:
                    best, bd = cur, d
    if best is ir:
        return ir
    if LINEARIZE:
        best = _linearize(best, ir)
    if _depth(best) != bd or _frame_signature(best) != _frame_signature(ir):
        return ir
    return best


def _linearize(sched, ir):
    """Keep the per-wire gate order of `sched` (which fixes every gate's two-qubit level, hence the depth) and
    otherwise follow the input order: Kahn's algorithm on the per-wire precedence, smallest input index first."""

    pos = {id(g): k for k, g in enumerate(ir)}
    n = len(sched)
    idx = [pos[id(g)] for g in sched]
    last, succ, indeg = {}, [[] for _ in range(n)], [0] * n
    prev1 = None
    for k, g in enumerate(sched):
        for w in g[1]:
            if w in last:
                succ[last[w]].append(k)
                indeg[k] += 1
            last[w] = k
        if CHAIN1Q and len(g[1]) == 1 and _wtypes(g)[0][1] != "Z":
            if prev1 is not None:
                succ[prev1].append(k)
                indeg[k] += 1
            prev1 = k
    h = [(idx[k], k) for k in range(n) if indeg[k] == 0]
    heapq.heapify(h)
    out = []
    while h:
        _, k = heapq.heappop(h)
        out.append(sched[k])
        for s in succ[k]:
            indeg[s] -= 1
            if indeg[s] == 0:
                heapq.heappush(h, (idx[s], s))
    return out if len(out) == n else sched


def rewrite(ir, ctx):
    body, phase, nph = [], 0.0, 0
    for g in ir:
        if g[0] == "gphase" or len(g[1]) == 0:
            phase += float(g[2]) if g[2] is not None else 0.0
            nph += 1
        else:
            body.append((g[0], list(g[1]), g[2]))
    for _ in range(10):
        body, ch = _merge_once(body)
        if not ch:
            break
    body = _reschedule(body)
    if nph:
        body.append(("gphase", [], phase))
    return body
