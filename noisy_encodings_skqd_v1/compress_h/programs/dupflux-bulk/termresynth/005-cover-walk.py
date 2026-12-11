"""F5 termresynth, fifth move: diagonal parity walks whose leaf excursions become one rzz (cover walks).

SUMMARY: a pass on the best circuit of each case: every diagonal parity walk on one target t (a run of cx(c, t) and items rz(t), p(t), cz / cp / rzz(t, x), extended across gates that avoid t and commute with every later run gate, as in termresynth-003's walk search) is re-planned by an exact dynamic programme over (items done, cursor mask) in which the cursor moves by cx steps through the item masks, the empty mask and Hamming-1 Steiner masks, and a one-qubit item whose mask is one control bit w away from the cursor is applied in place as rzz(w, t) (p items: plus a gphase), ending at the walk's own target parity; a walk is replaced only when its emitted two-qubit count is strictly smaller and the old and new run agree on random states of the run's wires (else the region is left unchanged); then termresynth-004's prune-block-confined commuting depth schedule; each case keeps the smallest key of parent, rewrite and schedule; circuits on more than 20 wires with more than 600 two-qubit gates (the heavy 2x4 layer units) are returned unchanged.  The Ry-walk version of the cover (rx(pi/2) rzz rx(-pi/2) on t) is implemented but off (MODES), because it multiplies the X1 simulator support.
WHY: a diagonal walk is the permutation x_t -> x_t xor R.x times a product of diagonal factors, each a phase function of (x_t xor m.x, x) bound to its mask m, which commute (zd_mul_diag, exp_sum_commuting) and are carried through the cx steps by cx_conj_zd_target / zz_on_parity_wire, so any order and any cursor path with the same items and final parity is the same operator; an rz(theta) item at mask m = c xor {w} seen from cursor c is exp(-i theta/2 Z_w Z_t) = rzz(theta) on (w, t) (rzz_as_cx_rz_cx; p = rz times the global phase e^{i lambda/2}, emitted as gphase), moved gates avoid t and commute with every gate they pass (cx_comm_cx, cx_comm_diagonal_of_indep, kron_disjoint_comm), and the schedule is termresynth-004's commuting re-order.
DISCOVERY: the round-4 best duplicated-flux walks are shortest Hamming tours, but a cover walk (a Hamming-1 rotation item applied in place as one rzz, the cursor free to rest on a non-item Steiner mask) still shortens the 14-mask Z walk on wire 7 of the last 2x3 plaquette (plaq1, 16 -> 15 two-qubit gates) and of the 2x4 plaq1 / plaq2, so 11 cases drop by 1-4 two-qubit gates (2x3 plaq1 82 -> 81, HPD layer 774 -> 773, HPD|HPD 1527 -> 1523; 2x4 plaq1>plaq2 213 -> 211, plaq0>plaq1>plaq2 274 -> 272); the 2x4 HPD|HPD unit would drop 2514 -> 2501 but its X1 simulator support rises 13.8M -> 25.4M on 32 columns (2.6 GB), so heavy units are skipped.
DISCOVERY: the Ry-walk cover (exp(-i phi/2 Z_w Y_t) = rx(pi/2)_t^dag rzz(phi) rx(pi/2)_t) shortens hop3/hop4/hop7 walks too (2x4 HPD|HPD 2494, hop run 998 -> 994) but multiplies the X1 simulator's peak support: 2x3 HPD layer 129544 -> 260524 on 32 columns, 2x4 HPD layer 5.76M -> 28.6M (2.9 GB), so it is not used.
DISCOVERY: stacking the round-4 passes (frameshare, diagfold, finish, termresynth 004) once more on the round-4 best gives only two-qubit depth (2x3 hop run 479 -> 478, HPD|HPD 1092 -> 1089) and no two-qubit gate.
"""
FAMILY = "termresynth"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["exp_sum_commuting", "zd_mul_diag", "cx_conj_zd_target", "zz_on_parity_wire", "rzz_as_cx_rz_cx",
         "diag_cx_invariant", "cx_comm_cx", "cx_comm_diagonal_of_indep", "kron_disjoint_comm", "RZZ_comm",
         "cx_comm_flip_target", "cx_comm_lincomb_flip_target", "walk_factors_comm"]

