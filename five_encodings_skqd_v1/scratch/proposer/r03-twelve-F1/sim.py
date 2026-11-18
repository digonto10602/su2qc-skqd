"""Small statevector simulator + pivot-form analysis for twelve-hop frames."""
import numpy as np, itertools
S = np.load('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F1/S.npy')
H = np.load('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F1/H.npy')
SQ2 = 1/np.sqrt(2)
Hm = np.array([[1,1],[1,-1]])*SQ2
X = np.array([[0,1],[1,0]],complex)
Z = np.diag([1,-1]).astype(complex)
CXCOST = {'cx':1,'cz':1,'ch':1,'ccx':6,'ccz':6,'rccx':3,'swap':3,'x':0,'z':0,'h':0,'s':0,'sdg':0,'cs':2,'csdg':2}

def apply1(V, n, q, U):
    sh = V.shape
    T = V.reshape((2**(n-1-q), 2, 2**q, -1))
    T = np.einsum('ab,ibjk->iajk', U, T)
    return T.reshape(sh)

def apply_ctrl(V, n, ctrls, q, U):
    # ctrls: list of (qubit, value)
    idx = np.arange(2**n)
    mask = np.ones(2**n, bool)
    for c, v in ctrls:
        mask &= ((idx >> c) & 1) == v
    W = apply1(V, n, q, U)
    out = V.copy()
    out[mask] = W[mask]
    return out

RCCX = None
def rccx_matrix():
    # qiskit RCCXGate (c1,c2,t) little endian q0=c1,q1=c2,q2=t
    from qiskit.circuit.library import RCCXGate
    from qiskit.quantum_info import Operator
    return Operator(RCCXGate()).data

def apply_gate(V, n, g):
    k = g[0]; a = g[1:]
    if k == 'x': return apply1(V, n, a[0], X)
    if k == 'z': return apply1(V, n, a[0], Z)
    if k == 'h': return apply1(V, n, a[0], Hm)
    if k == 's': return apply1(V, n, a[0], np.diag([1,1j]))
    if k == 'sdg': return apply1(V, n, a[0], np.diag([1,-1j]))
    if k == 'cx': return apply_ctrl(V, n, [(a[0],1)], a[1], X)
    if k == 'cz': return apply_ctrl(V, n, [(a[0],1)], a[1], Z)
    if k == 'cs': return apply_ctrl(V, n, [(a[0],1)], a[1], np.diag([1,1j]))
    if k == 'csdg': return apply_ctrl(V, n, [(a[0],1)], a[1], np.diag([1,-1j]))
    if k == 'ch': return apply_ctrl(V, n, [(a[0],1)], a[1], Hm)
    if k == 'ccx': return apply_ctrl(V, n, [(a[0],1),(a[1],1)], a[2], X)
    if k == 'ccz': return apply_ctrl(V, n, [(a[0],1),(a[1],1)], a[2], Z)
    if k == 'cch': return apply_ctrl(V, n, [(a[0],1),(a[1],1)], a[2], Hm)
    if k == 'rccx':
        global RCCX
        if RCCX is None: RCCX = rccx_matrix()
        c1, c2, t = a
        idx = np.arange(2**n)
        sub = ((idx >> c1) & 1) + 2*((idx >> c2) & 1) + 4*((idx >> t) & 1)
        base = idx & ~((1<<c1)|(1<<c2)|(1<<t))
        out = np.zeros_like(V)
        for col in range(8):
            for row in range(8):
                m = RCCX[row, col]
                if abs(m) < 1e-12: continue
                src = base | ((col&1)<<c1) | (((col>>1)&1)<<c2) | (((col>>2)&1)<<t)
                sel = sub == col
                dst = base[sel] | ((row&1)<<c1) | (((row>>1)&1)<<c2) | (((row>>2)&1)<<t)
                out[dst] += m * V[idx[sel]]
        return out
    raise ValueError(k)

