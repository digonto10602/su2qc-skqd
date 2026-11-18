"""Frame simulator + Z/8 phase solver for the F3 fold frame (round 4)."""
import pickle, itertools, cmath, numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
D = pickle.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/data.pkl', 'rb'))
NQ = 8; N = 1 << NQ; PIV = 1
_, S80, H80 = D['eta=+1']; S80 = [int(s) for s in S80]; H80 = np.asarray(H80)
W8 = np.exp(1j * np.pi / 4)

def qc_op(op, kind):
    """return qiskit circuit for op with given kind"""
    qc = QuantumCircuit(NQ)
    nm = op[0]
    if nm == 'cx': qc.cx(op[1], op[2]); return qc
    if nm == 'z': qc.z(op[1]); return qc
    if nm == 'x': qc.x(op[1]); return qc
    _, a, pa, c, pc, t = op
    if not pa: qc.x(a)
    if not pc: qc.x(c)
    if nm == 'cch':
        qc.sdg(t); qc.h(t); qc.t(t); qc.h(t); qc.s(t)
    if kind == 'ccx': qc.ccx(a, c, t)
    elif kind == 'rccx': qc.rccx(a, c, t)
    elif kind == 'rccx2': qc.rccx(c, a, t)
    elif kind in ('rel4', 'rel4c'):
        p, q = ('t', 'tdg') if kind == 'rel4' else ('tdg', 't')
        qc.h(t); getattr(qc, p)(t); qc.cx(a, t); getattr(qc, q)(t); qc.cx(c, t); getattr(qc, p)(t)
        qc.cx(a, t); getattr(qc, q)(t); qc.cx(c, t); qc.h(t)
    if nm == 'cch':
        qc.sdg(t); qc.h(t); qc.tdg(t); qc.h(t); qc.s(t)
    if not pa: qc.x(a)
    if not pc: qc.x(c)
    return qc

CXC = {'ccx': 6, 'rccx': 3, 'rccx2': 3, 'rel4': 4, 'rel4c': 4}
_UC = {}
def U_of(op, kind):
    k = (op, kind)
    if k not in _UC: _UC[k] = Operator(qc_op(op, kind)).data
    return _UC[k]

def op_cx(op, kind):
    if op[0] == 'cx': return 1
    if op[0] in ('z', 'x'): return 0
    return CXC[kind]

def frame_U(ops, kinds, phases=None):
    """phases: dict pos -> list of (wire, k) T^k inserted before op pos (pos==len(ops): at end)"""
    V = np.eye(N, dtype=complex)
    for i in range(len(ops) + 1):
        if phases and i in phases:
            d = np.ones(N, complex)
            for w, k in phases[i]:
                d *= W8 ** (k * ((np.arange(N) >> w) & 1))
            V = d[:, None] * V
        if i < len(ops): V = U_of(ops[i], kinds[i]) @ V
    return V

def pivot(V, piv=PIV):
    Vs = V[:, S80]; G = Vs @ H80 @ Vs.conj().T
    occ = np.abs(Vs).sum(1) > 1e-9; pb = 1 << piv
    lam = {}; G2 = G.copy()
    for s in range(N):
        if s & pb: continue
        if occ[s] or occ[s | pb]:
            lam[s] = G[s, s | pb]; G2[s, s | pb] = 0; G2[s | pb, s] = 0
    return lam, np.abs(G2).max(), occ

def components():
    n = len(S80); comp = [-1] * n; c = 0
    for i in range(n):
        if comp[i] >= 0: continue
        st = [i]
        while st:
            u = st.pop()
            if comp[u] >= 0: continue
            comp[u] = c
            st += [j for j in range(n) if abs(H80[u, j]) > 1e-12 and comp[j] < 0]
        c += 1
    return comp, c