import heapq
import math

import numpy as np

TWOQ = ("cx", "cz", "cp", "rzz")
DIAG1 = ("p", "rz", "s", "sdg")
DIAG2 = ("cz", "cp", "rzz")
MAX_MASKS = 14          # dynamic programme over 2^n item subsets
MAX_STEINER = 24        # extra cursor masks
MAX_SKIP = 200
MAX_CHECK_WIRES = 16    # local check on at most 2^16 amplitudes
CHECK_TOL = 1e-9
INF = 1 << 20
MODES = ("Z",)
HEAVY_WIRES = 20       # 2x3 register
HEAVY_2Q = 600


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


# ------------------------------------------------------------------ walk detection (termresynth-003, both modes)
def _blocks(g):
    """wires c for which gate g (not on t) does not commute with a Z-type use of c (cx control, diagonal item)."""
    nm, qs = g[0], [int(q) for q in g[1]]
    if nm in DIAG1 or nm in DIAG2 or nm == "gphase" or len(qs) == 0:
        return ()
    if nm == "cx":
        return (qs[1],)
    return tuple(qs)


def _item(h, t, mode):
    """-1 for a one-qubit rotation item on t, the partner wire for a two-qubit diagonal item (Z mode), else None."""
    n2, q2 = h[0], [int(q) for q in h[1]]
    if t not in q2:
        return None
    if mode == "Y":
        return -1 if (n2 == "ry" and len(q2) == 1) else None
    if n2 in ("rz", "p") and len(q2) == 1:
        return -1
    if n2 in DIAG2 and len(q2) == 2 and q2[0] != q2[1]:
        return q2[0] if q2[1] == t else q2[1]
    return None


def _find_run(g, i, used, mode, t):
    run = []
    blocked = set()
    nskip = 0
    j = i
    while j < len(g) and nskip <= MAX_SKIP:
        h = g[j]
        n2, q2 = h[0], h[1]
        if not used[j] and n2 == "cx" and len(q2) == 2 and q2[1] == t and q2[0] != t:
            if q2[0] in blocked:
                break
            run.append(j)
        elif not used[j] and _item(h, t, mode) is not None:
            x = _item(h, t, mode)
            if x >= 0 and x in blocked:
                break
            run.append(j)
        else:
            if t in q2:
                break
            blocked.update(_blocks(h))
            nskip += 1
        j += 1
    return run


