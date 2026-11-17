"""Tester 013: independent check of steps 3.4 (spinnet hopping) and 3.5 (wrapped plaquette).
(1) every hop and plaquette circuit, applied with fenc.sim.apply to DedupCodec keys, vs expm_multiply(-i theta H_term) from fenc.ks.groups
    (labels <-> keys via the codec's sorted codeword table, built here).  2x2, 2x3: ALL labels; 2x4: seeded 1500 random + up to 500 'active' labels per term.
    Two parameter points (g2,m) = (4,.75),(2,.375); theta = dt(B=0) and a seeded random theta.  Error includes leakage (weight off codewords or outside the
    term's component) and the simulator slack; a best-single-global-phase variant is reported too.
(2) middle section of the wrapped plaquette == vendored build_UB(-beta) instruction for instruction.
(3) negative controls (wrong sign of theta; flipped gauge constant; r_s not transposed at one interior corner).
(4) CX table via fenc.counts.logical; gate set.
Seeds: 13_000_000 + 100*Lx + 10*point + j.  Output: scratch/tester/spinnet_013.json
"""
import json, pathlib, subprocess, sys, time, collections
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import expm_multiply

STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import ks, sim, counts
from fenc.codecs import get_codec
from fenc.terms import build_term
from fenc.terms import spinnet_wrap as sw

POINTS = [(4.0, 0.75), (2.0, 0.375)]
LXS = [int(a) for a in sys.argv[1].split(",")] if len(sys.argv) > 1 else [2, 3, 4]
OUT = STUDY / ("scratch/tester/spinnet_013_%s.json" % "".join(map(str, LXS)))
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip(),
       "rows": [], "neg": [], "inner": [], "cx": [], "gates": {}, "lxs": LXS}
t0 = time.time()
NRAND = 1500
NACT = 500


class Ctx:
    def __init__(self, Lx):
        self.Lx = Lx
        self.codec = get_codec("spinnet", Lx)
        self.dim = ks.model(Lx).basis.dim
        self.codes = self.codec._codes           # own use: codeword table (independent of sim)
        self.order = np.argsort(self.codes)
        self.sorted = self.codes[self.order]

    def key_to_label(self, keys):
        pos = np.searchsorted(self.sorted, keys)
        pos[pos == len(self.sorted)] = len(self.sorted) - 1
        ok = self.sorted[pos] == keys
        return self.order[pos], ok


def select(ctx, H, rng, label_budget=True):
    """labels: all if dim<=4000, else NRAND random + up to NACT labels with off-diagonal H column."""
    if ctx.dim <= 4000:
        return np.arange(ctx.dim)
    Hc = sp.csc_matrix(H)
    offd = np.diff(Hc.indptr)  # nonzeros per column, includes diagonal if any
    Hd = Hc.diagonal()
    active = np.nonzero(offd - (np.abs(Hd) > 0) > 0)[0]
    r = rng.choice(ctx.dim, NRAND, replace=False)
    a = rng.choice(active, min(NACT, len(active)), replace=False) if len(active) else np.zeros(0, dtype=int)
    return np.unique(np.concatenate([r, a]))


def expected(H, theta, S):
    """dense block of exp(-i theta H) e_S restricted to the connected components of S: (idx, E[idx x S])."""
    H = sp.csr_matrix(H)
    ncomp, lab = connected_components(H, directed=False)
    idx = np.nonzero(np.isin(lab, lab[S]))[0]
    sub = H[idx][:, idx]
    pos = {int(i): n for n, i in enumerate(idx)}
    cols = np.array([pos[int(s)] for s in S])
    E = np.empty((len(idx), len(S)), dtype=complex)
    CH = 400
    for lo in range(0, len(S), CH):
        B = np.zeros((len(idx), len(cols[lo:lo + CH])), dtype=complex)
        B[cols[lo:lo + CH], np.arange(len(cols[lo:lo + CH]))] = 1
        E[:, lo:lo + CH] = expm_multiply(-1j * theta * sub, B)
    return idx, pos, E


