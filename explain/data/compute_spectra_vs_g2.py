"""Low-lying spectra versus the coupling g^2 for the explainer page.

Ladders 2xLx (package naming: 2xN = skqd.exact.Model(N)), Lx = 2..6; sectors B = 0 (2B = 0) and B = 1 (2B = 2);
m = 0.75 at every g^2; j_max = 1/2; g^2 in {1, 1.5, 2, 2.5, 3, 4, 5, 6, 8}.  Levels kept: lowest 3 (B = 0) and
lowest Lx + 2 (B = 1).

Hamiltonian (src/skqd/hamiltonian.py, Terms.H):
    H(g^2) = m * mass + (g^2/2) * electric + sum_l hop_l - sum_P W_P / (2 g^2)
The g^2-independent pieces are built ONCE per ladder and sector:
    d_mass (diagonal), d_elec (diagonal), K = sum_l hop_l (sparse), P = -sum_P W_P / 2 (sparse),
so that H(g^2) = diag(m d_mass + (g^2/2) d_elec) + K + P / g^2.  H(g^2) is applied as an operator (no recombined
copy): y = K x + (P x) / g^2 + d x, with the two sparse products split in row blocks over threads (scipy's CSR
product releases the GIL; a row split does not change any row sum, so the result is bitwise the serial one).

Builders.
  * Lx <= 5 ("package"): skqd.exact.Model(Lx).terms restricted to basis.sector(2B).
  * Lx = 6 ("l56"): the sector-restricted layer of ladder_2x5_2x6_v1/src/l56 (Basis56, local_terms,
    assemble_H, diag_values); K is assembled with the plaquette tables zeroed, P with the hopping tables zeroed
    (tables built at g^2 = 1, so the plaquette table is -(W + W^dag)/2), the diagonal pieces from diag_values.
    No term matrices are stored on disk by that study (only JSON summaries), so they are rebuilt here.
  * Cross-check of the l56 path ("--l56-crosscheck 4"): the 2x4 spectra at all g^2 rebuilt through the l56 path and
    compared with the package path -- this tests the g^2 recombination of the code that the 2x6 run uses.

Eigensolver: dense numpy.linalg.eigh for dim <= 4000 (as skqd.exact.DENSE_MAX), otherwise scipy ARPACK eigsh,
which = "SA", tol = 1e-10, k = levels kept + 2 (margin against a missed level at the cut), complex start vector from
numpy.random.default_rng(SEED).  Every kept level carries its residual ||H v - E v||_2.

Checks (written into the JSON):
  * check_g2_4: at g^2 = 4 the kept levels equal validation/E3.json (2x2..2x4) and
    ladder_2x5_2x6_v1/results/m1/exact_2x{5,6}_2B={0,2}.json (2x5, 2x6) within 1e-9 (levels present in both);
  * check_g2_scaling: 2x3 at (g^2, m) = (2, 0.375) and (1, 0.1875) against validation/E3.json (these references use
    m = 3 g^2 / 16) -- tests the g^2 and 1/g^2 scaling of the recombination, not only the g^2 = 4 point;
  * check_l56_vs_package (when run): 2x4 levels from both builders at every g^2;
  * truncation_2x2_jmax1: 2x2 with j_max = 1 versus j_max = 1/2 at m = 0.75 and every g^2 (information).

Usage (add-only: writes only explain/data/spectra_vs_g2.json, merging into an existing file):
    PYTHONDONTWRITEBYTECODE=1 taskset -c 9-11,13-17 python explain/data/compute_spectra_vs_g2.py --ladders 2 3 4 5
    PYTHONDONTWRITEBYTECODE=1 taskset -c 9-11,13-17 python explain/data/compute_spectra_vs_g2.py --ladders 6
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as _dt
import hashlib
import json
import os
import platform
import resource
import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import scipy
import scipy.sparse as sp
import scipy.sparse.linalg as spl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
STUDY56 = os.path.join(ROOT, "ladder_2x5_2x6_v1")
OUT = os.path.join(HERE, "spectra_vs_g2.json")
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(STUDY56, "src"))

G2S = (1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0)
MASS = 0.75
JMAX = 0.5
TOL = 1e-10
DENSE_MAX = 4000
EXTRA = 2
SEED = 20261124
SECTORS = {"B0": 0, "B1": 2}
CHECK_TOL = 1e-9


def n_levels(Lx: int, key: str) -> int:
    return 3 if key == "B0" else Lx + 2


def peak_gib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0 ** 2


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def git_head() -> str:
    """HEAD commit read from .git without running git (read-only)."""
    gd = os.path.join(ROOT, ".git")
    with open(os.path.join(gd, "HEAD")) as f:
        head = f.read().strip()
    if not head.startswith("ref:"):
        return head
    ref = head.split(None, 1)[1]
    p = os.path.join(gd, ref)
    if os.path.exists(p):
        with open(p) as f:
            return f.read().strip()
    with open(os.path.join(gd, "packed-refs")) as f:
        for line in f:
            if line.strip().endswith(" " + ref):
                return line.split()[0]
    raise RuntimeError(f"cannot resolve {ref}")


def provenance(args) -> dict:
    cpu = ""
    with open("/proc/cpuinfo") as f:
        for line in f:
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    with open("/proc/meminfo") as f:
        mem_kib = int(f.readline().split()[1])
    src = {os.path.relpath(p, ROOT): sha256(p) for p in (
        os.path.join(ROOT, "src", "skqd", "hamiltonian.py"), os.path.join(ROOT, "src", "skqd", "exact.py"),
        os.path.join(ROOT, "src", "skqd", "basis.py"),
        os.path.join(STUDY56, "src", "l56", "sector.py"), os.path.join(STUDY56, "src", "l56", "exact.py"))}
    return {"git_commit": git_head(),
            "note_git": "HEAD read from .git; the explain/ folder is untracked at this commit",
            "script": os.path.relpath(os.path.abspath(__file__), ROOT), "script_sha256": sha256(os.path.abspath(__file__)),
            "source_sha256": src,
            "command": " ".join([os.path.basename(sys.executable)] + sys.argv),
            "date_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
            "machine": {"hostname": socket.gethostname(), "cpu": cpu, "mem_total_gib": round(mem_kib / 1024 ** 2, 1),
                        "affinity": sorted(os.sched_getaffinity(0)), "matvec_threads": args.threads,
                        "threads_env": {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                                                                      "MKL_NUM_THREADS")}},
            "versions": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                         "executable": sys.executable}}


# ---------------------------------------------------------------------------- term pieces
@dataclasses.dataclass
class Pieces:
    dim: int
    d_mass: np.ndarray
    d_elec: np.ndarray
    K: sp.csr_matrix          # sum of hopping terms
    P: sp.csr_matrix          # -sum_P W_P / 2  (coefficient of 1/g^2)
    builder: str
    seconds: float


def pieces_package(model, twoB: int) -> Pieces:
    t0 = time.time()
    T = model.terms
    idx = model.basis.sector(twoB)
    d_mass = np.asarray(T.mass.diagonal())[idx].real.astype(float)
    d_elec = np.asarray(T.electric.diagonal())[idx].real.astype(float)
    for D in (T.mass, T.electric):
        off = (sp.csr_matrix(D) - sp.diags(D.diagonal())).tocsr()
        off.eliminate_zeros()
        if off.nnz:
            raise AssertionError("mass/electric not diagonal")
    K = sp.csr_matrix(T.hop[0].shape, dtype=complex)
    for h in T.hop:
        K = K + h
    W = sp.csr_matrix(T.plaq[0].shape, dtype=complex)
    for w in T.plaq:
        W = W + w
    K = sp.csr_matrix(K[idx][:, idx], dtype=complex)
    P = sp.csr_matrix(-W[idx][:, idx] / 2.0, dtype=complex)
    K.sort_indices()
    P.sort_indices()
    return Pieces(len(idx), d_mass, d_elec, K, P, "package skqd.exact.Model", time.time() - t0)


def hermitian_csc_to_csr(Ac: sp.csc_matrix) -> sp.csr_matrix:
    """CSR of a Hermitian matrix from its CSC arrays without a conversion copy: the CSC arrays read as CSR are
    A^T = conj(A), so conjugating the data in place gives CSR(A).  Hermiticity is checked (max |A - A^dag|)."""
    from l56.exact import hermiticity_defect_csc
    hd = hermiticity_defect_csc(Ac)
    if not hd <= 1e-13:
        raise AssertionError(f"term sum not Hermitian: defect {hd}")
    np.conj(Ac.data, out=Ac.data)
    A = sp.csr_matrix((Ac.data, Ac.indices, Ac.indptr), shape=Ac.shape)
    A.has_sorted_indices = True
    return A


def pieces_l56(Lx: int, twoB: int) -> Pieces:
    from l56.exact import assemble_H
    from l56.sector import Basis56, diag_values, local_terms
    t0 = time.time()
    B = Basis56(Lx, sectors=(twoB,))
    lts = local_terms(B.geo, B.all_codes, 1.0)           # plaquette tables = -(W + W^dag)/2
    sb = B.sectors[twoB]
    del B.all_codes, B.all_twoB
    hop_only = {nm: (lt if nm.startswith("hop") else dataclasses.replace(lt, h=np.zeros_like(lt.h)))
                for nm, lt in lts.items()}
    K = hermitian_csc_to_csr(assemble_H(sb, hop_only, 0.0, 0.0))
    del hop_only
    plaq_only = {nm: (lt if nm.startswith("plaq") else dataclasses.replace(lt, h=np.zeros_like(lt.h)))
                 for nm, lt in lts.items()}
    P = hermitian_csc_to_csr(assemble_H(sb, plaq_only, 0.0, 0.0))
    del plaq_only
    d_mass = diag_values(sb.geo, sb.codes, 0.0, 1.0)
    d_elec = diag_values(sb.geo, sb.codes, 2.0, 0.0)       # (2/2) * electric
    K.sort_indices()
    P.sort_indices()
    return Pieces(sb.dim, d_mass, d_elec, K, P, "l56 sector layer (ladder_2x5_2x6_v1/src/l56)", time.time() - t0)


# ---------------------------------------------------------------------------- operator
def row_blocks(A: sp.csr_matrix, nb: int):
    n = A.shape[0]
    cuts = np.searchsorted(A.indptr, np.linspace(0, A.nnz, nb + 1)).clip(0, n)
    cuts[0], cuts[-1] = 0, n
    cuts = np.unique(cuts)
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        s, e = int(A.indptr[a]), int(A.indptr[b])
        blk = sp.csr_matrix((A.data[s:e], A.indices[s:e], A.indptr[a:b + 1] - A.indptr[a]), shape=(b - a, A.shape[1]))
        out.append((int(a), int(b), blk))
    return out


class HOp(spl.LinearOperator):
    def __init__(self, pc: Pieces, g2: float, m: float, pool, nb: int):
        self.d = m * pc.d_mass + 0.5 * g2 * pc.d_elec
        self.inv = 1.0 / g2
        self.Kb, self.Pb = row_blocks(pc.K, nb), row_blocks(pc.P, nb)
        self.pool = pool
        self.n = 0
        super().__init__(dtype=complex, shape=(pc.dim, pc.dim))

    def _matvec(self, x):
        x = np.asarray(x, dtype=complex).ravel()
        self.n += 1
        y = self.d * x
        yp = np.zeros_like(y)

        def f(args):
            blocks, out = args
            for a, b, blk in blocks:
                out[a:b] += blk @ x
        list(self.pool.map(f, [([kb], y) for kb in self.Kb] + [([pb], yp) for pb in self.Pb]))
        return y + self.inv * yp


def solve(pc: Pieces, g2: float, m: float, k: int, pool, nb: int) -> dict:
    t0 = time.time()
    op = HOp(pc, g2, m, pool, nb)
    if pc.dim <= DENSE_MAX:
        H = op.matmat(np.eye(pc.dim, dtype=complex))
        herm = float(np.abs(H - H.conj().T).max())
        w, v = np.linalg.eigh(H)
        method, kk = "dense eigh", pc.dim
    else:
        kk = min(k + EXTRA, pc.dim - 2)
        rng = np.random.default_rng(SEED)
        v0 = rng.standard_normal(pc.dim) + 1j * rng.standard_normal(pc.dim)
        w, v = spl.eigsh(op, k=kk, which="SA", tol=TOL, v0=v0)
        o = np.argsort(w)
        w, v = w[o], v[:, o]
        method, herm = f"ARPACK eigsh SA tol={TOL} k={kk}", None
    E = [float(e) for e in w[:k]]
    res = [float(np.linalg.norm(op.matvec(v[:, i]) - w[i] * v[:, i])) for i in range(k)]
    out = {"levels": E, "residuals": res, "method": method, "matvecs": op.n, "seconds": round(time.time() - t0, 3)}
    if herm is not None:
        out["hermiticity_defect"] = herm
    if pc.dim > DENSE_MAX:
        out["extra_levels_computed"] = [float(e) for e in w[k:kk]]
    return out


# ---------------------------------------------------------------------------- JSON
def load_out() -> dict:
    if os.path.exists(OUT):
        with open(OUT) as f:
            return json.load(f)
    return {}


def write_out(doc: dict):
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(doc, f, indent=1)
    os.replace(tmp, OUT)


def references_g2_4(Lx: int, key: str):
    twoB = SECTORS[key]
    if Lx <= 4:
        p = os.path.join(ROOT, "validation", "E3.json")
        with open(p) as f:
            d = json.load(f)["data"]["references"][f"2x{Lx}|g2=4.0|2B={twoB}"]
        if abs(d["m"] - MASS) > 0 or d["g2"] != 4.0:
            raise AssertionError("E3 reference at a different (g2, m)")
        return d["energies"], os.path.relpath(p, ROOT)
    p = os.path.join(STUDY56, "results", "m1", f"exact_2x{Lx}_2B={twoB}.json")
    with open(p) as f:
        d = json.load(f)
    if abs(d["m"] - MASS) > 0 or d["g2"] != 4.0:
        raise AssertionError("m1 reference at a different (g2, m)")
    return d["energies"], os.path.relpath(p, ROOT)


def summarize(doc: dict):
    """Recompute the cross-ladder summaries from what is in the document."""
    chk, worst = {}, 0.0
    for lad, secs in doc.get("data", {}).items():
        for key, row in secs.items():
            c = doc["check_g2_4_detail"].get(lad, {}).get(key)
            if c is not None:
                chk[f"{lad}|{key}"] = c["max_abs_diff"]
    doc["check_g2_4"] = {"tolerance": CHECK_TOL, "max_abs_diff_per_ladder_sector": chk,
                         "max_abs_diff": max(chk.values()) if chk else None,
                         "status": ("PASS" if chk and max(chk.values()) <= CHECK_TOL else "FAIL") if chk else "NOT RUN",
                         "ladders_checked": sorted({k.split("|")[0] for k in chk})}
    for lad, secs in doc.get("residuals", {}).items():
        for key, by in secs.items():
            for g, r in by.items():
                worst = max(worst, max(r))
    doc["max_residual"] = worst
    gaps = {}
    for lad, secs in doc.get("data", {}).items():
        gaps[lad] = {key: {g: lv[1] - lv[0] for g, lv in by.items()} for key, by in secs.items()}
    doc["E1_minus_E0"] = gaps


def run_ladder(Lx: int, doc: dict, args, pool, model_cache: dict):
    lad = f"2x{Lx}"
    doc.setdefault("data", {}).setdefault(lad, {})
    doc.setdefault("residuals", {}).setdefault(lad, {})
    doc.setdefault("solver", {}).setdefault(lad, {})
    doc.setdefault("check_g2_4_detail", {}).setdefault(lad, {})
    model = None
    if Lx <= 5:
        from skqd.exact import Model
        t0 = time.time()
        model = Model(Lx, jmax=JMAX)
        model_cache[Lx] = model
        doc["solver"][lad]["seconds_package_model"] = round(time.time() - t0, 2)
    for key, twoB in SECTORS.items():
        k = n_levels(Lx, key)
        pc = pieces_package(model, twoB) if model is not None else pieces_l56(Lx, twoB)
        print(f"{lad} {key}: dim {pc.dim} nnz K {pc.K.nnz} P {pc.P.nnz} built in {pc.seconds:.1f} s "
              f"({pc.builder}), peak {peak_gib():.2f} GiB", flush=True)
        lv, rs, info = {}, {}, {}
        for g2 in G2S:
            r = solve(pc, g2, MASS, k, pool, args.threads)
            gk = repr(float(g2))
            lv[gk], rs[gk] = r["levels"], r["residuals"]
            info[gk] = {kk: r[kk] for kk in r if kk not in ("levels", "residuals")}
            print(f"  g2={g2}: {np.round(r['levels'], 6).tolist()} max res {max(r['residuals']):.1e} "
                  f"({r['matvecs']} matvecs, {r['seconds']} s)", flush=True)
            doc["data"][lad][key], doc["residuals"][lad][key] = lv, rs
            doc["solver"][lad][key] = {"dim": pc.dim, "nnz_hop_sum": int(pc.K.nnz), "nnz_plaq_sum": int(pc.P.nnz),
                                       "builder": pc.builder, "seconds_build": round(pc.seconds, 2),
                                       "levels_kept": k, "per_g2": info, "peak_rss_gib_so_far": round(peak_gib(), 3)}
            if g2 == 4.0:
                ref, src = references_g2_4(Lx, key)
                n = min(len(ref), k)
                diff = float(np.max(np.abs(np.array(r["levels"][:n]) - np.array(ref[:n]))))
                doc["check_g2_4_detail"][lad][key] = {"reference": src, "levels_compared": n, "max_abs_diff": diff,
                                                      "pass": diff <= CHECK_TOL}
            summarize(doc)
            write_out(doc)
        del pc


def scaling_check(doc: dict, model_cache: dict, pool, args):
    """2x3 at (g2, m) = (2, 0.375), (1, 0.1875) against validation/E3.json (m = 3 g^2/16 there)."""
    if 3 not in model_cache:
        return
    with open(os.path.join(ROOT, "validation", "E3.json")) as f:
        refs = json.load(f)["data"]["references"]
    out = {}
    for key, twoB in SECTORS.items():
        pc = pieces_package(model_cache[3], twoB)
        for g2 in (2.0, 1.0):
            name = f"2x3|g2={g2}|2B={twoB}"
            if name not in refs:
                continue
            ref = refs[name]
            r = solve(pc, g2, ref["m"], len(ref["energies"]), pool, args.threads)
            out[name] = {"m": ref["m"], "max_abs_diff": float(np.max(np.abs(np.array(r["levels"]) -
                                                                              np.array(ref["energies"])))),
                         "levels_compared": len(ref["energies"])}
    doc["check_g2_scaling"] = {"what": "2x3 levels from the same recombination at (g2, m) of validation/E3.json "
                                       "(m = 3 g^2/16 there), tests the g^2 and 1/g^2 scaling",
                               "tolerance": CHECK_TOL, "cases": out,
                               "status": "PASS" if out and all(v["max_abs_diff"] <= CHECK_TOL for v in out.values())
                               else "FAIL"}
    write_out(doc)


def l56_crosscheck(Lx: int, doc: dict, pool, args):
    """The 2x6 code path (l56 pieces + recombination) against the package path at every g^2."""
    worst, per = 0.0, {}
    for key, twoB in SECTORS.items():
        k = n_levels(Lx, key)
        pc = pieces_l56(Lx, twoB)
        pkg = doc["data"][f"2x{Lx}"][key]
        for g2 in G2S:
            r = solve(pc, g2, MASS, k, pool, args.threads)
            d = float(np.max(np.abs(np.array(r["levels"]) - np.array(pkg[repr(float(g2))]))))
            per[f"{key}|{g2}"] = d
            worst = max(worst, d)
    doc["check_l56_vs_package"] = {"ladder": f"2x{Lx}", "what": "levels from the l56 builder (the 2x6 path) "
                                   "against the package builder, every sector and g^2", "tolerance": CHECK_TOL,
                                   "max_abs_diff": worst, "per_case": per,
                                   "status": "PASS" if worst <= CHECK_TOL else "FAIL"}
    write_out(doc)
    print("l56 vs package", f"2x{Lx}", worst, flush=True)


def truncation_2x2(doc: dict, model_cache: dict, pool, args):
    """2x2, j_max = 1 vs 1/2 at m = 0.75 and every g^2 (dense)."""
    from skqd.exact import Model
    M1 = Model(2, jmax=1.0)
    M0 = model_cache.get(2) or Model(2, jmax=JMAX)
    out = {}
    for key, twoB in SECTORS.items():
        p0, p1 = pieces_package(M0, twoB), pieces_package(M1, twoB)
        for g2 in G2S:
            a = solve(p0, g2, MASS, 2, pool, args.threads)["levels"]
            b = solve(p1, g2, MASS, 2, pool, args.threads)["levels"]
            out.setdefault(key, {})[repr(float(g2))] = {
                "E0_jmax_half": a[0], "E0_jmax_one": b[0], "E0_shift": b[0] - a[0],
                "gap_jmax_half": a[1] - a[0], "gap_jmax_one": b[1] - b[0], "dim_half": p0.dim, "dim_one": p1.dim}
    with open(os.path.join(ROOT, "validation", "E3.json")) as f:
        e3 = json.load(f)["data"]["truncation_2x2"]
    doc["truncation_note"] = {
        "statement": "j_max = 1/2 truncation is poor at small g^2: the electric term (g^2/2) j(j+1) that suppresses "
                     "higher link spins weakens as g^2 decreases while the plaquette term 1/(2 g^2) that excites them "
                     "grows.  reports/E3_exact_references.md (truncation table, B = 0, 2x2) gives the ground-energy "
                     "shift j_max = 1/2 -> 1 of -0.34 at g^2 = 1 (vs -0.0019 at g^2 = 4).  Spectra at g^2 <= 2 here "
                     "are those of the truncated model and are not a continuum-like SU(2) statement.",
        "E3_truncation_table_2x2_B0": e3,
        "E3_table_mass_note": "the E3 table uses m = 3 g^2/16 (skqd.exact.mass_default), not m = 0.75",
        "this_run_2x2_m0.75": out,
        "this_run_note": "computed here: 2x2, m = 0.75, j_max = 1 (skqd.exact.Model(2, jmax=1.0)) vs j_max = 1/2, "
                         "dense diagonalization; E0_shift = E0(j_max=1) - E0(j_max=1/2); gap = E1 - E0"}
    write_out(doc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ladders", type=int, nargs="+", required=True)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--l56-crosscheck", type=int, default=0, help="Lx at which to compare l56 vs package (0 = off)")
    ap.add_argument("--extras", action="store_true", help="scaling check (needs 3 in --ladders) and 2x2 truncation")
    ap.add_argument("--out", default=None, help="output JSON (default explain/data/spectra_vs_g2.json)")
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = os.path.abspath(args.out)
    t_start = time.time()
    doc = load_out()
    doc.setdefault("params", {
        "ladders": "2xLx = skqd.exact.Model(Lx), Lx = 2..6", "sectors": {"B0": "2B = 0", "B1": "2B = 2"},
        "m": MASS, "j_max": JMAX, "g2": list(G2S),
        "levels_kept": {"B0": 3, "B1": "Lx + 2"},
        "hamiltonian": "H = m*mass + 0.5*g2*electric - sum_P W_P/(2*g2) + sum_l hop_l (src/skqd/hamiltonian.py Terms.H)",
        "eigensolver": {"dense_max": DENSE_MAX, "lanczos": "scipy.sparse.linalg.eigsh which=SA", "tol": TOL,
                        "extra_levels": EXTRA, "start_vector_seed": SEED},
        "residual": "||H v - E v||_2 per kept level, v unit-norm"})
    doc.setdefault("provenance_runs", [])
    run = provenance(args)
    doc["provenance_runs"].append(run)
    doc["provenance"] = run
    write_out(doc)
    model_cache: dict = {}
    with ThreadPoolExecutor(max(2 * args.threads, 1)) as pool:
        for Lx in args.ladders:
            t0 = time.time()
            run_ladder(Lx, doc, args, pool, model_cache)
            doc["solver"][f"2x{Lx}"]["seconds_ladder_total"] = round(time.time() - t0, 2)
            write_out(doc)
            if Lx not in (2, 3):
                model_cache.pop(Lx, None)
        if args.extras:
            scaling_check(doc, model_cache, pool, args)
            truncation_2x2(doc, model_cache, pool, args)
        if args.l56_crosscheck:
            l56_crosscheck(args.l56_crosscheck, doc, pool, args)
    run["wall_seconds"] = round(time.time() - t_start, 2)
    run["peak_rss_gib"] = round(peak_gib(), 3)
    run["ladders"] = args.ladders
    summarize(doc)
    write_out(doc)
    print("done", run["wall_seconds"], "s, peak", run["peak_rss_gib"], "GiB;", doc["check_g2_4"]["status"],
          doc["check_g2_4"]["max_abs_diff"], "max residual", doc["max_residual"], flush=True)


if __name__ == "__main__":
    main()
