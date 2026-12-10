"""F5 termresynth, fourth move: 003's shortest parity-walk tours, then a commutation-aware two-qubit-depth schedule.

SUMMARY: a pass on the best circuit of each case: termresynth-003's rewrite (every multiplexed-Ry parity walk re-ordered to an exact Held-Karp shortest Hamming tour with the same masks, angles and final parity, then the c2x4 peephole; code unchanged), followed by a re-ordering that changes no gate, done inside each aligned 32-gate block of the list (the X1 simulator's prune interval, so the state after every block stays the parent's): each wire's gates are cut into maximal runs of one type on that wire (Z-type: p, rz, s, sdg, cz, cp, rzz, cx control; X-type: x, rx, cx target; any other gate is a run of its own), a gate may only follow every gate of the previous run on each of its wires, and a greedy list scheduler (ready gate on the lowest current wire level first, longest remaining two-qubit path as tie-break, forward and on the reversed list, 4 rounds, wire levels carried across blocks) keeps the order with the smallest two-qubit depth; zero-qubit gphase gates are carried as wire-less gates; each case keeps the smallest key of parent, walk rewrite and schedule.
WHY: the walk rewrite is termresynth-003's operator identity (walk_factors_comm, exp_sum_commuting, exp_conj_cx_yt; every moved gate avoids t and commutes with each cx it passes), and the schedule only swaps gates that share no wire or have the same type on every shared wire, which commute as operators on the whole register (kron_disjoint_comm; diagonal gates and cx controls: RZZ_comm, cx_comm_diagonal_of_indep, cx_comm_cx; x, rx and cx targets: cx_comm_flip_target, cx_comm_lincomb_flip_target, cx_comm_cx), a property re-checked on the output (on every wire the run index of the parent never decreases, else the parent order is kept), so the pass is the same operator at every angle and sign pattern.
DISCOVERY: the round-3 A6 failure of termresynth-003 on U4 2x4 B1 HPD L=3 does not reproduce in a clean process: the two cheapest coverings with 003 adopted (start + 003's HPD|HPD piece, 3171 after the passes; start + two 003 HPD pieces, 3225), rebuilt at set 0, signs [1,1], are exact before and after every adopted pass (X1 1.6e-13; same result with PYTHONHASHSEED 1), while the round's cached X1 of that unit at the same set was 1.27 with 3x the simulator support (1.63M against 0.54M), error proportional to the angle (4.2e-10 at s10); 003 holds only a deterministic tour cache, and the `_tsp_walk` lead is spin-network code (spinnet termresynth-002 and its copies), absent from every dupflux chain.
DISCOVERY: commuting re-ordering alone recovers two-qubit depth in the best duplicated-flux circuits: the assembled U4 2x4 B1 HPD L=3 unit goes from depth 2062 to 2000 over the whole list, but the X1 simulator support then grows 536k -> 1.28M (even with a 30-gate window: 1.03M), because near-zero amplitudes now sit at other prune points; confined to the aligned 32-gate prune blocks it gives 2062 -> 2019 at 571k support, and with the walk tours 3175 / 2062 -> 3171 / 2014.
"""
FAMILY = "termresynth"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["walk_factors_comm", "exp_sum_commuting", "cx_conj_yt", "exp_conj_cx_yt", "cx_comm_cx",
         "cx_comm_diagonal_of_indep", "kron_disjoint_comm", "zd_comm_yt", "RZZ_comm", "cx_comm_flip_target",
         "cx_comm_lincomb_flip_target"]

import heapq

import numpy as np

TWOQ = ("cx", "cz", "cp", "rzz")
DIAG1 = ("p", "rz", "s", "sdg")
DIAG2 = ("cz", "cp", "rzz")
MAX_MASKS = 16
MAX_SKIP = 200
_WALK = {}


def _key(ir):
    n2 = 0
    n1 = 0
    depth = {}
    d2 = 0
    for nm, qs, _ in ir:
        if nm in TWOQ:
            n2 += 1
            a, b = int(qs[0]), int(qs[1])
            v = max(depth.get(a, 0), depth.get(b, 0)) + 1
            depth[a] = depth[b] = v
            d2 = max(d2, v)
        elif nm != "gphase":
            n1 += 1
    return (n2, d2, n1)


def _hd(a, b):
    return bin(a ^ b).count("1")


