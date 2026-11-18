import numpy as np, random
W = [0, 2, 3, 4, 5, 6, 7]
def rows_of(lam):
    ks = sorted(lam)
    A = np.array([[(-1) ** bin(m & sum(((s >> w) & 1) << k for k, w in enumerate(W))).count('1') for m in range(128)] for s in ks], float)
    r = np.array([lam[s].real for s in ks])
    return A, r
def feasible(A, r, sup):
    if not sup: return np.max(np.abs(r)) < 1e-10
    B = A[:, sup]; c, *_ = np.linalg.lstsq(B, r, rcond=None)
    return np.max(np.abs(B @ c - r)) < 1e-10
def sparse(lam, restarts=60, seed=1):
    A, r = rows_of(lam); rng = random.Random(seed); best = None
    for it in range(restarts):
        sup = list(range(1, 128)) + [0]
        order = sup[:]; rng.shuffle(order)
        for m in order:
            t = [x for x in sup if x != m]
            if feasible(A, r, t): sup = t
        if best is None or len(sup) < len(best): best = sorted(sup)
    return best
def tourcost(path):
    return sum(bin(a ^ b).count('1') for a, b in zip(path, path[1:]))
def tour(masks, restarts=200, seed=2):
    rng = random.Random(seed); pts = [m for m in masks if m != 0]; best = None
    for it in range(restarts):
        rng.shuffle(pts); p = [0] + pts[:] + [0]
        improved = True
        while improved:
            improved = False
            for i in range(1, len(p) - 2):
                for j in range(i + 1, len(p) - 1):
                    q = p[:i] + p[i:j + 1][::-1] + p[j + 1:]
                    if tourcost(q) < tourcost(p): p = q; improved = True
            for i in range(1, len(p) - 1):
                x = p[i]; rest = p[:i] + p[i + 1:]
                for j in range(1, len(rest)):
                    q = rest[:j] + [x] + rest[j:]
                    if tourcost(q) < tourcost(p): p = q; improved = True; break
                if improved: break
        if best is None or tourcost(p) < tourcost(best): best = p
    return best, tourcost(best)

def irl1(lam, iters=30, restarts=10, seed=3):
    from scipy.optimize import linprog
    A, r = rows_of(lam); n = A.shape[1]; rng = np.random.default_rng(seed); best = None
    for rs in range(restarts):
        w = np.ones(n) if rs == 0 else rng.uniform(0.5, 1.5, n)
        for it in range(iters):
            # min w.|c|  s.t. A c = r ; c = u - v
            res = linprog(np.concatenate([w, w]), A_eq=np.hstack([A, -A]), b_eq=r, bounds=(0, None), method='highs')
            c = res.x[:n] - res.x[n:]
            w = 1.0 / (np.abs(c) + 1e-3)
        sup = [m for m in range(n) if abs(c[m]) > 1e-7]
        # prune greedily
        for m in sorted(sup, key=lambda m: abs(c[m])):
            t = [x for x in sup if x != m]
            if feasible(A, r, t): sup = t
        if feasible(A, r, sup) and (best is None or len(sup) < len(best)): best = sorted(sup)
    return best
