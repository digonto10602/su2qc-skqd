"""Workstream H, step H1: sector-basis Hamiltonian variational ansatz (HVA) engine.

Plan in force: notes/PLAN-H-vqe.md, sections 1-2 (owner decisions D1-D8 approved as recommended).

The state is
    |psi(theta)> = U_layer(theta_L) ... U_layer(theta_1) |start>,
    U_layer = prod over the gates of the layer order of exp(-i theta_gamma H_gamma)   (first listed acts first),
with the generators H_gamma = skqd.hamiltonian.Terms.groups(g2, m) restricted to the gauge-invariant sector of baryon
number B (every term keeps the sector, PLAN finding 2).

Exponentials are exact, in projector form:
    exp(-i theta G) = sum_lambda exp(-i theta lambda) P_lambda .
The spectrum is NOT typed in: each term block is a direct sum of small blocks (at most 5 x 5 at 2x3 and 2x4), which are
diagonalised densely; eigenvalues are clustered to the distinct values lambda and P_lambda is assembled from the block
eigenvectors.  Only the projectors with lambda != 0 are stored: with P_0 = 1 - sum_{lambda != 0} P_lambda,
    exp(-i theta G) psi = psi + sum_{lambda != 0} (exp(-i theta lambda) - 1) P_lambda psi .

Layer orders (first listed acts first): HPD = hops, plaquettes, diag; HD = hops, diag; PKG = diag, hops, plaquettes
(the coarse-step order of the SKQD circuits).  Hops and plaquettes keep the package order hop0, hop1, ..., plaq0, ...
Parameter modes: 'tied' = one angle per kind (diag, hop, plaq) and layer; 'perterm' = one angle per gate.
Parameter vector: [layer 1 angles, ..., layer L angles, start angles]; inside a layer, tied angles are ordered
(diag, hop, plaq) by kind, per-term angles by gate order.

Energy and gradient: E = <psi|H|psi>; dE/dtheta_i = 2 Im <phi_i| G_i |psi_i> with psi_i the state after gate i and
phi_i = U_{>i}^dag H psi; one forward pass and one backward pass that undoes the gates (adjoint method).
float64 / complex128 throughout.
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from scipy.optimize import minimize
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)                                     # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)
if os.path.join(ROOT, "src") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "src"))

from skqd.exact import Model, mass_default            # noqa: E402
from skqd.krylov import references                     # noqa: E402

G2 = 4.0
M = mass_default(G2)                                   # m = 3 g^2 / 16 = 0.75, the study's parameter line
SEED_BASE = 20261202
ORDERS = ("HPD", "HD", "PKG")
MODES = ("tied", "perterm")
KIND_CODE = {"diag": 0, "hop": 1, "plaq": 2}
# integer 'variant' of the plan's seed formula (section 2); the B=1 sign patterns and the single-reference contrast of
# the same (order, mode) share the code, so they start from the same random angles.
VARIANT_CODE = {("HPD", "tied"): 0, ("HPD", "perterm"): 1, ("HD", "tied"): 2, ("PKG", "tied"): 3,
                ("HD", "perterm"): 4, ("PKG", "perterm"): 5}
OPT_OPTIONS = {"maxiter": 1000, "maxfun": 1300, "ftol": 1e-14, "gtol": 1e-9}
EIG_CLUSTER_TOL = 1e-9


def seed_for(Lx, twoB, order, mode, L, start):
    """Plan section 2: 20261202 + 100000 Lx + 10000 twoB + 1000 variant + 100 L + start."""
    return int(SEED_BASE + 100000 * Lx + 10000 * twoB + 1000 * VARIANT_CODE[(order, mode)] + 100 * L + start)


# ------------------------------------------------------------------------------------------------ provenance
def git_commit():
    try:
        h = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
        st = subprocess.check_output(["git", "-C", ROOT, "status", "--porcelain", "--", "noisy_encodings_skqd_v1/src",
                                      "noisy_encodings_skqd_v1/scripts", "noisy_encodings_skqd_v1/tests_h"], text=True)
        return {"commit": h, "h_code_untracked_or_dirty": bool(st.strip())}
    except (subprocess.CalledProcessError, OSError) as exc:      # recorded, never swallowed silently
        return {"commit": f"unavailable: {exc}"}


def provenance(**extra):
    d = {"git": git_commit(), "command": " ".join([sys.executable] + sys.argv),
         "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "machine": {"node": platform.node(), "python": platform.python_version(), "numpy": np.__version__,
                     "scipy": __import__("scipy").__version__,
                     "cpu_model": [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo")
                                   if l.startswith("model name")][0]},
         "cores": sorted(os.sched_getaffinity(0)),
         "threads": {v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}}
    d.update(extra)
    return d


def dump(obj, path):
    """Atomic JSON write (tmp + os.replace)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------ term projectors
