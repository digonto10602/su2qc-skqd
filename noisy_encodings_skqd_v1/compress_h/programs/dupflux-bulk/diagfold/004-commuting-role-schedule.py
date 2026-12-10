"""F2 diagfold, fourth move: diagonal and X-type gate roles used to re-schedule the best circuit for two-qubit depth.

SUMMARY: a pass on the best circuit of each case that leaves every gate unchanged and only re-orders gates that commute: each gate gets a role per wire (Z: cx control, cz, cp, rzz, p, rz, s, sdg; X: cx target, x, rx; Y: ry; O: everything else), two gates commute when every shared wire has the same role and none is O, a critical-path list scheduler (and a commutation-aware ASAP scheduler, each run forward and on the reversed list) packs the two-qubit gates into the fewest layers allowed by the non-commuting precedences, and the list is re-emitted as a topological order of the new per-wire sequences with the original position as priority (so no gate leaves its neighbourhood and no wire is opened earlier); a case keeps the parent unless its two-qubit depth falls.
WHY: two gates whose actions on every shared wire lie in one commutative algebra ({1, Z} for the diagonal role, {1, X} for the X role, {1, Y} for ry) commute exactly (cx_comm_cx, cx_comm_diagonal_of_indep, cx_comm_flip_target, cx_comm_lincomb_flip_target, kron_disjoint_comm, RZZ_comm), every pair whose order changes on some wire is checked to be such a pair before emission, and a permutation whose inversions all commute leaves the product unchanged for every angle; the choices read gate names and wires only, so the gate list is one skeleton.
DISCOVERY: on the round-3 best duplicated-flux circuits the commuting-role precedence alone lowers the two-qubit depth of 2x3 cases by up to 20 layers (hop2>hop3 183 -> 163, HPD layer 576 -> 554, two-layer HPD 1149 -> 1116, HD layer 513 -> 501) and of 2x4 cases by up to 18 (HPD layer 886 -> 868, HD layer 781 -> 771, two-layer HD 1244 -> 1230, plaq1 55 -> 49) with identical gate lists up to order; the critical-path list scheduler and the plain commutation-aware ASAP schedule reach the same depth on every 2x3 case, which is the longest non-commuting chain, so the rest of the depth is set by walks into one target and by O-role gates (h, ry, constant unitaries) on the chain.
DISCOVERY: tracking the parity of every rzz / cp / cz of the best 2x3 circuits backward and forward through cx, x and diagonal gates until a non-diagonal gate finds a single carrier wire for none of them except three constant cp(+-pi/2, pi) gates of the 2x3 two-layer HPD case (frameshare-003, which finish-003 has not post-processed at case level); the diag parities are already folded as far as linear tracking allows.
"""
FAMILY = "diagfold"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["cx_comm_cx", "cx_comm_diagonal_of_indep", "cx_comm_flip_target", "cx_comm_lincomb_flip_target",
         "kron_disjoint_comm", "RZZ_comm", "exp_comm_indep_angles"]

import bisect
import heapq

TWOQ = ("cx", "cz", "cp", "rzz")
ZROLE1 = ("p", "rz", "s", "sdg")
XROLE1 = ("x", "rx")
YROLE1 = ("ry",)


def _roles(g):
    """{wire: 'Z' | 'X' | 'Y' | 'O'} of one gate ({} for a zero-qubit gate such as gphase)."""
    nm, qs = g[0], g[1]
    if len(qs) == 0:
        return {}
    if nm == "cx":
        return {int(qs[0]): "Z", int(qs[1]): "X"}
    if nm in ("cz", "cp", "rzz"):
        return {int(qs[0]): "Z", int(qs[1]): "Z"}
    if len(qs) == 1:
        if nm in ZROLE1:
            return {int(qs[0]): "Z"}
        if nm in XROLE1:
            return {int(qs[0]): "X"}
        if nm in YROLE1:
            return {int(qs[0]): "Y"}
    return {int(q): "O" for q in qs}


def _commute(ra, rb):
    for w, r in ra.items():
        s = rb.get(w)
        if s is None:
            continue
        if r == "O" or s == "O" or r != s:
            return False
    return True


def _depth2(ir):
    lv, d = {}, 0
    for g in ir:
        if g[0] in TWOQ and len(g[1]) == 2:
            a, b = int(g[1][0]), int(g[1][1])
            v = max(lv.get(a, 0), lv.get(b, 0)) + 1
            lv[a] = lv[b] = v
            if v > d:
                d = v
    return d


# ------------------------------------------------------------------------------------------------ schedulers
def _asap_keys(ir, R):
    """commutation-aware ASAP in list order: integer layers for 2q gates, half layers for 1q gates."""
    n = len(ir)
    T = [0.0] * n
    on_wire, used = {}, {}
    for i, g in enumerate(ir):
        r = R[i]
        if not r:
            T[i] = -1.0
            continue
        lb = 0.0
        for w in r:
            for j in on_wire.get(w, ()):
                if T[j] > lb and not _commute(r, R[j]):
                    lb = T[j]
        if g[0] in TWOQ and len(r) == 2:
            L = int(lb) + 1
            while any(L in used.get(w, ()) for w in r):
                L += 1
            T[i] = float(L)
            for w in r:
                used.setdefault(w, set()).add(L)
        else:
            T[i] = lb + 0.5 if lb == int(lb) else lb
        for w in r:
            on_wire.setdefault(w, []).append(i)
    return [(T[i], i) for i in range(n)]