# ------------------------------------------------------------------ cover walk: exact DP over (done items, cursor)
def _cover_walk(ms, R, coverable):
    """Items at distinct masks ms; start cursor 0, end cursor R.  Moves cost the Hamming distance (cx gates);
    a coverable item one bit from the cursor costs 1 (one two-qubit gate) and leaves the cursor in place.
    Returns (cost, plan, nodes); plan entries ('go', node) visit/relocate, ('cov', item, node)."""
    n = len(ms)
    nodes = list(ms)
    if 0 not in nodes:
        nodes.append(0)
    bits = R
    for m in ms:
        bits |= m
    ex = set()
    for i, m in enumerate(ms):
        if not coverable[i]:
            continue
        for w in range(bits.bit_length()):
            if (bits >> w) & 1:
                v = m ^ (1 << w)
                if v not in nodes:
                    ex.add(v)
    nodes += sorted(ex)[:MAX_STEINER]
    C = len(nodes)
    start = nodes.index(0)
    D = np.array([[_hd(a, b) for b in nodes] for a in nodes], dtype=np.int64)
    adj1 = D == 1
    N = 1 << n
    dp = np.full((N, C), INF, dtype=np.int64)
    pS = np.full((N, C), -1, dtype=np.int64)
    pc = np.full((N, C), -1, dtype=np.int64)
    pa = np.full((N, C), -1, dtype=np.int64)     # -2 relocate, j >= 0 visit item j, -(10 + j) cover item j
    dp[0, start] = 0
    cidx = np.arange(C)
    for S in range(N):
        row = dp[S]
        if row.min() >= INF:
            continue
        allowed = np.array([(((S >> c) & 1) == 1) if c < n else True for c in range(C)], bool)
        cand = row[:, None] + D
        best = cand.min(axis=0)
        arg = cand.argmin(axis=0)
        upd = allowed & (best < row)
        if upd.any():
            pS[S, upd] = S
            pc[S, upd] = arg[upd]
            pa[S, upd] = -2
            row[upd] = best[upd]
            cand = row[:, None] + D
            best = cand.min(axis=0)
            arg = cand.argmin(axis=0)
        for j in range(n):
            if (S >> j) & 1:
                continue
            T = S | (1 << j)
            if best[j] < dp[T, j]:
                dp[T, j] = best[j]
                pS[T, j] = S
                pc[T, j] = arg[j]
                pa[T, j] = j
            if coverable[j]:
                nv = np.where(adj1[:, j] & (row < INF), row + 1, INF)
                u = nv < dp[T]
                if u.any():
                    dp[T, u] = nv[u]
                    pS[T, u] = S
                    pc[T, u] = cidx[u]
                    pa[T, u] = -(10 + j)
    full = N - 1
    endc = [int(dp[full, c]) + _hd(nodes[c], R) if dp[full, c] < INF else INF for c in range(C)]
    c = int(np.argmin(endc))
    cost = endc[c]
    if cost >= INF:
        return INF, [], nodes
    plan = []
    S = full
    guard = 0
    while not (S == 0 and c == start):
        guard += 1
        if guard > 4 * (n + C) + 8:
            return INF, [], nodes
        a, s2, c2 = int(pa[S, c]), int(pS[S, c]), int(pc[S, c])
        if s2 < 0:
            return INF, [], nodes
        if a == -2:
            plan.append(("go", c))
        elif a >= 0:
            plan.append(("go", c))
        else:
            plan.append(("cov", -a - 10, c))
        S, c = s2, c2
    plan.reverse()
    return cost, plan, nodes


# ------------------------------------------------------------------ local check of a replaced run
def _mat1(nm, p):
    if nm == "ry":
        c, s = math.cos(float(p) / 2), math.sin(float(p) / 2)
        return np.array([[c, -s], [s, c]], complex)
    if nm == "rx":
        c, s = math.cos(float(p) / 2), math.sin(float(p) / 2)
        return np.array([[c, -1j * s], [-1j * s, c]], complex)
    if nm == "rz":
        return np.diag([np.exp(-0.5j * float(p)), np.exp(0.5j * float(p))])
    if nm == "p":
        return np.diag([1.0, np.exp(1j * float(p))]).astype(complex)
    return None


def _diag2(nm, p):
    if nm == "cz":
        return np.array([1, 1, 1, -1], complex)
    if nm == "cp":
        return np.array([1, 1, 1, np.exp(1j * float(p))], complex)
    if nm == "rzz":
        a, b = np.exp(-0.5j * float(p)), np.exp(0.5j * float(p))
        return np.array([a, b, b, a], complex)
    return None


