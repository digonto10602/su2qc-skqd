"""Tester 006 -- independent qubit-level check of TwelveCodec.encode at 2x2 (20 qubits, dim 2^20).

Operators are built here from METHODS section 4 / Paulo Eq. 28 as sparse 2^20 x 2^20 matrices (kron chains,
qubit k = bit k, little-endian).  Not used: tests/acceptance/qubit_ops.py, fenc.codecs.twelve internals (only
encode() is called), fenc terms.  Used: the package model (lattice geometry + the package Hamiltonian blocks as the
*target*), vendored su2plaq.su2.algebra.paulo_U only as a cross-check of my 8x8 link matrices.
"""
import json, subprocess, sys, time
import numpy as np
import scipy.sparse as sp

STUDY = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1"
sys.path[:0] = [STUDY + "/src", STUDY + "/vendor/su2qc-encoding-0eb4b72/src"]
import fenc.ks as ks
from fenc.codecs import get_codec
from su2plaq.su2.algebra import paulo_U, PAULO_ORDER

Lx = 2
M = ks.model(Lx)
lat = M.lat
NL, NS = lat.n_links, lat.n_sites
NQ = 3 * NL + 2 * NS
F0 = 3 * NL
assert NQ == 20
DIM = 1 << NQ
codec = get_codec("twelve", Lx)
nb = M.basis.dim

# ---------------------------------------------------------------- encoded vectors V (2^20 x nb), columns = encode(k)
rows, cols, vals = [], [], []
for k in range(nb):
    keys, amps = codec.encode(k)
    rows.append(np.asarray(keys, dtype=np.int64)); cols.append(np.full(len(keys), k)); vals.append(np.asarray(amps))
V = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(DIM, nb))
V.sum_duplicates()

# ---------------------------------------------------------------- operators
I2 = sp.identity(2, format="csr", dtype=complex)
Zq = sp.csr_matrix(np.diag([1.0, -1.0]).astype(complex))
Nq = sp.csr_matrix(np.diag([0.0, 1.0]).astype(complex))
SM = sp.csr_matrix(np.array([[0, 1], [0, 0]], dtype=complex))   # sigma^-: |1> -> |0> (basis |0>,|1>), annihilation


def chain(ops):
    """ops: dict qubit -> 2x2 sparse; kron with qubit NQ-1 leftmost (bit k = little endian)."""
    out = sp.identity(1, format="csr", dtype=complex)
    for q in range(NQ - 1, -1, -1):
        out = sp.kron(out, ops.get(q, I2), format="csr")
    return out


def embed3(l, m8):
    """8x8 matrix on qubits (3l, 3l+1, 3l+2) with local index = bit0 + 2 bit1 + 4 bit2."""
    hi = sp.identity(1 << (NQ - 3 * l - 3), format="csr", dtype=complex)
    lo = sp.identity(1 << (3 * l), format="csr", dtype=complex)
    return sp.kron(sp.kron(hi, sp.csr_matrix(m8), format="csr"), lo, format="csr")


# link operators U_ab on the 3-qubit code (q_j q_m q_m'), Paulo Eq. 28; codes 0:000 ++:111 +-:110 -+:101 --:100
CODE = {"0": 0b000, "++": 0b111, "+-": 0b110, "-+": 0b101, "--": 0b100}
s = {"+": 1.0, "-": -1.0}
bar = {"+": "-", "-": "+"}
col = {0: "+", 1: "-"}  # colour index 0 = '+'


def U8(a, b):
    A, B = col[a], col[b]
    m = np.zeros((8, 8), dtype=complex)
    r = 1 / np.sqrt(2)
    m[CODE[bar[A] + bar[B]], CODE["0"]] = r * s[A] * s[B]
    m[CODE["0"], CODE[A + B]] = r
    return m


# cross-check against vendored paulo_U (5x5 in PAULO_ORDER)
Uv = paulo_U()
dev = 0.0
for a in range(2):
    for b in range(2):
        m = U8(a, b)
        for i, ni in enumerate(PAULO_ORDER):
            for j, nj in enumerate(PAULO_ORDER):
                dev = max(dev, abs(m[CODE[ni], CODE[nj]] - Uv[a][b][i, j]))
print("link-U 8x8 vs vendored paulo_U max dev", dev)

# ---------------------------------------------------------------- terms
f = lambda mu: F0 + mu   # qubit of fermion mode mu = 2x + i


def psi(mu, dag):
    ops = {f(nu): Zq for nu in range(mu)}
    ops[f(mu)] = SM.getH().tocsr() if dag else SM
    return chain(ops)


# own site-index convention x = x1*Ly + x2
Ly = lat.Ly


def coord(x):
    return divmod(x, Ly)


def eta_own(l):
    x, y, kind = lat.links[l]
    x1, x2 = coord(x)
    return 1j if kind == "x" else (-1.0) ** (x1 + x2)


def parity_own(x):
    x1, x2 = coord(x)
    return (x1 + x2) % 2


res = {"commit": subprocess.check_output(["git", "-C", STUDY, "rev-parse", "--short", "HEAD"]).decode().strip(),
       "Lx": Lx, "n_qubits": NQ, "dim_basis": nb, "link_U_vs_paulo_U": dev}


def resid(HV, Hpkg):
    R = HV - V @ sp.csr_matrix(np.asarray(Hpkg.todense()) if sp.issparse(Hpkg) else Hpkg)
    R = R.tocsr()
    return float(np.abs(R.data).max()) if R.nnz else 0.0


