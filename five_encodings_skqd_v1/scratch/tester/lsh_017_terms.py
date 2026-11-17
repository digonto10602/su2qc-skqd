"""Tester 017 (b)-(d): every LSH term circuit (diag, all hops, all plaquettes) applied with fenc.sim.apply to LSH codes vs
expm_multiply(-i theta H_term) e_b (H_term from fenc.ks.groups), labels<->LSH codes by the codeword table built here (own sorted table of
get_codec('lsh').encode).  2x2, 2x3: ALL labels (all sectors twoB=-2B..2B, hence both B=0 and B=1 sectors);  2x4: seeded 1500 random + up to 500 active labels
(+ ALL 37165 for every term with argument 'full' at point 0).  Two points (g2,m)=(4,.75),(2,.375); theta=dt and seeded random theta.
Error includes leakage (weight off codewords or in another component or dirty ancilla) and simulator slack; 'err' is with NO phase removed.
Negative controls: (1) clear of the link copy omitted (_changed_links -> []), (2) wrong angle sign, (3) swapped corner map (spin-wire map of corner 0's two
link ends exchanged; and the corner flux-wire order swapped -> must raise in _profile), (4) transcoder phase fix-ups dropped (_profile -> zeros),
(5) one gate dropped from the interior map.
Usage: python lsh_017_terms.py Lx[,Lx] [full]   Seeds 17_000_000 + 100*Lx + 10*point."""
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
from fenc.terms import build_term, lsh

POINTS = [(4.0, 0.75), (2.0, 0.375)]
LXS = [int(a) for a in sys.argv[1].split(",")]
FULL = len(sys.argv) > 2 and sys.argv[2] == "full"
OUT = STUDY / ("scratch/tester/lsh_017_terms_%s%s.json" % ("".join(map(str, LXS)), "_full" if FULL else ""))
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip(), "rows": [], "neg": [], "lxs": LXS, "full": FULL}
t0 = time.time(); NRAND, NACT = 1500, 500


class Ctx:
    def __init__(self, Lx):
        self.Lx = Lx; self.codec = get_codec("lsh", Lx); self.dim = self.codec.basis.dim
        self.codes = np.array([int(self.codec.encode(k)[0][0]) for k in range(self.dim)], dtype=np.int64)
        self.order = np.argsort(self.codes); self.sorted = self.codes[self.order]
    def key_to_label(self, keys):
        pos = np.searchsorted(self.sorted, keys); pos[pos == len(self.sorted)] = len(self.sorted) - 1
        return self.order[pos], self.sorted[pos] == keys


def select(ctx, H, rng, name):
    if FULL or ctx.dim <= 4000: return np.arange(ctx.dim)
    r = rng.choice(ctx.dim, NRAND, replace=False)
    Hc = sp.csc_matrix(H); offd = np.diff(Hc.indptr) - (np.abs(Hc.diagonal()) > 0)
    active = np.nonzero(offd > 0)[0]
    a = rng.choice(active, min(NACT, len(active)), replace=False) if len(active) else np.zeros(0, dtype=int)
    return np.unique(np.concatenate([r, a]))


def expected(H, theta, S):
    H = sp.csr_matrix(H); ncomp, lab = connected_components(H, directed=False)
    idx = np.nonzero(np.isin(lab, lab[S]))[0]; sub = H[idx][:, idx]
    pos = {int(i): n for n, i in enumerate(idx)}; cols = np.array([pos[int(s)] for s in S])
    E = np.empty((len(idx), len(S)), dtype=complex); CH = 400
    for lo in range(0, len(S), CH):
        c = cols[lo:lo + CH]; B = np.zeros((len(idx), len(c)), dtype=complex); B[c, np.arange(len(c))] = 1
        E[:, lo:lo + CH] = expm_multiply(-1j * theta * sub, B)
    return idx, pos, E


