"""Prototype (research 001 sections b, e): the su2qc-encoding spin-network plaquette circuits (general `build_UB`, 54 CX,
and the compressed archive headline r02-F1-002, 31 CX) run VERBATIM on a ladder plaquette of the DedupCodec register,
wrapped by
   (1) a recoupling / sign unitary on the vertex bit of every interior corner (3 controls: its three link bits),
   (2) the corner bit [J = 1] of every interior corner computed into an ancilla (2-valent corners: a fresh |0>),
   (3) a diagonal Clifford sign gauge  Z^c (link b)  prod_q CZ(link b, q),
all solved numerically from the ladder's own coupling table.  Verified on every basis state of the lattice."""
import sys, json, time, itertools, importlib.util
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
import scipy.sparse as sp, scipy.linalg as sla
from qiskit import QuantumCircuit
from skqd.codec_dedup import DedupCodec
from skqd.reference_sim import localize, term_support, bits_to_int
from proto_recoupling import recoupling
from proto_signs import gf2_solve
from su2plaq.circuits import spinnet as csn
from su2plaq.evaluate.sparse_sim import run_batch
from su2plaq.metrics.logical import logical_metrics
from su2plaq.compress.spec import default_spec

SU2QC_SIGN = {0: 1, 2: 0, 4: 1}       # sign bit of K_su2qc by number of odd corners: -2, +1, -1/2

def solve_wrap(M, C, P):
    lat = M.lat; ends = lat.ends(); pl = lat.plaquettes[P]
    corners = [pl["c00"], pl["c10"], pl["c11"], pl["c01"]]
    plinks = [pl[k] for k in "brtl"]
    interior = [s for s in corners if len(ends[s]) == 3]
    base = {}
    for s in interior:
        pos = [i for i, (l, _) in enumerate(ends[s]) if l in plinks]
        roles = tuple(role for _, role in ends[s])
        base[s] = np.eye(2) if pos == [0, 1] else recoupling(roles, tuple(pos))[0]
    sup = term_support(M, "plaq", P, codec=C)
    flipmask = sum(1 << sup.index(l) for l in plinks)
    for choice in itertools.product((1.0, -1.0), repeat=len(interior)):
        r = {s: base[s] @ np.diag([sg, 1.0]) for s, sg in zip(interior, choice)}
        R = sp.identity(M.basis.dim, format="csr")
        for s in interior:
            rows, cols, vals = [], [], []
            for k, (j2, n, io) in enumerate(M.basis.labels):
                if tuple(j2[l] for l, _ in ends[s]) == (1, 1, 1):
                    for ip in (0, 1):
                        io2 = list(io); io2[s] = ip
                        rows.append(M.basis.index[(j2, n, tuple(io2))]); cols.append(k); vals.append(r[s][ip, io[s]])
                else:
                    rows.append(k); cols.append(k); vals.append(1.0)
            R = sp.csr_matrix((vals, (rows, cols)), shape=R.shape) @ R
        Wr = sp.csr_matrix(R.T @ M.terms.plaq[P] @ R); Wr.data[np.abs(Wr.data) < 1e-12] = 0; Wr.eliminate_zeros()
        states, h, pos = localize(M, Wr, sup, codec=C)
        rows, rhs, ok = [], [], True
        for i, st in enumerate(states):
            j = pos.get(st ^ flipmask)
            if j is None or abs(h[j, i]) < 1e-12:
                if np.abs(h[:, i]).max() > 1e-12: ok = False
                continue
            bits = {q: (st >> a) & 1 for a, q in enumerate(sup)}
            nw = sum(bits[a] ^ bits[b] for a, b in ((pl["l"], pl["b"]), (pl["b"], pl["r"]), (pl["r"], pl["t"]), (pl["t"], pl["l"])))
            if abs(abs(h[j, i]) - 2.0 ** (1 - nw / 2)) > 1e-10: ok = False
            rows.append((1 << len(sup)) | st); rhs.append((1 if h[j, i].real < 0 else 0) ^ SU2QC_SIGN[nw])
        if not ok: continue
        sol = gf2_solve(rows, rhs)
        if sol is None: continue
        lin = [sup[q] for q in range(len(sup)) if sol.get(q, 0)]
        return dict(r=r, const=sol.get(len(sup), 0), lin=lin, corners=corners, plinks=plinks, interior=interior, choice=choice)
    raise RuntimeError("no affine sign gauge found")

def controlled_orth(qc, U, ctrl, tgt):
    U = np.asarray(U, dtype=float)
    if np.linalg.det(U) < 0:
        qc.cz(ctrl, tgt); U = U @ np.diag([1.0, -1.0])
    phi = 2 * np.arctan2(U[1, 0], U[0, 0])
    if abs(phi) > 1e-12:
        qc.cry(phi, ctrl, tgt)