def _opt_walk(ms, R):
    """Shortest Hamming path 0 -> all masks ms (distinct ints) -> R; returns (cost, order)."""
    key = (tuple(ms), R)
    if key in _WALK:
        return _WALK[key]
    n = len(ms)
    N = 1 << n
    INF = 1 << 20
    D = np.array([[_hd(a, b) for b in ms] for a in ms], dtype=np.int32)
    dp = np.full((N, n), INF, dtype=np.int32)
    par = np.full((N, n), -1, dtype=np.int16)
    for k in range(n):
        dp[1 << k, k] = _hd(0, ms[k])
    for S in range(1, N):
        row = dp[S]
        if row.min() >= INF:
            continue
        cand = row[:, None] + D
        best = cand.min(axis=0)
        arg = cand.argmin(axis=0)
        for l in range(n):
            if (S >> l) & 1:
                continue
            T = S | (1 << l)
            if best[l] < dp[T, l]:
                dp[T, l] = best[l]
                par[T, l] = arg[l]
    full = N - 1
    endc = [int(dp[full, k]) + _hd(ms[k], R) for k in range(n)]
    k = int(np.argmin(endc))
    cost = endc[k]
    order = []
    S = full
    while k >= 0:
        order.append(k)
        pk = int(par[S, k])
        S &= ~(1 << k)
        k = pk
        if S == 0:
            break
    order.reverse()
    _WALK[key] = (cost, order)
    return cost, order


def _lower_bound(ms, R):
    pts = set(ms) | {0, R}
    lb = len(pts) - 1
    if R == 0 and any(m != 0 for m in ms):
        lb = len(set(ms) | {0})
    return lb


def _blocks(g):
    """wires c for which gate g (not on t) does not commute with a cx(c, *) (c as control)."""
    nm, qs = g[0], [int(q) for q in g[1]]
    if nm in DIAG1 or nm in DIAG2 or nm == "gphase":
        return ()
    if nm == "cx":
        return (qs[1],)
    return tuple(qs)


def _find_run(g, i, used):
    nm, qs = g[i][0], [int(q) for q in g[i][1]]
    t = qs[-1] if nm == "cx" else qs[0]
    run = []
    blocked = set()
    nskip = 0
    j = i
    while j < len(g) and nskip <= MAX_SKIP:
        h = g[j]
        n2, q2 = h[0], [int(q) for q in h[1]]
        isrun = not used[j] and ((n2 == "ry" and q2[0] == t) or (n2 == "cx" and q2[1] == t and q2[0] != t))
        if isrun:
            if n2 == "cx" and q2[0] in blocked:
                break
            run.append(j)
        else:
            if t in q2:
                break
            blocked.update(_blocks(h))
            nskip += 1
        j += 1
    return t, run


def rewalk(g):
    g = [(nm, [int(q) for q in qs], p) for nm, qs, p in g]
    used = [False] * len(g)
    out_runs = []
    for i in range(len(g)):
        if used[i] or g[i][0] not in ("cx", "ry"):
            continue
        if g[i][0] == "cx" and int(g[i][1][0]) == int(g[i][1][1]):
            continue
        t, run = _find_run(g, i, used)
        if sum(1 for k in run if g[k][0] == "ry") < 2:
            continue
        acc = 0
        rots = []
        ncx = 0
        for k in run:
            if g[k][0] == "cx":
                acc ^= 1 << int(g[k][1][0])
                ncx += 1
            else:
                rots.append((acc, g[k][2]))
        R = acc
        groups = {}
        for m, a in rots:
            groups.setdefault(m, []).append(a)
        ms = sorted(groups)
        merged = len(ms) < len(rots)
        if len(ms) > MAX_MASKS:
            continue
        if ncx <= _lower_bound(ms, R) and not merged:
            for k in run:
                used[k] = True
            continue
        cost, order = _opt_walk(ms, R)
        if cost > ncx or (cost == ncx and not merged):
            for k in run:
                used[k] = True
            continue
        new = []
        cur = 0
        for idx in order:
            m = ms[idx]
            d = cur ^ m
            for w in range(d.bit_length()):
                if (d >> w) & 1:
                    new.append(("cx", [w, t], None))
            a = groups[m][0]
            for b in groups[m][1:]:
                a = a + b
            new.append(("ry", [t], a))
            cur = m
        d = cur ^ R
        for w in range(d.bit_length()):
            if (d >> w) & 1:
                new.append(("cx", [w, t], None))
        for k in run:
            used[k] = True
        out_runs.append((run, new))
    if not out_runs:
        return g, 0
    # assemble: each run's new walk replaces its first gate position; the other run gates are dropped
    place = {}
    drop = set()
    for run, new in out_runs:
        place[run[0]] = new
        drop.update(run)
    res = []
    for i, x in enumerate(g):
        if i in place:
            res.extend(place[i])
        elif i in drop:
            continue
        else:
            res.append(x)
    return res, len(out_runs)



# ------------------------------------------------------------------ commutation-aware two-qubit-depth schedule
ZTYPE = ("p", "rz", "s", "sdg", "cz", "cp", "rzz")
XTYPE = ("x", "rx")
SCHED_ROUNDS = 4
BLOCK = 32                       # = the X1 simulator's prune interval (hc_evaluate.PRUNE_EVERY)


def _wtype(g, q):
    """Type of gate g on wire q: 'Z' (block diagonal in the Z basis of q), 'X' (in the X basis), None (other)."""
    nm, qs = g[0], g[1]
    if nm in ZTYPE:
        return "Z"
    if nm == "cx":
        return "Z" if int(qs[0]) == q else "X"
    if nm in XTYPE:
        return "X"
    return None