def spectral_projectors(G, tol=EIG_CLUSTER_TOL):
    """Exact spectral decomposition of a Hermitian sparse matrix that is a direct sum of small blocks.

    Returns (lams, S, info): lams = the distinct NONZERO eigenvalues, S = vstack of the projectors P_lambda (csr,
    shape (len(lams) * n, n)), info = residuals ||sum_all P - 1||_max and ||sum lambda P - G||_max, the full distinct
    spectrum (including 0 when present), the largest block size, the largest cluster spread.
    """
    G = sp.csr_matrix(G, dtype=complex)
    n = G.shape[0]
    herm = abs(G - G.getH()).max() if G.nnz else 0.0
    if herm > 1e-13:
        raise ValueError(f"term is not Hermitian (max |G - G^dag| = {herm})")
    pattern = G.copy()
    pattern.data = np.ones_like(pattern.data)
    ncomp, lab = connected_components(pattern, directed=False)
    order = np.argsort(lab, kind="stable")
    bounds = np.searchsorted(lab[order], np.arange(ncomp + 1))
    vals, rows, cols, vecs_val = [], [], [], []           # eigen-pieces: eigenvalue, support indices, eigenvector
    Gd = G.tolil()
    maxblock = 0
    for c in range(ncomp):
        ix = order[bounds[c]:bounds[c + 1]]
        maxblock = max(maxblock, len(ix))
        if len(ix) == 1:
            vals.append(float(np.real(G[ix[0], ix[0]])))
            vecs_val.append((ix, np.ones(1, complex)))
            continue
        blk = np.asarray(Gd[ix][:, ix].toarray())
        w, v = np.linalg.eigh(blk)
        for k in range(len(w)):
            vals.append(float(w[k]))
            vecs_val.append((ix, v[:, k]))
    vals = np.asarray(vals)
    o = np.argsort(vals, kind="stable")
    clusters = [[o[0]]]
    for a, b in zip(o[:-1], o[1:]):
        if vals[b] - vals[a] > tol:
            clusters.append([b])
        else:
            clusters[-1].append(b)
    spread = max(float(vals[c].max() - vals[c].min()) for c in clusters)
    lam_all = np.array([float(np.mean(vals[c])) for c in clusters])
    zero_tol = 1e-9
    lams, Ps = [], []
    sumP = sp.csr_matrix((n, n), dtype=complex)
    sumLP = sp.csr_matrix((n, n), dtype=complex)
    for lam, c in zip(lam_all, clusters):
        r, q, d = [], [], []
        for k in c:
            ix, v = vecs_val[k]
            r.append(np.repeat(ix, len(ix)))
            q.append(np.tile(ix, len(ix)))
            d.append(np.outer(v, v.conj()).ravel())
        P = sp.csr_matrix((np.concatenate(d), (np.concatenate(r), np.concatenate(q))), shape=(n, n))
        P.sum_duplicates()
        sumP = sumP + P
        sumLP = sumLP + lam * P
        if abs(lam) > zero_tol:
            lams.append(lam)
            Ps.append(P)
    r1 = abs(sumP - sp.identity(n, dtype=complex, format="csr")).max()
    r2 = abs(sumLP - G).max()
    S = sp.vstack(Ps).tocsr() if Ps else sp.csr_matrix((0, n), dtype=complex)
    info = {"residual_sumP_minus_1": float(r1), "residual_sum_lambdaP_minus_G": float(r2),
            "distinct_eigenvalues": lam_all.tolist(), "max_block": int(maxblock), "cluster_spread": spread,
            "nnz_nonzero_projectors": int(S.nnz)}
    return np.asarray(lams), S, info


