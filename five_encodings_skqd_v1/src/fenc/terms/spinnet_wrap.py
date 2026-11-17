"""Recoupling / corner-bit / sign-gauge wrapper of the vendored spin-network plaquette (METHODS section 5) -- step 3.5.

    exp(-i theta H_plaq_P) = V_P^dag  U_B^{su2qc}(-beta)  V_P,   beta = theta / (2 g^2),   V_P = D_P . B_P . prod_s R_s

on the DedupCodec register (ladder plaquette P).  Everything is SOLVED from the ladder's own coupling table by `solve`:
  R_s  (recoupling)  at each 3-valent corner s whose two plaquette link ends are not its first two ends: a real orthogonal 2x2
       matrix r_s^T on the vertex bit, controlled on the three link bits being 1 (the two states with n = 1); columns of r_s =
       (J_ab = 0, J_ab = 1) eigenvectors of (G_a + G_b)^2 on the two vertex tensors; the sign of the J_ab = 0 column is the
       gauge choice (2^#interior-corners candidates, the first one that gives an affine sign table is used);
  B_P  (corner bits)  cb_c = a & b & c & v at every 3-valent corner (after R_s), a fresh |0> at a 2-valent corner;
  D_P  (sign gauge)  Z_b^const prod_{q in Lambda_P} CZ(b, q) with Lambda_P found by Gaussian elimination over F_2 of
       sign(k_ladder(y)) . sign(k_su2qc(y)) = (-1)^(const + sum_{q in Lambda} y_q).
The table of the ladder after R_s must be a matching with |k| = 2^(1 - n_w/2) (n_w = number of corners whose two plaquette links
carry different flux; k_su2qc = -2, +1, -1/2 for n_w = 0, 2, 4).  `solve` raises RuntimeError -- it does NOT search other gauges --
if a magnitude is wrong or if none of the sign choices makes the table affine (plan 002 section 10: a stop condition).
The vendored circuit is inserted gate for gate, unmodified.
"""
from __future__ import annotations

import copy
import functools
import itertools

import numpy as np

from .. import ks
from ..codecs import get_codec

# sign bit (1 = negative) of the su2qc coupling k_su2qc = -2, +1, -1/2 by n_w = 0, 2, 4
SU2QC_SIGN = {0: 1, 2: 0, 4: 1}


def recoupling(roles: tuple, pair: tuple):
    """(r, M): r = real orthogonal 2x2 with columns (J_pair = 0, J_pair = 1) in the package's iota basis of an interior vertex
    with three flux ends (roles = 'out'/'in' x 3, n = 1); `pair` = end positions of the plaquette's two links; M = the 2x2
    matrix of (G_a + G_b)^2 on the two vertex tensors.  Columns are oriented: r[0, 0] >= 0 and det r = +1."""
    from skqd.fermions import Q_OPS  # noqa: F401  (documented dependency of the vertex tensors)
    from skqd.su2 import spin_matrices
    from skqd.vertex import vertex_tensors

    T = vertex_tensors(tuple((0.5, r) for r in roles), 1, False)
    if len(T) != 2:
        raise RuntimeError("an interior vertex with three flux ends and n = 1 must have two intertwiners")
    J = spin_matrices(0.5)
    dims = [2, 2, 2, 4]

    def emb(op, pos):
        mats = [np.eye(d, dtype=complex) for d in dims]
        mats[pos] = op
        out = np.array([[1.0 + 0j]])
        for m in mats:
            out = np.kron(out, m)
        return out

    G = [[emb(-J[a].T if roles[e] == "out" else J[a], e) for a in range(3)] for e in range(3)]
    Cab = sum((G[pair[0]][a] + G[pair[1]][a]) @ (G[pair[0]][a] + G[pair[1]][a]) for a in range(3))
    V = np.array([t.reshape(-1) for t in T]).T
    Mx = (V.conj().T @ Cab @ V).real
    w, v = np.linalg.eigh(Mx)
    if abs(w[0]) > 1e-9 or abs(w[1] - 2) > 1e-9:
        raise RuntimeError(f"(G_a + G_b)^2 has eigenvalues {w}, expected 0 and 2")
    if v[0, 0] < 0:
        v[:, 0] *= -1
    if np.linalg.det(v) < 0:
        v[:, 1] *= -1
    return v, Mx