def run(gates, n, cols=None):
    if cols is None:
        V = np.zeros((2**n, len(S)), complex)
        V[S, np.arange(len(S))] = 1
    else:
        V = cols
    for g in gates:
        V = apply_gate(V, n, g)
    return V

def cost(gates):
    return sum(CXCOST[g[0]] if g[0] in CXCOST else (6 if g[0]=='cch' else 0) for g in gates)

def analyze(gates, n, pivot=6, Hmat=None, tol=1e-9, verbose=False):
    """Return (ok, req) with req: dict slot-> required g (in units of the generator), None for DC."""
    if Hmat is None: Hmat = H
    V = run(gates, n)
    K = V @ Hmat @ V.conj().T
    occ = np.abs(V).sum(axis=1) > tol
    pb = 1 << pivot
    req = {}
    bad = 0
    G = np.zeros_like(K)
    for s in range(2**n):
        if s & pb: continue
        a, b = s, s | pb
        kab = K[b, a]
        if abs(kab) > tol:
            if abs(kab.imag) > tol: bad += 1
            req[s] = kab.real
            G[a, b] = G[b, a] = kab.real
        elif occ[a] or occ[b]:
            req[s] = 0.0
        else:
            req[s] = None
    err = np.abs(G @ V - K @ V).max()
    return err < 1e-9 and bad == 0, req, err, V

def walsh_fit(req, wires, masks):
    """least squares fit of required values with Walsh terms over given wires; return max residual and coeffs"""
    rows = []; rhs = []
    for s, v in req.items():
        if v is None: continue
        bits = [(s >> w) & 1 for w in wires]
        rows.append([(-1) ** sum(bits[k] for k in range(len(wires)) if (m >> k) & 1) for m in masks])
        rhs.append(v)
    A = np.array(rows, float); r = np.array(rhs)
    c, *_ = np.linalg.lstsq(A, r, rcond=None)
    return np.abs(A @ c - r).max(), c

def apply_phase_ctrl(V, n, ctrls, ph):
    idx = np.arange(2**n)
    mask = np.ones(2**n, bool)
    for c, v in ctrls:
        mask &= ((idx >> c) & 1) == v
    out = V.copy(); out[mask] *= ph
    return out

_apply_gate_base = apply_gate
def apply_gate(V, n, g):
    k = g[0]
    if k == 'rcch':   # ('rcch', c1, v1, c2, v2, t, sign)  CCH * CS^{sign*-1}: phase exp(-i*sign*pi/2) when controls hit
        _, c1, v1, c2, v2, t, sg = g
        V = apply_ctrl(V, n, [(c1, v1), (c2, v2)], t, Hm)
        return apply_phase_ctrl(V, n, [(c1, v1), (c2, v2)], np.exp(-1j*sg*np.pi/2))
    if k == 'rccx4':  # CCX * CS^{-sign}
        _, c1, v1, c2, v2, t, sg = g
        V = apply_ctrl(V, n, [(c1, v1), (c2, v2)], t, X)
        return apply_phase_ctrl(V, n, [(c1, v1), (c2, v2)], np.exp(-1j*sg*np.pi/2))
    if k == 'nccx':   # exact ccx with polarities
        _, c1, v1, c2, v2, t = g
        return apply_ctrl(V, n, [(c1, v1), (c2, v2)], t, X)
    if k == 'ph':     # ('ph', [(q,v),...], phase)
        return apply_phase_ctrl(V, n, g[1], g[2])
    return _apply_gate_base(V, n, g)

CXCOST.update({'rcch':4, 'rccx4':4, 'nccx':6, 'ph':0})
def cost(gates):
    return sum(CXCOST.get(g[0], 0) for g in gates)

_apply_gate_base2 = apply_gate
def apply_gate(V, n, g):
    k = g[0]
    if k == 't': return apply1(V, n, g[1], np.diag([1, np.exp(1j*np.pi/4)]))
    if k == 'tdg': return apply1(V, n, g[1], np.diag([1, np.exp(-1j*np.pi/4)]))
    return _apply_gate_base2(V, n, g)