def _apply(psi, gates, loc, k):
    """psi: tensor of shape (2,)*k, axis loc[w] = wire w.  Returns the new tensor or None for an unknown gate."""
    for nm, qs, p in gates:
        if nm == "gphase":
            psi = psi * np.exp(1j * float(p))
            continue
        if nm == "cx":
            a, b = loc[qs[0]], loc[qs[1]]
            psi = psi.copy()
            sl1 = [slice(None)] * k
            sl1[a] = 1
            sub = psi[tuple(sl1)]
            bb = b if b < a else b - 1
            psi[tuple(sl1)] = np.flip(sub, axis=bb)
            continue
        d2 = _diag2(nm, p)
        if d2 is not None:
            a, b = loc[qs[0]], loc[qs[1]]
            shp = [1] * k
            shp[a] = 2
            shp[b] = 2
            fac = d2.reshape(2, 2)
            if a > b:
                fac = fac.T
            psi = psi * fac.reshape(shp)
            continue
        m = _mat1(nm, p)
        if m is None or len(qs) != 1:
            return None
        a = loc[qs[0]]
        psi = np.moveaxis(np.tensordot(m, psi, axes=([1], [a])), 0, a)
    return psi


def _check(old, new):
    wires = sorted({int(q) for g in list(old) + list(new) for q in g[1]})
    k = len(wires)
    if k == 0 or k > MAX_CHECK_WIRES:
        return False
    loc = {w: i for i, w in enumerate(wires)}
    rng = np.random.default_rng(12345)
    for _ in range(2):
        v = rng.normal(size=2 ** k) + 1j * rng.normal(size=2 ** k)
        v = (v / np.linalg.norm(v)).reshape((2,) * k)
        a = _apply(v, old, loc, k)
        b = _apply(v, new, loc, k)
        if a is None or b is None:
            return False
        if np.max(np.abs(a - b)) > CHECK_TOL:
            return False
    return True


# ------------------------------------------------------------------ rewrite of all walks of one mode
def _emit(plan, nodes, ms, groups, g, t, R, mode):
    new = []
    cur = 0

    def move(to):
        nonlocal cur
        d = cur ^ to
        for w in range(d.bit_length()):
            if (d >> w) & 1:
                new.append(("cx", [w, t], None))
        cur = to

    done = set()
    for step in plan:
        if step[0] == "go":
            c = step[1]
            move(nodes[c])
            if c < len(ms) and c not in done:
                done.add(c)
                for kk in groups[ms[c]]:
                    new.append((g[kk][0], list(g[kk][1]), g[kk][2]))
        else:
            j, c = step[1], step[2]
            if nodes[c] != cur:
                move(nodes[c])
            d = cur ^ ms[j]
            if j in done or bin(d).count("1") != 1:
                return None
            done.add(j)
            w = d.bit_length() - 1
            mem = groups[ms[j]]
            if mode == "Y":
                ang = float(g[mem[0]][2])
                for kk in mem[1:]:
                    ang = ang + float(g[kk][2])
                new.append(("rx", [t], math.pi / 2))
                new.append(("rzz", [w, t], ang))
                new.append(("rx", [t], -math.pi / 2))
            else:
                ang = 0.0
                ph = 0.0
                has_p = False
                for kk in mem:
                    ang = ang + float(g[kk][2])
                    if g[kk][0] == "p":
                        ph = ph + float(g[kk][2]) / 2
                        has_p = True
                new.append(("rzz", [w, t], ang))
                if has_p:
                    new.append(("gphase", [], ph))
    if len(done) != len(ms):
        return None
    move(R)
    return new


