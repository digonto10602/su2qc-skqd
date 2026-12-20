"""The SKQD test list (tests/skqd_tests_2x3_2x4.md, A1-A9 and B1-B14) at 2x4, from the EXISTING 2x4 samples.

Driver for explain/results_2x3_2x4.html.  It re-uses workstream F's analysis code by import and does not edit it:
  noisy_encodings_skqd_v1/scripts/f_common.py   (support_from, ritz_point, observables, support_metrics, bootstrap_supports,
                                                  coarse_state, sample_exact, references, dt)
  noisy_encodings_skqd_v1/scripts/f_methods.py  (kqd_eps, shot_bound, laplace_filter, kqd_solve, poor_reference, stats)
and explain/data/skqd_shots.py (the chunk loader, the plan reader, the lowest-eigenvalue routine).
f_common is written for 2x3 (module constant LX = 3, dense exact diagonalization).  Here, in this process only, LX is set
to 4 and f_common.exact is replaced by a Lanczos version with the same return structure (the 2x4 sectors have 12843 / 8934
states; a dense eigh is not needed).  Everything else is f_common's own code.

Data (read only):
  noiseless      compressed_noiseless_v1/results/2x4/2x4_classA_v2/sequences.npz, plan 'plan_f1' of results/2x4/plan.json
  H2-2, Helios-1 noisy_encodings_skqd_v1/results/campaign/samples/dupflux_classA_v2_2x4/<device>/<circuit>/cNNN.npz,
                 shot plan results/plan/shot_plan_e.json (role 'plan', k <= 4)  -- as explain/data/skqd_shots.py
  other cells    results/d/samples/<cell>/<device> (lsh m7 2x4, twelve m7 2x3 and 2x4), plan results/plan/shot_plan.json

Commands (run from the repository root, cores 14-17, <= 3 processes, 6 GB each):
    python explain/data/f2x4_tests.py a                       -> results/f2x4/physics_2x4.json  (A1-A7, A9, bootstrap)
    python explain/data/f2x4_tests.py b1 b2 b3 ...            -> results/f2x4/methods_<test>.json
    python explain/data/f2x4_tests.py other                   -> results/f2x4/other_encodings.json (lsh, twelve)
Outputs go to noisy_encodings_skqd_v1/results/f2x4/ (new files only).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import functools
import glob
import json
import math
import platform
import subprocess
import sys
import time

import numpy as np
import scipy.sparse.linalg as spl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
STUDY = os.path.join(ROOT, "noisy_encodings_skqd_v1")
OUT = os.path.join(STUDY, "results", "f2x4")
for _p in (os.path.join(STUDY, "scripts"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import f_common as F          # noqa: E402  (workstream F; imported read-only)

F.LX = 4                       # f_common is written for 2x3; in this process it is 2x4 (see the module docstring)

import skqd_shots as SK        # noqa: E402  (explain/data/skqd_shots.py)
import f_methods as FM         # noqa: E402

CELL = "dupflux_classA_v2_2x4"
CELL_B = "dupflux_classB_v2_2x4"
NOISY = ("quantinuum_h2_2", "quantinuum_helios_1")
SECS = F.SECTORS               # (("B=0", 0), ("B=1", 2))
NBOOT = 60
SEED = 20261201
G2_SCAN = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0]
M_SCAN = [0.25, 0.5, 0.75, 1.0, 1.5]
NOISELESS_V1 = os.path.join(ROOT, "compressed_noiseless_v1", "results")


# ---------------------------------------------------------------------------------------------- exact (Lanczos)
@functools.lru_cache(maxsize=None)
def exact_sparse(twoB, g2=F.G2, m=F.MASS, k=8):
    """Same structure as f_common.exact (E, Emax, vecs as full-basis vectors, idx) from sparse Lanczos."""
    idx = F.sector(twoB)
    h = F.H_full(g2, m)[idx][:, idx]
    n = len(idx)
    w, v = spl.eigsh(h, k=k, which="SA", tol=1e-13, v0=np.ones(n), ncv=min(n - 1, 80))
    o = np.argsort(w)
    w, v = w[o], v[:, o]
    emax = float(spl.eigsh(h, k=1, which="LA", tol=1e-10, v0=np.ones(n), return_eigenvectors=False)[0])
    vecs = []
    for a in range(k):
        x = np.zeros(F.M().basis.dim, dtype=complex)
        x[idx] = v[:, a]
        vecs.append(x)
    return {"E": w, "Emax": emax, "vecs": vecs, "idx": idx}


F.exact = exact_sparse


def dump(obj, name):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    tmp = p + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, p)
    return p


def provenance(**extra):
    git = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    import scipy
    d = {"git_commit": git, "command": " ".join([sys.executable] + sys.argv),
         "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "machine": {"node": platform.node(), "python": platform.python_version(),
                     "affinity": sorted(os.sched_getaffinity(0)), "numpy": np.__version__, "scipy": scipy.__version__},
         "note": "workstream F's f_common (LX set to 4, exact -> Lanczos) and f_methods imported, not edited"}
    d.update(extra)
    return d


# ---------------------------------------------------------------------------------------------- data
class Data:
    """name -> sec -> {plan, post, lab, nf, N, accepted}.  Loaded once per process."""

    def __init__(self):
        self.A, self.CV = SK.import_study()
        self.rows = SK.load_plan_rows()
        self.ds = {}
        self.meta = {}

    def load(self, cell=CELL, names=("noiseless",) + NOISY, samples_root=None, tag=None):
        if samples_root:
            SK.SAMPLES = samples_root
        for sec, tb in SECS:
            dec = self.A.Decoder(cell, tb)
            for name in names:
                if name == "noiseless":
                    p_seq, p_plan = SK.noiseless_v1_paths(cell)
                    seq = np.load(p_seq)
                    plan = json.load(open(p_plan))["plans"]["plan_f1"][sec]["plan"]
                    plan = dict(sorted(((c, int(n)) for c, n in plan.items()), key=lambda kv: SK.A_parse(kv[0])))
                    post = {c: seq[c][:n].astype(np.int64) for c, n in plan.items()}
                    nf = {c: None for c in plan}
                    src = f"{os.path.relpath(p_seq, ROOT)} (first plan_f1 shots of each circuit)"
                else:
                    plan, pfile = SK.noisy_plan(self.rows, cell, name, sec)
                    post, nf = {}, {}
                    for c, n in plan.items():
                        p_, f_, _, meta = SK.load_chunks(cell, name, c, n)
                        post[c], nf[c] = p_, f_
                        self.meta[(cell, name, c)] = meta
                    src = f"{os.path.relpath(os.path.join(SK.SAMPLES, cell, name), ROOT)}/<circuit>/cNNN.npz, plan results/plan/{pfile}"
                lab = {c: dec.many(post[c]) for c in plan}
                key = (tag or "", name, sec)
                self.ds[key] = {"plan": plan, "post": post, "lab": lab, "nf": nf, "tb": tb, "source": src,
                                "N": int(sum(plan.values()))}
        return self

    def get(self, name, sec, tag=""):
        return self.ds[(tag, name, sec)]


def er0(B, tb):
    """E_R - E0 from sparse Lanczos on the support (dense below 300 states), E0 from the Lanczos exact."""
    e, how = SK.lowest_eig(F.H_full(), np.array(sorted(set(int(b) for b in B)), dtype=int))
    return e - float(F.exact(tb)["E"][0])


def support_of(d, circuits=None, n_scale=1.0):
    """references + accepted labels of the given circuits (all by default) at plan * n_scale shots per circuit."""
    tb = d["tb"]
    plan = {c: max(1, int(round(n * n_scale))) for c, n in d["plan"].items() if circuits is None or c in circuits}
    return F.support_from(d["lab"], plan, tb)


def check_against_skqd_shots(name, sec, err):
    """The acceptance check: E_R - E0 at the full plan against explain/data/skqd_shots.json."""
    ref = json.load(open(os.path.join(HERE, "skqd_shots.json")))["cells"][CELL]["series"][name][sec]["final_metrics"]["err"]
    return {"name": f"{name}|{sec}", "mine": err, "skqd_shots_json": ref, "abs_diff": abs(err - ref),
            "tol": 1e-9, "ok": bool(abs(err - ref) <= 1e-9)}


def summarize(vals):
    a = np.asarray(vals, dtype=float)
    return {"mean": float(a.mean()), "sd": float(a.std(ddof=1)) if len(a) > 1 else 0.0,
            "ci95": [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))], "n": int(len(a))}


# ---------------------------------------------------------------------------------------------- A1-A7, A9
def point(B, tb):
    r = F.ritz_point(B, tb, n_levels=2)
    obs = F.observables(r["_psi"])
    return r, obs


def run_a():
    t0 = time.time()
    D = Data().load()
    ex = {}
    for sec, tb in SECS:
        e = F.exact(tb)
        ex[sec] = {"E": e["E"][:4].tolist(), "Emax": e["Emax"], "dim": int(len(e["idx"])),
                   "splitting_E1_minus_E0": float(e["E"][1] - e["E"][0]), "observables": F.observables(e["vecs"][0])}
    ex["baryon_mass_exact"] = ex["B=1"]["E"][0] - ex["B=0"]["E"][0]
    res = {"exact": ex, "datasets": {}, "checks": [], "cell": CELL}
    names = ("noiseless",) + NOISY
    i = 0
    for name in names:
        for sec, tb in SECS:
            d = D.get(name, sec)
            B, st = F.support_from(d["lab"], d["plan"], tb)
            r, obs = point(B, tb)
            exo = ex[sec]["observables"]
            rec = {"source": d["source"], "plan_total_shots": st["shots"], "accepted": st["accepted"],
                   "point": F.clean(r), "support": F.support_metrics(B, tb), "observables": obs,
                   "obs_minus_exact": {
                       "staggered_occupation": obs["staggered_occupation"] - exo["staggered_occupation"],
                       "energy_parts": {k: obs["energy_parts"][k] - exo["energy_parts"][k] for k in exo["energy_parts"]},
                       "rung_baryon": (np.array(obs["rung_baryon"]) - exo["rung_baryon"]).tolist(),
                       "density_corr_maxabs": float(np.abs(np.array(obs["density_corr"]) - exo["density_corr"]).max()),
                       "n_site_maxabs": float(np.abs(np.array(obs["n_site"]) - exo["n_site"]).max())},
                   "A6": {"E_R1": r["levels"][1]["E_R"], "r_H1": r["levels"][1]["r_H"],
                          "E_R1_minus_E1": r["levels"][1]["E_R"] - ex[sec]["E"][1],
                          "splitting_R": r["levels"][1]["E_R"] - r["E_R"],
                          "splitting_exact": ex[sec]["E"][1] - ex[sec]["E"][0]}}
            res["checks"].append(check_against_skqd_shots(name, sec, r["E_R_minus_E0"]))
            # bootstrap of E_R - E0 only (Lanczos); NBOOT resamples
            seed = SEED + i
            boots = F.bootstrap_supports(d["lab"], d["plan"], tb, NBOOT, seed)
            bv = [er0(b, tb) for b in boots]
            rec["bootstrap"] = {"B": NBOOT, "seed": seed, "scheme": "shots resampled within each circuit",
                                "stats": {"E_R_minus_E0": summarize(bv)}, "E_R_minus_E0_values": bv,
                                "note": "E_R - E0 only, sparse Lanczos on each resampled support; the 2x3 run (F) used 200 "
                                        "resamples and also the observables"}
            # A9: re-diagonalization of the g2 = 4 support at other parameters
            scan = {"g2_at_m0.75": {}, "m_at_g2_4": {}}
            for g2 in G2_SCAN:
                rr = F.ritz_point(B, tb, g2=g2, m=F.MASS, n_levels=1)
                sm = F.support_metrics(B, tb, g2, F.MASS)
                scan["g2_at_m0.75"][str(g2)] = {"E_R": rr["E_R"], "E0": rr["E0"], "E_R_minus_E0": rr["E_R_minus_E0"],
                                                "rel_err": rr["E_R_minus_E0"] / abs(rr["E0"]), "r_H": rr["r_H"],
                                                "recall_S999": sm["recall"], "captured_weight": sm["captured_weight"]}
            for m in M_SCAN:
                rr = F.ritz_point(B, tb, g2=F.G2, m=m, n_levels=1)
                scan["m_at_g2_4"][str(m)] = {"E_R": rr["E_R"], "E0": rr["E0"], "E_R_minus_E0": rr["E_R_minus_E0"],
                                             "rel_err": rr["E_R_minus_E0"] / abs(rr["E0"]),
                                             "recall_S999": F.support_metrics(B, tb, F.G2, m)["recall"]}
            rec["A9"] = scan
            res["datasets"][f"{name}|{sec}"] = rec
            print(name, sec, r["E_R_minus_E0"], f"{time.time() - t0:.0f}s", flush=True)
            i += 1
    a7 = {}
    for name in names:
        d0, d1 = res["datasets"][f"{name}|B=0"], res["datasets"][f"{name}|B=1"]
        p0, p1 = d0["point"], d1["point"]
        mb = p1["E_R"] - p0["E_R"]
        w = (p1["weinstein"][0] - p0["weinstein"][1], p1["weinstein"][1] - p0["weinstein"][0])
        kt0 = p0.get("kato_temple_exactE1")
        mixed = (p1["weinstein"][0] - kt0[1], p1["weinstein"][1] - kt0[0]) if kt0 else None
        kt1 = p1.get("kato_temple_exactE1")
        mixed2 = (kt1[0] - p0["weinstein"][1], kt1[1] - p0["weinstein"][0]) if kt1 else None
        bm = np.array(d1["bootstrap"]["E_R_minus_E0_values"]) + ex["B=1"]["E"][0] - (
            np.array(d0["bootstrap"]["E_R_minus_E0_values"]) + ex["B=0"]["E"][0])
        a7[name] = {"M_B": mb, "M_B_minus_exact": mb - ex["baryon_mass_exact"], "interval_weinstein_both": list(w),
                    "interval_weinstein_B1_KTexactE1_B0": list(mixed) if mixed else None,
                    "interval_KTexactE1_B1_weinstein_B0": list(mixed2) if mixed2 else None,
                    "exact_inside_weinstein_both": bool(w[0] <= ex["baryon_mass_exact"] <= w[1]),
                    "bootstrap_M_B": summarize(bm),
                    "note": "bootstrap pairs B=0 and B=1 replicates by index (independent seeds, independent data)"}
    res["A7"] = a7
    res["params"] = {"g2": F.G2, "m": F.MASS, "NBOOT": NBOOT, "SEED": SEED, "G2_SCAN_m_fixed": G2_SCAN,
                     "M_SCAN_g2_4": M_SCAN, "datasets": list(names)}
    res["provenance"] = provenance(wall_s=time.time() - t0)
    print(dump(res, "physics_2x4.json"))
    bad = [c for c in res["checks"] if not c["ok"]]
    print("checks:", len(res["checks"]), "failed:", len(bad))
    if bad:
        print(bad)
        sys.exit(1)


# ---------------------------------------------------------------------------------------------- B tests
def plan_f1(sec):
    d = json.load(open(os.path.join(NOISELESS_V1, "2x4", "plan.json")))["plans"]["plan_f1"][sec]
    plan = dict(sorted(((c, int(n)) for c, n in d["plan"].items()), key=lambda kv: SK.A_parse(kv[0])))
    return plan, int(d["N_eq"])


def parse(cid):
    return F.parse(cid)


@functools.lru_cache(maxsize=None)
def cstate(tb, ref, k, fct=1.0):
    return F.coarse_state(tb, ref, k, dt_=fct * F.dt(tb) if fct != 1.0 else None)


def sample_support(states, plan, tb, rng, refs):
    B = set(refs)
    for cid, n in plan.items():
        B.update(int(x) for x in F.sample_exact(states[cid], tb, n, rng))
    return B


def rep_sampling(states, plan, tb, seed, refs, reps):
    rng = np.random.default_rng(seed)
    e, s = [], []
    for _ in range(reps):
        B = sample_support(states, plan, tb, rng, refs)
        e.append(er0(B, tb)); s.append(len(B))
    return {"E_R_minus_E0": FM.stats(e), "size": FM.stats(s), "seed": seed, "reps": reps}


R = 8


def b1(D):
    import targets as T
    out = {}
    for si, (sec, tb) in enumerate(SECS):
        plan, _ = plan_f1(sec)
        full = {c: cstate(tb, parse(c)[1], parse(c)[2]) for c in plan}
        nod = {c: F.coarse_state(tb, parse(c)[1], parse(c)[2], drop_diag=True) for c in plan}
        dev = max(float(np.abs(full[c] - T.target(4, tb, parse(c)[1], parse(c)[2])).max()) for c in plan)
        pdiff = max(float(np.abs(np.abs(full[c]) ** 2 - np.abs(nod[c]) ** 2).max()) for c in plan)
        refs = F.references(tb)
        out[sec] = {"max_abs_outcome_probability_difference": pdiff, "n_circuits_checked": len(plan),
                    "max_abs_diff_product_formula_vs_targets_target": dev,
                    "with_diag": rep_sampling(full, plan, tb, SEED + 10 * si, refs, 4),
                    "without_diag": rep_sampling(nod, plan, tb, SEED + 10 * si, refs, 4),
                    "plan_total": int(sum(plan.values())),
                    "note": "noiseless product formula (= class A noiseless output); same seeds for both variants; plan_f1 shots"}
    return out


def b2(D):
    out = {}
    for si, (sec, tb) in enumerate(SECS):
        refs = F.references(tb)
        ex0 = F.exact(tb)["vecs"][0]
        res = {"references": refs, "gamma0_sq": {str(r): float(abs(ex0[r]) ** 2) for r in refs}, "from_samples": {}}
        for name in ("noiseless",) + NOISY:
            d = D.get(name, sec)
            row = {}
            B_all, st = F.support_from(d["lab"], d["plan"], tb)
            row["all_references"] = {"size": len(B_all), "E_R_minus_E0": er0(B_all, tb), "shots": st["shots"]}
            per = {}
            for r in refs:
                cids = [c for c in d["plan"] if parse(c)[1] == r]
                plan = {c: d["plan"][c] for c in cids}
                B = {int(r)}
                acc = 0
                for c in cids:
                    l = d["lab"][c][:plan[c]]
                    B.update(int(x) for x in l[l >= 0]); acc += int((l >= 0).sum())
                per[str(r)] = {"size": len(B), "E_R_minus_E0": er0(B, tb), "shots": int(sum(plan.values()))}
            row["single_reference"] = per
            res["from_samples"][name] = row
        # poor reference, noiseless product formula, the plan_f1 total split equally over k = 1..4
        plan, _ = plan_f1(sec)
        tot = int(sum(plan.values()))
        poor, poorE = FM.poor_reference(tb)
        g = float(abs(ex0[poor]) ** 2)
        n_k = tot // 4
        rng = np.random.default_rng(SEED + 200 + si)
        e_poor, e_first = [], []
        for _ in range(R):
            Bp, Bf = {poor}, {refs[0]}
            for k in range(1, 5):
                Bp.update(int(x) for x in F.sample_exact(cstate(tb, poor, k), tb, n_k, rng))
                Bf.update(int(x) for x in F.sample_exact(cstate(tb, refs[0], k), tb, n_k, rng))
            e_poor.append(er0(Bp, tb)); e_first.append(er0(Bf, tb))
        res["poor_reference_noiseless"] = {"poor_ref": int(poor), "gamma0_sq": g, "shots_total": tot,
                                           "E_R_minus_E0": FM.stats(e_poor),
                                           "first_reference_same_shots": FM.stats(e_first), "reps": R,
                                           "definition": "flux-free sector basis state with the largest diagonal energy (f_methods.poor_reference)"}
        out[sec] = res
    return out


def b3(D):
    out = {}
    for si, (sec, tb) in enumerate(SECS):
        refs = F.references(tb)
        res = {"definition": "d = number of Krylov states per reference including the reference (k = 0); circuits k = 1..d-1"}
        sam = {}
        for name in ("noiseless",) + NOISY:
            d = D.get(name, sec)
            row = {}
            for dd in range(1, 6):
                cids = [c for c in d["plan"] if parse(c)[2] <= dd - 1]
                B, st = F.support_from(d["lab"], {c: d["plan"][c] for c in cids}, tb)
                row[str(dd)] = {"size": len(B), "E_R_minus_E0": er0(B, tb), "shots": st["shots"]}
            sam[name] = row
        res["from_samples_plan_shots_per_circuit"] = sam
        _, neq = plan_f1(sec)
        rng = np.random.default_rng(SEED + 300 + si)
        curves = []
        for rep in range(5):
            seqs = {(r, k): F.sample_exact(cstate(tb, r, k), tb, neq, rng) for r in refs for k in range(1, 8)}
            row = []
            for dd in range(1, 9):
                B = set(refs)
                for r in refs:
                    for k in range(1, dd):
                        B.update(int(x) for x in seqs[(r, k)])
                row.append((er0(B, tb), len(B)))
            curves.append(row)
        arr = np.array(curves)
        res["noiseless_product_formula"] = {"N_eq_per_circuit": neq, "reps": 5, "seed": SEED + 300 + si,
                                            "curve": {str(dd): {"E_R_minus_E0": FM.stats(arr[:, dd - 1, 0]),
                                                                "size": FM.stats(arr[:, dd - 1, 1]),
                                                                "shots_total": int(neq * len(refs) * (dd - 1))}
                                                      for dd in range(1, 9)}}
        out[sec] = res
    return out


FACT = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]


def b4(D):
    out = {}
    for si, (sec, tb) in enumerate(SECS):
        plan, _ = plan_f1(sec)
        refs = F.references(tb)
        e = F.exact(tb)
        W = e["Emax"] - e["E"][0]
        res = {"dt_pi_over_W": F.dt(tb), "pi_over_W_recomputed": math.pi / W, "W_B": W, "scan": {}}
        for fct in FACT:
            st = {c: cstate(tb, parse(c)[1], parse(c)[2], fct) for c in plan}
            r = rep_sampling(st, plan, tb, SEED + 400 + si, refs, 5)
            r["dt"] = fct * F.dt(tb)
            res["scan"][str(fct)] = r
            cstate.cache_clear()
        out[sec] = res
    return out


def b5(D):
    out = {}
    for sec, tb in SECS:
        e = F.exact(tb)
        p = np.abs(e["vecs"][0][e["idx"]]) ** 2
        ps = np.sort(p)[::-1]
        cs = np.cumsum(ps)
        S = float(-np.sum(p[p > 0] * np.log(p[p > 0])))
        res = {"S_shannon_nat": S, "N_eff": math.exp(S), "PR": float(1 / np.sum(p ** 2)), "dim": int(len(p)),
               "S99_size": int(np.searchsorted(cs, 0.99) + 1), "S999_size": int(np.searchsorted(cs, 0.999) + 1),
               "S9999_size": int(np.searchsorted(cs, 0.9999) + 1),
               "top_weights": ps[:10].tolist()}
        order = e["idx"][np.argsort(p)[::-1]]
        res["probability_ordered_curve"] = {str(k): {"E_R_minus_E0": er0(order[:k], tb)}
                                           for k in (1, 2, 5, 10, 20, 50, 100, 200, 300, 500, 1000, 2000, 3000) if k <= len(order)}
        out[sec] = res
    return out


def b6(D):
    out = {}
    for si, (sec, tb) in enumerate(SECS):
        g = F.exact(tb)["vecs"][0]
        N0 = plan_f1(sec)[1] * 0 + sum(plan_f1(sec)[0].values())
        rng = np.random.default_rng(SEED + 600 + si)
        res = {}
        for nm, N in (("noiseless_plan", N0), ("x4", 4 * N0)):
            e, s = [], []
            for _ in range(R):
                B = set(int(x) for x in F.sample_exact(g, tb, N, rng))
                e.append(er0(B, tb)); s.append(len(B))
            res[nm] = {"shots": N, "E_R_minus_E0": FM.stats(e), "size": FM.stats(s)}
        res["seed"] = SEED + 600 + si
        res["note"] = "samples drawn directly from |<b|Omega>|^2 (exact ground state), no references added"
        out[sec] = res
    return out


PHI = [1 / 16, 1 / 8, 1 / 4, 1 / 2, 1.0]


def b7(D):
    out = {}
    for si, (sec, tb) in enumerate(SECS):
        res = {"sector_dim": int(len(F.sector(tb)))}
        for name in ("noiseless",) + NOISY:
            d = D.get(name, sec)
            cur = {}
            for phi in PHI:
                B, st = F.support_from(d["lab"], {c: max(1, int(round(n * phi))) for c, n in d["plan"].items()}, tb,
                                       extra_refs=False)
                cur[str(st["shots"])] = {"unique_accepted": len(B), "accepted": st["accepted"]}
            res[name] = cur
        g = F.exact(tb)["vecs"][0]
        rng = np.random.default_rng(SEED + 700 + si)
        res["ideal_ground_state_sampling"] = {
            str(N): {"unique": FM.stats([len(set(F.sample_exact(g, tb, N, rng).tolist())) for _ in range(3)])}
            for N in (1000, 10000, 100000, 300000, 1000000)}
        out[sec] = res
    return out


def b8b9(D):
    import scipy.stats as ss
    out = {"eta": 0.05, "formulas": "arXiv:2501.09702 Theorem 1 / Eq. 5 and arXiv:2609.05957 Eqs. 5-9 as in f_methods.b8b9"}
    for sec, tb in SECS:
        e = F.exact(tb)
        E0, E1 = e["E"][0], e["E"][1]
        dE1, dEN = float(E1 - E0), float(e["Emax"] - E0)
        p = np.sort(np.abs(e["vecs"][0][e["idx"]]) ** 2)[::-1]
        cs = np.cumsum(p)
        Ls = {"S99": int(np.searchsorted(cs, 0.99) + 1), "S999": int(np.searchsorted(cs, 0.999) + 1)}
        refs = F.references(tb)
        best = max(refs, key=lambda r: FM.gamma2(tb, r))
        g2b = FM.gamma2(tb, best)
        res = {"dE1": dE1, "dE_N-1": dEN, "r": 1 + math.pi * dE1 / dEN, "best_reference": best, "gamma0_sq_best": g2b, "L": Ls}
        bounds = {}
        for Ln, L in Ls.items():
            beta = float(p[L - 1])
            row = {"beta_L": beta, "smallest_d_with_finite_bound": None}
            for d in (2, 3, 5, 6, 10, 20, 50, 100, 200, 500, 1000):
                row[str(d)] = FM.shot_bound(d, L, 0.05, g2b, beta, dE1, dEN)
            dmin = next((d for d in range(1, 20000) if FM.shot_bound(d, L, 0.05, g2b, beta, dE1, dEN)), None)
            row["smallest_d_with_finite_bound"] = dmin
            if dmin:
                row["bound_at_smallest_d"] = FM.shot_bound(dmin, L, 0.05, g2b, beta, dE1, dEN)
                vals = [(FM.shot_bound(d, L, 0.05, g2b, beta, dE1, dEN), d) for d in range(dmin, dmin + 400)]
                vals = [v for v in vals if v[0]]
                mv = min(vals)
                row["min_bound_over_d"] = {"M": mv[0], "d": mv[1]}
            bounds[Ln] = row
        res["B8_bound_per_krylov_state"] = bounds
        b9 = {}
        r_ = 1 + math.pi * dE1 / dEN
        beta0 = float(p[Ls["S999"] - 1])
        A = 8 * dEN * (1 - g2b) / g2b
        Bc = 2 * math.sqrt(A / dE1)

        def dstar(lam):
            if lam >= 1:
                return None
            kap = math.log(1 / lam) / math.log(r_)
            return {"kappa": kap, "d_star": 1 + 2 / math.log(r_) * math.log(Bc * (1 + 2 * kap) / (2 * kap * beta0))}
        for dev in NOISY:
            d = D.get(dev, sec)
            fg, ff = {}, {}
            for c, n in d["plan"].items():
                k = parse(c)[2]
                meta = D.meta[(CELL, dev, c)]
                fg.setdefault(k, []).append(float(meta["f_gate"]))
                ff.setdefault(k, []).append(float((d["nf"][c][:n] == 0).mean()))
            ks = np.array(sorted(fg))
            fa = np.array([np.mean(fg[k]) for k in ks])
            fm = np.array([np.mean(ff[k]) for k in ks])
            fit_a = ss.linregress(ks, np.log(fa))
            kk = np.concatenate([[k] * len(ff[k]) for k in ks])
            vv = np.concatenate([ff[k] for k in ks])
            fit_m = ss.linregress(kk, np.log(vv))
            lam_a, lam_m = math.exp(fit_a.slope), math.exp(fit_m.slope)
            ci = [math.exp(fit_m.slope - 1.96 * fit_m.stderr), math.exp(fit_m.slope + 1.96 * fit_m.stderr)]
            f1 = float(fa[0])
            b9[dev] = {"analytic_f_by_k": {str(k): float(v) for k, v in zip(ks, fa)},
                       "measured_fault_free_fraction_by_k": {str(k): float(v) for k, v in zip(ks, fm)},
                       "lambda_fit_analytic": lam_a, "lambda_fit_measured": lam_m, "lambda_fit_measured_ci95": ci,
                       "d_star_coarse_circuits_measured": dstar(lam_m), "counterfactual_repeated_steps_lambda_eq_f_k1": f1,
                       "d_star_counterfactual": dstar(f1),
                       "note": "measured survival = fraction of shots with no fault (nf == 0) in the first plan shots of "
                               "each circuit; 2x3 workstream F used the reference-hit fraction f_hit instead"}
        res["B9"] = b9
        out[sec] = res
    return out


def b10(D):
    ints = F.tmodel()["ints"]
    out = {}
    for name in NOISY:
        for sec, tb in SECS:
            d = D.get(name, sec)
            secset = [int(x) for x in F.sector(tb)]
            valid = {int(ints[i]): int(i) for i in secset}
            nd = int(next(m for (cell, dv, c), m in D.meta.items() if dv == name)["n_data"])
            B_rej, B_rep = set(F.references(tb)), set(F.references(tb))
            cnt = {"shots": 0, "accepted": 0, "rejected": 0, "repaired": 0, "ambiguous": 0, "no_neighbour": 0}
            for c, n in d["plan"].items():
                lab, post = d["lab"][c][:n], d["post"][c][:n]
                cnt["shots"] += n
                ok = lab >= 0
                cnt["accepted"] += int(ok.sum())
                B_rej.update(int(x) for x in lab[ok]); B_rep.update(int(x) for x in lab[ok])
                u, cts = np.unique(post[~ok], return_counts=True)
                cnt["rejected"] += int(cts.sum())
                for cc, mult in zip(u.tolist(), cts.tolist()):
                    nb = [valid[cc ^ (1 << q)] for q in range(nd) if (cc ^ (1 << q)) in valid]
                    if len(nb) == 1:
                        cnt["repaired"] += mult; B_rep.add(nb[0])
                    elif len(nb) > 1:
                        cnt["ambiguous"] += mult
                    else:
                        cnt["no_neighbour"] += mult
            g = np.abs(F.exact(tb)["vecs"][0]) ** 2
            new = B_rep - B_rej
            out[f"{name}|{sec}"] = {
                "counts": cnt, "n_data": nd,
                "rejection": {"size": len(B_rej), "E_R_minus_E0": er0(B_rej, tb)},
                "repair": {"size": len(B_rep), "E_R_minus_E0": er0(B_rep, tb)},
                "new_labels_from_repair": len(new), "ground_state_weight_of_new_labels": float(sum(g[x] for x in new)),
                "rule": "a rejected shot is repaired iff exactly one of its n_data single-bit flips is a codeword of the target "
                        "sector (f_b10_repair.py rule; reason breakdown omitted)"}
    return out


def b11(D):
    out = {}
    D.load(cell=CELL_B, names=NOISY, tag="B")
    for name in NOISY:
        row = {}
        fA = float(np.mean([float(m["f_gate"]) for (cell, dv, c), m in D.meta.items() if cell == CELL and dv == name and parse(c)[2] <= 4]))
        fB = float(np.mean([float(m["f_gate"]) for (cell, dv, c), m in D.meta.items() if cell == CELL_B and dv == name and parse(c)[2] <= 4]))
        row["mean_f_gate_k_le_4"] = {"classA": fA, "classB": fB}
        row["shots_relative_to_classA"] = {"classB": fA / fB}
        for sec, tb in SECS:
            a, b = D.get(name, sec), D.get(name, sec, "B")
            neq = {c: min(a["plan"][c], b["plan"].get(c, a["plan"][c])) for c in a["plan"]}
            sA, stA = F.support_from(a["lab"], neq, tb)
            sB, stB = F.support_from({c: b["lab"][c] for c in b["lab"]}, neq, tb)
            row[sec] = {"own_plan": {"classA": {"shots": a["N"], "E_R_minus_E0": er0(F.support_from(a["lab"], a["plan"], tb)[0], tb)},
                                     "classB": {"shots": b["N"], "E_R_minus_E0": er0(F.support_from(b["lab"], b["plan"], tb)[0], tb)}},
                        "equal_shots": {"shots": stA["shots"], "classA": {"accepted": stA["accepted"], "size": len(sA),
                                                                             "E_R_minus_E0": er0(sA, tb)},
                                        "classB": {"accepted": stB["accepted"], "size": len(sB), "E_R_minus_E0": er0(sB, tb)}}}
        out[name] = row
    return out


def b12(D):
    out = {}
    for sec, tb in SECS:
        K = int(len(F.sector(tb)))
        res = {}
        for name in ("noiseless",) + NOISY:
            d = D.get(name, sec)
            dec = D.A.Decoder(CELL, tb)
            nd = 28
            for var, nst in (("literal_2^n_data", 2 ** int(next(m for (cell, dv, c), m in D.meta.items() if dv == NOISY[0])["n_data"])),
                             ("my_variant_sector_size", K)):
                B = set(F.references(tb))
                kept = total = 0
                for c, n in d["plan"].items():
                    keep, allu = FM.laplace_filter(d["post"][c][:n], nst)
                    lab = dec.many(keep)
                    B.update(int(x) for x in lab[lab >= 0])
                    kept += len(keep); total += len(allu)
                res[f"{name}|{var}"] = {"distinct_strings_per_circuit_summed": total, "kept": kept, "size": len(B),
                                        "E_R_minus_E0": er0(B, tb)}
            B, _ = F.support_from(d["lab"], d["plan"], tb)
            res[f"{name}|unfiltered"] = {"size": len(B), "E_R_minus_E0": er0(B, tb)}
        out[sec] = res
    return out


def b13(D):
    out = {}
    H = F.H_full()
    for si, (sec, tb) in enumerate(SECS):
        plan, _ = plan_f1(sec)
        Ntot = int(sum(plan.values()))
        E0 = float(F.exact(tb)["E"][0])
        res = {"N_tot": Ntot}
        for variant in ("single_ref_d5", "all_refs_k0_4"):
            refs = [F.references(tb)[0]] if variant == "single_ref_d5" else F.references(tb)
            states = []
            for r in refs:
                for k in range(0, 5):
                    states.append(cstate(tb, r, k) if k else np.eye(1, F.M().basis.dim, r, dtype=complex)[0])
            V = np.array(states).T
            Sm = V.conj().T @ V
            Hm = V.conj().T @ (H @ V)
            d = V.shape[1]
            nreal = 2 * d * d - d
            Mper = Ntot / nreal
            sig = 1 / math.sqrt(Mper)
            thr = max(1e-8, 3 * sig)
            exact_kqd = FM.kqd_solve(Hm, Sm, 1e-10)
            rng = np.random.default_rng(SEED + 1300 + si + (0 if variant.startswith("single") else 7))
            errs, nonvar, fail = [], 0, 0
            for _ in range(200):
                nH = rng.normal(0, sig, (d, d)) + 1j * rng.normal(0, sig, (d, d))
                nH = np.triu(nH, 1); nH = nH + nH.conj().T + np.diag(rng.normal(0, sig, d))
                nS = rng.normal(0, sig, (d, d)) + 1j * rng.normal(0, sig, (d, d))
                nS = np.triu(nS, 1); nS = nS + nS.conj().T
                ev = FM.kqd_solve(Hm + nH, Sm + nS, thr)
                if ev is None:
                    fail += 1
                    continue
                errs.append(ev - E0); nonvar += ev < E0
            sub = {c: n for c, n in plan.items() if parse(c)[1] in refs}
            scale = Ntot / sum(sub.values())
            subp = {c: int(round(n * scale)) for c, n in sub.items()}
            st = {c: cstate(tb, parse(c)[1], parse(c)[2]) for c in subp}
            sk = rep_sampling(st, subp, tb, SEED + 1350 + si, F.references(tb) if variant != "single_ref_d5" else refs, R)
            res[variant] = {"d": d, "real_numbers_estimated": nreal, "shots_per_real_number": Mper, "sigma": sig,
                            "S_threshold": thr, "KQD_noiseless_E_minus_E0": exact_kqd - E0,
                            "KQD_noisy_E_minus_E0": FM.stats(errs) if errs else None,
                            "KQD_below_E0_fraction": nonvar / max(1, len(errs)), "KQD_failures": fail,
                            "SKQD_same_budget": sk}
        out[sec] = res
    return out


def b14(D):
    from sklearn.neural_network import MLPRegressor
    from scipy.interpolate import CubicSpline
    from skqd.krylov import apply_groups, basis_vector, term_groups
    plan, neq = plan_f1("B=0")
    n_per = int(round(sum(plan.values()) / len(plan)))
    G_TRAIN = [1.0, 2.0, 3.0, 4.0, 6.0, 8.0]
    G_TEST = [1.5, 2.5, 3.5, 5.0]

    def skqd_at(g2, seed):
        tb = 0
        ex = F.exact(tb, g2, F.MASS)
        dt = math.pi / (ex["Emax"] - ex["E"][0])
        groups = term_groups(F.M().terms, g2, F.MASS)
        rng = np.random.default_rng(seed)
        B = set(F.references(tb))
        for r in F.references(tb):
            for k in range(1, 5):
                psi = apply_groups(groups, basis_vector(F.M().basis.dim, r), k * dt)
                B.update(int(x) for x in F.sample_exact(psi, tb, n_per, rng))
        rr = F.ritz_point(sorted(B), tb, g2=g2, m=F.MASS, n_levels=1)
        ob = F.observables(rr["_psi"], g2, F.MASS)
        oe = F.observables(ex["vecs"][0], g2, F.MASS)
        return {"g2": g2, "dt": dt, "size": rr["size"], "E_R": rr["E_R"], "E0": rr["E0"],
                "stagg_R": ob["staggered_occupation"], "stagg_exact": oe["staggered_occupation"], "seed": seed}
    pts = {g: skqd_at(g, 20261204 + i) for i, g in enumerate(sorted(G_TRAIN + G_TEST))}
    Xtr = np.array(G_TRAIN)
    mu, sd = Xtr.mean(), Xtr.std()
    out = {"points": {str(g): v for g, v in pts.items()}, "train": G_TRAIN, "test": G_TEST, "shots_per_circuit": n_per,
           "models": {}}
    for obs, ex_key in (("E_R", "E0"), ("stagg_R", "stagg_exact")):
        y = np.array([pts[g][obs] for g in G_TRAIN])
        ym, ys = y.mean(), y.std()
        nn = MLPRegressor(hidden_layer_sizes=(16, 16), activation="tanh", solver="lbfgs", max_iter=20000, random_state=0, alpha=1e-6)
        nn.fit(((Xtr - mu) / sd)[:, None], (y - ym) / ys)
        cs = CubicSpline(Xtr, y)
        rows = {}
        for g in G_TEST:
            pn = float(nn.predict(np.array([[(g - mu) / sd]]))[0] * ys + ym)
            ps = float(cs(g))
            rows[str(g)] = {"nn": pn, "spline": ps, "skqd_direct": pts[g][obs], "exact": pts[g][ex_key],
                            "nn_minus_exact": pn - pts[g][ex_key], "spline_minus_exact": ps - pts[g][ex_key],
                            "skqd_minus_exact": pts[g][obs] - pts[g][ex_key]}
        out["models"][obs] = {"held_out": rows,
                              "max_abs_nn_minus_exact": max(abs(r["nn_minus_exact"]) for r in rows.values()),
                              "max_abs_spline_minus_exact": max(abs(r["spline_minus_exact"]) for r in rows.values()),
                              "max_abs_skqd_minus_exact": max(abs(r["skqd_minus_exact"]) for r in rows.values())}
    return out


TESTS = {"b1": b1, "b2": b2, "b3": b3, "b4": b4, "b5": b5, "b6": b6, "b7": b7, "b8b9": b8b9, "b10": b10, "b11": b11,
         "b12": b12, "b13": b13, "b14": b14}


# ---------------------------------------------------------------------------------------------- other encodings
def run_other():
    """lsh m7 2x4 noisy (results/d/samples) and twelve m7 2x3 / 2x4 noisy: E_R - E0 at the plan (role 'plan', k <= 4)."""
    t0 = time.time()
    A, CV = SK.import_study()
    sys.path.insert(0, os.path.join(STUDY, "src"))
    import d_decode as DD
    rows = SK.load_plan_rows()
    D_SAMPLES = os.path.join(STUDY, "results", "d", "samples")
    out = {"cells": {}}
    models = {}
    for cell, lx, enc in (("lsh_m7_2x4", 4, "lsh"), ("twelve_m7_2x3", 3, "twelve"), ("twelve_m7_2x4", 4, "twelve")):
        M = A._model(lx)
        lat = f"2x{lx}"
        for dev in NOISY:
            for sec, tb in SECS:
                key = (lx, sec)
                if key not in models:
                    models[key] = CV.Sector(M, lat, sec, tb, 0.0)
                Sx = models[key]
                plan, pfile = SK.noisy_plan(rows, cell, dev, sec)
                SK.SAMPLES = D_SAMPLES
                labs = {}
                B = set(Sx.refs)
                acc = tot = 0
                if enc == "lsh":
                    dec = A.Decoder(cell, tb)
                for cid, n in plan.items():
                    post, nf, w, meta = SK.load_chunks(cell, dev, cid, n)
                    tot += n
                    if enc == "lsh":
                        l = dec.many(post)
                        B.update(int(x) for x in l[l >= 0]); acc += int((l >= 0).sum())
                    else:
                        sd = DD.StringDecoder("twelve", lx, tb)
                        u, c = np.unique(post.astype(np.int64), return_counts=True)
                        for s, mult in zip(u.tolist(), c.tolist()):
                            labs_s, why = sd.one(s)
                            if why is None:
                                acc += mult
                                B.update(labs_s)
                Bs = np.array(sorted(B), dtype=int)
                e, how = SK.lowest_eig(Sx.H, Bs)
                met = Sx.basis_metrics(Bs) if len(Bs) <= 3500 else None
                rec = {"cell": cell, "device": dev, "sector": sec, "shots": tot, "accepted": acc, "size": int(len(Bs)),
                       "E_R_minus_E0": e - Sx.E0, "eig_method": how, "sector_dim": Sx.dim, "E0": Sx.E0,
                       "plan_file": pfile,
                       "recall_S999": float(len(set(Bs.tolist()) & set(Sx.S999.tolist())) / len(Sx.S999)),
                       "W": float(Sx.prob[Bs].sum())}
                if met:
                    rec.update({"rH": met["rH"], "weinstein": met["weinstein"], "E0_in_weinstein": met["E0_in_weinstein"],
                                "E_R_minus_E0_dense": met["err"]})
                out["cells"][f"{cell}|{dev}|{sec}"] = rec
                print(cell, dev, sec, rec["E_R_minus_E0"], rec["size"], f"{time.time() - t0:.0f}s", flush=True)
    out["provenance"] = provenance(wall_s=time.time() - t0)
    out["note"] = ("twelve is not a unit codec: a string decodes to every label with non-zero overlap (d_decode.StringDecoder, "
                   "the five_encodings overlap rule); B = references + all decoded labels of accepted strings; the 'anc' flag "
                   "of the chunks is not used (as in explain/data/skqd_shots.py); lsh via a_common.Decoder")
    print(dump(out, "other_encodings.json"))


def main():
    names = sys.argv[1:]
    if not names:
        print(__doc__)
        return
    if names == ["a"]:
        run_a()
        return
    if names == ["other"]:
        run_other()
        return
    D = Data().load()
    for nm in names:
        t0 = time.time()
        res = TESTS[nm](D)
        res["provenance"] = provenance(test=nm, seed_base=SEED, replicates=R, wall_s=time.time() - t0)
        print(nm, dump(res, f"methods_{nm}.json"), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
