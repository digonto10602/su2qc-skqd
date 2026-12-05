"""Workstream H, step H7: SPSA on the noisy post-selected VQE energy (noise-aware optimisation, 2x3 duplicated flux).

Plan in force: notes/PLAN-H-vqe.md, section 4 item 2 and the H7 row of section 6.  Owner decision D4: ideal measurement
of the hop / plaquette sets, no readout error -> every noisy energy here is OPTIMISTIC FOR VQE.

SPSA (simultaneous-perturbation stochastic approximation, Spall 1992 / 1998): one gradient estimate per iteration from
two energy evaluations, whatever the number of angles.  Iteration k = 0, 1, ..., K-1 (plan section 4 item 2):
    a_k = A_GAIN / (k+1)^ALPHA,   c_k = C_GAIN / (k+1)^GAMMA     (A_GAIN = C_GAIN = 0.05, ALPHA = 0.602, GAMMA = 0.101)
    Delta_k in {-1, +1}^n          (Rademacher, seeded)
    E_+- = E_PS(theta_k +- c_k Delta_k)   (same trajectory seed in both evaluations: common random numbers)
    g_k  = (E_+ - E_-) / (2 c_k) * Delta_k    (1 / Delta_i = Delta_i for +-1)
    theta_{k+1} = theta_k - a_k g_k
E_PS is the stratified post-selected energy of src/h_noisy.py (exact expectation per trajectory, P0 exact, 500 faulty
trajectories per evaluation).  The parameter vector is the full ansatz vector: the tied layer angles and, at B=1, the
start-state angle a of the fixed-symmetry start (h_ansatz.Ansatz.n_params).

Seeds (all from the cell's base seed s = 20261202 + cell index, plan section 4 item 2):
    Delta_k                     numpy.random.default_rng([s, 0, k])
    trajectory t of iteration k numpy.random.default_rng([s, 1, k, t])   (both evaluations: the same seed per trajectory)
    bootstrap of iteration k    [s, 3, k]
    final re-evaluation         trajectory t of chunk j: [s, 2, j, t] (j = 1 only for the N4 doubling); bootstrap [s, 4, .]
PER-TRAJECTORY seeds (run 2).  Run 1 drew all trajectories of an evaluation from one stream default_rng([s, 1, k]).  The
Quantinuum RZZ error rate depends on the angle (noise_models.rzz_angle scaling), so P0 and the fault probabilities move
with theta; as soon as one trajectory draws a different fault set in the two evaluations, the number of random numbers
it consumes differs and every later trajectory of the stream is drawn independently.  Measured by `scripts/h_noisy_opt.py crn-check`
(results/h/opt/crn_check.json): fault lists identical only up to the first divergence, and the e_t correlation between
the two angle sets far below its value on identical fault lists.  With one stream per trajectory a
divergence affects that trajectory only, which is what "the same trajectory seed in both evaluations" is for.
The gate list (skeleton) does not move with theta: it is checked at every evaluation.
"""
from __future__ import annotations

import math
import os
import resource
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import h_ansatz as HA          # noqa: E402
import h_noisy as HN           # noqa: E402

SEED_BASE = 20261202
A_GAIN, C_GAIN, ALPHA, GAMMA = 0.05, 0.05, 0.602, 0.101      # PLAN section 4 item 2
N_ITER = 100
N_TRAJ_ITER = 500                                            # faulty trajectories per SPSA evaluation
STREAM = {"delta": 0, "traj": 1, "final": 2, "boot_iter": 3, "boot_final": 4}


def gains(k):
    """(a_k, c_k) of iteration k (0-based)."""
    return A_GAIN / (k + 1) ** ALPHA, C_GAIN / (k + 1) ** GAMMA


def seed(base, stream, k):
    return [int(base), int(STREAM[stream]), int(k)]


def delta(base, k, n):
    """Rademacher perturbation of iteration k."""
    return np.random.default_rng(seed(base, "delta", k)).choice(np.array([-1.0, 1.0]), size=n)


def spsa_step(theta, k, e_plus, e_minus, d):
    """(gradient estimate, next theta)."""
    a_k, c_k = gains(k)
    g = (float(e_plus) - float(e_minus)) / (2.0 * c_k) * np.asarray(d, float)
    return g, np.asarray(theta, float) - a_k * g


def run_faulty_per_trajectory(E, proj, n, seed_prefix):
    """h_noisy.run_faulty with one generator per trajectory, default_rng(seed_prefix + [t]) for t = 0..n-1 (the same
    sampling rule E.sample_faults_given_one and the same per-trajectory quantities)."""
    out = {k: [] for k in ("w", "e", "a", "b", "nf", "support", "bound", "t")}
    pre = [int(v) for v in seed_prefix]
    for t in range(int(n)):
        ts_ = time.time()
        faults = E.sample_faults_given_one(np.random.default_rng(pre + [t]))
        idx, amp, bnd, nf = HN.trajectory(E, faults)
        w, e, a, b = proj.measure(idx, amp)
        out["t"].append(time.time() - ts_)
        for key, v in (("w", w), ("e", e), ("a", a), ("b", b), ("nf", nf), ("support", len(idx)), ("bound", bnd)):
            out[key].append(v)
    return {k_: np.asarray(v) for k_, v in out.items()}


