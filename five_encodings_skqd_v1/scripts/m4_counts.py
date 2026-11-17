"""Step 4.6 -- gate counts and exactness of the compressed circuits (plan prompts/003 section 5, M4; METHODS sections 4-9).

For each (encoding, lattice) the script writes (variant "compressed" = the su2qc-encoding archive plaquette circuits, plan 003 section 3.1)
    <out>/counts/compressed_<enc>_2x<L>.json   per term and per step: logical counts (cx, n_rot, t_fixed, depth, qubits), ancillas, wires,
                                              T(1e-6) by pygridsynth, CZ all-to-all (Qiskit level 3, seeds 7/8/9: per seed, min / median /
                                              max), construction, archive id, program sha256, derived flag; per step the shares of the
                                              diagonal, hopping, plaquette and transcoder circuits
    <out>/verify/compressed_<enc>_2x<L>.json   PATTERN-COMPLETE cover (verify.pattern_cover; plan 004) of every plaquette in both sectors at both parameter
                                              points, rows carry n_columns and n_label_cover; for the diagonal
                                              and hopping terms the gate-for-gate identity with variant "general" (they are not re-simulated:
                                              the general circuits are verified by step 3.9); the step error for every reference of both
                                              sectors (k = 1..4 at 2x2 and 2x3, k = 1 at 2x4); status FAIL if any error exceeds TOL_EXACT
    <out>/verify/twelve_r05_F2_005_2x<L>.json  (twelve only) the three verdicts for the archive best entry r05-F2-005 on every plaquette:
                                              outer="none" refused; "zero" wrong (error >= 1e-3); "gauss" exact (error <= TOL_EXACT);
                                              errors on the pattern-complete cover at both points, CX of each circuit
    <out>/counts/table_variants.json           general / compressed / package synthesis per encoding and lattice with the diagonal, hopping,
                                              plaquette and transcoder shares of each step.  The general numbers are READ from
                                              <general-dir>/general_<enc>_2x<L>.json (step 3.9), the compressed ones from this run's counts
                                              files; the package-synthesis row (spin network only) is recomputed by step 3.9's baseline_row.
Whole-step CZ: as step 3.9 -- one Qiskit transpile of the assembled step per seed under a wall-clock limit (`--step-cz-timeout`); on a timeout
the step CZ is the sum over its circuits and the row carries "cz_mode": "sum_of_terms".
Nothing is typed by hand: every number is computed here or read from a file named in the output.  Provenance is captured once at the start of
the run (fenc.provenance.provenance + derive); nothing is logged into the study folder by the script.

  python scripts/m4_counts.py [--only twelve,2 --only lsh,3 ...] [--what counts|verify|f2005|table|all] [--out DIR] [--general-dir DIR]
  python scripts/m4_counts.py --dry-run --out /tmp/x      # tiny structural run (never writes into results/)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import fenc  # noqa: E402,F401
import m3_counts as m3  # noqa: E402  (step 3.9: row helpers, step-CZ fallback, package baseline)
from fenc import counts, ks, terms, verify  # noqa: E402
from fenc.codecs import get_codec  # noqa: E402
from fenc.params import ARCHIVE, CZ_SEEDS, KMAX, POINTS, TOL_EXACT  # noqa: E402
from fenc.paths import RESULTS  # noqa: E402
from fenc.provenance import derive, provenance  # noqa: E402
from fenc.terms import term_sequence  # noqa: E402

EPS_T = m3.EPS_T
ENCS = ("twelve", "spinnet", "lsh")
F2_ID = "r05-F2-005"
ZERO_MIN = 1e-3                      # plan 003 section 7 T10: the unrewired circuit must be wrong by at least this
SHARE_KINDS = ("diag", "hop", "plaq", "transcoder")


def _share_kind(kind):
    return "transcoder" if str(kind).startswith("transcoder") else kind


def build_c(enc, Lx, kind, index, theta, g2):
    return terms.build_term(enc, Lx, kind, index, theta, g2, variant="compressed")


def _gate_list(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(x) for x in i.operation.params)) for i in qc.data]


def identical(a, b):
    """Gate-for-gate identity of two TermCircuits: qubits, ancillas, global phase, instruction names / wires / parameters."""
    return (list(a.qubits) == list(b.qubits) and a.n_anc == b.n_anc and a.circuit.num_qubits == b.circuit.num_qubits
            and float(a.circuit.global_phase) == float(b.circuit.global_phase) and _gate_list(a.circuit) == _gate_list(b.circuit))


def _prov_meta(meta):
    return {"variant": meta.get("variant"), "archive_id": meta.get("archive_id"), "program_sha256": meta.get("program_sha256"),
            "derived": bool(meta.get("derived", False))}


# --------------------------------------------------------------------------------------------- counts
def step_row(label, st, codec, seeds, opts):
    """One row of the step: per-circuit counts, the whole-step circuit, sums, T, shares by circuit kind, CZ (whole step with fallback)."""
    t1 = time.time()
    circuits = [{"kind": tc.meta.get("kind"), "index": tc.meta.get("index"), "construction": tc.meta.get("construction"),
                 "step_construction": tc.meta.get("step_construction"), **_prov_meta(tc.meta), "logical": m3.logical_row(tc.circuit),
                 "T_1e-6": counts.t_count(tc.circuit, EPS_T), "ancillas": tc.n_anc, "wires": tc.circuit.num_qubits,
                 "data_qubits": len(tc.qubits)} for tc in st]
    whole = m3.assemble(st, codec.n_qubits)
    wl = m3.logical_row(whole)
    sums = {k: sum(c["logical"][k] for c in circuits) for k in ("cx", "n_rot", "t_fixed")}
    shares = {}
    for kd in SHARE_KINDS:
        sel = [c for c in circuits if _share_kind(c["kind"]) == kd]
        shares[kd] = {"n_circuits": len(sel), "cx": sum(c["logical"]["cx"] for c in sel), "T_1e-6": sum(c["T_1e-6"] for c in sel)}
    tot_cx = sum(v["cx"] for v in shares.values())
    for kd in SHARE_KINDS:
        shares[kd]["cx_fraction"] = (shares[kd]["cx"] / tot_cx) if tot_cx else None
    srow = {"label": label, "n_circuits": len(st), "circuits": circuits, "logical_whole_step": wl, "logical_sum_of_circuits": sums,
            "logical_additive": all(wl[k] == sums[k] for k in sums), "shares": shares,
            "shares_cx_total_matches_step": tot_cx == sums["cx"],
            "T_1e-6": sum(c["T_1e-6"] for c in circuits), "T_mode": "sum_of_circuits (T_fixed + sum of pygridsynth T per rotation, exact additivity)",
            "ancillas": max(c["ancillas"] for c in circuits), "wires": whole.num_qubits}
    per_circ = {s: 0 for s in seeds}
    for tc in st:
        for s in seeds:
            per_circ[s] += int(counts.cz_all_to_all(tc.circuit, s)["cz"])
    srow["cz_sum_of_terms"] = {"per_seed": {int(s): per_circ[s] for s in seeds}, **m3.cz_stats({s: {"cz": per_circ[s]} for s in seeds})}
    attempt = {"timeout_s": opts.step_cz_timeout, "seeds": {}}
    if opts.dry_run or opts.step_cz_timeout <= 0:
        srow["cz_mode"], attempt["skipped"] = "sum_of_terms", ("dry run" if opts.dry_run else "timeout 0")
    else:
        whole_res, mode = {}, "whole_step"
        for s in seeds:
            res, status, secs = m3.timed_cz(whole, s, opts.step_cz_timeout)
            attempt["seeds"][int(s)] = {"status": status, "seconds": round(secs, 1)}
            if res is None:
                mode = "sum_of_terms"
                break
            whole_res[int(s)] = {k: res[k] for k in ("cz", "depth", "depth_2q", "n_1q", "rz")}
        srow["cz_mode"] = mode
        if mode == "whole_step":
            srow["cz_whole_step"] = {"per_seed": whole_res, **m3.cz_stats(whole_res)}
    srow["cz_attempt"] = attempt
    srow["cz"] = srow["cz_whole_step"] if srow["cz_mode"] == "whole_step" else srow["cz_sum_of_terms"]
    srow["wall_s"] = round(time.time() - t1, 1)
    return srow


def run_counts(enc, Lx, opts, prov):
    t0 = time.time()
    g2 = 4.0
    theta = ks.reference(Lx, g2, 0)["dt"]
    codec = get_codec(enc, Lx)
    seq = term_sequence(Lx)
    if opts.dry_run:
        seq = seq[:1] + seq[1:2] + seq[-1:]
    seeds = CZ_SEEDS[:1] if opts.dry_run else CZ_SEEDS
    rows = []
    for kind, index in seq:
        t1 = time.time()
        tc = build_c(enc, Lx, kind, index, theta, g2)
        row = {"term": m3.term_name(kind, index), "kind": kind, "index": index, "construction": tc.meta.get("construction"),
               **_prov_meta(tc.meta), "logical": m3.logical_row(tc.circuit), "data_qubits": len(tc.qubits), "ancillas": tc.n_anc,
               "wires": tc.circuit.num_qubits, "T_1e-6": counts.t_count(tc.circuit, EPS_T), "cz_all_to_all": m3.cz_row(tc.circuit, seeds)}
        row["wall_s"] = round(time.time() - t1, 2)
        rows.append(row)
        print(f"[{enc} 2x{Lx}] {row['term']:6s} cx {row['logical']['cx']:5d} T {row['T_1e-6']:6d} cz {row['cz_all_to_all']['median']}  {row['wall_s']} s", flush=True)
    st = terms.build_step(enc, Lx, theta, g2, variant="compressed")
    srow = step_row("step", st, codec, seeds, opts)
    print(f"[{enc} 2x{Lx}] step: cx {srow['logical_whole_step']['cx']} T {srow['T_1e-6']} cz {srow['cz']['median']} ({srow['cz_mode']})  {srow['wall_s']} s", flush=True)
    out = {"provenance": derive(prov, parameters={"encoding": enc, "Lx": Lx, "variant": "compressed", "g2": g2, "m": POINTS[g2], "theta": theta,
                                                  "archive": ARCHIVE.get(enc), "theta_rule": "dt of the B = 0 sector at g2 = 4 (counts do not depend on the angle; T(eps) does)",
                                                  "eps_T": EPS_T, "cz_seeds": list(seeds), "step_cz_timeout_s": opts.step_cz_timeout,
                                                  "dry_run": opts.dry_run}),
           "encoding": enc, "Lx": Lx, "variant": "compressed", "n_qubits": codec.n_qubits, "terms": rows, "steps": [srow]}
    checks = {"provenance": not prov["provenance_errors"], "step_logical_additive": srow["logical_additive"],
              "shares_sum_to_step": srow["shares_cx_total_matches_step"], "n_rows": len(rows) == len(seq),
              "all_rows_variant_compressed": all(r["variant"] == "compressed" for r in rows)
              and all(c["variant"] in ("compressed", None) for c in srow["circuits"])}
    out["summary"] = {"checks": checks, "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}
    return out


# --------------------------------------------------------------------------------------------- verify
def run_verify(enc, Lx, opts, prov):
    from skqd.krylov import references

    t0 = time.time()
    codec = get_codec(enc, Lx)
    M = ks.model(Lx)
    seq = term_sequence(Lx)
    if opts.dry_run:
        seq = seq[:1] + seq[1:2] + seq[-1:]
    points = list(POINTS.items())[: 1 if opts.dry_run else None]
    rows, worst, ident = [], 0.0, []
    for g2, m in points:
        theta = ks.reference(Lx, g2, 0)["dt"]
        for kind, index in seq:
            t1 = time.time()
            tc = build_c(enc, Lx, kind, index, theta, g2)
            if kind != "plaq":
                gen = terms.build_term(enc, Lx, kind, index, theta, g2, variant="general")
                ident.append({"g2": g2, "term": m3.term_name(kind, index), "identical_to_general": identical(tc, gen)})
                continue
            n_label = len(verify.local_cover(Lx, kind, index, (0, 2)))          # size of the old (label) cover, always the full one
            cols = verify.pattern_cover(codec, tc, Lx, kind, index, (0, 2), limit=4 if opts.dry_run else None)
            err = verify.term_error(codec, tc, Lx, kind, index, theta, g2, m, cols)
            worst = max(worst, err)
            rows.append({"g2": g2, "m": m, "theta": theta, "term": m3.term_name(kind, index), **_prov_meta(tc.meta), "n_columns": len(cols),
                         "n_label_cover": n_label, "error": err, "cx": counts.logical(tc.circuit)["cx"], "wall_s": round(time.time() - t1, 2)})
            print(f"[{enc} 2x{Lx}] verify g2={g2} {rows[-1]['term']:6s} cols {len(cols):5d} err {err:.2e}  cx {rows[-1]['cx']}  {rows[-1]['wall_s']} s", flush=True)
    step_rows = []
    kmax = KMAX if Lx <= 3 else 1
    for g2, m in points:
        for twoB in (0, 2):
            dt = ks.reference(Lx, g2, twoB)["dt"]
            refs = [int(r) for r in references(M.basis, twoB)]
            if opts.dry_run:
                refs, kmax = refs[:1], 1
            for k in range(1, kmax + 1):
                t1 = time.time()
                step = terms.build_step(enc, Lx, k * dt, g2, variant="compressed")
                err, per = verify.step_error(codec, step, Lx, refs, k * dt, g2, m)
                worst = max(worst, err)
                step_rows.append({"g2": g2, "m": m, "twoB": twoB, "k": k, "theta": k * dt, "references": refs, "error": err,
                                  "error_per_reference": per, "wall_s": round(time.time() - t1, 1)})
                print(f"[{enc} 2x{Lx}] verify step g2={g2} 2B={twoB} k={k} refs {len(refs)} err {err:.2e}  {step_rows[-1]['wall_s']} s", flush=True)
    checks = {"all_errors_within_tol": worst <= TOL_EXACT, "diag_hop_identical_to_general": all(r["identical_to_general"] for r in ident),
              "provenance": not prov["provenance_errors"]}
    return {"provenance": derive(prov, parameters={"encoding": enc, "Lx": Lx, "variant": "compressed", "points": {str(g): mm for g, mm in POINTS.items()},
                                                   "cover": m3.COVER if not opts.dry_run else "dry run: first 4 columns",
                                                   "theta_rule": "term: dt of B = 0 at each point; step: k dt of the sector at each point, k = 1..%d" % kmax,
                                                   "tol": TOL_EXACT, "dry_run": opts.dry_run}),
            "encoding": enc, "Lx": Lx, "variant": "compressed", "terms": rows, "identity_to_general": ident, "steps": step_rows,
            "summary": {"max_error": worst, "tol": TOL_EXACT, "checks": checks, "status": "PASS" if all(checks.values()) else "FAIL",
                        "wall_s": round(time.time() - t0, 1)}}


OUTER_REFUSAL = "instruction on outer wires"     # the text of fenc.terms.twelve.plaquette_archive's outer="none" refusal


def is_outer_wire_refusal(e: Exception) -> bool:
    """True iff `e` is the ValueError of an outer-wire instruction (any other ValueError, e.g. a missing archive entry, is a bug)."""
    return isinstance(e, ValueError) and OUTER_REFUSAL in str(e)


def run_f2005(Lx, opts, prov):
    """The three verdicts for r05-F2-005 on every plaquette (plan 003 step 4.2): none refused, zero wrong, gauss exact."""
    from fenc.terms import twelve

    t0 = time.time()
    codec = get_codec("twelve", Lx)
    nplaq = Lx - 1
    plaqs = range(1) if opts.dry_run else range(nplaq)
    points = list(POINTS.items())[: 1 if opts.dry_run else None]
    rows = []
    for g2, m in points:
        theta = ks.reference(Lx, g2, 0)["dt"]
        for P in plaqs:
            n_label = len(verify.local_cover(Lx, "plaq", P, (0, 2)))
            cols = verify.pattern_cover(codec, None, Lx, "plaq", P, (0, 2), limit=4 if opts.dry_run else None)          # twelve: tc is not used
            row = {"g2": g2, "m": m, "theta": theta, "term": f"plaq{P}", "entry": F2_ID, "n_columns": len(cols), "n_label_cover": n_label}
            try:
                twelve.plaquette_archive(Lx, P, theta, g2, m, entry_id=F2_ID, outer="none")
                row["none"] = {"refused": False}
            except ValueError as e:
                if not is_outer_wire_refusal(e):            # audit 003 N6: only the outer-wire refusal counts as "refused"
                    raise
                row["none"] = {"refused": True, "message": str(e)}
            for mode in ("zero", "gauss"):
                t1 = time.time()
                tc = twelve.plaquette_archive(Lx, P, theta, g2, m, entry_id=F2_ID, outer=mode)
                err = verify.term_error(codec, tc, Lx, "plaq", P, theta, g2, m, cols)
                row[mode] = {"error": err, "cx": counts.logical(tc.circuit)["cx"], "data_qubits": len(tc.qubits), "ancillas": tc.n_anc,
                             "wires": tc.circuit.num_qubits, "wall_s": round(time.time() - t1, 2)}
            row["gauss"]["read_qubits_appended"] = row["gauss"]["data_qubits"] - 12
            row["gauss"]["cx_minus_zero_cx"] = row["gauss"]["cx"] - row["zero"]["cx"]
            rows.append(row)
            print(f"[twelve 2x{Lx}] {F2_ID} g2={g2} plaq{P}: none refused {row['none']['refused']}  zero err {row['zero']['error']:.2e} cx {row['zero']['cx']}  "
                  f"gauss err {row['gauss']['error']:.2e} cx {row['gauss']['cx']}", flush=True)
    checks = {"none_refused_everywhere": all(r["none"]["refused"] for r in rows),
              # a dry run uses 4 columns that need not expose the missing outer reads: the check is only meaningful on the full cover
              "zero_wrong_by_at_least_1e-3": opts.dry_run or all(r["zero"]["error"] >= ZERO_MIN for r in rows),
              "gauss_exact": all(r["gauss"]["error"] <= TOL_EXACT for r in rows),
              "gauss_extra_cx_is_twice_the_extra_read_qubits_beyond_4": all(r["gauss"]["cx_minus_zero_cx"] == 2 * (r["gauss"]["read_qubits_appended"] - 4) for r in rows),
              "provenance": not prov["provenance_errors"]}
    return {"provenance": derive(prov, parameters={"encoding": "twelve", "Lx": Lx, "entry": F2_ID, "points": {str(g): mm for g, mm in POINTS.items()},
                                                   "cover": m3.COVER if not opts.dry_run else "dry run: first 4 columns",
                                                   "tol_exact": TOL_EXACT, "zero_min": ZERO_MIN, "dry_run": opts.dry_run,
                                                   "zero_check": "skipped (dry run)" if opts.dry_run else "enforced"}),
            "encoding": "twelve", "Lx": Lx, "entry": F2_ID, "rows": rows,
            "summary": {"max_error_gauss": max(r["gauss"]["error"] for r in rows), "min_error_zero": min(r["zero"]["error"] for r in rows),
                        "tol": TOL_EXACT, "checks": checks, "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}}


# --------------------------------------------------------------------------------------------- table
def _sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _variant_numbers(d, label="step"):
    """Step numbers of a counts JSON (step 3.9 or 4.6 format) with the shares by circuit kind."""
    s = next(x for x in d["steps"] if x["label"] == label)
    shares = {kd: {"cx": 0, "T_1e-6": 0} for kd in SHARE_KINDS}
    for c in s["circuits"]:
        sh = shares[_share_kind(c["kind"])]
        sh["cx"] += c["logical"]["cx"]
        sh["T_1e-6"] += c["T_1e-6"]
    tot = sum(v["cx"] for v in shares.values())
    for v in shares.values():
        v["cx_fraction"] = v["cx"] / tot if tot else None
    plaq = [t["logical"]["cx"] for t in d["terms"] if t["kind"] == "plaq"]
    return {"cx": s["logical_whole_step"]["cx"], "n_rot": s["logical_whole_step"]["n_rot"], "t_fixed": s["logical_whole_step"]["t_fixed"],
            "T_1e-6": s["T_1e-6"], "cz_median": s["cz"]["median"], "cz_mode": s["cz_mode"], "wires": s["wires"], "ancillas": s["ancillas"],
            "n_circuits": s["n_circuits"], "plaquette_cx_per_term": plaq, "shares": shares}


def run_table(selected, opts, prov):
    t0 = time.time()
    rows, sources, missing = [], [], []
    for enc, Lx in selected:
        cpath = opts.out / "counts" / f"compressed_{enc}_2x{Lx}.json"
        gpath = opts.general_dir / f"general_{enc}_2x{Lx}.json"
        row = {"encoding": enc, "Lx": Lx, "general": None, "compressed": None, "package_synthesis": None}
        for key, path in (("general", gpath), ("compressed", cpath)):
            if not path.is_file():
                missing.append(str(path))
                continue
            d = json.loads(path.read_text())
            row[key] = _variant_numbers(d)
            row[key]["source"] = str(path)
            sources.append({"path": str(path), "sha256": _sha(path), "git_commit": d["provenance"].get("git_commit"),
                            "git_dirty_study": d["provenance"].get("git_dirty_study")})
        if row["general"] and row["compressed"]:
            row["difference_general_minus_compressed"] = {k: row["general"][k] - row["compressed"][k] for k in ("cx", "n_rot", "t_fixed", "T_1e-6")}
        if enc == "spinnet" and not opts.dry_run:
            row["package_synthesis"] = m3.baseline_row(Lx)
        elif enc != "spinnet":
            row["package_synthesis_note"] = "the package synthesises the spin-network (DedupCodec) circuit only; no package baseline for this encoding"
        rows.append(row)
    checks = {"no_missing_sources": not missing, "provenance": not prov["provenance_errors"],
              "package_baseline_matches_enc_compare": all(r["package_synthesis"]["match"] is True for r in rows if r["package_synthesis"]
                                                          and r["package_synthesis"]["has_reference"])}
    out = {"provenance": derive(prov, parameters={"selected": [list(x) for x in selected], "general_dir": str(opts.general_dir),
                                                  "dry_run": opts.dry_run}),
           "rows": rows, "sources": sources, "missing_sources": missing,
           "summary": {"checks": checks, "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}}
    return out


# --------------------------------------------------------------------------------------------- main
def _only(s):
    try:
        enc, L = s.split(",")
        enc, L = enc.strip(), int(L)
    except ValueError:
        raise argparse.ArgumentTypeError(f"--only expects 'enc,L' (e.g. twelve,2), got {s!r}")
    if enc not in ENCS or L not in (2, 3, 4):
        raise argparse.ArgumentTypeError(f"--only {s!r}: enc in {ENCS}, L in (2, 3, 4)")
    return (enc, L)


def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", action="append", type=_only, help="restrict to one (encoding, lattice), e.g. --only twelve,2 (repeatable); default: all nine")
    ap.add_argument("--what", default="all", choices=["counts", "verify", "f2005", "table", "all"])
    ap.add_argument("--out", type=pathlib.Path, default=RESULTS, help="output root (counts/ and verify/ below it); default results/")
    ap.add_argument("--general-dir", type=pathlib.Path, default=RESULTS / "counts", help="where the step-3.9 general_<enc>_2x<L>.json files are read from")
    ap.add_argument("--step-cz-timeout", type=float, default=600.0, help="seconds per seed for the whole-step transpile (0 = skip)")
    ap.add_argument("--dry-run", action="store_true", help="tiny structural run: 3 terms, seed 7, first reference, k = 1, one point; needs --out != results/")
    return ap.parse_args(argv)


def _write(path, res):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        json.dump(m3._py(res), fh, indent=1)
    print(f"wrote {path}: {res['summary']['status']}  ({res['summary']['wall_s']} s)", flush=True)
    return 0 if res["summary"]["status"] == "PASS" else 1


def main(argv=None) -> int:
    opts = parse(argv)
    if opts.dry_run and opts.out.resolve() == RESULTS.resolve():
        raise SystemExit("--dry-run must not write into results/ (give --out)")
    selected = sorted(set(opts.only)) if opts.only else [(e, L) for L in (2, 3, 4) for e in ENCS]
    selected = sorted(selected, key=lambda t: (t[1], ENCS.index(t[0])))
    command = "python scripts/m4_counts.py " + " ".join(sys.argv[1:] if argv is None else argv)
    # provenance once, at the start, before any output is written
    prov = provenance(command=command, parameters={"selected": [list(x) for x in selected], "what": opts.what},
                      seeds={"cz_transpiler_seeds": list(CZ_SEEDS)}, files=[pathlib.Path(__file__)])
    status = 0
    for enc, Lx in selected:
        if opts.what in ("counts", "all"):
            status |= _write(opts.out / "counts" / f"compressed_{enc}_2x{Lx}.json", run_counts(enc, Lx, opts, prov))
        if opts.what in ("verify", "all"):
            status |= _write(opts.out / "verify" / f"compressed_{enc}_2x{Lx}.json", run_verify(enc, Lx, opts, prov))
        if opts.what in ("f2005", "all") and enc == "twelve":
            status |= _write(opts.out / "verify" / f"twelve_r05_F2_005_2x{Lx}.json", run_f2005(Lx, opts, prov))
    if opts.what in ("table", "all"):
        status |= _write(opts.out / "counts" / "table_variants.json", run_table(selected, opts, prov))
    return status


if __name__ == "__main__":
    sys.exit(main())
