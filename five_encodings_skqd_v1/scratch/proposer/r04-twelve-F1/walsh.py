import numpy as np, itertools
def wht(f):
    n = len(f); F = np.array(f, float).copy(); h = 1
    while h < n:
        for i in range(0, n, 2*h):
            a = F[i:i+h].copy(); b = F[i+h:i+2*h].copy(); F[i:i+h] = a+b; F[i+h:i+2*h] = a-b
        h *= 2
    return F / n
# f = A + B*(1 - chi1 - chi3 - chi13)/2, feature an = !w1 & !w3 ; per coset of K={0,e1,e3,e13}
K = [0, 2, 8, 10]
T = np.eye(4) - 0.5*np.ones((4,4))   # acts within coset (index order K), B-hat -> contribution
def coset_options(fh, base, maxextra=0):
    """all (costA,costB) decompositions with minimal (or minimal+maxextra) support; returns list of (A dict, B dict)"""
    v = np.array([fh[base ^ k] for k in K])
    best = None; out = []
    for nb in range(5):
        for SB in itertools.combinations(range(4), nb):
            # fhat - T[:,SB] b must be supported on SA; minimize |SA| given b free: solve over subsets SA
            for na in range(5):
                for SA in itertools.combinations(range(4), na):
                    M = np.concatenate([np.eye(4)[:, list(SA)], T[:, list(SB)]], axis=1)
                    if M.shape[1] == 0:
                        ok = np.abs(v).max() < 1e-9; sol = np.zeros(0)
                    else:
                        sol = np.linalg.lstsq(M, v, rcond=None)[0]; ok = np.abs(M @ sol - v).max() < 1e-9
                    if ok and np.all(np.abs(sol) > 1e-9):
                        c = na + nb
                        if best is None or c < best: best = c
                        out.append((c, {base ^ K[i]: sol[j] for j, i in enumerate(SA)}, {base ^ K[i]: sol[len(SA)+j] for j, i in enumerate(SB)}))
    return [o for o in out if o[0] <= best + maxextra]
def min_support(f, maxextra=0):
    fh = wht(f); seen = set(); res = []
    for base in range(64):
        rep = min(base ^ k for k in K)
        if rep in seen: continue
        seen.add(rep); res.append(coset_options(fh, rep, maxextra))
    return res

_cache = {}
def coset_min(v):
    key = tuple(np.round(v, 9))
    if key in _cache: return _cache[key]
    best = None; outs = []
    for tot in range(9):
        for nb in range(min(tot, 4) + 1):
            na = tot - nb
            if na > 4: continue
            for SB in itertools.combinations(range(4), nb):
                for SA in itertools.combinations(range(4), na):
                    M = np.concatenate([np.eye(4)[:, list(SA)], T[:, list(SB)]], axis=1)
                    if M.shape[1] == 0:
                        ok = np.abs(v).max() < 1e-9; sol = np.zeros(0)
                    else:
                        sol = np.linalg.lstsq(M, v, rcond=None)[0]; ok = np.abs(M @ sol - v).max() < 1e-9
                    if ok and np.all(np.abs(sol) > 1e-9):
                        outs.append((tot, SA, SB, sol))
        if outs: break
    _cache[key] = outs
    return outs
def min_support_fast(f):
    fh = wht(f); res = []
    for rep in range(64):
        if any((rep ^ k) < rep for k in K): continue
        v = np.array([fh[rep ^ k] for k in K])
        opts = coset_min(v)
        res.append([(t, {rep ^ K[i]: s[j] for j, i in enumerate(SA)}, {rep ^ K[i]: s[len(SA) + j] for j, i in enumerate(SB)}) for t, SA, SB, s in opts])
    return res