def cpu_s():
    r = resource.getrusage(resource.RUSAGE_SELF)
    return r.ru_utime + r.ru_stime


class NoisyEnergy:
    """E_PS(theta) of one (encoding, lattice, sector, variant, L, start, device) circuit family: the circuit is rebuilt
    at every theta (h_noisy.Circuit, gate list never pruned), engine = h_noisy.make_engine('fast'), projector built
    once (it does not depend on theta)."""

    def __init__(self, enc, Lx, twoB, variant, L, start_spec, device, engine="fast"):
        self.enc, self.Lx, self.twoB, self.variant, self.L = enc, int(Lx), int(twoB), variant, int(L)
        self.start_spec, self.device, self.engine = start_spec, device, engine
        self.sec = HA.Sector(self.Lx, self.twoB, eig=False)
        self.proj = None
        self.skeleton = None

    def circuit(self, x):
        c = HN.Circuit(self.enc, self.Lx, self.twoB, self.variant, self.L,
                       {"start_spec": self.start_spec, "x": [float(v) for v in x], "source": "h_spsa"}, sec=self.sec)
        if self.proj is None:
            self.proj = HN.Projector(c)
        return c

    def evaluate(self, x, n, traj_seed, boot_seed, keep_arrays=False):
        """Stratified E_PS at x with n faulty trajectories, trajectory t from default_rng(traj_seed + [t]).  Returns a
        JSON-ready dict (and the per-trajectory arrays when keep_arrays)."""
        t0, c0 = time.time(), cpu_s()
        c = self.circuit(x)
        E = HN.make_engine(self.engine, c, self.device)
        idx, amp, cb = HN.engine_clean(E)
        clean = self.proj.measure(idx, amp)
        P0 = HN.engine_P0(E)
        t_build = time.time() - t0
        r = run_faulty_per_trajectory(E, self.proj, int(n), traj_seed)
        S = HN.stratified(P0, clean, r["w"], r["e"], r["a"], r["b"], seed=boot_seed)
        sk = c.info["skeleton_sha256"]
        if self.skeleton is None:
            self.skeleton = sk
        out = {"x": [float(v) for v in x], "E_PS": S["E_PS"], "se_E_PS": S["se_E_PS"], "Y": S["Y"],
               "se_Y": S["se_Y"], "P0": P0, "E_clean": S["E_clean"], "w_clean": S["w_clean"],
               "E_noiseless_ansatz": c.E_ansatz, "mean_w_faulty": S["mean_w_faulty"], "N_f": S["N_f"],
               "n_events": int(len(E.ev_p)), "n_2q": int(c.info["total_n_2q"]), "skeleton_sha256": sk,
               "skeleton_same_as_first": sk == self.skeleton, "ir_sha256": c.info["ir_sha256"],
               "traj_seed": list(traj_seed), "bootstrap_seed": list(boot_seed), "clean_prune_bound": cb,
               "prune_bound_max": float(r["bound"].max()) if len(r["bound"]) else 0.0,
               "faults_per_trajectory_mean": float(r["nf"].mean()) if len(r["nf"]) else None,
               "set_var": S["set_var"], "build_s": t_build, "wall_s": time.time() - t0, "cpu_s": cpu_s() - c0}
        if keep_arrays:
            return out, {"P0": P0, "clean": clean, **r}
        return out


def paired_difference(A, B, nboot, boot_seed):
    """E_PS(A) - E_PS(B) for two stratified samples with the SAME trajectory seeds (common random numbers): bootstrap
    over the trajectory index, the same resampled indices for both (paired).  A, B: dicts with P0, clean, w, e."""
    n = len(A["w"])
    if len(B["w"]) != n:
        raise ValueError("paired samples of different length")

    def eps(S, ii):
        wc, ec = float(S["clean"][0]), float(S["clean"][1])
        P0 = float(S["P0"])
        w, e = S["w"][ii], S["e"][ii]
        mw = w.mean(axis=-1)
        me = e.mean(axis=-1)
        return (P0 * ec + (1 - P0) * me) / (P0 * wc + (1 - P0) * mw)

    full = np.arange(n)
    d0 = float(eps(A, full) - eps(B, full))
    rng = np.random.default_rng(boot_seed)
    ii = rng.integers(0, n, size=(nboot, n))
    db = eps(A, ii) - eps(B, ii)
    return {"difference": d0, "se_paired": float(db.std(ddof=1)), "nboot": int(nboot), "bootstrap_seed": boot_seed,
            "rule": "paired bootstrap over the trajectory index (same resampled indices for both)"}


def combined_z(d, se1, se2):
    s = math.sqrt(se1 ** 2 + se2 ** 2)
    return d / s if s > 0 else float("inf")