class Gate:
    __slots__ = ("name", "kind", "diag", "lams", "S", "k", "info")

    def __init__(self, name, G):
        self.name = name
        self.kind = "diag" if name == "diag" else ("hop" if name.startswith("hop") else "plaq")
        G = sp.csr_matrix(G, dtype=complex)
        if self.kind == "diag":
            off = G - sp.diags(G.diagonal())
            if off.nnz and abs(off).max() > 0.0:
                raise ValueError("the 'diag' group is not diagonal in the sector basis")
            im = np.abs(G.diagonal().imag).max()
            if im > 1e-13:
                raise ValueError(f"diag group has imaginary diagonal {im}")
            self.diag = np.real(G.diagonal()).copy()
            self.lams, self.S, self.k = None, None, 0
            self.info = {"residual_sumP_minus_1": 0.0, "residual_sum_lambdaP_minus_G": 0.0,
                         "distinct_eigenvalues": np.unique(np.round(self.diag, 12)).tolist()}
        else:
            self.diag = None
            self.lams, self.S, self.info = spectral_projectors(G)
            self.k = len(self.lams)

    def apply(self, theta, psi):
        """exp(-i theta G) psi (psi: (n,) or (n, c))."""
        if self.kind == "diag":
            u = np.exp(-1j * theta * self.diag)
            return u * psi if psi.ndim == 1 else u[:, None] * psi
        n = psi.shape[0]
        Y = (self.S @ psi).reshape((self.k, n) + psi.shape[1:])
        c = np.exp(-1j * theta * self.lams) - 1.0
        return psi + np.tensordot(c, Y, axes=1)

    def gen(self, psi):
        """G psi."""
        if self.kind == "diag":
            return self.diag * psi if psi.ndim == 1 else self.diag[:, None] * psi
        n = psi.shape[0]
        Y = (self.S @ psi).reshape((self.k, n) + psi.shape[1:])
        return np.tensordot(self.lams, Y, axes=1)


# ------------------------------------------------------------------------------------------------ sector model
_MODELS = {}


def model(Lx):
    if Lx not in _MODELS:
        _MODELS[Lx] = Model(Lx)
    return _MODELS[Lx]