def gf2_solve(rows, rhs):
    """Solve sum_{q in row} x_q = rhs over F_2 for the rows (int bit masks); {q: x_q} (free variables 0) or None."""
    piv = []
    for r, b in zip((int(r) for r in rows), rhs):
        for (p, pr, pb) in piv:
            if (r >> p) & 1:
                r ^= pr
                b ^= pb
        if r == 0:
            if b:
                return None
        else:
            piv.append((r.bit_length() - 1, r, b))
    sol: dict = {}
    for (p, pr, pb) in reversed(piv):
        v = pb
        for q in range(p):
            if (pr >> q) & 1:
                v ^= sol.get(q, 0)
        sol[p] = v
    return sol


def _rotation_matrix(M, ends, interior, r):
    """Sparse orthogonal R on the label basis: |new iota> = sum_ip r[ip, iota] |ip> on the vertex of each interior corner s
    (acts only on labels with all three fluxes 1)."""
    import scipy.sparse as sp

    R = sp.identity(M.basis.dim, format="csr")
    for s in interior:
        rows, cols, vals = [], [], []
        for k, (j2, n, io) in enumerate(M.basis.labels):
            if tuple(j2[l] for l, _ in ends[s]) == (1, 1, 1):
                for ip in (0, 1):
                    io2 = list(io)
                    io2[s] = ip
                    rows.append(M.basis.index[(j2, n, tuple(io2))])
                    cols.append(k)
                    vals.append(r[s][ip, io[s]])
            else:
                rows.append(k)
                cols.append(k)
                vals.append(1.0)
        R = sp.csr_matrix((vals, (rows, cols)), shape=R.shape) @ R
    return R


@functools.lru_cache(maxsize=None)
def _solve(Lx: int, P: int) -> dict:
    import scipy.sparse as sp
    from skqd.reference_sim import localize

    codec = get_codec("spinnet", Lx)
    M = ks.model(Lx)
    lat, ends = M.lat, M.lat.ends()
    pl = lat.plaquettes[P]
    corners = [pl["c00"], pl["c10"], pl["c11"], pl["c01"]]
    plinks = [pl[k] for k in "brtl"]
    interior = [s for s in corners if len(ends[s]) == 3]
    base = {}
    for s in interior:
        pos = [i for i, (l, _) in enumerate(ends[s]) if l in plinks]
        base[s] = np.eye(2) if pos == [0, 1] else recoupling(tuple(role for _, role in ends[s]), tuple(pos))[0]
    sup = sorted(int(q) for q in codec.dedup.support("plaq", P))
    flipmask = sum(1 << sup.index(l) for l in plinks)
    ring = ((pl["l"], pl["b"]), (pl["b"], pl["r"]), (pl["r"], pl["t"]), (pl["t"], pl["l"]))
    for choice in itertools.product((1.0, -1.0), repeat=len(interior)):
        r = {s: base[s] @ np.diag([sg, 1.0]) for s, sg in zip(interior, choice)}
        R = _rotation_matrix(M, ends, interior, r)
        Wr = sp.csr_matrix(R.T @ M.terms.plaq[P] @ R)
        Wr.data[np.abs(Wr.data) < 1e-12] = 0
        Wr.eliminate_zeros()
        states, h, pos = localize(M, Wr, sup, codec=codec.dedup)
        rows, rhs, matching = [], [], True
        for i, st in enumerate(states):
            j = pos.get(st ^ flipmask)
            if j is None or abs(h[j, i]) < 1e-12:
                if np.abs(h[:, i]).max() > 1e-12:
                    matching = False              # a bright state with a partner other than the four-link flip
                continue
            bits = {q: (st >> a) & 1 for a, q in enumerate(sup)}
            nw = sum(bits[a] ^ bits[b] for a, b in ring)
            if nw not in SU2QC_SIGN:
                raise RuntimeError(f"2x{Lx} plaquette {P}: odd number of unequal-flux corners ({nw})")
            if abs(abs(h[j, i]) - 2.0 ** (1 - nw / 2)) > 1e-10:
                raise RuntimeError(f"2x{Lx} plaquette {P}: |k| = {abs(h[j, i])} but 2^(1 - n_w/2) = {2.0 ** (1 - nw / 2)} "
                                   f"(n_w = {nw}); plan 002 section 10 stop condition")
            if abs(h[j, i].imag) > 1e-10:
                raise RuntimeError(f"2x{Lx} plaquette {P}: complex coupling {h[j, i]}")
            rows.append((1 << len(sup)) | st)
            rhs.append((1 if h[j, i].real < 0 else 0) ^ SU2QC_SIGN[nw])
        if not matching:
            continue
        sol = gf2_solve(rows, rhs)
        if sol is None:
            continue
        lam = [sup[q] for q in range(len(sup)) if sol.get(q, 0)]
        n_links = lat.n_links
        if any(q >= n_links for q in lam):
            raise RuntimeError(f"2x{Lx} plaquette {P}: the sign gauge involves vertex bits {lam}, expected link bits only")
        return {"r": r, "const": int(sol.get(len(sup), 0)), "links": lam, "corners": corners, "plinks": plinks,
                "interior": interior, "choice": choice, "support": sup, "n_states": len(states)}
    raise RuntimeError(f"2x{Lx} plaquette {P}: no affine sign gauge among the {2 ** len(interior)} recoupling sign choices")


