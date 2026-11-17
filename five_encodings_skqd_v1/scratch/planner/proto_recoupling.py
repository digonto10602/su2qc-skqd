"""Prototype: recoupling rotation at interior corners makes the ladder plaquette a matching in the
spin-network (DedupCodec) basis; coupling table and its dependence on the local bits."""
import sys, json, itertools
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
import scipy.sparse as sp
from skqd.codec_dedup import DedupCodec
from skqd.reference_sim import localize, term_support
from skqd.vertex import vertex_tensors
from skqd.su2 import spin_matrices
from skqd.fermions import Q_OPS

def recoupling(roles, pair):
    """2x2 real orthogonal r with columns = (J_pair = 0, J_pair = 1) in the skqd iota basis, for an
    interior vertex with three flux ends (roles = ('out'|'in') x 3) and n = 1.  pair = (a, b) end positions."""
    ends = tuple((0.5, r) for r in roles)
    T = vertex_tensors(ends, 1, False)
    assert len(T) == 2
    J = spin_matrices(0.5)
    dims = [2, 2, 2, 4]
    def emb(op, pos):
        mats = [np.eye(d, dtype=complex) for d in dims]; mats[pos] = op
        out = np.array([[1.0 + 0j]])
        for m in mats: out = np.kron(out, m)
        return out
    G = [[emb(-J[a].T if roles[e] == "out" else J[a], e) for a in range(3)] for e in range(3)]
    Cab = sum((G[pair[0]][a] + G[pair[1]][a]) @ (G[pair[0]][a] + G[pair[1]][a]) for a in range(3))
    V = np.array([t.reshape(-1) for t in T]).T          # columns iota = 0, 1
    Mx = (V.conj().T @ Cab @ V).real
    w, v = np.linalg.eigh(Mx)
    assert abs(w[0]) < 1e-9 and abs(w[1] - 2) < 1e-9, w
    if v[0, 0] < 0: v[:, 0] *= -1
    if np.linalg.det(v) < 0: v[:, 1] *= -1
    return v, Mx

def rot_matrix(M, P):
    """Sparse orthogonal R_P on the label basis: recoupling at every interior corner of plaquette P whose
    canonical first-two-ends pair is not the plaquette's inner pair."""
    lat = M.lat; ends = lat.ends(); pl = lat.plaquettes[P]
    plinks = {pl["b"], pl["r"], pl["t"], pl["l"]}
    R = sp.identity(M.basis.dim, format="csr")
    info = {}
    for s in (pl["c00"], pl["c10"], pl["c11"], pl["c01"]):
        if len(ends[s]) != 3: continue
        pos = [i for i, (l, _) in enumerate(ends[s]) if l in plinks]
        if pos == [0, 1]:
            info[s] = "native"; continue
        r, Mx = recoupling(tuple(role for _, role in ends[s]), tuple(pos))
        info[s] = dict(pair=pos, r=np.round(r, 12).tolist())
        rows, cols, vals = [], [], []
        for k, (j2, n, io) in enumerate(M.basis.labels):
            flux = tuple(j2[l] for l, _ in ends[s])
            if flux == (1, 1, 1):
                for ip in (0, 1):
                    io2 = list(io); io2[s] = ip
                    kp = M.basis.index[(j2, n, tuple(io2))]
                    rows.append(kp); cols.append(k); vals.append(r[ip, io[s]])   # |new basis iota> = sum_ip r[ip, iota] |old ip>
            else:
                rows.append(k); cols.append(k); vals.append(1.0)
        R = sp.csr_matrix((vals, (rows, cols)), shape=R.shape) @ R
    return R, info

def analyse(Lx, P):
    M = model(Lx); C = DedupCodec(M.basis); lat = M.lat
    R, info = rot_matrix(M, P)
    W = M.terms.plaq[P]
    Wr = sp.csr_matrix(R.T @ W @ R); Wr.data[np.abs(Wr.data) < 1e-12] = 0; Wr.eliminate_zeros()
    sup = term_support(M, "plaq", P, codec=C)
    states, h, pos = localize(M, Wr, sup, codec=C)
    A = np.abs(h) > 1e-12
    pl = lat.plaquettes[P]
    lbits = [sup.index(pl[k]) for k in "brtl"]
    flipmask = sum(1 << q for q in lbits)
    ok = all(states[j] == states[i] ^ flipmask for i, j in np.argwhere(A))
    mags = sorted({round(float(abs(v)), 10) for v in h[A]})
    print(f"2x{Lx} plaq {P}: recoupling {info}\n   support {len(sup)} states {len(states)} max degree {int(A.sum(1).max())} "
          f"partner = flip of the 4 link bits: {ok}; |k| values {mags}; imag {np.abs(h.imag).max():.1e}; "
          f"bright {int(A.any(1).sum())} dark {int((~A.any(1)).sum())}", flush=True)
    # table: for each bright state, features
    ends = lat.ends(); corners = [pl["c00"], pl["c10"], pl["c11"], pl["c01"]]
    tab = []
    for i, st in enumerate(states):
        j = pos.get(st ^ flipmask)
        bits = {q: (st >> a) & 1 for a, q in enumerate(sup)}
        feat = {}
        for ci, s in enumerate(corners):
            inner = [l for l, _ in ends[s] if l in (pl["b"], pl["r"], pl["t"], pl["l"])]
            third = [l for l, _ in ends[s] if l not in inner]
            feat[f"w{ci}"] = bits[inner[0]] ^ bits[inner[1]]
            feat[f"a{ci}"] = bits[inner[0]]
            feat[f"v{ci}"] = bits[C.vertex_qubit(s)]
            feat[f"c{ci}"] = bits[third[0]] if third else 0
        k = float(h[j, i].real) if j is not None else 0.0
        tab.append((st, k, feat))
    return M, C, sup, states, h, tab, corners

if __name__ == "__main__":
    res = {}
    for Lx, P in ((2, 0), (3, 0), (3, 1), (4, 0), (4, 1), (4, 2)):
        M, C, sup, states, h, tab, corners = analyse(Lx, P)
        # dependence: group bright entries by (w, v, c) features
        groups = {}
        for st, k, f in tab:
            if abs(k) < 1e-12: continue
            key = tuple(f[f"{x}{c}"] for c in range(4) for x in "wvc")
            groups.setdefault(key, set()).add(round(k, 10))
        amb = {k: v for k, v in groups.items() if len(v) > 1}
        print(f"   bright feature classes (w,v,c per corner): {len(groups)}; classes with >1 value (sign depends on other bits): {len(amb)}")
        # does sign depend only on w's and v's and c's? list k by number of w=1
        byw = {}
        for key, vals in groups.items():
            nw = sum(key[0::3])
            byw.setdefault(nw, set()).update(vals)
        print("   k values by number of odd-parity corners:", {k: sorted(v) for k, v in byw.items()})
        res[f"{Lx}_{P}"] = dict(n_states=len(states), classes=len(groups), ambiguous=len(amb),
                                by_w={k: sorted(v) for k, v in byw.items()})
    json.dump(res, open(__file__.replace(".py", ".json"), "w"), indent=1)