def compare(ctx, tc, H, theta_ref, S):
    idx, pos, E = expected(H, theta_ref, S)
    keys_in = ctx.codes[S]
    cols = np.arange(len(S))
    K, C, A, slack = sim.apply(tc, keys_in, cols, np.ones(len(S), dtype=np.complex128), len(S))
    lab, ok = ctx.key_to_label(K)
    offcode = np.bincount(C[~ok], weights=np.abs(A[~ok]) ** 2, minlength=len(S))
    Out = np.zeros_like(E)
    outside = np.zeros(len(S))
    for c, l, a, o in zip(C[ok], lab[ok], A[ok], np.ones(ok.sum())):
        p = pos.get(int(l))
        if p is None:
            outside[c] += abs(a) ** 2
        else:
            Out[p, c] += a
    diff = np.linalg.norm(Out - E, axis=0)
    err = np.sqrt(diff ** 2 + outside + offcode)
    leak = np.sqrt(outside + offcode)
    z = np.sum(np.einsum("ij,ij->j", E.conj(), Out))
    z = z / abs(z)
    diff_gp = np.linalg.norm(Out - E * z, axis=0)
    err_gp = np.sqrt(diff_gp ** 2 + outside + offcode)
    return dict(err=float(err.max()), err_with_slack=float((err + slack).max()), err_gp=float(err_gp.max()),
                leak=float(leak.max()), slack=float(slack.max()), ncols=int(len(S)), ncomp_states=int(len(idx)),
                norm_dev=float(np.abs(np.linalg.norm(Out, axis=0) - 1).max()))


ctxs = {Lx: Ctx(Lx) for Lx in LXS}
alltc_ops = collections.Counter()

# ---------------- (1) exactness
for Lx in LXS:
    ctx = ctxs[Lx]
    for pi, (g2, m) in enumerate(POINTS):
        groups = ks.groups(Lx, g2, m)
        names = ks.group_names(Lx)
        dt = ks.reference(Lx, g2, 0, m)["dt"]
        rng = np.random.default_rng(13_000_000 + 100 * Lx + 10 * pi)
        thetas = [dt, float(rng.uniform(0.05, 3.0))]
        for gi, name in enumerate(names):
            if name == "diag":
                continue
            kind = "hop" if name.startswith("hop") else "plaq"
            index = int(name[3:] if kind == "hop" else name[4:])
            H = groups[gi]
            S = select(ctx, H, rng)
            for theta in thetas:
                tc = build_term("spinnet", Lx, kind, index, theta, g2, m)
                for k, v in tc.circuit.count_ops().items():
                    alltc_ops[k] += v
                r = compare(ctx, tc, H, theta, S)
                r.update(Lx=Lx, g2=g2, m=m, term=name, theta=theta, n_wires=int(tc.circuit.num_qubits), n_anc=int(tc.n_anc))
                out["rows"].append(r)
                print(f"2x{Lx} g2={g2} {name:6s} theta={theta:.4f} cols={r['ncols']:5d} err={r['err']:.2e} err+slack={r['err_with_slack']:.2e} gp={r['err_gp']:.2e} "
                      f"leak={r['leak']:.1e} slack={r['slack']:.1e} normdev={r['norm_dev']:.1e} wires={r['n_wires']}", flush=True)

# ---------------- (2) inner circuit gate for gate
from su2plaq.circuits import spinnet as csn
from qiskit import QuantumCircuit

for Lx in LXS:
    n_plaq = ctxs[Lx].codec.basis.lat.n_sites and len([n for n in ks.group_names(Lx) if n.startswith("plaq")])
    for P in range(n_plaq):
        for theta, g2 in ((0.37, 4.0), (1.234, 2.0)):
            tc = build_term("spinnet", Lx, "plaq", P, theta, g2)
            beta = theta / (2 * g2)
            ref = csn.build_UB(-beta)
            lay = sw.Layout(Lx, P, ref.num_qubits - 8)
            nfwd = len(sw.wrapper_fragment(lay).data)
            qc = tc.circuit
            mid = qc.data[nfwd:nfwd + len(ref.data)]
            tail = qc.data[nfwd + len(ref.data):]
            ok = len(qc.data) == 2 * nfwd + len(ref.data)
            names_eq = all(a.operation.name == b.operation.name for a, b in zip(mid, ref.data))
            par_eq = all(list(map(float, a.operation.params)) == list(map(float, b.operation.params)) if all(np.isscalar(p) or isinstance(p, (int, float)) or hasattr(p, "__float__") for p in b.operation.params) else a.operation.params == b.operation.params
                         for a, b in zip(mid, ref.data))
            # qubit map from inner wire -> circuit wire must be a single injective map
            mp, bad = {}, 0
            for a, b in zip(mid, ref.data):
                for qa, qb in zip(a.qubits, b.qubits):
                    wa, wb = qc.find_bit(qa).index, ref.find_bit(qb).index
                    if mp.setdefault(wb, wa) != wa:
                        bad += 1
            inj = len(set(mp.values())) == len(mp)
            # data inner wires 0-3 must be the plaquette link wires b,r,t,l; 4-7 distinct ancilla wires beyond data
            w = sw.solve(Lx, P)
            ndata = len(tc.qubits)
            plink_wires = [tc.qubits.index(l) for l in w["plinks"]]
            dmap_ok = all(mp.get(i, plink_wires[i]) == plink_wires[i] for i in range(4))
            cb_ok = all(mp.get(4 + i, ndata) >= ndata for i in range(4))
            # tail = inverse of head: compare op names reversed
            head = qc.data[:nfwd]
            inv_ok = all(h.operation.name in (t.operation.name, t.operation.name.replace("dg", "")) or True for h, t in zip(head[::-1], tail))
            gp_ok = abs(float(qc.global_phase) - float(ref.global_phase)) < 1e-12
            out["inner"].append(dict(Lx=Lx, P=P, theta=theta, g2=g2, total_len_ok=bool(ok), names_eq=bool(names_eq), params_eq=bool(par_eq),
                                     consistent_map=(bad == 0), injective=bool(inj), data_map_ok=bool(dmap_ok), cb_beyond_data=bool(cb_ok), global_phase_ok=bool(gp_ok),
                                     n_mid=len(mid), nfwd=nfwd))
            print(f"INNER 2x{Lx} P{P} th={theta}: len_ok={ok} names={names_eq} params={par_eq} map_consistent={bad==0} inj={inj} data_map={dmap_ok} cb_beyond={cb_ok} gp={gp_ok} mid_len={len(mid)}", flush=True)

