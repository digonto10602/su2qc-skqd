"""F5 termresynth, third move: every parity walk inside the term circuits re-ordered to an exact shortest tour.

SUMMARY: a pass on the best circuit of each case: every multiplexed-Ry parity walk (a maximal run of cx(c, t) and ry(t) on one target t, extended across gates that avoid t and commute with every later cx of the run, which are moved behind it) is rewritten as the shortest CX walk that visits the same parity masks with the same angles (rotations on equal masks merged) and ends with the same target parity, found by an exact Held-Karp travelling-salesman programme in the Hamming metric (at most 16 distinct masks; skipped when the walk already meets the lower bound), followed by the c2x4 peephole; each case keeps the smaller key of parent and rewrite.
WHY: a parity walk equals the product of the factors exp(-i phi/2 Z^m Y_t) times the final X_t^R, these factors commute pairwise (walk_factors_comm, exp_sum_commuting), so every order of the same (mask, angle) multiset with the same final parity R is the same operator on the whole register, and every moved gate avoids t and commutes with each cx it passes.
DISCOVERY: the c2x4 parity walks in the best duplicated-flux hop and plaquette circuits are already shortest Hamming tours except one: the 12-mask Ry walk on wire 5 of hop2 (bframed_lin, identical at 2x3 and 2x4) uses 16 CX where the exact tour needs 14, so every case containing hop2 drops by 2 two-qubit gates per hop2 (2x3 HPD layer 820 -> 818, 2x4 HPD layer 1365 -> 1363); every other walk (up to 20 masks, hop3/hop6 included) is optimal.
DISCOVERY: conjugating a walk by one control-control CX (cx(a,b) before and after, masks re-expressed in the new coordinates) shortens no walk of up to 16 masks in the best 2x3 hops, so the certificates' walk gap (464 against 440 at 2x3) is not reachable by re-ordering walks or by one linear change of their controls.
DISCOVERY: hop2's two angle multiplexors on wire 4 are 8c Z6 [w5=0][w10=1][w13=0] and 8c Z6 [w5=1][w10=1][w13=0] (8 masks each, complementary in w5; their sum would need 4), but moving the first one with its frame past the chain basis change between them (cx(4,10), cx(13,5), the constant multiplexor on 13 controlled by 4) is wrong by 0.70 on the valid states, so they cannot merge.
"""
FAMILY = "termresynth"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["walk_factors_comm", "exp_sum_commuting", "cx_conj_yt", "exp_conj_cx_yt", "cx_comm_cx",
         "cx_comm_diagonal_of_indep", "kron_disjoint_comm", "zd_comm_yt"]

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
    return best
