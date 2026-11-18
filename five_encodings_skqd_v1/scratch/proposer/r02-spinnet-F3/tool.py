import importlib.util, sys, numpy as np, itertools, math
spec = importlib.util.spec_from_file_location("par", "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/spinnet-hop/F3/001-canon-gadget.py")
par = importlib.util.module_from_spec(spec); spec.loader.exec_module(par)
import fenc.compress.tasks as T
_task = T.get("spinnet-hop")
_cases = {c.key: c for c in _task.cases("full")}
def load(key, theta=0.37):
    return _cases[key].context(theta)

class Prob:
    def __init__(self, ctx, nanc=0):
        self.ctx = ctx
        self.n = ctx.n_data + nanc
        self.st = [int(s) for s in ctx.states]
        self.h = np.asarray(ctx.h, dtype=complex)
        self.hs = par._Hs(self.h)
        self.m = len(self.st)
        C = np.zeros((2 ** self.n, self.m), dtype=complex)
        for i, s in enumerate(self.st):
            C[s, i] = 1
        self.C = C
        self.roles = ctx.roles
    def frame(self, ops):
        return par._run(ops, self.n, self.C)
    def pivot(self, ops, L=None, WC=None):
        if WC is None:
            WC = self.frame(ops)
        if L is None:
            L = self.roles["link"]
        return par._pivot_g(WC, self.hs, L, self.n)
    def cost(self, ops, L=None, flag=True):
        out = self.pivot(ops, L)
        if out is None:
            return None
        rest, idx, g = out
        if flag:
            syn = par._rot_synth(rest, idx, g, -1)
        else:
            f = par._walsh_fit(rest, idx, g)
            syn = (f[0], "direct", f)
        return syn

# ---------------- exact-ish Walsh optimizer --------------------------------
from functools import lru_cache
def tour_cost(terms):
    """min CX of a parity walk from 0 through all term masks back to 0 (target L), Held-Karp"""
    terms = [t for t in terms if t]
    k = len(terms)
    if k == 0:
        return 0, []
    pc = lambda x: bin(x).count("1")
    INF = 10 ** 9
    dp = [[INF] * k for _ in range(1 << k)]
    par_ = [[-1] * k for _ in range(1 << k)]
    for i, t in enumerate(terms):
        dp[1 << i][i] = pc(t)
    for S in range(1, 1 << k):
        for i in range(k):
            if dp[S][i] >= INF or not (S >> i) & 1:
                continue
            for j in range(k):
                if (S >> j) & 1:
                    continue
                c = dp[S][i] + pc(terms[i] ^ terms[j])
                if c < dp[S | 1 << j][j]:
                    dp[S | 1 << j][j] = c
                    par_[S | 1 << j][j] = i
    full = (1 << k) - 1
    best, bi = min((dp[full][i] + pc(terms[i]), i) for i in range(k))
    order = []
    S, i = full, bi
    while i != -1:
        order.append(terms[i])
        pi = par_[S][i]
        S ^= 1 << i
        i = pi
    return best, order[::-1]

def walsh_min(idx, vals, nb, maxd=4, tol=1e-9):
    """idx: pattern ints over nb bits, vals: required g. returns (cost, coef dict mask->c)"""
    idx = np.asarray(idx); vals = np.asarray(vals, float)
    # dedupe
    d = {}
    for i, v in zip(idx.tolist(), vals.tolist()):
        if i in d and abs(d[i] - v) > tol:
            return None
        d[i] = v
    pts = np.array(sorted(d)); fv = np.array([d[p] for p in pts])
    masks = np.arange(1 << nb)
    par = np.array([[bin(int(p) & int(mk)).count("1") & 1 for mk in masks] for p in pts])
    A = 1.0 - 2.0 * par  # rows pts, cols characters
    c0, res, rk, sv = np.linalg.lstsq(A, fv, rcond=None)
    if np.abs(A @ c0 - fv).max() > 1e-8:
        return None
    # nullspace
    u, s, vt = np.linalg.svd(A)
    r = int((s > 1e-9).sum())
    N = vt[r:].T  # (2^nb, dim)
    dim = N.shape[1]
    cands = [c0]
    if dim > 0 and dim <= maxd:
        ncol = N.shape[0]
        for comb in itertools.combinations(range(1, ncol), dim):
            M = N[list(comb)]
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            t = np.linalg.solve(M, -c0[list(comb)])
            cands.append(c0 + N @ t)
    elif dim > maxd:
        return ("dim", dim)
    best = None
    seen = set()
    for c in cands:
        sup = tuple(int(m) for m in masks[1:] if abs(c[m]) > 1e-9)
        if sup in seen:
            continue
        seen.add(sup)
        if len(sup) > 12:
            continue
        cost, order = tour_cost(list(sup))
        if best is None or cost < best[0]:
            best = (cost, {int(m): float(c[m]) for m in masks if abs(c[m]) > 1e-9}, order)
    return best

_MG = np.eye(8, dtype=complex)
_MG[[3, 7]] = _MG[[7, 3]]
_MG[5, 5] = -1
_orig_apply = par._apply
def _apply2(state, n, op):
    if op[0] == "mg":
        return par._mat3(state, n, _MG, [op[1], op[2], op[3]])
    if op[0] == "cs":
        return par._ctrl(state, n, par._S, op[1], op[2])
    return _orig_apply(state, n, op)
par._apply = _apply2
COST = {"cx": 1, "cz": 1, "ch": 1, "mg": 3, "rccx": 3, "ccx": 6, "cs": 2, "csdg": 2}
def cxcost(ops):
    return sum(COST.get(o[0], 0) for o in ops)
def inv(ops):
    out = []
    for o in reversed(ops):
        if o[0] in ("mg",):
            out.append(o)
        else:
            out += par._inv([o])
    return out
