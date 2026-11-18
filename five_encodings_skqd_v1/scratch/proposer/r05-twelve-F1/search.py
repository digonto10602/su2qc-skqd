from gen import *
import itertools, random, time, sys
ctx = ctxs()[0]
hint = P4.HINTS[0]
S, h1, comps, cent = prep(ctx)
PHI = cmath.phase(ctx.eta)
def sysm(ops, sign):
    pos, ph = P4.trace(ops, S)
    ph = (ph + P4.landing_phase(pos[-1])) % 8
    names = [(p, w) for p in range(len(pos)) for w in range(7)]
    Ac = np.array([P4.bit(pos[p], w) for p, w in names]).T
    rows = []; rhs = []; srow = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            sv = [0] * len(comps); sv[ci] = 4 * ((s in cent) - (s0 in cent))
            rows.append(Ac[s] - Ac[s0]); srow.append(sv); rhs.append(-(ph[s] - ph[s0]))
    A = np.array(rows) % 8; Sg = np.array(srow); r = np.array(rhs) % 8
    rr = (r - Sg @ np.array(sign)) % 8
    return A, rr, names
def solve_sparse(ops, sign, odd_pos, rng=None):
    A, rr, names = sysm(ops, sign)
    idx = [names.index(op) for op in odd_pos]
    for vals in itertools.product((1, 3, 5, 7), repeat=len(idx)):
        u = np.zeros(A.shape[1], dtype=np.int64)
        for i, v in zip(idx, vals): u[i] = v
        rem = (rr - A @ u) % 8
        if (rem % 2).any(): continue
        k2 = P4.solve_mod8((2 * A) % 8, rem)
        if k2 is None: continue
        # sparsify even part
        keep = list(range(A.shape[1]))
        order = list(range(A.shape[1]))
        if rng: rng.shuffle(order)
        cur = (u + 2 * k2) % 8
        for c in order:
            if cur[c] % 2 or cur[c] == 0: continue
            trial = [x for x in keep if x != c]
            sub = P4.solve_mod8((2 * A[:, trial]) % 8, rem)
            if sub is not None:
                keep = trial
                k = np.zeros(A.shape[1], dtype=np.int64); k[trial] = sub; cur = (u + 2 * k) % 8
        return {nm: int(v) for nm, v in zip(names, cur) if int(v) % 8}
    return None
def drop_tail_diag(fr):
    fr = list(fr); out = []
    for i in range(len(fr) - 1, -1, -1):
        g = fr[i]
        if g[0] in DIAG8 and g[1] != 6 and all(commute(g, h) for h in out):
            continue
        out.append(g)
    return out[::-1]
def eta_gates(phi, sgn):
    k = int(round(sgn * phi / (np.pi / 4))) % 8
    assert abs(sgn * phi - k * np.pi / 4) % (2 * np.pi) < 1e-9 or abs(abs(sgn * phi - k * np.pi / 4) % (2 * np.pi) - 2 * np.pi) < 1e-9
    return [(n, w) for w in (0, 1) for n in K2G[k]]
def build_gates(ops, phases, path, terms, wl, theta, an_after=None, drop=True):
    fr = frame(ops, phases, an_after)
    if drop: fr = drop_tail_diag(fr)
    mx = mux(path, terms, wl, theta)
    g = eta_gates(PHI, -1) + fr + mx + inverse(fr) + eta_gates(PHI, 1)
    return g
def evaluate(gs):
    g2 = merge_diag(gs)
    g3, L = schedule(g2)
    return L, g3
# held-karp with random optimal backtracking
def hk_table(nodes):
    nodes = sorted(set(m for m in nodes if m)); n = len(nodes); pts = nodes + [0]
    D = np.array([[bin(a ^ b).count('1') for b in pts] for a in pts], dtype=np.int64)
    N = 1 << n; INF = 1 << 40
    dp = np.full((N, n), INF, dtype=np.int64)
    for b in range(n): dp[1 << b, b] = D[n, b]
    pc = np.array([bin(s).count('1') for s in range(N)])
    for c in range(1, n):
        Ss = np.nonzero(pc == c)[0]
        for a in range(n):
            Sa = Ss[((Ss >> a) & 1) == 1]; va = dp[Sa, a]
            for b in range(n):
                m = ((Sa >> b) & 1) == 0; T = Sa[m] | (1 << b)
                dp[T, b] = np.minimum(dp[T, b], va[m] + D[a, b])
    return nodes, D, dp
def sample_cycle(tab, rng, slack=0):
    nodes, D, dp = tab; n = len(nodes); full = (1 << n) - 1
    tot = dp[full] + D[:n, n]; best = tot.min()
    js = [j for j in range(n) if tot[j] <= best + slack]
    j = rng.choice(js); order = [j]; Sx = full
    while Sx != (1 << j):
        P = Sx & ~(1 << j)
        cand = [i for i in range(n) if (P >> i) & 1 and dp[P, i] + D[i, j] == dp[Sx, j]]
        i = rng.choice(cand); order.append(i); Sx = P; j = i
    return [0] + [nodes[i] for i in reversed(order)] + [0], int(best)