def _preds(ir, R):
    """earlier gates on a shared wire that do not commute with the gate (the scan stops at an O-role gate,
    which itself precedes every earlier gate of that wire)."""
    n = len(ir)
    preds = [set() for _ in range(n)]
    on_wire = {}
    for v in range(n):
        rv = R[v]
        for w in rv:
            lst = on_wire.setdefault(w, [])
            for j in range(len(lst) - 1, -1, -1):
                u = lst[j]
                if not _commute(R[u], rv):
                    preds[v].add(u)
                    if R[u][w] == "O":
                        break
            lst.append(v)
    return preds


def _list_keys(ir, R):
    """critical-path list scheduling: layer by layer, ready two-qubit gates by longest remaining chain."""
    n = len(ir)
    preds = _preds(ir, R)
    succs = [[] for _ in range(n)]
    for v in range(n):
        for u in preds[v]:
            succs[u].append(v)
    is2 = [ir[v][0] in TWOQ and len(R[v]) == 2 for v in range(n)]
    tail = [0] * n
    for v in range(n - 1, -1, -1):
        t = 0
        for s in succs[v]:
            if tail[s] > t:
                t = tail[s]
        tail[v] = t + (1 if is2[v] else 0)
    npred = [len(p) for p in preds]
    avail = [1] * n
    key = [None] * n
    ready1, ready2 = [], []
    for v in range(n):
        if npred[v] == 0:
            (ready2 if is2[v] else ready1).append(v)
    seq, done, L = 0, 0, 1

    def finish(v):
        for s in succs[v]:
            if avail[v] > avail[s]:
                avail[s] = avail[v]
            npred[s] -= 1
            if npred[s] == 0:
                (ready2 if is2[s] else ready1).append(s)

    while done < n:
        while ready1:
            u = ready1.pop()
            key[u] = (avail[u] - 0.5, seq)
            seq += 1
            done += 1
            finish(u)
        if done >= n:
            break
        if not ready2:
            return None
        cand = [v for v in ready2 if avail[v] <= L]
        if not cand:
            L = max(L, min(avail[v] for v in ready2))
            continue
        cand.sort(key=lambda v: (-tail[v], v))
        busy, placed = set(), []
        for v in cand:
            ws = list(R[v])
            if ws[0] in busy or ws[1] in busy:
                continue
            busy.update(ws)
            placed.append(v)
        ps = set(placed)
        ready2[:] = [v for v in ready2 if v not in ps]
        for v in placed:
            key[v] = (float(L), seq)
            seq += 1
            avail[v] = L + 1
            done += 1
        for v in placed:
            finish(v)
        L += 1
    return key


# ------------------------------------------------------------------------------------------------ emission
def _wire_seqs(R, key):
    order = sorted(range(len(R)), key=lambda i: key[i])
    seq = {}
    for i in order:
        for w in R[i]:
            seq.setdefault(w, []).append(i)
    return seq


def _inversions_commute(R, seq):
    """every pair of gates whose order on a wire differs from the input order must commute."""
    for w, s in seq.items():
        seen = []
        for v in s:
            k = bisect.bisect_right(seen, v)
            for u in seen[k:]:
                if not _commute(R[u], R[v]):
                    return False
            bisect.insort(seen, v)
    return True


def _emit(ir, seq):
    """topological order of the per-wire sequences, smallest input position first."""
    n = len(ir)
    succ = [[] for _ in range(n)]
    indeg = [0] * n
    for s in seq.values():
        for a, b in zip(s, s[1:]):
            succ[a].append(b)
            indeg[b] += 1
    h = [i for i in range(n) if indeg[i] == 0]
    heapq.heapify(h)
    out = []
    while h:
        i = heapq.heappop(h)
        out.append(i)
        for j in succ[i]:
            indeg[j] -= 1
            if indeg[j] == 0:
                heapq.heappush(h, j)
    if len(out) != n:
        return None
    return [ir[i] for i in out]


def _reorder(ir, which):
    R = [_roles(g) for g in ir]
    key = _list_keys(ir, R) if which == "list" else _asap_keys(ir, R)
    if key is None:
        return None
    seq = _wire_seqs(R, key)
    if not _inversions_commute(R, seq):
        return None
    return _emit(ir, seq)


def _same_multiset(a, b):
    def sig(g):
        return (g[0], tuple(int(q) for q in g[1]))
    if len(a) != len(b):
        return False
    ca, cb = {}, {}
    for g in a:
        ca[sig(g)] = ca.get(sig(g), 0) + 1
    for g in b:
        cb[sig(g)] = cb.get(sig(g), 0) + 1
    return ca == cb


def rewrite(ir, ctx):
    ir = list(ir)
    best, bd = ir, _depth2(ir)
    for which in ("list", "asap"):
        cur = ir
        for _ in range(2):
            a = _reorder(cur, which)
            if a is None:
                break
            rb = _reorder(a[::-1], which)
            if rb is None:
                break
            b = rb[::-1]
            for c in (a, b):
                d = _depth2(c)
                if d < bd and _same_multiset(c, ir):
                    best, bd = c, d
            cur = b
    return best