def _run_index(ir):
    """Per gate and wire: index of the maximal same-type run on that wire the gate belongs to."""
    cur = {}
    out = []
    for g in ir:
        d = {}
        for q in [int(x) for x in g[1]]:
            t = _wtype(g, q)
            c = cur.get(q)
            if c is None:
                cur[q] = (t, 0)
            elif t is None or t != c[0]:
                cur[q] = (t, c[1] + 1)
            d[q] = cur[q][1]
        out.append(d)
    return out


def _schedule(ir, lev=None):
    n = len(ir)
    preds = [set() for _ in range(n)]
    runs = {}
    for j, g in enumerate(ir):
        for q in [int(x) for x in g[1]]:
            t = _wtype(g, q)
            c = runs.get(q)
            if c is None:
                runs[q] = (t, [j], [])
                continue
            ct, cg, pg = c
            if t is not None and t == ct:
                preds[j].update(pg)
                cg.append(j)
            else:
                preds[j].update(cg)
                runs[q] = (t, [j], cg)
    succ = [[] for _ in range(n)]
    indeg = [0] * n
    for j in range(n):
        for i in preds[j]:
            succ[i].append(j)
        indeg[j] = len(preds[j])
    tail = [0] * n
    for j in range(n - 1, -1, -1):
        w = 1 if ir[j][0] in TWOQ else 0
        tail[j] = w + max((tail[s] for s in succ[j]), default=0)
    lev = {} if lev is None else lev

    def k(j):
        L = max((lev.get(int(q), 0) for q in ir[j][1]), default=0)
        return (L, -tail[j], j)
    heap = [k(j) for j in range(n) if indeg[j] == 0]
    heapq.heapify(heap)
    out = []
    while heap:
        kk = heapq.heappop(heap)
        j = kk[2]
        nk = k(j)
        if nk != kk:
            heapq.heappush(heap, nk)
            continue
        g = ir[j]
        out.append(g)
        if g[0] in TWOQ:
            a, b = int(g[1][0]), int(g[1][1])
            v = max(lev.get(a, 0), lev.get(b, 0)) + 1
            lev[a] = lev[b] = v
        for s in succ[j]:
            indeg[s] -= 1
            if indeg[s] == 0:
                heapq.heappush(heap, k(s))
    if len(out) != n:
        return None
    return out


def _order_ok(old, new):
    """The re-ordering keeps, on every wire, the run indices of the old list non-decreasing (and the same gates)."""
    if len(old) != len(new):
        return False
    pos = {}
    for i, g in enumerate(old):
        pos.setdefault((g[0], tuple(int(q) for q in g[1]), repr(g[2])), []).append(i)
    ri = _run_index(old)
    last = {}
    seen = set()
    for g in new:
        lst = pos.get((g[0], tuple(int(q) for q in g[1]), repr(g[2])))
        if not lst:
            return False
        i = lst.pop(0)                  # identical gates are interchangeable: the earliest unused copy
        seen.add(i)
        for q, r in ri[i].items():
            if r < last.get(q, -1):
                return False
            last[q] = r
    return len(seen) == len(old)


def _sched_blocks(ir, rev):
    """Schedule inside the aligned blocks [BLOCK k, BLOCK (k+1)) of the list only (wire levels carried across blocks),
    so that the state after every block -- where the X1 simulator prunes -- is the parent's state."""
    n = len(ir)
    blocks = [ir[i:i + BLOCK] for i in range(0, n, BLOCK)]
    lev = {}
    out = [None] * len(blocks)
    order = range(len(blocks) - 1, -1, -1) if rev else range(len(blocks))
    for b in order:
        blk = blocks[b][::-1] if rev else blocks[b]
        c = _schedule(blk, lev)
        if c is None:
            return None
        out[b] = c[::-1] if rev else c
    return [g for blk in out for g in blk]


def depth_schedule(ir):
    best, kb = ir, _key(ir)
    cur = ir
    for _ in range(SCHED_ROUNDS):
        for rev in (False, True):
            c = _sched_blocks(cur, rev)
            if c is None:
                return best
            kc = _key(c)
            if kc < kb:
                best, kb = c, kc
            cur = c
    if best is not ir and not _order_ok(ir, best):
        return ir
    return best


def rewrite(ir, ctx):
    pp = ctx.c2x4.peephole
    par = [(nm, [int(q) for q in qs], p) for nm, qs, p in ir]
    best, kbest = par, _key(par)
    g = par
    for _ in range(4):
        g, nr = rewalk(g)
        if nr == 0:
            break
        g, _ = pp.optimise(g)
        g = [(nm, [int(q) for q in qs], p) for nm, qs, p in g]
        k = _key(g)
        if k < kbest:
            best, kbest = g, k
    s = depth_schedule(best)
    if _key(s) < kbest:
        best = s
    return best
