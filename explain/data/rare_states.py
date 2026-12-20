"""What one rare state does to the Ritz energy of the A1 point (explain/results_2x3_2x4.html, test A1).

Owner's question (2026-12-15): why is the A1 bootstrap 95 % range not centred on E_R?  Answer shown on the page: the
replicas lose states that were seen only once or twice, and losing a state can only raise the lowest eigenvalue.  This
script measures, for every A1 dataset (lattice 2x3 / 2x4, sector B=0 / B=1, data noiseless / H2-2 / Helios-1) and every
non-reference state s of the sample subspace S:

  count(s)        accepted shots (over all circuits of the plan) that decoded to s; per-circuit counts m_c(s) as well
  w_exact(s)      |<s|psi_0>|^2, psi_0 = exact ground state of the sector (f_common.exact: dense at 2x3, Lanczos at 2x4)
  w_ritz(s)       |<s|psi_R>|^2, psi_R = lowest Ritz vector on S
  dE(s)           E_R(S minus {s}) - E_R(S)
  P_miss(s)       probability that a bootstrap replica does not contain s (formula below)
  miss_freq(s)    fraction of the A1 bootstrap replicas (same seed, same draws) that do not contain s

The datasets, shot plans and samples are the A1 ones, built with workstream F's own functions:
  2x3  noisy_encodings_skqd_v1/scripts/f_common.py (labels_noiseless + noiseless_plan_f1; labels_noisy + noisy_plan with
       F_NOISY_SOURCE=E, i.e. workstream E's samples, as results/f/physics_E.json); point = F.ritz_point (skqd.skqd.ritz)
  2x4  explain/data/f2x4_tests.py Data().load() (the A1 driver of results/f2x4/physics_2x4.json; f_common with LX = 4)
The two lattices run in separate processes because f2x4_tests sets f_common.LX = 4 for its whole process.

How dE is computed (two ways; the first is the one stored as dE):
  (1) secular equation.  F.ritz_point already diagonalizes H on S completely: H_S = sum_j lambda_j v_j v_j^dag.  Deleting
      row and column s gives a matrix whose eigenvalues mu interlace the lambda_j and are the roots of
          sum_j |v_j(s)|^2 / (lambda_j - mu) = 0
      (Cauchy interlacing / rank-one bordering identity).  With delta = mu_0 - lambda_0, g_j = lambda_j - lambda_0, w_j =
      |v_j(s)|^2, the lowest root solves  w_0 - delta * sum_{j>=1} w_j / (g_j - delta) = 0  on (0, g_first) and is found
      by brentq.  No subtraction of two nearly equal energies, so it stays accurate for dE far below 1e-12, and dE >= 0
      by construction.  It is computed for EVERY non-reference state.
  (2) direct re-diagonalization of H on S minus {s} with the solver of the A1 bootstrap replicas of that lattice
      (2x3: F.ritz_point = dense skqd.skqd.ritz; 2x4: f2x4_tests.er0 = explain/data/skqd_shots.lowest_eig, Lanczos
      tol 1e-13) minus the same solver on S.  Done for every singleton (count 1), for a deterministic sample of states
      with count 2..5 (up to SAMPLE_PER_COUNT per count, evenly spaced in basis-index order) and for the TOP_N most
      frequent states.  Check: |direct - secular| <= TOL_DIRECT.

Bootstrap miss probability (the A1 resampling, f_common.bootstrap_supports): each circuit c has its N_c plan shots
(accepted and rejected) redrawn N_c times uniformly with replacement, independently of the other circuits.  If s occurs
m_c times among the N_c shots of circuit c, one draw misses it with probability 1 - m_c / N_c, so
    P_miss(s) = prod_c (1 - m_c / N_c)^{N_c}      (computed as exp(sum_c N_c log1p(-m_c / N_c)))
For a singleton seen in one circuit, P_miss = (1 - 1/N_c)^{N_c}, which is e^{-1} = 0.368 up to O(1/N_c).

Extra, per dataset: E_R(S minus every singleton) with the lattice's replica solver; per replica of the A1 bootstrap
(re-drawn with the seed recorded in the physics JSON) the sum of dE over the non-reference states the replica missed,
next to the replica's own E_R - E_0 read from the physics JSON (a first-order, additive estimate -- my label, not a
standard term); the first N_REPLICA_CHECK replica energies are recomputed and must equal the stored ones.

Commands (repository root; cores 5-6, one thread):
    python explain/data/rare_states.py                 # both lattices (two worker processes), then assemble
    python explain/data/rare_states.py --worker 2x3    # one lattice -> explain/data/rare_states_parts/<lat>.json
    python explain/data/rare_states.py --assemble      # merge the parts, run the checks -> explain/data/rare_states.json
Read-only inputs: noisy_encodings_skqd_v1/** (samples, plans, results/f/physics_E.json, results/f2x4/physics_2x4.json).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import math
import platform
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
STUDY = os.path.join(ROOT, "noisy_encodings_skqd_v1")
PARTS = os.path.join(HERE, "rare_states_parts")
OUT = os.path.join(HERE, "rare_states.json")
PHYS = {"2x3": "noisy_encodings_skqd_v1/results/f/physics_E.json",
        "2x4": "noisy_encodings_skqd_v1/results/f2x4/physics_2x4.json"}
NAMES = ("noiseless", "quantinuum_h2_2", "quantinuum_helios_1")
SECS = (("B=0", 0), ("B=1", 2))
SAMPLE_PER_COUNT = 30          # comparison states per count value 2..5
SAMPLE_COUNTS = (2, 3, 4, 5)
TOP_N = 10
N_REPLICA_CHECK = 3
TOL_POINT = 1e-10              # owner: no-removal E_R equals the A1 point to 1e-10
TOL_NEG = -1e-12               # owner: every dE >= -1e-12
TOL_DIRECT = 1e-10             # direct re-diagonalization vs secular equation (fixed before the run)
TOL_REPLICA = 1e-10            # recomputed replica energies vs the physics JSON


def git_short():
    return subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


def provenance(**extra):
    import scipy
    d = {"git_commit": git_short(), "command": " ".join([sys.executable] + sys.argv),
         "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "machine": {"node": platform.node(), "python": platform.python_version(),
                     "affinity": sorted(os.sched_getaffinity(0)), "numpy": np.__version__, "scipy": scipy.__version__,
                     "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS")}}
    d.update(extra)
    return d


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, path)
    return path


# ---------------------------------------------------------------------------------------------- the lattice back ends
class Lat23:
    """2x3 through f_common directly (as scripts/f_physics.py)."""
    lat = "2x3"

    def __init__(self):
        os.environ["F_NOISY_SOURCE"] = "E"         # physics_E.json = workstream E's noisy samples
        sys.path.insert(0, os.path.join(STUDY, "scripts"))
        import f_common as F
        self.F = F

    def dataset(self, name, sec):
        F = self.F
        if name == "noiseless":
            plan, _ = F.noiseless_plan_f1(sec)
            return {c: F.labels_noiseless(c) for c in plan}, plan, "compressed_noiseless_v1 sequences"
        plan, _ = F.noisy_plan(name, sec)
        src = F.noisy_source(name)
        return {c: F.labels_noisy(name, c)[0] for c in plan}, plan, f"{src[0]}: {src[1]}"

    def replica_energy(self, B, tb):
        """E_R - E_0 of a replica support, the way f_physics.py computed it (F.ritz_point, dense)."""
        return self.F.ritz_point(B, tb, n_levels=1)["E_R_minus_E0"], "F.ritz_point (dense skqd.skqd.ritz)"

    def stored_replicas(self, rec):
        E0 = rec["point"]["E0"]
        return [x - E0 for x in rec["bootstrap"]["E_R_values"]]


class Lat24:
    """2x4 through explain/data/f2x4_tests.py (f_common with LX = 4, exact -> Lanczos)."""
    lat = "2x4"

    def __init__(self):
        sys.path.insert(0, HERE)
        import f2x4_tests as T
        self.T, self.F = T, T.F
        self.D = T.Data().load()

    def dataset(self, name, sec):
        d = self.D.get(name, sec)
        return d["lab"], d["plan"], d["source"]

    def replica_energy(self, B, tb):
        return self.T.er0(B, tb), "f2x4_tests.er0 (skqd_shots.lowest_eig, Lanczos tol 1e-13; dense below 300 states)"

    def stored_replicas(self, rec):
        return list(rec["bootstrap"]["E_R_minus_E0_values"])


# ---------------------------------------------------------------------------------------------- the pieces
def secular_shift(lam, V, loc):
    """E_R(S minus state loc) - E_R(S) from the full eigen-decomposition (lam ascending, V columns = eigenvectors)."""
    from scipy.optimize import brentq
    w = np.abs(V[loc, :]) ** 2
    w0 = float(w[0])
    if w0 == 0.0:
        return 0.0
    g = lam[1:] - lam[0]
    wj = w[1:]
    nz = np.nonzero(wj > 0.0)[0]
    if not len(nz):
        raise ValueError(f"state {loc}: no weight outside the lowest eigenvector")
    hi = float(g[nz[0]])                       # the root lies below the first level the state couples to
    if hi <= 0.0:
        raise ValueError(f"state {loc}: degenerate lowest level (gap {hi})")

    def psi(d):
        return w0 - d * float(np.sum(wj / (g - d)))
    b = hi * (1.0 - 1e-15)
    if psi(b) > 0.0:
        raise ValueError(f"state {loc}: secular function has no sign change on (0, {hi})")
    root = float(brentq(psi, 0.0, b, xtol=1e-300, rtol=1e-15, maxiter=500))
    # a level with exactly zero weight on s survives the deletion unchanged and caps the lowest new eigenvalue
    zero = np.nonzero(wj == 0.0)[0]
    return min(root, float(g[zero[0]])) if len(zero) else root


def label_str(M, b):
    j2, n, iota = M.basis.labels[b]
    return "2j=" + "".join(str(x) for x in j2) + " n=" + "".join(str(x) for x in n) + " iota=" + "".join(str(x) for x in iota)


def one_dataset(L, name, sec, tb, rec):
    F = L.F
    t0 = time.time()
    tim = {}
    lab, plan, src = L.dataset(name, sec)
    circuits = list(plan)
    Nc = [int(plan[c]) for c in circuits]
    S, st = F.support_from(lab, plan, tb)
    refs = sorted(set(F.references(tb)))
    # ---- point (F.ritz_point: the A1 point function) and its full eigen-decomposition
    t = time.time()
    r = F.ritz_point(S, tb, n_levels=1)
    res = r["_res"]
    lam, V = np.asarray(res.energies, dtype=float), res.vectors
    Bloc = {int(b): i for i, b in enumerate(res.B)}
    tim["point_ritz_s"] = time.time() - t
    E_R, E0 = float(r["E_R"]), float(r["E0"])
    # ---- counts
    cnt_c = {}                       # state -> {circuit index: m_c}
    for ci, c in enumerate(circuits):
        x = lab[c][:plan[c]]
        x = x[x >= 0]
        u, m = np.unique(x, return_counts=True)
        for s, k in zip(u.tolist(), m.tolist()):
            cnt_c.setdefault(int(s), {})[ci] = int(k)
    states = [s for s in S if s not in set(refs)]
    for s in states:
        if s not in cnt_c:
            raise ValueError(f"{name} {sec}: non-reference state {s} in S has no accepted shot")
    count = np.array([sum(cnt_c[s].values()) for s in states], dtype=np.int64)
    logp = np.array([sum(Nc[ci] * math.log1p(-m / Nc[ci]) for ci, m in cnt_c[s].items()) for s in states])
    pmiss = np.exp(logp)
    psi0 = F.exact(tb)["vecs"][0]
    w_exact = np.abs(psi0[np.array(states, dtype=int)]) ** 2
    loc = np.array([Bloc[s] for s in states], dtype=int)
    w_ritz = np.abs(V[loc, 0]) ** 2
    # ---- secular dE for every non-reference state
    t = time.time()
    dE = np.array([secular_shift(lam, V, i) for i in loc])
    tim["secular_all_s"] = time.time() - t
    # ---- which states get the direct re-diagonalization
    order = np.argsort(np.array(states))           # states are sorted already; kept explicit
    single = [i for i in order if count[i] == 1]
    sample = []
    sample_rule = {}
    for k in SAMPLE_COUNTS:
        ids = [i for i in order if count[i] == k]
        if len(ids) > SAMPLE_PER_COUNT:
            pick = np.unique(np.round(np.linspace(0, len(ids) - 1, SAMPLE_PER_COUNT)).astype(int))
            ids = [ids[j] for j in pick]
        sample += ids
        sample_rule[str(k)] = len(ids)
    top = sorted(range(len(states)), key=lambda i: (-count[i], states[i]))[:TOP_N]
    role = {}
    for i in single:
        role[i] = "singleton"
    for i in sample:
        role.setdefault(i, f"count {count[i]} sample")
    for i in top:
        role.setdefault(i, "top-10 frequent")
    # ---- direct removal with the replica solver of this lattice
    t = time.time()
    er_full, solver = L.replica_energy(S, tb)
    Sset = list(S)
    direct = {}
    for i in sorted(role, key=lambda i: states[i]):
        s = states[i]
        e, _ = L.replica_energy([b for b in Sset if b != s], tb)
        direct[i] = e - er_full
    tim["direct_s"] = time.time() - t
    tim["direct_n"] = len(direct)
    # ---- all singletons removed at once
    t = time.time()
    single_set = set(states[i] for i in single)
    e_nos, _ = L.replica_energy([b for b in Sset if b not in single_set], tb)
    tim["no_singletons_s"] = time.time() - t
    # ---- the A1 bootstrap replicas, re-drawn with the recorded seed
    t = time.time()
    nb, seed = int(rec["bootstrap"]["B"]), int(rec["bootstrap"]["seed"])
    boots = F.bootstrap_supports(lab, plan, tb, nb, seed)
    stored = L.stored_replicas(rec)
    pos = {s: i for i, s in enumerate(states)}
    missed_n = np.zeros(len(states))
    add_sum, add_single = [], []
    for Bb in boots:
        inb = np.zeros(len(states), dtype=bool)
        for b in Bb:
            i = pos.get(b)
            if i is not None:
                inb[i] = True
        missed_n += ~inb
        add_sum.append(float(dE[~inb].sum()))
        add_single.append(int(np.sum(~inb & (count == 1))))
    rep_check = []
    for k in range(min(N_REPLICA_CHECK, nb)):
        e, _ = L.replica_energy(boots[k], tb)
        rep_check.append({"replica": k, "recomputed_E_R_minus_E0": e, "stored": stored[k], "abs_diff": abs(e - stored[k])})
    tim["bootstrap_s"] = time.time() - t
    miss_freq = missed_n / nb
    # ---- aggregate checks of P_miss against the replicas (singletons; independence across states assumed for the sd)
    s_idx = np.array(single, dtype=int)
    if len(s_idx):
        pm, fm = float(pmiss[s_idx].mean()), float(miss_freq[s_idx].mean())
        sd = math.sqrt(float(np.sum(pmiss[s_idx] * (1 - pmiss[s_idx]))) / nb) / len(s_idx)
        miss_check = {"mean_P_miss_singletons": pm, "mean_miss_freq_singletons": fm, "sd_binomial_indep": sd,
                      "z": (fm - pm) / sd if sd > 0 else 0.0}
    else:
        miss_check = None
    # ---- summary
    sh = np.array(stored)
    imax = int(np.argmax(np.where(count == 1, dE, -np.inf))) if len(s_idx) else None
    hist = {}
    for k in count.tolist():
        hist[str(k)] = hist.get(str(k), 0) + 1
    summ = {
        "n_states_S": len(S), "n_references": len(refs), "n_nonref": len(states), "n_singletons": int(len(s_idx)),
        "n_count2": int(np.sum(count == 2)), "n_count3to5": int(np.sum((count >= 3) & (count <= 5))),
        "sum_dE_singletons": float(dE[s_idx].sum()) if len(s_idx) else 0.0,
        "sum_dE_all_nonref": float(dE.sum()),
        "sum_w_exact_singletons": float(w_exact[s_idx].sum()) if len(s_idx) else 0.0,
        "max_dE_singleton": float(dE[imax]) if imax is not None else None,
        "max_dE_singleton_state": int(states[imax]) if imax is not None else None,
        "max_dE_singleton_label": label_str(F.M(), states[imax]) if imax is not None else None,
        "max_dE_singleton_w_exact": float(w_exact[imax]) if imax is not None else None,
        "max_dE_any": float(dE.max()), "max_dE_any_state": int(states[int(np.argmax(dE))]),
        "max_dE_any_count": int(count[int(np.argmax(dE))]),
        "E_R": E_R, "E0": E0, "E_R_minus_E0": E_R - E0,
        "E_R_minus_E0_no_singletons": e_nos, "shift_no_singletons": e_nos - er_full,
        "expected_additive_shift": float(np.sum(pmiss * dE)),
        "expected_additive_shift_singletons": float(np.sum(pmiss[s_idx] * dE[s_idx])) if len(s_idx) else 0.0,
        "replica_mean_additive_shift": float(np.mean(add_sum)),
        "replica_mean_actual_shift": float(np.mean(sh - (E_R - E0))),
        "replica_mean_singletons_missed": float(np.mean(add_single)),
        "corr_additive_vs_actual": float(np.corrcoef(add_sum, sh)[0, 1]) if nb > 2 else None,
        "count_histogram": dict(sorted(hist.items(), key=lambda kv: int(kv[0]))),
    }
    a1 = {"E_R": rec["point"]["E_R"], "E_R_minus_E0": rec["point"]["E_R_minus_E0"], "size": rec["point"]["size"],
          "bootstrap_ci95": rec["bootstrap"]["stats"]["E_R_minus_E0"]["ci95"],
          "bootstrap_mean": rec["bootstrap"]["stats"]["E_R_minus_E0"]["mean"], "bootstrap_B": nb, "bootstrap_seed": seed,
          "plan_total_shots": rec["plan_total_shots"], "accepted": rec["accepted"], "source": rec["source"],
          "read_from": PHYS[L.lat]}
    dvals = np.array([direct[i] for i in sorted(direct)])
    svals = np.array([dE[i] for i in sorted(direct)])
    checks = {
        "point_vs_A1": {"mine": E_R, "A1": rec["point"]["E_R"], "abs_diff": abs(E_R - rec["point"]["E_R"]), "tol": TOL_POINT,
                        "size_mine": len(S), "size_A1": rec["point"]["size"],
                        "ok": bool(abs(E_R - rec["point"]["E_R"]) <= TOL_POINT and len(S) == rec["point"]["size"]
                                   and st["shots"] == rec["plan_total_shots"] and st["accepted"] == rec["accepted"])},
        "replica_solver_on_S_vs_point": {"mine": er_full, "point": E_R - E0, "abs_diff": abs(er_full - (E_R - E0)),
                                         "tol": TOL_POINT, "ok": bool(abs(er_full - (E_R - E0)) <= TOL_POINT)},
        "secular_nonneg": {"min": float(dE.min()), "tol": TOL_NEG, "ok": bool(dE.min() >= TOL_NEG)},
        "direct_nonneg": {"min": float(dvals.min()) if len(dvals) else None, "tol": TOL_NEG,
                          "ok": bool(len(dvals) == 0 or dvals.min() >= TOL_NEG)},
        "direct_vs_secular": {"n": int(len(dvals)), "max_abs_diff": float(np.abs(dvals - svals).max()) if len(dvals) else 0.0,
                              "tol": TOL_DIRECT, "ok": bool(len(dvals) == 0 or np.abs(dvals - svals).max() <= TOL_DIRECT)},
        "replicas_reproduced": {"rows": rep_check, "tol": TOL_REPLICA,
                                "ok": bool(all(x["abs_diff"] <= TOL_REPLICA for x in rep_check))},
        "miss_probability_vs_replicas": dict(miss_check or {}, tol_abs_z=4.0,
                                             ok=bool(miss_check is None or abs(miss_check["z"]) <= 4.0)),
        "source_matches_A1": {"mine": src, "A1": rec["source"], "ok": bool(src == rec["source"])},
    }
    out = {
        "lattice": L.lat, "name": name, "sector": sec, "twoB": tb, "source": src,
        "circuits": circuits, "N_c": Nc, "references": refs, "plan_total_shots": st["shots"], "accepted": st["accepted"],
        "a1": a1, "summary": summ, "checks": checks, "direct_solver": solver,
        "direct_selection": {"singletons": len(single), "sample_per_count": sample_rule, "top": TOP_N,
                             "rule": f"every singleton; per count 2..5 up to {SAMPLE_PER_COUNT} states evenly spaced in "
                                     f"basis-index order (numpy linspace, rounded); the {TOP_N} largest counts (ties: lower index)"},
        "states": {
            "index": states, "label": [label_str(F.M(), s) for s in states], "count": count.tolist(),
            "per_circuit": [sorted([ci, m] for ci, m in cnt_c[s].items()) for s in states],
            "n_circuits": [len(cnt_c[s]) for s in states],
            "w_exact": w_exact.tolist(), "w_ritz": w_ritz.tolist(), "dE": dE.tolist(), "P_miss": pmiss.tolist(),
            "miss_freq": miss_freq.tolist(),
            "direct_role": [role.get(i) for i in range(len(states))],
            "dE_direct": [direct.get(i) for i in range(len(states))]},
        "replicas": {"stored_E_R_minus_E0": stored, "additive_sum_dE_missed": add_sum, "singletons_missed": add_single},
        "timing_s": dict(tim, total=time.time() - t0),
    }
    print(f"{L.lat} {name} {sec}: |S| {len(S)} singletons {len(s_idx)} max dE {summ['max_dE_singleton']} "
          f"sum {summ['sum_dE_singletons']} direct {len(direct)} in {tim['direct_s']:.0f}s total {time.time() - t0:.0f}s",
          flush=True)
    return out


def worker(lat):
    t0 = time.time()
    L = Lat23() if lat == "2x3" else Lat24()
    phys = json.load(open(os.path.join(ROOT, PHYS[lat])))
    res = {"lattice": lat, "datasets": {}}
    for name in NAMES:
        for sec, tb in SECS:
            res["datasets"][f"{lat}|{name}|{sec}"] = one_dataset(L, name, sec, tb, phys["datasets"][f"{name}|{sec}"])
    res["provenance"] = provenance(wall_s=time.time() - t0, physics_json=PHYS[lat],
                                   noisy_source_env=os.environ.get("F_NOISY_SOURCE"))
    print(dump(res, os.path.join(PARTS, f"{lat}.json")), f"{time.time() - t0:.0f}s", flush=True)


def assemble():
    parts = {lat: json.load(open(os.path.join(PARTS, f"{lat}.json"))) for lat in ("2x3", "2x4")}
    ds = {}
    for lat in ("2x3", "2x4"):
        ds.update(parts[lat]["datasets"])
    flat = []
    for k, d in ds.items():
        for cname, c in d["checks"].items():
            flat.append({"dataset": k, "check": cname, "ok": c["ok"]})
    bad = [c for c in flat if not c["ok"]]
    out = {
        "what": "per non-reference state of each A1 sample subspace: count, ground-state weights, E_R shift on removal, "
                "bootstrap miss probability (see the docstring of explain/data/rare_states.py)",
        "formulas": {
            "dE": "E_R(S minus {s}) - E_R(S); stored value from the secular equation sum_j |v_j(s)|^2/(lambda_j - mu) = 0 "
                  "on the full eigen-decomposition of H on S; dE_direct = re-diagonalization with the lattice's replica solver",
            "P_miss": "prod_c (1 - m_c/N_c)^{N_c}; m_c = shots of circuit c that decoded to s, N_c = plan shots of c "
                      "(accepted and rejected), each circuit redrawn N_c times with replacement independently",
            "P_miss_singleton_one_circuit": "(1 - 1/N_c)^{N_c} -> e^{-1} = 0.3679 for large N_c",
            "expected_additive_shift": "sum_s P_miss(s) dE(s) over non-reference states (first-order estimate, ignores "
                                       "interaction between removed states)"},
        "params": {"SAMPLE_PER_COUNT": SAMPLE_PER_COUNT, "SAMPLE_COUNTS": list(SAMPLE_COUNTS), "TOP_N": TOP_N,
                   "N_REPLICA_CHECK": N_REPLICA_CHECK, "TOL_POINT": TOL_POINT, "TOL_NEG": TOL_NEG,
                   "TOL_DIRECT": TOL_DIRECT, "TOL_REPLICA": TOL_REPLICA,
                   "seeds": {k: d["a1"]["bootstrap_seed"] for k, d in ds.items()}},
        "datasets": ds,
        "checks": flat, "n_checks": len(flat), "n_failed": len(bad),
        "provenance": provenance(parts={lat: parts[lat]["provenance"] for lat in parts}),
    }
    print(dump(out, OUT), "checks", len(flat), "failed", len(bad))
    for c in bad:
        print("FAIL", c)
    if bad:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", choices=("2x3", "2x4"))
    ap.add_argument("--assemble", action="store_true")
    a = ap.parse_args()
    if a.worker:
        worker(a.worker)
        return
    if not a.assemble:
        procs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker", lat], cwd=ROOT)
                 for lat in ("2x3", "2x4")]
        rc = [p.wait() for p in procs]
        if any(rc):
            raise SystemExit(f"worker exit codes {rc}")
    assemble()


if __name__ == "__main__":
    main()