def solve(Lx: int, P: int) -> dict:
    """Wrapper data of plaquette P of the 2 x Lx ladder: r {site: 2x2 ndarray}, const (0/1), links (Lambda_P: link indices =
    link qubits), corners [c00, c10, c11, c01], plinks [b, r, t, l], interior (3-valent corners), choice (sign choice of the
    J_ab = 0 columns), support, n_states.  Raises RuntimeError (never silently) if no affine gauge exists."""
    return copy.deepcopy(_solve(int(Lx), int(P)))


# ------------------------------------------------------------------------------------------------ circuits
def controlled_orth(qc, U, ctrl: int, tgt: int) -> None:
    """Append (controlled on `ctrl`) the real orthogonal 2x2 matrix U on `tgt`:  cz (if det U < 0) then cry."""
    U = np.asarray(U, dtype=float)
    if abs(abs(np.linalg.det(U)) - 1) > 1e-9 or np.abs(U.T @ U - np.eye(2)).max() > 1e-9:
        raise ValueError("controlled_orth needs a real orthogonal 2x2 matrix")
    if np.linalg.det(U) < 0:
        qc.cz(ctrl, tgt)
        U = U @ np.diag([1.0, -1.0])
    phi = 2 * np.arctan2(U[1, 0], U[0, 0])
    if abs(phi) > 1e-12:
        qc.cry(phi, ctrl, tgt)


class Layout:
    """Wire layout of a wrapped plaquette circuit: data wires `qubits` (global codec qubits), then ancillas
    cb[0..3] (corner qubits of the inner circuit), t1, t2 (scratch), then the inner circuit's own ancillas."""

    def __init__(self, Lx: int, P: int, n_inner_anc: int):
        codec = get_codec("spinnet", Lx)
        w = solve(Lx, P)
        ends = ks.model(Lx).lat.ends()
        data = list(w["plinks"])
        for s in w["interior"]:
            data += [l for l, _ in ends[s] if l not in w["plinks"]]
            data.append(codec.dedup.vertex_qubit(s))
        data += list(w["links"])
        self.qubits = list(dict.fromkeys(int(q) for q in data))
        self.w = w
        self.wire = {q: i for i, q in enumerate(self.qubits)}
        k = len(self.qubits)
        self.cb = [k + i for i in range(4)]
        self.t1, self.t2 = k + 4, k + 5
        self.anc0 = k + 6
        self.n_wires = self.anc0 + n_inner_anc
        self.ends = ends
        self.codec = codec