class Sector:
    """Sector block of H and of every term group, exact low levels, references and the symmetric B=1 start."""

    def __init__(self, Lx, twoB, g2=G2, m=M, n_eig=3, eig=True):
        t0 = time.time()
        self.Lx, self.twoB, self.g2, self.m = Lx, twoB, g2, m
        Mo = model(Lx)
        self.lat, self.basis = Mo.lat, Mo.basis
        self.idx = np.asarray(Mo.basis.sector(twoB), dtype=int)
        self.dim = len(self.idx)
        self.pos = {int(i): k for k, i in enumerate(self.idx)}
        Hfull = sp.csr_matrix(Mo.terms.H(g2, m))
        self.H = Hfull[self.idx][:, self.idx].tocsr().astype(complex)
        groups = Mo.terms.groups(g2, m)
        self.names = list(groups)
        self.full_groups = {n: sp.csr_matrix(groups[n]) for n in self.names}
        leak = 0.0
        self.gates = {}
        for n in self.names:
            g = self.full_groups[n]
            rows = g[self.idx].tocsr()
            blk = rows[:, self.idx].tocsr()
            leak = max(leak, float(abs(rows).sum() - abs(blk).sum()))
            self.gates[n] = Gate(n, blk)
        self.leak_out_of_sector = leak
        self.refs = [int(r) for r in references(Mo.basis, twoB)]
        self.setup_s = time.time() - t0
        self.E = self.V = None
        if eig:
            self.solve(n_eig)

    def solve(self, n_eig=3):
        t0 = time.time()
        if self.dim <= 4000:                                   # dense, as tests_justification_verify.eig
            w, v = np.linalg.eigh(self.H.toarray())
            self.E, self.V = w[:n_eig].copy(), v[:, :n_eig].copy()
            self.eig_method = "numpy.linalg.eigh (dense)"
        else:
            w, v = spl.eigsh(self.H, k=n_eig, which="SA", tol=1e-11)
            o = np.argsort(w)
            self.E, self.V = w[o], v[:, o]
            self.eig_method = "scipy.sparse.linalg.eigsh(k=%d, which='SA', tol=1e-11)" % n_eig
        self.eig_s = time.time() - t0

    def projector_residual(self):
        return max(max(g.info["residual_sumP_minus_1"], g.info["residual_sum_lambdaP_minus_G"])
                   for g in self.gates.values())

    def layer(self, order):
        hops = [n for n in self.names if n.startswith("hop")]
        plq = [n for n in self.names if n.startswith("plaq")]
        seq = {"PKG": ["diag"] + hops + plq, "HPD": hops + plq + ["diag"], "HD": hops + ["diag"]}[order]
        return seq

    # ---------------------------------------------------------------- lattice symmetry and starts
    def symmetry_site_map(self):
        """The ladder symmetry that keeps the site parity: mirror x -> Lx-1-x when Lx-1 is even (2x3),
        else rotation by 180 degrees (x, y) -> (Lx-1-x, Ly-1-y) (2x4)."""
        lat = self.lat
        out = {}
        for s in range(lat.n_sites):
            x, y = lat.coords(s)
            if (lat.Lx - 1) % 2 == 0:
                t = lat.site_index(lat.Lx - 1 - x, y)
            else:
                t = lat.site_index(lat.Lx - 1 - x, lat.Ly - 1 - y)
            if lat.parity(t) != lat.parity(s):
                raise ValueError("symmetry map does not keep the site parity")
            out[s] = t
        return out

    def diquark_site(self, r):
        n = self.basis.labels[r][1]
        sites = [s for s in range(self.lat.n_sites) if n[s] == 2 and self.lat.parity(s) == 0]
        if len(sites) != 1:
            raise ValueError(f"reference {r} is not a single-diquark reference")
        return sites[0]

    def b1_pairs(self):
        """[(r1, r2), (r3, r4) or (r_mid,)]: references ordered as skqd.krylov.references, grouped into symmetry orbits."""
        if self.twoB != 2:
            raise ValueError("B=1 only")
        smap = self.symmetry_site_map()
        site_ref = {self.diquark_site(r): r for r in self.refs}
        orbits, seen = [], set()
        for r in self.refs:
            if r in seen:
                continue
            img = site_ref[smap[self.diquark_site(r)]]
            orb = (r,) if img == r else (r, img)
            seen.update(orb)
            orbits.append(orb)
        return orbits

    def sym_start(self, signs):
        """Fixed-symmetry start (PLAN section 2): u1 = (|r1> + s|r2>)/sqrt2, u = |r_mid> or (|r3> + s'|r4>)/sqrt2.
        signs = (s,) at 2x3, (s, s') at 2x4."""
        orbits = self.b1_pairs()
        if len(orbits) != 2 or len(orbits[0]) != 2:
            raise ValueError(f"unexpected reference orbits {orbits}")
        n_pairs = sum(1 for o in orbits if len(o) == 2)
        if len(signs) != n_pairs:
            raise ValueError(f"need {n_pairs} signs, got {signs}")
        us, si = [], iter(signs)
        for orb in orbits:
            u = np.zeros(self.dim)
            if len(orb) == 1:
                u[self.pos[orb[0]]] = 1.0
            else:
                s = next(si)
                u[self.pos[orb[0]]] = 1.0 / np.sqrt(2.0)
                u[self.pos[orb[1]]] = s / np.sqrt(2.0)
            us.append(u)
        return StartSym(us[0], us[1], orbits, tuple(signs))

    def basis_start(self, r):
        return StartBasis(self.pos[int(r)], int(r))

    def exact_signs(self):
        """Signs (s, [s']) of the exact ground state on the reference orbits (ratio of amplitudes, real check)."""
        out, info = [], []
        for orb in self.b1_pairs():
            if len(orb) != 2:
                continue
            a, b = self.V[self.pos[orb[0]], 0], self.V[self.pos[orb[1]], 0]
            ratio = b / a
            info.append({"pair": list(orb), "ratio": [float(ratio.real), float(ratio.imag)]})
            if abs(ratio.imag) > 1e-8 * abs(ratio):
                raise ValueError(f"exact amplitude ratio on {orb} is not real: {ratio}")
            out.append(1 if ratio.real > 0 else -1)
        return tuple(out), info