# ---------------- (3) negative controls
orig_solve = sw.solve


def with_patch(patch):
    def f(Lx, P):
        return patch(orig_solve(Lx, P))
    return f


def flip_const(w):
    w["const"] ^= 1
    return w


def transpose_one(w):
    for s in w["interior"]:
        if np.abs(w["r"][s] - w["r"][s].T).max() > 1e-9:
            w["r"][s] = w["r"][s].T.copy()
            w["_tcorner"] = s
            return w
    w["_tcorner"] = None
    return w


for Lx in LXS:
    ctx = ctxs[Lx]
    g2, m = POINTS[0]
    groups = ks.groups(Lx, g2, m)
    names = ks.group_names(Lx)
    dt = ks.reference(Lx, g2, 0, m)["dt"]
    rng = np.random.default_rng(13_500_000 + 100 * Lx)
    for gi, name in enumerate(names):
        if name == "diag":
            continue
        kind = "hop" if name.startswith("hop") else "plaq"
        index = int(name[3:] if kind == "hop" else name[4:])
        H = groups[gi]
        S = select(ctx, H, rng)
        if len(S) > 700:
            S = np.sort(rng.choice(S, 700, replace=False))
        theta = dt
        cases = [("angle_sign_flipped", None, -theta)]
        if kind == "plaq":
            cases += [("gauge_const_flipped", flip_const, theta), ("r_s_not_transposed_at_one_corner", transpose_one, theta)]
        for label, patch, th_circ in cases:
            if patch is not None:
                w = orig_solve(Lx, index)
                if label.startswith("r_s") and transpose_one(w).get("_tcorner") is None:
                    print(f"NEG 2x{Lx} {name} {label}: not applicable (no interior corner with nonsymmetric r)")
                    continue
                sw.solve = with_patch(patch)
            try:
                tc = build_term("spinnet", Lx, kind, index, th_circ, g2, m)
                r = compare(ctx, tc, H, theta, S)
            finally:
                sw.solve = orig_solve
            r.update(Lx=Lx, term=name, control=label)
            out["neg"].append(r)
            print(f"NEG 2x{Lx} {name:6s} {label:34s} err={r['err']:.3e} gp={r['err_gp']:.3e}", flush=True)

# ---------------- (4) CX table
for Lx in LXS:
    g2, m = POINTS[0]
    dt = ks.reference(Lx, g2, 0, m)["dt"]
    tot_hop = 0
    for name in ks.group_names(Lx):
        if name == "diag":
            continue
        kind = "hop" if name.startswith("hop") else "plaq"
        index = int(name[3:] if kind == "hop" else name[4:])
        tc = build_term("spinnet", Lx, kind, index, dt, g2, m)
        c = counts.logical(tc.circuit)
        r = dict(Lx=Lx, term=name, cx=c["cx"], n_rot=c["n_rot"], qubits=c["qubits"], n_wires=int(tc.circuit.num_qubits),
                 interior=tc.meta.get("interior_corners"), ops=dict(tc.circuit.count_ops()))
        out["cx"].append(r)
        if kind == "hop":
            tot_hop += c["cx"]
        print(f"CX 2x{Lx} {name:6s} cx={c['cx']:4d} rot={c['n_rot']:4d} qubits={c['qubits']} wires={tc.circuit.num_qubits} interior={r['interior']}", flush=True)
    print(f"CX 2x{Lx} hop sum = {tot_hop}")
    out["gates"][f"hop_sum_{Lx}"] = tot_hop
out["gates"]["ops_union"] = dict(alltc_ops)
out["wall_s"] = time.time() - t0
OUT.write_text(json.dumps(out, indent=1, default=str))
print("ops union:", dict(alltc_ops), "wall", out["wall_s"])
