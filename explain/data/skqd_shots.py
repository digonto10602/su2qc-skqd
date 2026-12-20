"""Shot-by-shot signal of the noisy-encodings SKQD runs on 2x3 and 2x4, for explain/skqd_shots.html.

Every number on the page comes from explain/data/skqd_shots.json, written by this script from the campaign chunks
(noisy_encodings_skqd_v1/results/campaign/samples/<cell>/<device>/<circuit>/cNNN.npz) and, for the noiseless
duplicated-flux series, from compressed_noiseless_v1 (the samples workstream F and the 2x4 noiseless run analysed).

How the existing analysis turns chunks into the SKQD sample (reused, imported, not re-implemented):
  * measured outcome = the `post` array (data-register string after readout flips, qubit q = bit q);
  * decoding = noisy_encodings_skqd_v1/src/a_common.Decoder (workstream A; for the dupflux cell the same codeword table
    as scripts/f_common.decode of workstream F): a string is accepted iff it is the codeword of a basis state of the
    target sector, otherwise rejected;
  * plan = the first plan[circuit] shots of each circuit's sample, in file order (chunks c000, c001, ...), plan from
    results/plan/shot_plan_e.json (dupflux cells) or results/plan/shot_plan.json (spin network / LSH), role 'plan'
    (k <= 4); noiseless dupflux: compressed_noiseless_v1 plan_f1 on its sequences.npz (what workstream F analysed);
  * support B = the sector's references + every accepted label (F.support_from); E_R = lowest eigenvalue of the exact
    H on B (skqd.skqd.ritz); E_R - E_0 with E_0 from gate_CV.Sector (model.reference, Lanczos);
  * ground-state weight W = sum over B of |psi_0(x)|^2 (gate_CV.Sector.prob; = F.support_metrics captured_weight).
The ONE new definition is the global shot order used for the curves ("shots so far"): each circuit keeps its own file
order; the circuits are interleaved in proportion to their plan, i.e. shot j (0-based) of a circuit with plan N_c gets
the time key (j + 0.5) / N_c and all shots of all circuits are sorted by that key (stable, circuits in sorted order).
After T shots every circuit has contributed about T * N_c / N shots (workstream A/gate CV use the same proportional
prefixes, phi * N_c); after T = N shots exactly the plan, so the last curve point is workstream F's number.

Run from the repository root (see the resource rules in the owner's request: cores 15-17, 6 GB):
    taskset -c 15-17 systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0 \
        python explain/data/skqd_shots.py                 # all cells (3 worker processes), then assemble + inject
    python explain/data/skqd_shots.py --worker dupflux_classA_2x3   # one cell -> explain/data/skqd_shots_parts/
    python explain/data/skqd_shots.py --assemble                    # only merge the parts, run the checks, inject
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import datetime
import glob
import json
import platform
import re
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
STUDY = os.path.join(ROOT, "noisy_encodings_skqd_v1")
SAMPLES = os.path.join(STUDY, "results", "campaign", "samples")
NOISELESS_V1 = os.path.join(ROOT, "compressed_noiseless_v1", "results")
PARTS = os.path.join(HERE, "skqd_shots_parts")
OUT_JSON = os.path.join(HERE, "skqd_shots.json")
PAGE = os.path.join(ROOT, "explain", "skqd_shots.html")

CELLS = ["dupflux_classA_2x3", "dupflux_classA_v2_2x4", "spinnet_m7_2x3", "spinnet_m7_2x4",
         "dupflux_classB_2x3", "dupflux_classB_v2_2x4", "lsh_m7_2x3", "lsh_m7_2x4"]
CELL_LABEL = {"dupflux_classA": "Duplicated flux, class A", "dupflux_classB": "Duplicated flux, class B",
              "spinnet_m7": "Spin network (m7)", "lsh_m7": "LSH (m7)"}
LAT_OF = {"2x3": 3, "2x4": 4}
SECTORS = (("B=0", 0), ("B=1", 2))
NOISY_DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
G2 = 4.0
STRIP_N = 40
N_CHECKPOINTS = 30


def short(cell):
    """('dupflux_classA', '2x3') from 'dupflux_classA_v2_2x4'."""
    lat = cell[-3:]
    fam = re.sub(r"_v2", "", cell[:-4])
    return fam, lat


# ------------------------------------------------------------------------------------------------ provenance
def git_short():
    return subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


def provenance():
    import scipy
    return {"git": git_short(), "utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "command": " ".join([sys.executable] + sys.argv),
            "machine": {"node": platform.node(), "python": platform.python_version(),
                        "affinity": sorted(os.sched_getaffinity(0)), "numpy": np.__version__,
                        "scipy": scipy.__version__}}


# ------------------------------------------------------------------------------------------------ imports of the study
def import_study():
    for p in (os.path.join(STUDY, "src"), os.path.join(STUDY, "scripts")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import a_common as A          # noqa: E402  (adds the package src/, scripts/, noise src, fenc src to sys.path)
    import e_cells                # noqa: E402,F401  (adds the class B cells to A.CELLS, in memory only)
    import gate_CV as CV          # noqa: E402
    return A, CV


# ------------------------------------------------------------------------------------------------ plans and data
def load_plan_rows():
    out = {}
    for fn in ("shot_plan.json", "shot_plan_e.json"):
        d = json.load(open(os.path.join(STUDY, "results", "plan", fn)))
        for r in d["rows"]:
            if r["role"] == "plan":
                out[(fn, r["cell"], r["device"], r["circuit"])] = r
    return out


def noisy_plan(rows, cell, dev, sec):
    fn = "shot_plan_e.json" if cell.startswith("dupflux") else "shot_plan.json"
    plan = {c: int(r["N_noisy"]) for (f, ce, d, c), r in rows.items()
            if f == fn and ce == cell and d == dev and r["sector"] == sec}
    return dict(sorted(plan.items(), key=lambda kv: A_parse(kv[0]))), fn


def noiseless_1x_plan(rows, cell, sec):
    fn = "shot_plan_e.json" if cell.startswith("dupflux") else "shot_plan.json"
    plan = {}
    for (f, ce, d, c), r in rows.items():
        if f == fn and ce == cell and r["sector"] == sec:
            plan.setdefault(c, int(r["N_noiseless"]))
    return dict(sorted(plan.items(), key=lambda kv: A_parse(kv[0])))


def A_parse(cid):
    b, r, k = cid.split("_")
    return (int(b[1:]), int(r[3:]), int(k[1:]))


def load_chunks(cell, dev, cid, need):
    """First `need` shots (post, nf, w) of one circuit in file order; continuity of the chunk starts is checked
    (as scripts/f_common.load_noisy)."""
    base = os.path.join(SAMPLES, cell, dev, cid)
    files = sorted(glob.glob(os.path.join(base, "c[0-9][0-9][0-9].npz")))
    post, nf, w = [], [], []
    pos = 0
    meta0 = None
    for f in files:
        if pos >= need:
            break
        mt = json.load(open(f[:-4] + ".json"))
        if int(mt["start"]) != pos:
            raise ValueError(f"{cell}/{dev}/{cid}: chunk {mt['chunk']} starts at {mt['start']}, expected {pos}")
        z = np.load(f)
        post.append(z["post"].astype(np.int64))
        nf.append(z["nf"].astype(np.int64))
        w.append(z["w"].astype(np.float64))
        pos += int(mt["shots"])
        meta0 = meta0 or mt
    if pos < need:
        raise ValueError(f"{cell}/{dev}/{cid}: only {pos} shots on disk, plan {need}")
    return (np.concatenate(post)[:need], np.concatenate(nf)[:need], np.concatenate(w)[:need], meta0)


def noiseless_v1_paths(cell):
    fam, lat = short(cell)
    if not fam.startswith("dupflux"):
        return None
    cls = fam[-1]
    sub = f"{lat}_class{cls}" + ("_v2" if lat == "2x4" else "")
    return (os.path.join(NOISELESS_V1, lat, sub, "sequences.npz"), os.path.join(NOISELESS_V1, lat, "plan.json"))


# ------------------------------------------------------------------------------------------------ analysis
def checkpoints(N):
    pts = np.unique(np.round(np.logspace(0, np.log10(N), N_CHECKPOINTS)).astype(np.int64))
    pts = pts[(pts >= 1) & (pts <= N)]
    return [int(x) for x in sorted(set(pts.tolist()) | {N})]


def lowest_eig(H, B):
    """Lowest eigenvalue of H on the index set B (sparse Lanczos; dense for small B)."""
    import scipy.linalg as sl
    import scipy.sparse.linalg as spl
    HB = H[B][:, B]
    n = len(B)
    if n <= 300:
        return float(np.linalg.eigvalsh((HB.toarray() + HB.toarray().conj().T) / 2)[0]), "dense"
    try:
        w = spl.eigsh(HB, k=1, which="SA", tol=1e-13, v0=np.ones(n), ncv=min(n - 1, 60), return_eigenvectors=False)
        return float(w[0]), "lanczos"
    except spl.ArpackNoConvergence:
        w = sl.eigh(HB.toarray(), eigvals_only=True, subset_by_index=[0, 0])
        return float(w[0]), "dense-fallback"


def interleave(labels, plan):
    """Global shot order: circuits interleaved in proportion to their plan.  Returns (labels in global order,
    circuit index per shot in global order)."""
    ids = list(plan)
    lab = np.concatenate([labels[c][: plan[c]] for c in ids])
    key = np.concatenate([(np.arange(plan[c]) + 0.5) / plan[c] for c in ids])
    cid = np.concatenate([np.full(plan[c], i, dtype=np.int32) for i, c in enumerate(ids)])
    o = np.argsort(key, kind="stable")
    return lab[o], cid[o]


def analyse(Sx, labels, plan, fault=None, with_ritz_final=True):
    """One (cell, device, sector) series.  labels: {cid: decoded labels (-1 = rejected)} for the first plan shots."""
    N = int(sum(plan.values()))
    lab, _ = interleave(labels, plan)
    acc = lab >= 0
    cum_acc = np.cumsum(acc)
    idx_acc = np.nonzero(acc)[0]
    u, fi = np.unique(lab[idx_acc], return_index=True)
    first_pos = idx_acc[fi]                                   # first global position (0-based) of each accepted label
    refs = set(Sx.refs)
    nonref = np.array([x not in refs for x in u])
    u_n, fp_n = u[nonref], first_pos[nonref]
    o = np.argsort(fp_n, kind="stable")
    u_n, fp_n = u_n[o], fp_n[o]
    p = Sx.prob
    wref = float(p[list(refs)].sum())
    cumw = wref + np.cumsum(p[u_n])
    Wfinal = float(cumw[-1]) if len(cumw) else wref
    cps = checkpoints(N)
    out = {"T": cps, "accepted": [], "acc_frac": [], "distinct_accepted": [], "size": [], "size_frac": [], "W": [],
           "E_R_minus_E0": [], "eig_method": []}
    nref_acc = None
    for T in cps:
        m = int(np.searchsorted(fp_n, T, side="left"))        # non-reference labels first seen before position T
        B = np.array(sorted(refs | set(int(x) for x in u_n[:m])), dtype=int)
        a = int(cum_acc[T - 1])
        out["accepted"].append(a)
        out["acc_frac"].append(a / T)
        # distinct accepted labels in the first T shots (references included if they were measured)
        out["distinct_accepted"].append(int(np.sum(first_pos < T)))
        out["size"].append(int(len(B)))
        out["size_frac"].append(len(B) / Sx.dim)
        out["W"].append(float(p[B].sum()))
        if T == N and with_ritz_final:
            met = Sx.basis_metrics(B)                         # skqd.skqd.ritz (dense eigh): workstream F's path
            out["E_R_minus_E0"].append(float(met["err"]))
            out["eig_method"].append("ritz-dense")
            out["final_metrics"] = {"E_R": met["E_R"], "err": met["err"], "rH": met["rH"], "size": met["size"],
                                    "W": met["W"], "recall_S999": met["recall_S999"],
                                    "weinstein": met["weinstein"], "E0_in_weinstein": met["E0_in_weinstein"]}
        else:
            e, how = lowest_eig(Sx.H, B)
            out["E_R_minus_E0"].append(e - Sx.E0)
            out["eig_method"].append(how)
    # crossing points
    err = np.array(out["E_R_minus_E0"])
    sizes = np.array(out["size"])
    def first_T(cond):
        k = np.nonzero(cond)[0]
        return int(out["T"][k[0]]) if len(k) else None
    # exact crossings of W (from the first-occurrence table): smallest T with W(T) >= f * W_final
    def t_w(frac):
        target = frac * Wfinal
        if wref >= target:
            return 0
        j = int(np.searchsorted(cumw, target, side="left"))
        return int(fp_n[j]) + 1
    def t_size(frac):
        target = frac * out["size"][-1]
        n_ref = len(refs)
        need = int(np.ceil(target)) - n_ref
        if need <= 0:
            return 0
        if need > len(fp_n):
            return None
        return int(fp_n[need - 1]) + 1
    out["crossings"] = {"W90": t_w(0.90), "W99": t_w(0.99), "size90": t_size(0.90), "size99": t_size(0.99),
                        "err_le_2x_final": first_T(err <= 2 * err[-1]),
                        "err_le_1p1x_final": first_T(err <= 1.1 * err[-1])}
    out["N"] = N
    out["W_final"] = Wfinal
    out["W_refs_only"] = wref
    out["E_R_minus_E0_refs_only"] = None
    out["n_refs"] = len(refs)
    out["sector_dim"] = int(Sx.dim)
    out["E0"] = Sx.E0
    out["monotone_err"] = bool(np.all(np.diff(err) <= 1e-12))
    out["n_circuits"] = len(plan)
    out["circuits"] = list(plan)
    if fault is not None:
        out["fault"] = fault
    return out


def fault_stats(nf_by_cid, lab_by_cid, plan):
    nf = np.concatenate([nf_by_cid[c][: plan[c]] for c in plan])
    lab = np.concatenate([lab_by_cid[c][: plan[c]] for c in plan])
    z = nf == 0
    return {"shots": int(len(nf)), "fault_free_frac": float(z.mean()),
            "accepted_given_fault_free": float((lab[z] >= 0).mean()) if z.any() else None,
            "accepted_given_faulty": float((lab[~z] >= 0).mean()) if (~z).any() else None,
            "mean_faults_per_shot": float(nf.mean()), "max_faults": int(nf.max()),
            "hist": {str(k): int(v) for k, v in zip(*np.unique(np.minimum(nf, 6), return_counts=True))}}


# ------------------------------------------------------------------------------------------------ strips
def strip(cell, dev, cid, dec, refs, nd, n=STRIP_N):
    post, nf, w, meta = load_chunks(cell, dev, cid, n)
    refcode = int(meta["reference_code"])
    lab = dec.many(post)
    seen = set()
    rows = []
    for i in range(n):
        s = int(post[i])
        L = int(lab[i])
        diff = [q for q in range(nd) if ((s ^ refcode) >> q) & 1]
        is_ref = L >= 0 and L in refs
        new = L >= 0 and (not is_ref) and L not in seen
        if L >= 0:
            seen.add(L)
        rows.append({"i": i + 1, "bits": "".join(str((s >> q) & 1) for q in range(nd)), "diff": diff,
                     "nf": int(nf[i]), "w": float(w[i]), "label": L, "acc": bool(L >= 0), "new": bool(new),
                     "is_ref_state": bool(L == int(meta["reference"])), "is_any_ref": bool(is_ref)})
    return {"circuit": cid, "reference": int(meta["reference"]), "k": int(meta["k"]), "reference_code": refcode,
            "p_ref_exact_encoded": float(meta["p_ref"]), "f_gate": float(meta["f_gate"]), "n_data": int(nd),
            "rows": rows, "n_shown": n, "chunk_file": os.path.relpath(
                os.path.join(SAMPLES, cell, dev, cid, "c000.npz"), ROOT)}


# ------------------------------------------------------------------------------------------------ worker: one cell
def worker(cell):
    A, CV = import_study()
    fam, lat = short(cell)
    Lx = LAT_OF[lat]
    t0 = time.time()
    M = A._model(Lx)
    rows = load_plan_rows()
    res = {"cell": cell, "family": fam, "lattice": lat, "Lx": Lx, "series": {}, "strips": {}, "notes": [],
           "sources": {}}
    devs = [d for d in ("noiseless",) + NOISY_DEVICES if os.path.isdir(os.path.join(SAMPLES, cell, d))
            and glob.glob(os.path.join(SAMPLES, cell, d, "*", "c000.npz"))]
    rep_cid = None
    for sec, tb in SECTORS:
        Sx = CV.Sector(M, lat, sec, tb, 0.0)
        dec = A.Decoder(cell, tb)
        res["sources"].setdefault("sector", {})[sec] = {"dim": int(Sx.dim), "E0": Sx.E0, "E1": Sx.E1,
                                                         "references": Sx.refs}
        # ---- noiseless from compressed_noiseless_v1 (dupflux only; the sample workstream F / the 2x4 noiseless run analysed)
        nv = noiseless_v1_paths(cell)
        if nv is not None and os.path.exists(nv[0]):
            seq = np.load(nv[0])
            plan_f1 = json.load(open(nv[1]))["plans"]["plan_f1"][sec]["plan"]
            plan_f1 = dict(sorted(((c, int(n)) for c, n in plan_f1.items()), key=lambda kv: A_parse(kv[0])))
            labels = {c: dec.many(seq[c][: plan_f1[c]].astype(np.int64)) for c in plan_f1}
            for c, n in plan_f1.items():
                if len(seq[c]) < n:
                    raise ValueError(f"{nv[0]} {c}: {len(seq[c])} < plan {n}")
            res["series"].setdefault("noiseless", {})[sec] = analyse(Sx, labels, plan_f1)
            res["series"]["noiseless"][sec]["source"] = (
                f"{os.path.relpath(nv[0], ROOT)} (first plan_f1 shots of each circuit; plan {os.path.relpath(nv[1], ROOT)})")
            print(cell, "noiseless_v1", sec, res["series"]["noiseless"][sec]["E_R_minus_E0"][-1],
                  f"{time.time() - t0:.0f}s", flush=True)
        # ---- campaign chunks
        for dev in devs:
            if dev == "noiseless":
                plan = noiseless_1x_plan(rows, cell, sec)
                key = "noiseless_1x" if nv is not None else "noiseless"
                pfile = "shot_plan_e.json" if cell.startswith("dupflux") else "shot_plan.json"
                plan = {c: n for c, n in plan.items()}
            else:
                plan, pfile = noisy_plan(rows, cell, dev, sec)
                key = dev
            if not plan:
                res["notes"].append(f"{dev} {sec}: no plan rows")
                continue
            labels, nfs = {}, {}
            for c, n in plan.items():
                post, nf, w, _ = load_chunks(cell, dev, c, n)
                labels[c] = dec.many(post)
                nfs[c] = nf
            fs = fault_stats(nfs, labels, plan) if dev != "noiseless" else None
            res["series"].setdefault(key, {})[sec] = analyse(Sx, labels, plan, fault=fs)
            res["series"][key][sec]["source"] = (
                f"{os.path.relpath(os.path.join(SAMPLES, cell, dev), ROOT)}/<circuit>/cNNN.npz; plan "
                f"results/plan/{pfile} (role 'plan', "
                f"{'N_noiseless' if dev == 'noiseless' else 'N_noisy'})")
            print(cell, key, sec, res["series"][key][sec]["E_R_minus_E0"][-1], f"{time.time() - t0:.0f}s", flush=True)
    # ---- shot strips: B=0, k=3 circuit of the representative reference
    A_refs = {tb: set(int(r) for r in A.references(Lx, tb)) for _, tb in SECTORS}
    rep = f"B0_ref{REP_REF[Lx]}_k3"
    dec0 = A.Decoder(cell, 0)
    nd = None
    for dev in devs:
        m0 = json.load(open(os.path.join(SAMPLES, cell, dev, rep, "c000.json")))
        res["strips"][dev] = strip(cell, dev, rep, dec0, A_refs[0], int(m0["n_data"]))
    res["wall_s"] = time.time() - t0
    res["provenance"] = provenance()
    os.makedirs(PARTS, exist_ok=True)
    with open(os.path.join(PARTS, cell + ".json"), "w") as fh:
        json.dump(res, fh)
    print("wrote", cell, f"{time.time() - t0:.0f}s", flush=True)


REP_REF = {3: 117, 4: 102}


# ------------------------------------------------------------------------------------------------ assemble + checks
def tol_check(name, mine, ref, source, tol=1e-9):
    d = abs(mine - ref)
    return {"name": name, "mine": mine, "reference": ref, "abs_diff": d, "tol": tol, "ok": bool(d <= tol),
            "reference_source": source}


def assemble():
    parts = {}
    for cell in CELLS:
        p = os.path.join(PARTS, cell + ".json")
        if os.path.exists(p):
            parts[cell] = json.load(open(p))
    checks = []
    physE = os.path.join(STUDY, "results", "f", "physics_E.json")
    fE = json.load(open(physE))["datasets"]
    rel = os.path.relpath(physE, ROOT)
    nlv1 = {}
    for lat in ("2x3", "2x4"):
        nlv1[lat] = json.load(open(os.path.join(NOISELESS_V1, lat, "summary.json")))["skqd"]
    famkey = {("dupflux_classA", "2x3"): "compressed_circuit_llm_2x3_classA",
              ("dupflux_classB", "2x3"): "compressed_circuit_llm_2x3_classB",
              ("dupflux_classA", "2x4"): "compressed_circuit_llm_2x4_classA_v2",
              ("dupflux_classB", "2x4"): "compressed_circuit_llm_2x4_classB_v2"}
    for cell, r in parts.items():
        fam, lat = short(cell)
        for dev, bysec in r["series"].items():
            for sec, s in bysec.items():
                last = s["E_R_minus_E0"][-1]
                name = f"{cell} {dev} {sec}"
                s["agrees_with"] = []
                if cell == "dupflux_classA_2x3" and dev in ("noiseless",) + NOISY_DEVICES:
                    ref = fE[f"{dev}|{sec}"]
                    for key, val in (("E_R_minus_E0", last), ("size", s["final_metrics"]["size"]),
                                     ("shots", s["N"])):
                        refv = {"E_R_minus_E0": ref["point"]["E_R_minus_E0"], "size": ref["point"]["size"],
                                "shots": ref["plan_total_shots"]}[key]
                        c = tol_check(f"{name}: {key} vs workstream F", float(val), float(refv),
                                      f"{rel} datasets['{dev}|{sec}']", 1e-9 if key == "E_R_minus_E0" else 0.0)
                        checks.append(c)
                    s["agrees_with"].append(f"{rel} datasets['{dev}|{sec}']")
                if dev == "noiseless" and (fam, lat) in famkey and "compressed_noiseless_v1" in s.get("source", ""):
                    ref = nlv1[lat][famkey[(fam, lat)]][sec]["plan_f1"]
                    p = f"compressed_noiseless_v1/results/{lat}/summary.json skqd['{famkey[(fam, lat)]}']['{sec}']['plan_f1']"
                    checks.append(tol_check(f"{name}: E_R-E0 vs compressed_noiseless_v1", last,
                                            float(ref["E_R_minus_E0"]), p))
                    checks.append(tol_check(f"{name}: |B| vs compressed_noiseless_v1",
                                            float(s["final_metrics"]["size"]), float(ref["B_all_size"]), p, 0.0))
                    checks.append(tol_check(f"{name}: W vs compressed_noiseless_v1", s["final_metrics"]["W"],
                                            float(ref["W"]), p))
                    s["agrees_with"].append(p)
                # fast Lanczos vs dense ritz at the last checkpoint with n>300 (internal check of the curve code)
        # internal: Lanczos curve point just before N vs monotone
    internal = []
    for cell, r in parts.items():
        for dev, bysec in r["series"].items():
            for sec, s in bysec.items():
                internal.append({"cell": cell, "device": dev, "sector": sec, "monotone_err": s["monotone_err"],
                                 "methods": sorted(set(s["eig_method"]))})
    noise_model = {}
    for dev in NOISY_DEVICES:
        m = json.load(open(os.path.join(SAMPLES, "dupflux_classA_2x3", dev, "B0_ref117_k3", "c000.json")))
        noise_model[dev] = dict(m["noise_model_params"], readout_p10_p01=m["readout_p10_p01"],
                                spec_file=m["noise_spec_file"], spec_sha256=m["noise_spec_sha256"],
                                read_from="noisy_encodings_skqd_v1/results/campaign/samples/dupflux_classA_2x3/"
                                          f"{dev}/B0_ref117_k3/c000.json")
    data = {"cells": {c: {k: v for k, v in r.items() if k not in ("provenance",)} for c, r in parts.items()},
            "noise_model": noise_model,
            "checks": checks, "internal": internal,
            "cell_labels": CELL_LABEL, "n_checkpoints": N_CHECKPOINTS, "strip_n": STRIP_N,
            "g2": G2, "m": 0.75,
            "sources": {"chunks": os.path.relpath(SAMPLES, ROOT),
                        "plans": ["noisy_encodings_skqd_v1/results/plan/shot_plan.json",
                                  "noisy_encodings_skqd_v1/results/plan/shot_plan_e.json"],
                        "noiseless_v1": "compressed_noiseless_v1/results/<lat>/<family>/sequences.npz and plan.json (plan_f1)",
                        "workstream_F": rel,
                        "analysis_code": ["noisy_encodings_skqd_v1/src/a_common.py (Decoder)",
                                          "noisy_encodings_skqd_v1/src/a_chunk.py (chunk format)",
                                          "noisy_encodings_skqd_v1/scripts/f_common.py (support_from, ritz_point)",
                                          "scripts/gate_CV.py (Sector: E0, psi0, basis_metrics)",
                                          "src/skqd/skqd.py (ritz, support_metrics)"]},
            "provenance": provenance(),
            "worker_provenance": {c: r.get("provenance") for c, r in parts.items()},
            "worker_wall_s": {c: r.get("wall_s") for c, r in parts.items()},
            "missing_cells": [c for c in CELLS if c not in parts]}
    with open(OUT_JSON, "w") as fh:
        json.dump(data, fh, indent=1)
    print("wrote", OUT_JSON)
    n_bad = sum(1 for c in checks if not c["ok"])
    for c in checks:
        print(("OK  " if c["ok"] else "FAIL"), c["name"], f"mine={c['mine']!r} ref={c['reference']!r} diff={c['abs_diff']:.3e}")
    if os.path.exists(PAGE):
        html = open(PAGE).read()
        blob = json.dumps(data).replace("<", "\\u003c")
        new, n = re.subn(r'(<script id="shots-data" type="application/json">).*?(</script>)',
                         lambda m: m.group(1) + blob + m.group(2), html, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("data block not found exactly once in skqd_shots.html")
        with open(PAGE, "w") as fh:
            fh.write(new)
        print("injected into", PAGE)
    if n_bad:
        print(f"{n_bad} acceptance check(s) FAILED")
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker")
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--procs", type=int, default=3)
    a = ap.parse_args()
    if a.worker:
        worker(a.worker)
        return
    if not a.assemble:
        todo = list(CELLS)
        running = []
        while todo or running:
            while todo and len(running) < a.procs:
                c = todo.pop(0)
                running.append((c, subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker", c])))
            time.sleep(2)
            for c, pr in list(running):
                if pr.poll() is not None:
                    running.remove((c, pr))
                    if pr.returncode != 0:
                        print("WORKER FAILED", c, pr.returncode)
    assemble()


if __name__ == "__main__":
    main()
