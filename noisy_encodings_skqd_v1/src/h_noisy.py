"""Workstream H, step H4: noisy energy estimator of the HVA circuits (post-selected exact expectation per trajectory).

Plan in force: notes/PLAN-H-vqe.md, section 4 (owner decisions D1-D8 as recommended; D4: the noisy energy assumes IDEAL
measurement of the hop and plaquette terms, so every number produced here is OPTIMISTIC FOR VQE).

Estimator (PLAN section 4).  A trajectory engine returns the final state |psi_t> of one faulty run as a sparse vector.
Pi = projector on the valid states of the sector (codewords of sector B, ancillas zero): the set the SKQD decoder keeps.
Per trajectory   w_t = <psi_t|Pi|psi_t>,   e_t = <psi_t|Pi H Pi|psi_t>.
Fault-free shots are not simulated again: they carry (w_c, e_c) of the engine's clean state and occur with the exactly
known probability P0 = prod_e (1 - p_e).  With N_f trajectories drawn conditioned on >= 1 fault
(sample_faults_given_one, the campaign's rule):
    Y    = P0 w_c + (1 - P0) mean(w)                      (yield: fraction of shots a decoder keeps)
    E_PS = (P0 e_c + (1 - P0) mean(e)) / Y                (energy of the kept shots)
(w_c = 1 and e_c = E_clean up to the engine's certified pruning, |a| < 1e-12; both are computed, not assumed.)
Standard errors: bootstrap over the faulty trajectories (NBOOT resamples, seed recorded).  Plain sampling (every shot one
trajectory from the unconditioned model, check N2) uses Y = mean(w), E = sum(e) / sum(w), bootstrap over shots.

Shot noise (added by formula, PLAN section 4).  H = sum_s H_s over sets of terms that commute: the diagonal group; hops
on links that share no site (minimum edge colouring of the ladder, exhaustive search); plaquettes that share no link.
Every commutator inside a set is checked on the full gauge-invariant space (check_commutators).  In the post-selected
(mixed) state
    <H_s>   = (P0 a_s,c + (1 - P0) mean a_s) / Y,   a_s = <v|H_s|v>,
    <H_s^2> = (P0 b_s,c + (1 - P0) mean b_s) / Y,   b_s = ||H_s v||^2       (v = Pi psi; H_s keeps the sector)
    sigma_s^2 = <H_s^2> - <H_s>^2,    sigma_shot(N) = sqrt( sum_s sigma_s^2 / ((N / n_sets) Y) ).

What this leaves out, in VQE's favour: the basis-rotation circuits for the hop / plaquette sets and their noise, readout
errors, shot noise (only added back by the formula above).  OPTIMISTIC FOR VQE.

Engines (read-only reuse):
  "fast"  src/a_engine.FastEngine (workstream A; fault-free shortcut + checkpoint restart; campaign checkpoint settings
          a_chunk.CK_EVERY / CK_MB),
  "base"  2x4_compression_using_ai_v1/noise/src/traj_sparse.Engine, unmodified (check N2 only),
  "block" src/d_block.BlockEngine (workstream D; term blocks; spin network only, one block per term), push=False:
          fault pushing (d_push) is exact for computational-basis measurement only -- it drops the Z part of a fault
          that passes the end, which changes the hop / plaquette expectation values.
Device noise: IR-level, 2x4_compression_using_ai_v1/noise/src/noise_models.py (traj_sparse.ir_events), sha256 of the
spec file recorded (noise_models.spec_sha256).
"""
from __future__ import annotations

import itertools
import math
import os
import resource
import sys
import time
import zlib

