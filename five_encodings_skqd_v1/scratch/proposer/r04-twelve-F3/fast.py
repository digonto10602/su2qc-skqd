import sys, itertools, time, numpy as np, cmath
sys.path.insert(0, '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from fr import *

def snf8(A):
    """returns U (m x m), T (n x n), vals list of valuations v_i (pivot 2^v) s.t. U A T = diag(2^v_i) (first r)"""
    A = np.array(A, dtype=np.int64) % 8
    m, n = A.shape
    M = np.concatenate([A, np.eye(m, dtype=np.int64)], axis=1)
    T = np.eye(n, dtype=np.int64); r = 0; vals = []
    while r < m and r < n:
        sub = M[r:, r:n]
        if not sub.any(): break
        val = np.where(sub == 0, 9, np.where(sub % 2 == 1, 0, np.where(sub % 4 == 2, 1, 2)))
        i, j = np.unravel_index(np.argmin(val), val.shape); i += r; j += r
        M[[r, i]] = M[[i, r]]
        M[:, [r, j]] = M[:, [j, r]]; T[:, [r, j]] = T[:, [j, r]]
        p = int(M[r, r]); v = 0
        while p % 2 == 0: p //= 2; v += 1
        M[r] = (M[r] * pow(p, -1, 8)) % 8
        pv = 1 << v
        for i2 in range(m):
            if i2 != r and M[i2, r] % 8:
                M[i2] = (M[i2] - (M[i2, r] // pv) * M[r]) % 8
        for j2 in range(r + 1, n):
            if M[r, j2] % 8:
                f = M[r, j2] // pv
                M[:, j2] = (M[:, j2] - f * M[:, r]) % 8; T[:, j2] = (T[:, j2] - f * T[:, r]) % 8
        vals.append(v); r += 1
    return M[:, n:], T, vals

class System:
    def __init__(self, ops, kopts, piv=PIV, quad=()):
        self.ops = ops; self.n = len(ops)
        self.kopts = kopts  # dict pos -> list of kinds
        comp, nc = components()
        var = {}
        for pos in range(self.n + 1):
            for w in range(NQ): var[('t', pos, w)] = len(var)
        for q in quad: var[('cs',) + tuple(q)] = len(var)
        for c in range(nc): var[('comp', c)] = len(var)
        nv = len(var)
        kcol = {}
        for pos, ks in kopts.items():
            for k in ks: kcol[(pos, k)] = nv + len(kcol)
        ncol = nv + len(kcol)
        Phi = {}
        for i, s in enumerate(S80):
            r = np.zeros(ncol, np.int64); r[var[('comp', comp[i])]] = 1; Phi[s] = r
        rows = []
        for pos in range(self.n + 1):
            for s, r in Phi.items():
                for w in range(NQ):
                    if (s >> w) & 1: r[var[('t', pos, w)]] += 1
                for q in quad:
                    if q[0] == pos and (s >> q[1]) & 1 and (s >> q[2]) & 1: r[var[('cs',) + tuple(q)]] += 2
            if pos == self.n: break
            op = ops[pos]; ek = exact_kind(op)
            Ue = U_of(op, ek)
            new = {}
            for s, r in Phi.items():
                nz = np.nonzero(np.abs(Ue[:, s]) > 1e-9)[0]
                for u in nz:
                    u = int(u)
                    if u in new: rows.append((new[u] - r) % 8)
                    else: new[u] = r.copy()
            if pos in kopts:
                for k in kopts[pos]:
                    d = np.diag(U_of(op, k) @ Ue.conj().T)
                    Dm = U_of(op, k) @ Ue.conj().T
                    assert np.abs(Dm - np.diag(d)).max() < 1e-9, (op, k)
                    for u, r in new.items():
                        r[kcol[(pos, k)]] += logw(d[u])
            Phi = new
        self.Ve = frame_U(ops, [exact_kind(o) for o in ops])
        lam, bad, occ = pivot(self.Ve, piv)
        assert bad < 1e-9
        pb = 1 << piv
        self.bright = [s for s, v in lam.items() if abs(v) > 1e-9]
        self.lam = lam
        self.diffs = np.array([(Phi[s] - Phi[s | pb]) % 8 for s in self.bright])
        rows += [(2 * d) % 8 for d in self.diffs]
        R = np.unique(np.array(rows) % 8, axis=0)
        R = R[R.any(axis=1)]
        self.A = R[:, :nv]; self.K = R[:, nv:]
        self.var = var; self.nv = nv; self.kcol = kcol
        self.U, self.T, self.vals = snf8(self.A)
        self.r = len(self.vals)
        self.Phi = Phi

    def solve(self, assign):
        """assign: dict pos->kind. returns (x0, gens, signs0, sign_gens) or None"""
        b = np.zeros(self.A.shape[0], np.int64)
        for pos, k in assign.items():
            if (pos, k) in self.kcol: b -= self.K[:, self.kcol[(pos, k)] - self.nv]
        b %= 8
        bp = (self.U @ b) % 8
        if (bp[self.r:] % 8).any(): return None
        y = np.zeros(self.A.shape[1], np.int64); gens = []
        for i, v in enumerate(self.vals):
            pv = 1 << v
            if bp[i] % pv: return None
            y[i] = bp[i] // pv
            if v: g = np.zeros_like(y); g[i] = 8 // pv; gens.append(g)
        x0 = (self.T @ y) % 8
        if getattr(self, 'sbasis', None) is None:
            for j in range(self.r, self.A.shape[1]):
                g = np.zeros_like(y); g[j] = 1; gens.append(g)
            gens = [(self.T @ g) % 8 for g in gens]
            self.gens = gens
        gens = self.gens
        # sign bits
        kc = np.zeros(self.K.shape[1], np.int64)
        for pos, k in assign.items():
            if (pos, k) in self.kcol: kc[self.kcol[(pos, k)] - self.nv] = 1
        D = self.diffs[:, :self.nv]; Dk = self.diffs[:, self.nv:]
        d0 = (D @ x0 + Dk @ kc) % 8
        assert (d0 % 4 == 0).all()
        s0 = (d0 // 4) % 2
        if getattr(self, 'sbasis', None) is None:
            sg = []
            for g in gens:
                dg = (D @ g) % 8; assert (dg % 4 == 0).all(); sg.append((dg // 4) % 2)
            self.sbasis = gf2_span(sg)
        return x0, gens, s0, self.sbasis

def gf2_span(vecs):
    basis = []
    for v in vecs:
        v = v.copy() % 2
        for bvec in basis:
            p = np.nonzero(bvec)[0][0]
            if v[p]: v = (v + bvec) % 2
        if v.any(): basis.append(v)
    return basis

def phases_of(x, var):
    ph = {}
    for key, j in var.items():
        if key[0] == 't' and x[j] % 8: ph.setdefault(key[1], []).append((key[2], int(x[j] % 8)))
    return ph

def solve_pattern(sy, assign, sigma):
    """full solve with fixed sign bits sigma (list over sy.bright). returns x minimizing T count (greedy)"""
    from fr import solve_z8
    nv = sy.nv
    kc = np.zeros(sy.K.shape[1], np.int64)
    for pos, k in assign.items():
        if (pos, k) in sy.kcol: kc[sy.kcol[(pos, k)] - nv] = 1
    rows = list(sy.A); rhs = list((-(sy.K @ kc)) % 8)
    D = sy.diffs[:, :nv]; Dk = sy.diffs[:, nv:]
    for i, sg in enumerate(sigma):
        rows.append(D[i]); rhs.append((4 * sg - Dk[i] @ kc) % 8)
    sol = solve_z8(np.array(rows), np.array(rhs))
    if sol is None: return None
    x, gens = sol
    tv = [j for key, j in sy.var.items() if key[0] == 't']
    def score(x):
        xs = x[tv] % 8
        return (int((xs % 2).sum()), int((xs != 0).sum()))
    best = score(x); improved = True
    while improved:
        improved = False
        for g in gens:
            for m in (1, 2, 3, 4, 5, 6, 7):
                y = (x + m * g) % 8; sc = score(y)
                if sc < best: x, best, improved = y, sc, True
    return x, best