class StartBasis:
    n_extra = 0

    def __init__(self, p, r):
        self.p, self.r = p, r

    def describe(self):
        return {"kind": "basis", "reference": self.r}

    def vec(self, a, n):
        v = np.zeros(n, complex)
        v[self.p] = 1.0
        return v, None

    def default_extra(self):
        return np.zeros(0)


class StartSym:
    n_extra = 1

    def __init__(self, u1, u2, orbits, signs):
        self.u1, self.u2, self.orbits, self.signs = u1, u2, orbits, signs

    def describe(self):
        return {"kind": "fixed_symmetry", "orbits": [list(o) for o in self.orbits], "signs": list(self.signs),
                "form": "cos(a) u1 + sin(a) u"}

    def vec(self, a, n):
        c, s = np.cos(a[0]), np.sin(a[0])
        return (c * self.u1 + s * self.u2).astype(complex), (-s * self.u1 + c * self.u2)

    def default_extra(self):
        return np.array([0.2])                                 # plan section 2: a = 0.2


# ------------------------------------------------------------------------------------------------ ansatz
class Ansatz:
    def __init__(self, sector: Sector, order: str, mode: str, L: int, start):
        if order not in ORDERS or mode not in MODES:
            raise ValueError((order, mode))
        self.sec, self.order, self.mode, self.L, self.start = sector, order, mode, L, start
        lay = sector.layer(order)
        self.layer_names = lay
        self.gates = [sector.gates[n] for n in lay] * L
        if mode == "tied":
            kinds = sorted(set(sector.gates[n].kind for n in lay), key=lambda k: KIND_CODE[k])
            km = {k: i for i, k in enumerate(kinds)}
            self.per_layer = len(kinds)
            self.param_labels = [f"L{l + 1}:{k}" for l in range(L) for k in kinds]
            self.pm = np.array([l * len(kinds) + km[sector.gates[n].kind] for l in range(L) for n in lay])
        else:
            self.per_layer = len(lay)
            self.param_labels = [f"L{l + 1}:{n}" for l in range(L) for n in lay]
            self.pm = np.arange(L * len(lay))
        self.n_angles = self.per_layer * L
        self.n_params = self.n_angles + start.n_extra
        self.param_labels += ["start_a"] * start.n_extra

    def state(self, x):
        x = np.asarray(x, dtype=float)
        th = x[:self.n_angles][self.pm]
        psi, _ = self.start.vec(x[self.n_angles:], self.sec.dim)
        for g, t in zip(self.gates, th):
            psi = g.apply(t, psi)
        return psi

    def energy(self, x):
        psi = self.state(x)
        return float(np.vdot(psi, self.sec.H @ psi).real)

    def energy_grad(self, x):
        x = np.asarray(x, dtype=float)
        th = x[:self.n_angles][self.pm]
        psi, dstart = self.start.vec(x[self.n_angles:], self.sec.dim)
        for g, t in zip(self.gates, th):
            psi = g.apply(t, psi)
        phi = self.sec.H @ psi
        E = float(np.vdot(psi, phi).real)
        gg = np.zeros(len(self.gates))
        pp = np.column_stack([psi, phi])
        for i in range(len(self.gates) - 1, -1, -1):
            g = self.gates[i]
            gg[i] = 2.0 * np.vdot(pp[:, 1], g.gen(pp[:, 0])).imag
            pp = g.apply(-th[i], pp)
        grad = np.bincount(self.pm, weights=gg, minlength=self.n_angles)
        if self.start.n_extra:
            grad = np.concatenate([grad, [2.0 * np.real(np.vdot(pp[:, 1], dstart))]])
        return E, grad

    def overlaps(self, x):
        psi = self.state(x)
        ov = np.abs(self.sec.V.conj().T @ psi) ** 2
        return psi, ov