import numpy as np
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
ROOT = os.path.dirname(STUDY)
for _p in (HERE, os.path.join(STUDY, "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import a_common as A                     # noqa: E402  (adds the package, noise and fenc paths, read-only)
import a_chunk                           # noqa: E402
import noise_models as nm                # noqa: E402
import traj_sparse as ts                 # noqa: E402
from a_engine import FastEngine          # noqa: E402
import d_block as DB                     # noqa: E402
import h_ansatz as HA                    # noqa: E402
import h_circuits as HC                  # noqa: E402

DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
ENGINES = ("fast", "base", "block")
VARIANTS = ("HPD", "HD")
NBOOT = 200
COMMUTE_TOL = 1e-12                       # PLAN section 4: every commutator inside a set to 1e-12
LABEL = "OPTIMISTIC FOR VQE: ideal measurement of hop/plaquette sets (no basis-rotation circuits, no readout error)"
NOISELESS = os.path.join(STUDY, "results", "h", "noiseless")
SEED_H4 = "H4"

# PLAN section 4 table: faulty trajectories per (sector, device) cell and the plan's placement (plan inputs, not results)
N_F = {("dupflux", 3): {1: 8000, 2: 8000, 3: 8000},
       ("spinnet", 3): {1: 2000, 2: 2000, 3: 2000},
       ("dupflux", 4): {1: 2000, 2: 400, 3: 400},
       ("spinnet", 4): {1: 400, 2: 400}}
PLAN_WHERE = {("dupflux", 3): {1: "desktop", 2: "desktop", 3: "desktop"},
              ("spinnet", 3): {1: "desktop", 2: "desktop", 3: "desktop"},
              ("dupflux", 4): {1: "desktop", 2: "perlmutter", 3: "perlmutter (only if owner decision D5 allows)"},
              ("spinnet", 4): {1: "perlmutter, optional (owner decision D3)", 2: "perlmutter, optional (owner decision D3)"}}


def seed_of(*parts) -> int:
    """Deterministic seed of a labelled stream: crc32("H4|part|part|...") mod 2^31 (same form as A's chunk rule)."""
    return zlib.crc32("|".join([SEED_H4] + [str(p) for p in parts]).encode()) % 2 ** 31


def peak_rss_mib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def noise_spec(device) -> dict:
    return {"device": device, "file": os.path.relpath(nm.spec_path(device), ROOT), "sha256": nm.spec_sha256(device)}


def skqd_noise_sha(device, cell="dupflux_classA_2x3"):
    """sha256 of the noise spec in the SKQD sample metadata of the device (first chunk JSON found; for check N7)."""
    d = os.path.join(a_chunk.SAMPLES, cell, device)
    if not os.path.isdir(d):
        return None, None
    for cid in sorted(os.listdir(d)):
        p = os.path.join(d, cid)
        if not os.path.isdir(p):
            continue
        for f in sorted(os.listdir(p)):
            if f.endswith(".json"):
                import json
                with open(os.path.join(p, f)) as fh:
                    return json.load(fh).get("noise_spec_sha256"), os.path.relpath(os.path.join(p, f), ROOT)
    return None, None


# ------------------------------------------------------------------------------------------------ angles and circuits
def _case(stem):
    import json
    p = os.path.join(NOISELESS, stem + ".json")
    if not os.path.exists(p):
        return None
    with open(p) as fh:
        return json.load(fh)


def noiseless_choice(Lx, twoB, variant, L):
    """The noiseless optimum to re-evaluate under noise (PLAN section 4, item 1): tied angles of `variant` at L.
    B=0: case 2x{Lx}_B0_{variant}_tied; B=1: the fixed-symmetry sign pattern with the lowest optimised energy at L.
    Returns None when the H2 result for this (variant, L) does not exist yet."""
    if twoB == 0:
        stems = [f"2x{Lx}_B0_{variant}_tied"]
    else:
        stems = sorted(f[:-5] for f in os.listdir(NOISELESS)
                       if f.startswith(f"2x{Lx}_B1s") and f.endswith(f"_{variant}_tied.json"))
    best = None
    for s in stems:
        c = _case(s)
        if c is None or str(L) not in c.get("levels", {}):
            continue
        lev = c["levels"][str(L)]
        if best is None or lev["E"] < best["E_stored"]:
            best = {"case": s, "start_spec": c["spec"]["start"], "x": [float(v) for v in lev["best_x"]],
                    "E_stored": float(lev["E"]), "E_minus_E0_stored": float(lev["E_minus_E0"]),
                    "source": f"results/h/noiseless/{s}.json levels[{L}].best_x"}
    return best


def angles_for(Lx, twoB, variant, L, allow_random=False):
    """noiseless_choice, or (allow_random only: timing and machinery checks) seeded random tied angles U[-0.5, 0.5]
    with the start of the HPD optimum at the same L (the B=1 sign pattern of the lowest HPD energy)."""
    ch = noiseless_choice(Lx, twoB, variant, L)
    if ch is not None or not allow_random:
        return ch
    ref = noiseless_choice(Lx, twoB, "HPD", L)
    spec = ref["start_spec"] if ref is not None else (["vac"] if twoB == 0 else ["sym", [1]])
    sec = HA.Sector(Lx, twoB, eig=False)
    st = start_of(sec, spec)
    ans = HA.Ansatz(sec, variant, "tied", L, st)
    seed = seed_of("random_angles", Lx, twoB, variant, L)
    x = np.concatenate([np.random.default_rng(seed).uniform(-0.5, 0.5, ans.n_angles), st.default_extra()])
    return {"case": None, "start_spec": spec, "x": x.tolist(), "E_stored": None, "E_minus_E0_stored": None,
            "source": f"seeded random U[-0.5, 0.5], seed {seed} (noiseless optimum of {variant} L={L} not yet available)"}


def start_of(sec, spec):
    import h_noiseless as HN                         # the H2 driver's own start constructor (read-only)
    return HN.start_of(sec, spec)


CIRCUITS = ("h3", "hc_v1")                 # circuit source: H3 (h_circuits) or the frozen compressed family (HC7)


def circuits_ir(circuits, b, ans, x):
    """(ir, info) of the circuit source `circuits` for an h_ansatz.Ansatz at parameter vector x: 'h3' =
    h_circuits.ansatz_ir (finished), 'hc_v1' = hc_circuits.ansatz_ir (the frozen family, src/h_hcv1.py)."""
    if circuits == "h3":
        return HC.ansatz_ir(b, ans, x, finish=True)
    if circuits == "hc_v1":
        import h_hcv1
        return h_hcv1.ansatz_ir(b, ans, x)
    raise ValueError(f"circuit source {circuits!r} not in {CIRCUITS}")


class Circuit:
    """One encoded HVA circuit: IR, wires, term blocks (spin network), sector, ansatz, angles.
    circuits='h3' (default): the H3 circuit, spin-network term blocks (unchanged).  circuits='hc_v1': the frozen
    compressed circuit; blocks for every encoding by h_hcv1.blocks (no term boundaries survive compression)."""

    def __init__(self, enc, Lx, twoB, variant, L, choice, sec=None, circuits="h3", wmax=None):
        self.enc, self.Lx, self.twoB, self.variant, self.L = enc, int(Lx), int(twoB), variant, int(L)
        self.circuits = circuits
        self.choice = choice
        self.b = HC.get_builder(enc, Lx)
        self.sec = sec if sec is not None else HA.Sector(Lx, twoB, eig=False)
        st = start_of(self.sec, choice["start_spec"])
        self.ans = HA.Ansatz(self.sec, variant, "tied", L, st)
        self.x = np.asarray(choice["x"], float)
        if len(self.x) != self.ans.n_params:
            raise ValueError(f"angle vector length {len(self.x)} != n_params {self.ans.n_params}")
        self.ir, self.info = circuits_ir(circuits, self.b, self.ans, self.x)
        self.n_wires, self.n_data = int(self.b.n_wires), int(self.b.n_data)
        if circuits == "h3":
            self.blocks = self._blocks() if enc == "spinnet" else None
        else:
            import h_hcv1
            self.block_rule = h_hcv1.block_rule(enc, self.Lx, wmax)
            self.blocks = h_hcv1.blocks(self.ir, self.block_rule["wmax"])
        self.E_ansatz = float(self.ans.energy(self.x))

    def _blocks(self):
        """(start, stop) per term: the spin-network circuit is the plain concatenation start + term circuits (no
        finishing pass), rebuilt here term by term and required to equal ansatz_ir's list (sha256 of names, wires and
        parameters)."""
        th = self.x[:self.ans.n_angles][self.ans.pm]
        ir, _ = HC.start_ir(self.b, self.sec, self.ans.start, self.x[self.ans.n_angles:])
        blocks = [(0, len(ir))] if ir else []
        for k, g in enumerate(self.ans.gates):
            t = self.b.term_ir(g.name, th[k])
            blocks.append((len(ir), len(ir) + len(t)))
            ir += t
        if HC.ir_sha256(ir) != HC.ir_sha256(self.ir):
            raise AssertionError("term-by-term spin-network assembly differs from h_circuits.ansatz_ir")
        return [(s, e) for s, e in blocks if e > s]

    def describe(self):
        d = {"encoding": self.enc, "lattice": f"2x{self.Lx}", "sector": f"B={self.twoB // 2}", "variant": self.variant,
             "mode": "tied", "L": self.L, "angles": self.choice, "n_wires": self.n_wires, "n_data": self.n_data,
             "n_2q": self.info["total_n_2q"], "n_gates": self.info["n_gates"],
             "skeleton_sha256": self.info["skeleton_sha256"], "ir_sha256": self.info["ir_sha256"],
             "n_blocks": None if self.blocks is None else len(self.blocks), "E_ansatz": self.E_ansatz}
        if self.circuits != "h3":                    # h3 records stay key-for-key as before
            d.update({"circuits": self.circuits, "block_rule": self.block_rule,
                      "frozen": {k: self.info[k] for k in ("unit", "case", "signs", "contract", "ir_sha256_hc",
                                                           "frozen_counts", "cached", "cache_key",
                                                           "at_reference_angles")}})
        return d


# ------------------------------------------------------------------------------------------------ commuting sets
def _min_colouring(items, conflict):
    """Smallest k and the lexicographically first assignment colour[i] in 0..k-1 with no conflicting pair sharing a
    colour (exhaustive search; at most 10 items here)."""
    n = len(items)
    for k in range(1, n + 1):
        col = [-1] * n

        def rec(i):
            if i == n:
                return True
            for c in range(k):
                if all(not (col[j] == c and conflict(items[i], items[j])) for j in range(i)):
                    col[i] = c
                    if rec(i + 1):
                        return True
            col[i] = -1
            return False

        if rec(0):
            return k, col
    raise AssertionError("no colouring")


def commuting_sets(Lx):
    """[(label, [term names])]: diag; hop sets = links sharing no site; plaquette sets = plaquettes sharing no link."""
    lat = HA.model(Lx).lat
    links = list(range(lat.n_links))
    ends = {l: {lat.links[l][0], lat.links[l][1]} for l in links}
    _, hc = _min_colouring(links, lambda a, b: bool(ends[a] & ends[b]))
    pl = lat.plaquettes
    plinks = {p: {pl[p][k] for k in ("b", "r", "t", "l")} for p in range(len(pl))}
    _, pc = _min_colouring(list(range(len(pl))), lambda a, b: bool(plinks[a] & plinks[b]))
    out = [("diag", ["diag"])]
    for c in sorted(set(hc)):
        out.append((f"hops{c}", [f"hop{l}" for l in links if hc[l] == c]))
    for c in sorted(set(pc)):
        out.append((f"plaqs{c}", [f"plaq{p}" for p in range(len(pl)) if pc[p] == c]))
    return out


def check_commutators(Lx, g2=HA.G2, m=HA.M):
    """Every commutator inside every set on the full gauge-invariant space, max |entry|; and that the sets cover the
    term groups exactly once and sum to H."""
    Mo = HA.model(Lx)
    groups = {k: sp.csr_matrix(v).astype(complex) for k, v in Mo.terms.groups(g2, m).items()}
    sets = commuting_sets(Lx)
    names = [n for _, ns in sets for n in ns]
    if sorted(names) != sorted(groups):
        raise AssertionError(f"commuting sets do not cover the groups exactly once: {names}")
    per = {}
    worst = 0.0
    for lab, ns in sets:
        mx = 0.0
        for a, b in itertools.combinations(ns, 2):
            C = groups[a] @ groups[b] - groups[b] @ groups[a]
            C.eliminate_zeros()
            v = float(abs(C).max()) if C.nnz else 0.0
            mx = max(mx, v)
        per[lab] = {"terms": ns, "max_abs_commutator": mx, "pairs": len(ns) * (len(ns) - 1) // 2}
        worst = max(worst, mx)
    Hs = sum(groups.values())
    H = sp.csr_matrix(Mo.terms.H(g2, m)).astype(complex)
    dH = abs(Hs - H)
    res = float(dH.max()) if dH.nnz else 0.0
    return {"lattice": f"2x{Lx}", "space": "full gauge-invariant basis (all sectors)", "dim": int(H.shape[0]),
            "n_sets": len(sets), "sets": per, "max_abs_commutator": worst, "tolerance": COMMUTE_TOL,
            "sum_of_groups_minus_H_max": res,
            "status": "PASS" if worst <= COMMUTE_TOL and res <= COMMUTE_TOL else "FAIL"}


class Projector:
    """Pi (valid states of the sector) and the per-trajectory quantities (w, e, a_s, b_s)."""

    def __init__(self, circ: Circuit):
        sec = circ.sec
        self.keys = np.asarray(circ.b.codes[sec.idx], dtype=np.int64)     # sector order; data register, ancillas 0
        self.order = np.argsort(self.keys)
        self.skeys = self.keys[self.order]
        self.H = sec.H
        self.sets = commuting_sets(circ.Lx)
        self.Hs = []
        for _, ns in self.sets:
            M = None
            for n in ns:
                blk = sec.full_groups[n][sec.idx][:, sec.idx].tocsr().astype(complex)
                M = blk if M is None else M + blk
            self.Hs.append(M.tocsr())
        d = abs(sum(self.Hs) - self.H)
        self.sum_residual = float(d.max()) if d.nnz else 0.0
        if self.sum_residual > COMMUTE_TOL:
            raise AssertionError(f"sector block: sum of sets differs from H by {self.sum_residual}")

    def vector(self, idx, amp):
        """Sector-basis amplitudes of Pi psi (psi given as sorted sparse (idx, amp))."""
        v = np.zeros(len(self.keys), dtype=complex)
        if len(idx) == 0:
            return v
        if len(idx) > 1 and not np.all(idx[1:] > idx[:-1]):
            o = np.argsort(idx, kind="stable")
            idx, amp = idx[o], amp[o]
        pos = np.searchsorted(idx, self.skeys)
        pc = np.minimum(pos, len(idx) - 1)
        hit = (pos < len(idx)) & (idx[pc] == self.skeys)
        v[self.order[hit]] = amp[pc[hit]]
        return v

    def measure(self, idx, amp):
        v = self.vector(idx, amp)
        w = float(np.vdot(v, v).real)
        e = float(np.vdot(v, self.H @ v).real)
        a = np.empty(len(self.Hs))
        b = np.empty(len(self.Hs))
        for k, M in enumerate(self.Hs):
            u = M @ v
            a[k] = np.vdot(v, u).real
            b[k] = np.vdot(u, u).real
        return w, e, a, b


# ------------------------------------------------------------------------------------------------ engines
def make_engine(kind, circ: Circuit, device, ck_every=None, ck_mb=None, clone_from=None):
    """Engine of `kind` for the circuit under the device model.  Campaign checkpoint settings by default."""
    if kind == "fast":
        return FastEngine(circ.ir, circ.n_wires, circ.n_data, device,
                          checkpoint_every=a_chunk.CK_EVERY if ck_every is None else ck_every,
                          ck_budget_bytes=(a_chunk.CK_MB if ck_mb is None else ck_mb) * 2 ** 20)
    if kind == "base":
        return ts.Engine(circ.ir, circ.n_wires, device)
    if kind == "block":
        if circ.blocks is None:
            raise ValueError("block engine: spin-network circuits only (term blocks)")
        if clone_from is not None:
            return clone_from.for_device(device)
        return DB.BlockEngine(circ.ir, circ.n_wires, device, circ.blocks)
    raise ValueError(kind)


def engine_P0(E) -> float:
    if isinstance(E, DB.BlockEngine):
        E._fault_tables()
        return float(E.P0)
    if isinstance(E, FastEngine):
        return float(E.P0)
    return float(math.exp(np.log1p(-np.clip(E.ev_p, 0, 1 - 1e-300)).sum()))


def engine_clean(E):
    if isinstance(E, DB.BlockEngine):
        idx, amp = E.clean
        return idx, amp, float(E.clean_bound)
    E.clean.to_sparse()
    return E.clean.idx, E.clean.amp, float(E.clean_prune)


def trajectory(E, faults):
    """(idx, amp, prune bound, n faults); block engine without fault pushing (see module docstring)."""
    if isinstance(E, DB.BlockEngine):
        idx, amp, b, nf, _ = E.trajectory(faults, push=False)
        return idx, amp, b, nf
    return E.trajectory(faults)


def zero_noise(E):
    """Set every fault probability of the engine to zero (check N1)."""
    E.ev_p = np.zeros_like(E.ev_p)
    if isinstance(E, FastEngine):
        E.logP0, E.P0 = 0.0, 1.0
        E.q_cum = np.zeros_like(E.ev_p)
    if isinstance(E, DB.BlockEngine):
        if hasattr(E, "_q_cum"):
            del E._q_cum
    return E


def engine_desc(kind):
    return {"fast": "src/a_engine.FastEngine (workstream A), checkpoints every %d gates, budget %d MiB"
                    % (a_chunk.CK_EVERY, a_chunk.CK_MB),
            "base": "2x4_compression_using_ai_v1/noise/src/traj_sparse.Engine (unmodified)",
            "block": "src/d_block.BlockEngine (workstream D), one block per term, push=False"}[kind]


# ------------------------------------------------------------------------------------------------ sampling
def run_faulty(E, proj: Projector, n, seed, time_budget=None, min_n=1):
    """n trajectories conditioned on >= 1 fault (or, with time_budget, as many as fit, at least min_n).
    Returns dict of arrays: w, e, a [n, S], b [n, S], nf, support, bound, t (seconds per trajectory incl. sampling
    and projection)."""
    rng = np.random.default_rng(seed)
    out = {k: [] for k in ("w", "e", "a", "b", "nf", "support", "bound", "t")}
    t0 = time.time()
    k = 0
    while True:
        if time_budget is None:
            if k >= n:
                break
        elif k >= min_n and time.time() - t0 >= time_budget:
            break
        ts_ = time.time()
        faults = E.sample_faults_given_one(rng)
        idx, amp, bnd, nf = trajectory(E, faults)
        w, e, a, b = proj.measure(idx, amp)
        out["t"].append(time.time() - ts_)
        for key, v in (("w", w), ("e", e), ("a", a), ("b", b), ("nf", nf), ("support", len(idx)), ("bound", bnd)):
            out[key].append(v)
        k += 1
    return {k_: np.asarray(v) for k_, v in out.items()}


def run_plain(E, proj: Projector, n, seed, clean_meas):
    """n shots from the unconditioned fault model of the base engine (every location drawn independently)."""
    rng = np.random.default_rng(seed)
    S = len(proj.Hs)
    w = np.empty(n)
    e = np.empty(n)
    a = np.empty((n, S))
    b = np.empty((n, S))
    nf = np.empty(n, dtype=np.int64)
    bound = 0.0
    for s in range(n):
        faults = E.sample_faults(rng)
        nf[s] = len(faults)
        if not faults:
            w[s], e[s], a[s], b[s] = clean_meas
            continue
        idx, amp, bnd, _ = trajectory(E, faults)
        w[s], e[s], a[s], b[s] = proj.measure(idx, amp)
        bound = max(bound, bnd)
    return {"w": w, "e": e, "a": a, "b": b, "nf": nf, "bound_max": bound}


# ------------------------------------------------------------------------------------------------ estimators
def stratified(P0, clean, w, e, a=None, b=None, nboot=NBOOT, seed=None):
    """Stratified estimator (module docstring).  clean = (w_c, e_c, a_c, b_c).  Returns a dict with Y, E_PS, their
    bootstrap standard errors (seed recorded) and, when a/b are given, the set variances sigma_s^2."""
    w = np.asarray(w, float)
    e = np.asarray(e, float)
    wc, ec = float(clean[0]), float(clean[1])
    q = 1.0 - float(P0)
    nfl = len(w)
    if nfl == 0 and q > 0:
        raise ValueError("faulty stratum has probability > 0 but no trajectories")
    mw = float(w.mean()) if nfl else 0.0
    me = float(e.mean()) if nfl else 0.0
    Y = P0 * wc + q * mw
    E = (P0 * ec + q * me) / Y
    out = {"P0": float(P0), "N_f": int(nfl), "w_clean": wc, "e_clean": ec, "E_clean": ec / wc, "mean_w_faulty": mw,
           "mean_e_faulty": me, "Y": Y, "E_PS": E, "nboot": int(nboot), "bootstrap_seed": seed}
    if nfl >= 2 and nboot:
        rng = np.random.default_rng(seed)
        ii = rng.integers(0, nfl, size=(nboot, nfl))
        mwb = w[ii].mean(axis=1)
        meb = e[ii].mean(axis=1)
        Yb = P0 * wc + q * mwb
        Eb = (P0 * ec + q * meb) / Yb
        out.update({"se_Y": float(Yb.std(ddof=1)), "se_E_PS": float(Eb.std(ddof=1)),
                    "se_Y_analytic": float(q * w.std(ddof=1) / math.sqrt(nfl))})
    else:
        out.update({"se_Y": 0.0 if q == 0 else None, "se_E_PS": 0.0 if q == 0 else None})
    if a is not None:
        a = np.asarray(a, float).reshape(nfl, -1) if nfl else np.zeros((0, len(clean[2])))
        b = np.asarray(b, float).reshape(nfl, -1) if nfl else np.zeros((0, len(clean[3])))
        ma = a.mean(axis=0) if nfl else np.zeros(len(clean[2]))
        mb = b.mean(axis=0) if nfl else np.zeros(len(clean[3]))
        Hs = (P0 * np.asarray(clean[2]) + q * ma) / Y
        Hs2 = (P0 * np.asarray(clean[3]) + q * mb) / Y
        out.update({"set_mean": Hs.tolist(), "set_var": (Hs2 - Hs ** 2).tolist(),
                    "sum_set_mean_minus_E_PS": float(Hs.sum() - E)})
    return out


def plain(w, e, a=None, b=None, nboot=NBOOT, seed=None):
    """Plain-sampling estimator: Y = mean(w), E = sum(e)/sum(w); bootstrap over shots."""
    w = np.asarray(w, float)
    e = np.asarray(e, float)
    n = len(w)
    Y = float(w.mean())
    E = float(e.sum() / w.sum())
    out = {"N": int(n), "Y": Y, "E_PS": E, "nboot": int(nboot), "bootstrap_seed": seed}
    rng = np.random.default_rng(seed)
    Yb = np.empty(nboot)
    Eb = np.empty(nboot)
    for k in range(nboot):                           # row by row: n can be large
        ii = rng.integers(0, n, size=n)
        sw = w[ii].sum()
        Yb[k] = sw / n
        Eb[k] = e[ii].sum() / sw
    out.update({"se_Y": float(Yb.std(ddof=1)), "se_E_PS": float(Eb.std(ddof=1)),
                "se_Y_analytic": float(w.std(ddof=1) / math.sqrt(n))})
    if a is not None:
        Hs = np.asarray(a).sum(axis=0) / w.sum()
        Hs2 = np.asarray(b).sum(axis=0) / w.sum()
        out.update({"set_mean": Hs.tolist(), "set_var": (Hs2 - Hs ** 2).tolist()})
    return out


def sigma_shot(set_var, Y, N):
    """sqrt( sum_s sigma_s^2 / ((N / n_sets) Y) ): shot noise of ONE energy evaluation with N shots split equally over
    the n_sets commuting sets, of which the fraction Y is kept."""
    sv = np.asarray(set_var, float)
    return float(math.sqrt(float(np.sum(sv)) / ((float(N) / len(sv)) * float(Y))))


def skqd_plan_shots(device, twoB):
    """plan_total_shots of the SKQD plan of the same sector and device (2x3; results/f/physics_E.json)."""
    import json
    with open(os.path.join(STUDY, "results", "f", "physics_E.json")) as fh:
        d = json.load(fh)
    key = f"{device}|B={twoB // 2}"
    ds = d["datasets"].get(key)
    return (None if ds is None else int(ds["plan_total_shots"])), key