# diagonal terms: mass and electric
mass_op = sum((1.0 if parity_own(x) == 0 else -1.0) * (chain({f(2 * x): Nq}) + chain({f(2 * x + 1): Nq})) for x in range(NS))
elec_op = sum(0.75 * chain({3 * l + 2: Nq}) for l in range(NL))
res["mass"] = resid(mass_op @ V, M.terms.mass)
res["electric"] = resid(elec_op @ V, M.terms.electric)
print("mass", res["mass"], "electric", res["electric"], flush=True)

# hopping
Uemb = {}
def Ue(l, a, b):
    if (l, a, b) not in Uemb:
        Uemb[(l, a, b)] = embed3(l, U8(a, b))
    return Uemb[(l, a, b)]

res["hop"] = {}
res["hop_hermitian_dev"] = {}
for l in range(NL):
    x, y, _ = lat.links[l]
    et = eta_own(l)
    assert abs(et - lat.eta(l)) < 1e-15
    H = None
    for a in range(2):
        for b in range(2):
            T = psi(2 * x + a, True) @ Ue(l, a, b) @ psi(2 * y + b, False)
            T = -0.5 * et * T
            Hh = T + T.getH()
            H = Hh if H is None else H + Hh
    # Hermiticity of the qubit operator
    res["hop_hermitian_dev"][l] = float(abs(H - H.getH()).max())
    res["hop"][l] = resid(H @ V, M.terms.hop[l])
    print("hop", l, res["hop"][l], flush=True)

# plaquette:  loop 0 -> 2 -> 3 -> 1 -> 0 derived from the links:  W = sum U_ij(b) U_jk(r) U_lk(t)^dag U_il(l)^dag
res["plaq"] = {}
for P, pl in enumerate(lat.plaquettes):
    # derive the loop from geometry: b: 0->2 forward, r: 2->3 forward, t: 1->3 so 3->1 backward, l: 0->1 so 1->0 backward
    bl, rl, tl, ll = pl["b"], pl["r"], pl["t"], pl["l"]
    L = lat.links
    assert (L[bl][0], L[bl][1]) == (pl["c00"], pl["c10"]) and (L[rl][0], L[rl][1]) == (pl["c10"], pl["c11"])
    assert (L[tl][0], L[tl][1]) == (pl["c01"], pl["c11"]) and (L[ll][0], L[ll][1]) == (pl["c00"], pl["c01"])
    W = None
    for i in range(2):
        for j in range(2):
            for k in range(2):
                for m_ in range(2):
                    T = Ue(bl, i, j) @ Ue(rl, j, k) @ Ue(tl, m_, k).getH() @ Ue(ll, i, m_).getH()
                    W = T if W is None else W + T
    H = W + W.getH()
    res["plaq"][P] = resid(H @ V, M.terms.plaq[P])
    # unitarity-type sanity: restricted to the physical subspace the operator is Hermitian
    G = (V.getH() @ (H @ V)).toarray()
    res["plaq_proj_hermitian_dev"] = float(np.abs(G - G.conj().T).max())
    print("plaq", P, res["plaq"][P], flush=True)


# ---- negative controls and operator magnitudes (sensitivity of the residual)
ctrl = {}
x, y, _ = lat.links[1]
def hopH(l, sgn=1, swap=False, conj_eta=False):
    x, y, _ = lat.links[l]; et = eta_own(l)
    if conj_eta: et = np.conj(et)
    H = None
    for a in range(2):
        for b in range(2):
            bb = (1-b) if swap else b
            T = -0.5 * sgn * et * (psi(2 * x + a, True) @ Ue(l, a, bb) @ psi(2 * y + b, False))
            Hh = T + T.getH(); H = Hh if H is None else H + Hh
    return H
for l in (0, 1):
    ctrl[f"hop{l}_norm_HV_vs_V"] = float(abs(hopH(l) @ V).max())
    ctrl[f"hop{l}_sign_flipped"] = resid(hopH(l, sgn=-1) @ V, M.terms.hop[l])
    ctrl[f"hop{l}_colour_swapped"] = resid(hopH(l, swap=True) @ V, M.terms.hop[l])
    ctrl[f"hop{l}_conj_eta"] = resid(hopH(l, conj_eta=True) @ V, M.terms.hop[l])
pl = lat.plaquettes[0]
def plaq(dag_t=True, dag_l=True):
    W = None
    for i in range(2):
        for j in range(2):
            for k in range(2):
                for m_ in range(2):
                    tt = Ue(pl["t"], m_, k); ll = Ue(pl["l"], i, m_)
                    T = Ue(pl["b"], i, j) @ Ue(pl["r"], j, k) @ (tt.getH() if dag_t else tt) @ (ll.getH() if dag_l else ll)
                    W = T if W is None else W + T
    return W + W.getH()
ctrl["plaq_norm_HV"] = float(abs(plaq() @ V).max())
ctrl["plaq_no_dagger_t"] = resid(plaq(dag_t=False) @ V, M.terms.plaq[0])
ctrl["plaq_no_dagger_l"] = resid(plaq(dag_l=False) @ V, M.terms.plaq[0])
# encoding mutated: flip the sign of every amplitude whose key has bit 1 of link 0 set (sign-map corruption)
V0 = V.copy()
mask = ((np.arange(DIM) >> 1) & 1).astype(float) * -2 + 1
Vbad = sp.diags(mask) @ V
Hh = hopH(0)
Rb = (Hh @ Vbad - Vbad @ sp.csr_matrix(M.terms.hop[0].toarray())).tocsr()
ctrl["hop0_with_corrupted_sign_map"] = float(abs(Rb.data).max())
for k, v in ctrl.items(): print(k, v)
import json; res = json.load(open(STUDY + "/scratch/tester/twelve_check_006.json")); res["controls"] = ctrl
json.dump(res, open(STUDY + "/scratch/tester/twelve_check_006.json", "w"), indent=1, default=float)