# ------------------------------------------------------------------------------------------------ optimiser
def optimise(ans: Ansatz, x0, options=None):
    """L-BFGS-B with the exact adjoint gradient (PLAN section 2 stopping rule)."""
    opts = dict(OPT_OPTIONS if options is None else options)
    t0 = time.time()
    r = minimize(ans.energy_grad, np.asarray(x0, dtype=float), jac=True, method="L-BFGS-B", options=opts)
    E = ans.energy(r.x)
    return {"E": E, "x": r.x.tolist(), "nit": int(r.nit), "nfev": int(r.nfev), "converged": bool(r.success),
            "message": str(r.message), "stopped_by_iteration_limit": bool(r.nit >= opts["maxiter"] or
                                                                         r.nfev >= opts["maxfun"]),
            "wall_s": time.time() - t0}


def initial_points(ans: Ansatz, Lx, twoB, start_ids, prev_best=None):
    """start ids 0..7 and 9..16: random angles U[-0.5, 0.5], start angle at its default; id 8: warm start = best of
    L-1 with the new layer U[-0.05, 0.05] (only when prev_best is given).  Each id has its own seed (seed_for)."""
    out = []
    for s in start_ids:
        seed = seed_for(Lx, twoB, ans.order, ans.mode, ans.L, s)
        rng = np.random.default_rng(seed)
        if s == 8:
            if prev_best is None:
                continue
            prev = np.asarray(prev_best, dtype=float)
            n_old = ans.n_angles - ans.per_layer
            if len(prev) != n_old + ans.start.n_extra:
                raise ValueError("warm start: previous angle vector has the wrong length")
            x0 = np.concatenate([prev[:n_old], rng.uniform(-0.05, 0.05, ans.per_layer), prev[n_old:]])
            out.append((s, "warm", seed, x0))
        else:
            x0 = np.concatenate([rng.uniform(-0.5, 0.5, ans.n_angles), ans.start.default_extra()])
            out.append((s, "random", seed, x0))
    return out


FIRST_BATCH = list(range(0, 9))           # 8 random (0-7) + warm (8)
SECOND_BATCH = list(range(9, 17))         # 8 more random starts, run once if the first batch disagrees
AGREE_TOL = 1e-5


def run_layer(ans: Ansatz, Lx, twoB, prev_best=None, options=None, log=None):
    """Multistart at one L (PLAN section 2).  Returns the per-L record (starts, best, agreement)."""
    t0 = time.time()
    starts = []

    def batch(ids):
        for s, kind, seed, x0 in initial_points(ans, Lx, twoB, ids, prev_best):
            r = optimise(ans, x0, options)
            r.update({"start": s, "kind": kind, "seed": seed, "x0": x0.tolist()})
            starts.append(r)
            if log:
                log(f"   start {s:2d} {kind:6s} E={r['E']:.12f} nit={r['nit']} conv={r['converged']} "
                    f"{r['wall_s']:.1f}s")

    def agree():
        e = sorted(r["E"] for r in starts)
        return len(e) >= 2 and e[1] - e[0] <= AGREE_TOL

    batch(FIRST_BATCH)
    second = False
    if not agree():
        second = True
        batch(SECOND_BATCH)
    best = min(starts, key=lambda r: r["E"])
    psi, ov = ans.overlaps(best["x"])
    sec = ans.sec
    rec = {"L": ans.L, "n_params": ans.n_params, "param_labels": ans.param_labels,
           "E": best["E"], "E_minus_E0": best["E"] - float(sec.E[0]),
           "fidelity_E0": float(ov[0]), "weight_E1": float(ov[1]), "weight_two_lowest": float(ov[0] + ov[1]),
           "norm_minus_1": float(np.linalg.norm(psi) - 1.0),
           "best_start": best["start"], "best_x": best["x"],
           "second_batch_run": second, "multistart_agreement": agree(),
           "two_lowest_gap": float(np.diff(sorted(r["E"] for r in starts)[:2])[0]),
           "starts": [{k: r[k] for k in ("start", "kind", "seed", "E", "nit", "nfev", "converged",
                                         "stopped_by_iteration_limit", "message", "wall_s")} for r in starts],
           "start_x0": {str(r["start"]): r["x0"] for r in starts},
           "wall_s": time.time() - t0}
    return rec