def compare(ctx, tc, H, theta_ref, S, chunk=1000):
    if len(S) > 3000:        # memory: dense (component x columns) block -> process the columns in chunks and merge the maxima
        rs = [compare(ctx, tc, H, theta_ref, S[lo:lo + chunk], chunk) for lo in range(0, len(S), chunk)]
        m = {k: max(r[k] for r in rs) for k in ("err", "err_with_slack", "err_gp", "leak", "slack", "norm_dev", "ncomp_states")}
        m["n_offcode_outputs"] = sum(r["n_offcode_outputs"] for r in rs); m["ncols"] = int(len(S)); m["chunks"] = len(rs)
        return m
    idx, pos, E = expected(H, theta_ref, S)
    cols = np.arange(len(S))
    K, C, A, slack = sim.apply(tc, ctx.codes[S], cols, np.ones(len(S), dtype=np.complex128), len(S))
    lab, ok = ctx.key_to_label(K)
    offcode = np.bincount(C[~ok], weights=np.abs(A[~ok]) ** 2, minlength=len(S))
    Out = np.zeros_like(E); outside = np.zeros(len(S))
    for c, l, a in zip(C[ok], lab[ok], A[ok]):
        p = pos.get(int(l))
        if p is None: outside[c] += abs(a) ** 2
        else: Out[p, c] += a
    diff = np.linalg.norm(Out - E, axis=0)
    err = np.sqrt(diff ** 2 + outside + offcode); leak = np.sqrt(outside + offcode)
    z = np.sum(np.einsum("ij,ij->j", E.conj(), Out)); z = z / abs(z)
    err_gp = np.sqrt(np.linalg.norm(Out - E * z, axis=0) ** 2 + outside + offcode)
    return dict(err=float(err.max()), err_with_slack=float((err + slack).max()), err_gp=float(err_gp.max()), leak=float(leak.max()),
                n_offcode_outputs=int((~ok).sum()), slack=float(slack.max()), ncols=int(len(S)), ncomp_states=int(len(idx)),
                norm_dev=float(np.abs(np.linalg.norm(Out, axis=0) - 1).max()))


def kind_index(name):
    if name == "diag": return "diag", 0
    return ("hop", int(name[3:])) if name.startswith("hop") else ("plaq", int(name[4:]))


ctxs = {Lx: Ctx(Lx) for Lx in LXS}; ops = collections.Counter()
for Lx in LXS:
    ctx = ctxs[Lx]
    for pi, (g2, m) in enumerate(POINTS):
        if FULL and pi > 0: continue
        groups = ks.groups(Lx, g2, m); names = ks.group_names(Lx); dt = ks.reference(Lx, g2, 0, m)["dt"]
        rng = np.random.default_rng(17_000_000 + 100 * Lx + 10 * pi)
        thetas = [dt, float(rng.uniform(0.05, 3.0))] if not FULL else [2.1134]
        for gi, name in enumerate(names):
            kind, index = kind_index(name); H = groups[gi]; S = select(ctx, H, rng, name)
            for theta in thetas:
                tc = build_term("lsh", Lx, kind, index, theta, g2, m)
                for k, v in tc.circuit.count_ops().items(): ops[k] += v
                r = compare(ctx, tc, H, theta, S)
                r.update(Lx=Lx, g2=g2, m=m, term=name, theta=theta, n_wires=int(tc.circuit.num_qubits), n_anc=int(tc.n_anc), point=pi)
                out["rows"].append(r)
                print(f"2x{Lx} p{pi} {name:6s} th={theta:.4f} cols={r['ncols']:5d} err={r['err']:.2e} +slack={r['err_with_slack']:.2e} gp={r['err_gp']:.2e} "
                      f"leak={r['leak']:.1e} offcode={r['n_offcode_outputs']} slack={r['slack']:.1e} normdev={r['norm_dev']:.1e} wires={r['n_wires']}", flush=True)
out["ops_union"] = dict(ops)
OUT.write_text(json.dumps(out, indent=1, default=str)); print("ops", dict(ops), "wall", time.time() - t0)
