"""(neg controls; shares helpers with lsh_017_terms.py) Tester 017 (b)-(d): every LSH term circuit (diag, all hops, all plaquettes) applied with fenc.sim.apply to LSH codes vs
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
LXS = [2, 3, 4]
FULL = False
OUT = STUDY / "scratch/tester/lsh_017_neg.json"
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


def compare(ctx, tc, H, theta_ref, S):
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



NMAX = 700
ctxs = {Lx: Ctx(Lx) for Lx in LXS}
orig_changed, orig_profile, orig_plan = lsh._changed_links, lsh._profile, lsh._plan
orig_corner = dict(lsh._CORNER); orig_interior = dict(lsh._INTERIOR)


def restore():
    lsh._changed_links = orig_changed; lsh._profile = orig_profile; lsh._plan = orig_plan
    lsh._CORNER.clear(); lsh._CORNER.update(orig_corner); lsh._INTERIOR.clear(); lsh._INTERIOR.update(orig_interior)
    orig_profile.cache_clear()


def swap_corner_spin_map(Lx, *a, **k):
    """spin-wire map of the two link ends at corner site 0 exchanged (a wrong corner 'map'); the gates are unchanged."""
    p = orig_plan(Lx, *a, **k)
    cl = get_codec("lsh", Lx)
    la, lb = [l for l, _r in cl.ends[0]]
    p["spin"][la], p["spin"][lb] = p["spin"][lb], p["spin"][la]
    return p


def zero_profile(kind):
    nw = 3 if kind == "corner" else 6
    return (0,) * nw, 0


def run_control(label, setup, theta_sign=1.0, kinds=("hop", "plaq", "diag")):
    for Lx in LXS:
        ctx = ctxs[Lx]; g2, m = POINTS[0]; groups = ks.groups(Lx, g2, m); names = ks.group_names(Lx)
        dt = ks.reference(Lx, g2, 0, m)["dt"]; rng = np.random.default_rng(17_500_000 + 100 * Lx)
        worst = {}
        for gi, name in enumerate(names):
            kind, index = kind_index(name)
            if kind not in kinds: continue
            H = groups[gi]; S = select(ctx, H, rng, name)
            if len(S) > NMAX: S = np.sort(rng.choice(S, NMAX, replace=False))
            try:
                setup()
                tc = build_term("lsh", Lx, kind, index, theta_sign * dt, g2, m)
                r = compare(ctx, tc, H, dt, S)
                res = dict(err=r["err"], leak=r["leak"], raised=None)
            except Exception as e:
                res = dict(err=None, leak=None, raised=f"{type(e).__name__}: {str(e)[:150]}")
            finally:
                restore()
            res.update(Lx=Lx, term=name, control=label); out["neg"].append(res)
            print(f"NEG 2x{Lx} {name:6s} {label:34s} " + (f"err={res['err']:.3e} leak={res['leak']:.2e}" if res["raised"] is None else "RAISED " + res["raised"]), flush=True)


def s_clear(): lsh._changed_links = lambda codec, kind, index: []
def s_none(): pass
def s_swap(): lsh._plan = swap_corner_spin_map
def s_noprofile(): lsh._profile = zero_profile
def s_flux_swapped():
    lsh._CORNER["flux_wires"] = (1, 0); orig_profile.cache_clear()
def s_drop_corner_gate():
    lsh._CORNER["gates"] = lsh._CORNER["gates"][:-1]; orig_profile.cache_clear()
def s_drop_interior_gate():
    lsh._INTERIOR["gates"] = lsh._INTERIOR["gates"][:-1]; orig_profile.cache_clear()
def s_swap_corner_gate_order():   # swap two gates of the corner map
    g = list(lsh._CORNER["gates"]); g[3], g[4] = g[4], g[3]; lsh._CORNER["gates"] = g; orig_profile.cache_clear()

run_control("link_copy_clear_omitted", s_clear, kinds=("hop", "plaq"))
run_control("angle_sign_flipped", s_none, theta_sign=-1.0)
run_control("corner0_spin_wire_map_swapped", s_swap)
run_control("phase_fixups_dropped", s_noprofile)
run_control("corner_flux_wire_order_swapped", s_flux_swapped)
run_control("corner_map_last_gate_dropped", s_drop_corner_gate)
run_control("interior_map_last_gate_dropped", s_drop_interior_gate)
run_control("corner_map_two_gates_swapped", s_swap_corner_gate_order)
OUT.write_text(json.dumps(out, indent=1, default=str))