def cover_rewalk(g, mode):
    g = [(nm, [int(q) for q in qs], p) for nm, qs, p in g]
    used = [False] * len(g)
    out_runs = []
    for i in range(len(g)):
        if used[i]:
            continue
        nm, qs = g[i][0], g[i][1]
        if nm == "cx":
            if len(qs) != 2 or qs[0] == qs[1]:
                continue
            ts = [qs[1]]
        else:
            ts = [q for q in qs if _item(g[i], q, mode) is not None]
            if not ts:
                continue
        for t in ts:
            run = _find_run(g, i, used, mode, t)
            if any(used[k] for k in run):
                continue
            acc = 0
            ncx = 0
            n2old = 0
            groups = {}
            for k in run:
                if g[k][0] == "cx" and g[k][1][1] == t:
                    acc ^= 1 << g[k][1][0]
                    ncx += 1
                else:
                    groups.setdefault(acc, []).append(k)
                if g[k][0] in TWOQ:
                    n2old += 1
            if not groups:
                continue
            R = acc
            ms = sorted(groups)
            # each item not at mask 0 costs at least one two-qubit gate in any plan
            lb = sum(1 for m in ms if m != 0)
            if len(ms) > MAX_MASKS or ncx <= lb:
                for k in run:
                    used[k] = True
                break
            onq = ("ry",) if mode == "Y" else ("rz", "p")
            cov = [all(g[k][0] in onq and len(g[k][1]) == 1 for k in groups[m]) for m in ms]
            cost, plan, nodes = _cover_walk(ms, R, cov)
            if cost >= ncx:
                for k in run:
                    used[k] = True
                break
            new = _emit(plan, nodes, ms, groups, g, t, R, mode)
            if new is None:
                for k in run:
                    used[k] = True
                break
            n2new = sum(1 for x in new if x[0] in TWOQ)
            old = [g[k] for k in run]
            if n2new >= n2old or not _check(old, new):
                for k in run:
                    used[k] = True
                break
            for k in run:
                used[k] = True
            out_runs.append((run, new))
            break
    if not out_runs:
        return g, 0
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


# ------------------------------------------------------------------ termresynth-004's block-confined depth schedule
ZTYPE = ("p", "rz", "s", "sdg", "cz", "cp", "rzz")
XTYPE = ("x", "rx")
SCHED_ROUNDS = 4
BLOCK = 32                       # = the X1 simulator's prune interval (hc_evaluate.PRUNE_EVERY)


def _wtype(g, q):
    nm, qs = g[0], g[1]
    if nm in ZTYPE:
        return "Z"
    if nm == "cx":
        return "Z" if int(qs[0]) == q else "X"
    if nm in XTYPE:
        return "X"
    return None


def _run_index(ir):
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
        i = lst.pop(0)
        seen.add(i)
        for q, r in ri[i].items():
            if r < last.get(q, -1):
                return False
            last[q] = r
    return len(seen) == len(old)


def _sched_blocks(ir, rev):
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


# ------------------------------------------------------------------ the pass
def rewrite(ir, ctx):
    par = [(nm, [int(q) for q in qs], p) for nm, qs, p in ir]
    body = [g for g in par if g[0] != "gphase"]
    phase = 0.0
    nph = 0
    for g in par:
        if g[0] == "gphase":
            phase += float(g[2])
            nph += 1
    if any(len(g[1]) == 0 for g in body):
        return par
    # heavy circuits (more than HEAVY_WIRES wires and HEAVY_2Q two-qubit gates: the 2x4 layer units) are left
    # unchanged: their rewritten walks raise the X1 simulator support (2x4 HPD|HPD 13.8M -> 25.4M on 32 columns)
    n2 = sum(1 for g in body if g[0] in TWOQ)
    nw = 1 + max((q for g in body for q in g[1]), default=-1)
    if nw > HEAVY_WIRES and n2 > HEAVY_2Q:
        return par
    g = body
    changed = False
    for _ in range(2):
        nr = 0
        for mode in MODES:
            g, n = cover_rewalk(g, mode)
            nr += n
        if nr == 0:
            break
        changed = True
    if not changed:
        return par
    # gphase gates emitted by the Z covers are summed with the parent's into one trailing gphase
    out = [x for x in g if x[0] != "gphase"]
    for x in g:
        if x[0] == "gphase":
            phase += float(x[2])
            nph += 1
    if _key(out) >= _key(body):
        return par
    s = depth_schedule(out)
    if _key(s) < _key(out):
        out = s
    if nph:
        out.append(("gphase", [], phase))
    return out