def inner_circuit(kind, beta):
    """(QuantumCircuit, data qubit list d[0..7], ancilla list) of the su2qc circuit for exp(-i beta K_su2qc)."""
    if kind == "general":
        qc = csn.build_UB(beta)
        return qc, list(range(8)), list(range(8, qc.num_qubits))
    path = os.path.join(VENDOR, "compress/programs/spinnet/F1/002-dimer-linear-corner-walk.py")
    spec = importlib.util.spec_from_file_location("prog_sn", path); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    qc = mod.build(default_spec("spinnet", "step").with_angles(0.0, beta)).circuit()
    used = {qc.find_bit(q).index for inst in qc.data for q in inst.qubits}
    assert not (used & set(range(8, 16))), "the compressed program touches the outer register"
    return qc, list(range(8)), list(range(16, qc.num_qubits))

def wrapped(M, C, P, theta, g2, kind):
    w = solve_wrap(M, C, P); lat = M.lat; ends = lat.ends()
    beta = theta / (2 * g2)
    inner, dq, aq = inner_circuit(kind, -beta)             # exp(+i beta K_su2qc) = U_B^{su2qc}(-beta)
    n = C.n_qubits
    cb = [n + i for i in range(4)]; t1, t2 = n + 4, n + 5
    anc0 = n + 6
    qc = QuantumCircuit(anc0 + len(aq))
    fwd = QuantumCircuit(anc0 + len(aq))
    for ci, s in enumerate(w["corners"]):
        if s not in w["interior"]: continue
        a, b = [l for l, _ in ends[s] if l in w["plinks"]]
        c = [l for l, _ in ends[s] if l not in w["plinks"]][0]
        v = C.vertex_qubit(s)
        fwd.rccx(a, b, t1); fwd.rccx(t1, c, t2)
        controlled_orth(fwd, w["r"][s].T, t2, v)
        fwd.rccx(t2, v, cb[ci])
        fwd.rccx(t1, c, t2); fwd.rccx(a, b, t1)
    lb = w["plinks"][0]
    if w["const"]: fwd.z(lb)
    for q in w["lin"]:
        if q == lb: fwd.z(lb)
        else: fwd.cz(lb, q)
    qc.compose(fwd, inplace=True)
    qmap = {}
    for i in range(4): qmap[dq[i]] = w["plinks"][i]
    for i in range(4): qmap[dq[4 + i]] = cb[i]
    for i, q in enumerate(aq): qmap[q] = anc0 + i
    for inst in inner.data:
        qs = [qmap[inner.find_bit(q).index] for q in inst.qubits]
        qc.append(inst.operation, qs)
    qc.global_phase += inner.global_phase
    qc.compose(fwd.inverse(), inplace=True)
    return qc, w

if __name__ == "__main__":
    g2 = 4.0; res = {}
    for Lx in (2, 3, 4):
        M = model(Lx); C = DedupCodec(M.basis)
        theta = float(M.reference(g2, 0).dt)
        cwi = np.array([bits_to_int(row) for row in C.all_codewords()], dtype=np.int64)
        order = np.argsort(cwi); sc = cwi[order]
        for P in range(len(M.lat.plaquettes)):
            O = (-M.terms.plaq[P] / (2 * g2)).tocsc()
            for kind in ("general", "compressed"):
                t0 = time.time()
                qc, w = wrapped(M, C, P, theta, g2, kind)
                rng = np.random.default_rng(20261116)
                cols = np.arange(M.basis.dim) if M.basis.dim <= 2000 else rng.choice(M.basis.dim, 1500, replace=False)
                batch = run_batch(qc, cwi[cols])
                pos = np.minimum(np.searchsorted(sc, batch.keys), len(sc) - 1)
                okk = sc[pos] == batch.keys
                leak = float(np.sqrt(np.max(np.bincount(batch.cols[~okk], weights=np.abs(batch.amps[~okk]) ** 2, minlength=len(cols))))) if (~okk).any() else 0.0
                Mx = sp.csr_matrix((batch.amps[okk], (order[pos[okk]], batch.cols[okk])), shape=(M.basis.dim, len(cols)))
                import scipy.sparse.linalg as spl
                E = np.zeros((M.basis.dim, len(cols)), dtype=complex); E[cols, np.arange(len(cols))] = 1.0
                V = spl.expm_multiply(-1j * theta * O, E)
                D = Mx.toarray() - V
                ph = np.vdot(V, Mx.toarray()); ph = ph / abs(ph)
                err = float(np.abs(Mx.toarray() - ph * V).max())
                lm = logical_metrics(qc)
                print(f"2x{Lx} plaq {P} {kind:10s}: interior corners {w['interior']} sign choice {w['choice']} gauge const {w['const']} "
                      f"CZ partners {w['lin']} | columns {len(cols)} max entry error {err:.1e} leak amp {leak:.1e} phase {np.angle(ph):+.1e} | "
                      f"CX {lm['cx']} rot {lm['n_rot']} T_fixed {lm['t_fixed']} qubits {qc.num_qubits} (data {C.n_qubits}) ({time.time()-t0:.1f}s)", flush=True)
                res[f"2x{Lx}_plaq{P}_{kind}"] = dict(err=err, leak=leak, cx=lm["cx"], n_rot=lm["n_rot"], t_fixed=lm["t_fixed"],
                                                      qubits=qc.num_qubits, interior=len(w["interior"]), lin=w["lin"], const=w["const"],
                                                      choice=list(w["choice"]), columns=int(len(cols)))
    json.dump(res, open(__file__.replace(".py", ".json"), "w"), indent=1)