# ---------- Z/8 linear algebra ----------
def solve_z8(A, b):
    """solve A x = b mod 8. returns (x0, nullspace generators list) or None"""
    A = np.array(A, dtype=np.int64) % 8; b = np.array(b, dtype=np.int64) % 8
    m, n = A.shape
    M = np.concatenate([A, b[:, None]], axis=1)
    colperm = list(range(n))
    T = np.eye(n, dtype=np.int64)  # column ops: x = T y
    r = 0
    piv_info = []
    while r < m and r < n:
        sub = M[r:, r:n]
        if not sub.any(): break
        val = np.full(sub.shape, 9)
        nz = sub != 0
        v2 = np.where(sub % 2 == 1, 0, np.where(sub % 4 == 2, 1, 2))
        val[nz] = v2[nz]
        i, j = np.unravel_index(np.argmin(val), val.shape)
        i += r; j += r
        M[[r, i]] = M[[i, r]]
        M[:, [r, j]] = M[:, [j, r]]; T[:, [r, j]] = T[:, [j, r]]
        p = M[r, r]; v = 0
        while p % 2 == 0: p //= 2; v += 1
        inv = pow(int(p), -1, 8)
        M[r] = (M[r] * inv) % 8  # pivot now 2^v
        T[:, r] = T[:, r] * 1  # row scaling doesn't affect x
        pv = 1 << v
        for i2 in range(m):
            if i2 != r and M[i2, r] % 8:
                f = (M[i2, r] // pv)
                M[i2] = (M[i2] - f * M[r]) % 8
        for j2 in range(r + 1, n):
            if M[r, j2] % 8:
                f = M[r, j2] // pv
                M[:, j2] = (M[:, j2] - f * M[:, r]) % 8
                T[:, j2] = (T[:, j2] - f * T[:, r]) % 8
        piv_info.append(v); r += 1
    # now M[:, :n] diagonal-ish (diag 2^v in first r) ; solve
    y = np.zeros(n, dtype=np.int64); gens = []
    for i in range(r):
        pv = 1 << piv_info[i]
        if M[i, n] % pv: return None
        y[i] = M[i, n] // pv
        if piv_info[i] > 0:
            g = np.zeros(n, dtype=np.int64); g[i] = 8 // pv; gens.append(g)
    if (M[r:, n] % 8).any(): return None
    for j in range(r, n):
        g = np.zeros(n, dtype=np.int64); g[j] = 1; gens.append(g)
    x0 = (T @ y) % 8
    gens = [(T @ g) % 8 for g in gens]
    return x0, gens

def exact_kind(op):
    return 'ccx' if op[0] in ('ccx', 'cch', 'rccx') else None

def logw(z):
    k = cmath.phase(z) / (np.pi / 4); r = round(k)
    assert abs(k - r) < 1e-6 and abs(abs(z) - 1) < 1e-6, z
    return r % 8

def track(ops, kinds, comp_free=True, quad=()):
    """Build the Z/8 system. quad: list of (pos, w1, w2) optional paid CS positions (var counts).
    returns dict with A rows, rhs, var names, bright slots, Phi_end."""
    n = len(ops)
    comp, nc = components()
    var = {}
    def V(key):
        if key not in var: var[key] = len(var)
        return var[key]
    for pos in range(n + 1):
        for w in range(NQ): V(('t', pos, w))
    for (pos, a, b) in quad: V(('cs', pos, a, b))
    if comp_free:
        for c in range(nc): V(('comp', c))
    nv = len(var)
    Phi = {}
    for i, s in enumerate(S80):
        r = np.zeros(nv + 1, np.int64)
        if comp_free: r[var[('comp', comp[i])]] = 1
        Phi[s] = r
    rows = []
    Vt = np.eye(N, dtype=complex)[:, S80]
    for pos in range(n + 1):
        for s, r in Phi.items():
            for w in range(NQ):
                if (s >> w) & 1: r[var[('t', pos, w)]] += 1
            for (qp, a, b) in quad:
                if qp == pos and (s >> a) & 1 and (s >> b) & 1: r[var[('cs', qp, a, b)]] += 2
        if pos == n: break
        op = ops[pos]; ek = exact_kind(op)
        Ue = U_of(op, ek); Uk = U_of(op, kinds[pos]) if ek else Ue
        Dm = Uk @ Ue.conj().T
        d = np.diag(Dm)
        assert np.abs(Dm - np.diag(d)).max() < 1e-9, (op, kinds[pos])
        new = {}
        for s, r in Phi.items():
            col = Ue[:, s]; nz = np.nonzero(np.abs(col) > 1e-9)[0]
            if len(nz) == 1:
                u = int(nz[0])
                if u in new:
                    rows.append((new[u] - r) % 8)
                else: new[u] = r.copy()
            else:
                for s2 in Phi:
                    pass
                partner = [int(u) for u in nz]
                # partner input state t: the other basis state mapping into same pair
                for u in partner:
                    if u in new:
                        rows.append((new[u] - r) % 8)
                    else: new[u] = r.copy()
        # relative phase of the chosen kind
        for u, r in new.items():
            k = logw(d[u])
            if k: r[nv] += k
        Phi = new
        Vt = Uk @ Vt
    return dict(var=var, nv=nv, rows=rows, Phi=Phi)

def end_constraints(Phi, Vexact, nv, piv=PIV):
    lam, bad, occ = pivot(Vexact, piv)
    assert bad < 1e-9
    pb = 1 << piv
    bright = [s for s, v in lam.items() if abs(v) > 1e-9]
    rows = []; diffs = []
    for s in bright:
        dvec = (Phi[s] - Phi[s | pb]) % 8
        rows.append((2 * dvec) % 8); diffs.append(dvec)
    return bright, rows, diffs, lam