def wrapper_fragment(lay: Layout):
    """V_P = D_P B_P prod_s R_s as a QuantumCircuit on `lay.n_wires` wires (ancillas |0> in; the corner bits cb stay computed:
    the caller must undo the fragment with `.inverse()` after the inner circuit)."""
    from qiskit import QuantumCircuit

    w, ends, codec = lay.w, lay.ends, lay.codec
    fwd = QuantumCircuit(lay.n_wires)
    for ci, s in enumerate(w["corners"]):
        if s not in w["interior"]:
            continue
        a, b = [lay.wire[l] for l, _ in ends[s] if l in w["plinks"]]
        c = [lay.wire[l] for l, _ in ends[s] if l not in w["plinks"]][0]
        v = lay.wire[codec.dedup.vertex_qubit(s)]
        fwd.rccx(a, b, lay.t1)
        fwd.rccx(lay.t1, c, lay.t2)
        controlled_orth(fwd, w["r"][s].T, lay.t2, v)
        fwd.rccx(lay.t2, v, lay.cb[ci])
        fwd.rccx(lay.t1, c, lay.t2)
        fwd.rccx(a, b, lay.t1)
    lb = lay.wire[w["plinks"][0]]
    if w["const"]:
        fwd.z(lb)
    for q in w["links"]:
        if lay.wire[q] == lb:
            fwd.z(lb)
        else:
            fwd.cz(lb, lay.wire[q])
    return fwd


def build_wrapped(Lx: int, P: int, theta: float, g2: float, inner=None):
    """TermCircuit of exp(-i theta H_plaq_P) = V_P^dag U_B^{su2qc}(-theta / 2 g^2) V_P on the DedupCodec register.

    `inner` = None (the vendored general circuit `su2plaq.circuits.spinnet.build_UB(-beta)`) or a tuple
    (circuit, data_wires[0..7], ancilla_wires) of an inner su2qc circuit for U_B(-beta); its data wires 0-3 are the plaquette
    links (b, r, t, l) and 4-7 the corner qubits.  The inner circuit is inserted gate for gate, unmodified."""
    from qiskit import QuantumCircuit

    from . import TermCircuit

    beta = float(theta) / (2.0 * float(g2))
    if inner is None:
        from su2plaq.circuits import spinnet as csn

        qc_in = csn.build_UB(-beta)
        dq, aq = list(range(8)), list(range(8, qc_in.num_qubits))
        construction = "wrapped vendored spinnet build_UB (general)"
    else:
        qc_in, dq, aq = inner
        construction = "wrapped inner circuit supplied by the caller"
    lay = Layout(Lx, P, len(aq))
    fwd = wrapper_fragment(lay)
    qc = QuantumCircuit(lay.n_wires)
    qc.compose(fwd, inplace=True)
    span_start = len(qc.data)
    qmap = {}
    for i in range(4):
        qmap[dq[i]] = lay.wire[lay.w["plinks"][i]]
        qmap[dq[4 + i]] = lay.cb[i]
    for i, q in enumerate(aq):
        qmap[q] = lay.anc0 + i
    for inst in qc_in.data:
        qc.append(inst.operation, [qmap[qc_in.find_bit(q).index] for q in inst.qubits])
    qc.global_phase += qc_in.global_phase
    span_stop = len(qc.data)
    qc.compose(fwd.inverse(), inplace=True)
    tc = TermCircuit(circuit=qc, qubits=list(lay.qubits), n_anc=lay.n_wires - len(lay.qubits),
                       meta={"encoding": "spinnet", "kind": "plaq", "index": int(P), "theta": float(theta), "g2": float(g2),
                             "variant": "general", "construction": construction,
                             "interior_corners": len(lay.w["interior"]), "gauge_const": lay.w["const"],
                             "gauge_links": list(lay.w["links"]), "sign_choice": list(lay.w["choice"])})
    if inner is not None:
        # instruction indices [start, stop) of the inner circuit in tc.circuit.data; circuit wire of inner data wire 0..7
        # (links b, r, t, l; corner qubits), then of the inner circuit's ancillas
        tc.meta["inner_span"] = [span_start, span_stop]
        tc.meta["inner_wires"] = [qmap[q] for q in list(dq) + list(aq)]
    return tc
