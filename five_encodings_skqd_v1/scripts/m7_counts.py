#!/usr/bin/env python
"""Step 7.6 -- gate counts and exactness of variant "m7" (plan prompts/003 section 5 row 7.6; plan 004 sections 4, 5; METHODS sections 8, 14).

Variant "m7" = "compressed" with the hopping circuits, the LSH transcoder and the LSH diagonal replaced by the frozen programs of the compression
loop wherever they have fewer CX (`fenc.terms.m7`; the entry is `fenc.compress.archive.best(task)` unless `fenc.params.M7_PIN` pins one).
For each (encoding, lattice) the script writes
    <out>/counts/m7_<enc>_2x<L>.json    as step 4.6's compressed_<enc>_2x<L>.json (per term and per step: logical counts, ancillas, wires, T(1e-6), CZ all-to-all,
                                        shares), with, per term and per circuit of the step, the loop entry that supplied it (m7_entry, m7_program, m7_program_sha256,
                                        m7_all), whether it was adopted, the CX of the circuit of variant "compressed" it replaces, and a fallback record if the
                                        program fell back to ctx.baseline() (the production circuit is used then; never hidden)
    <out>/verify/m7_<enc>_2x<L>.json    EVERY term (diag, hop, plaq) on the PATTERN-COMPLETE cover (verify.pattern_cover; the diagonal: every code word of both sectors)
                                        at both parameter points, rows carry n_columns and n_label_cover; the step error for every reference of both sectors
                                        (k = 1..4 at 2x2 and 2x3, k = 1 at 2x4); status FAIL if any error exceeds TOL_EXACT
    <out>/compress/<task>.json          (--what compress) digest of compress/archive/<task>/: every entry (id, round, family, parent, valid, reason, error, key,
                                        metrics, program path and sha256, summary, discoveries, lattice-row count and cover), loop.json, the entry that variant
                                        m7 adopts, the archive's integrity check; with provenance
Nothing is typed by hand: every number is computed here or read from the archive.  Provenance is captured once at the start of the run.

  python scripts/m7_counts.py [--only twelve,2 --only lsh,3 ...] [--what counts|verify|compress|all] [--out DIR]
  python scripts/m7_counts.py --dry-run --out /tmp/x      # tiny structural run (never writes into results/)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import fenc  # noqa: E402,F401
import m3_counts as m3  # noqa: E402
import m4_counts as m4  # noqa: E402  (step_row, row helpers)
from fenc import counts, ks, terms, verify  # noqa: E402
from fenc.codecs import get_codec  # noqa: E402
from fenc.compress import archive as A  # noqa: E402
from fenc.compress import tasks as T  # noqa: E402
from fenc.params import CZ_SEEDS, KMAX, POINTS, TOL_EXACT  # noqa: E402
from fenc.paths import RESULTS  # noqa: E402
from fenc.provenance import derive, provenance  # noqa: E402
from fenc.terms import m7, term_sequence  # noqa: E402

EPS_T = m3.EPS_T
ENCS = m4.ENCS
VARIANT = "m7"
TASK_OF = {"twelve": ("twelve-hop",), "spinnet": ("spinnet-hop",), "lsh": ("lsh-transcoder", "lsh-diag", "spinnet-hop")}


def build_m7(enc, Lx, kind, index, theta, g2):
    return terms.build_term(enc, Lx, kind, index, theta, g2, variant=VARIANT)


def build_comp(enc, Lx, kind, index, theta, g2):
    return terms.build_term(enc, Lx, kind, index, theta, g2, variant="compressed")


def m7_fields(meta, cx_comp=None):
    """The loop-entry record of a term circuit (from meta["m7"], ["m7_all"], ["m7_fallback"], ["m7_detail"])."""
    mm = meta.get("m7")
    return {"m7_entry": mm["entry"] if mm else None, "m7_task": mm["task"] if mm else None, "m7_program": mm["program"] if mm else None,
            "m7_program_sha256": mm["program_sha256"] if mm else None, "m7_all": [f"{x['task']}/{x['entry']}" for x in meta.get("m7_all", [])],
            "m7_adopted": mm is not None, "cx_compressed": cx_comp, "m7_fallback": meta.get("m7_fallback")}


def _fallbacks(rows):
    out = []
    for r in rows:
        fb = r.get("m7_fallback")
        if fb:
            out.append({"term": r.get("term"), "record": fb})
    return out


# --------------------------------------------------------------------------------------------- counts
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
        tc = build_m7(enc, Lx, kind, index, theta, g2)
        cx_comp = counts.logical(build_comp(enc, Lx, kind, index, theta, g2).circuit)["cx"]
        row = {"term": m3.term_name(kind, index), "kind": kind, "index": index, "construction": tc.meta.get("construction"),
               **m4._prov_meta(tc.meta), **m7_fields(tc.meta, cx_comp), "logical": m3.logical_row(tc.circuit), "data_qubits": len(tc.qubits),
               "ancillas": tc.n_anc, "wires": tc.circuit.num_qubits, "T_1e-6": counts.t_count(tc.circuit, EPS_T), "cz_all_to_all": m3.cz_row(tc.circuit, seeds)}
        row["wall_s"] = round(time.time() - t1, 2)
        rows.append(row)
        print(f"[{enc} 2x{Lx}] {row['term']:6s} cx {row['logical']['cx']:5d} (compressed {cx_comp:5d}) entry {row['m7_entry']}  T {row['T_1e-6']:6d}  "
              f"cz {row['cz_all_to_all']['median']}  {row['wall_s']} s", flush=True)
    st = terms.build_step(enc, Lx, theta, g2, variant=VARIANT)
    st_comp = terms.build_step(enc, Lx, theta, g2, variant="compressed")
    srow = m4.step_row("step", st, codec, seeds, opts)
    for c, tc in zip(srow["circuits"], st):
        c.update(m7_fields(tc.meta))
        c["variant"] = tc.meta.get("variant")
    cx_comp_step = sum(counts.logical(tc.circuit)["cx"] for tc in st_comp)
    srow["cx_compressed_step"] = cx_comp_step
    print(f"[{enc} 2x{Lx}] step: cx {srow['logical_whole_step']['cx']} (compressed {cx_comp_step}) T {srow['T_1e-6']} cz {srow['cz']['median']} ({srow['cz_mode']})  "
          f"{srow['wall_s']} s", flush=True)
    fb = _fallbacks(rows) + _fallbacks(srow["circuits"])
    out = {"provenance": derive(prov, parameters={"encoding": enc, "Lx": Lx, "variant": VARIANT, "g2": g2, "m": POINTS[g2], "theta": theta,
                                                  "m7_entries": {t: (m7.entry(t) or {}).get("id") for t in TASK_OF[enc]},
                                                  "m7_pins": dict(fenc.params.M7_PIN),
                                                  "theta_rule": "dt of the B = 0 sector at g2 = 4 (counts do not depend on the angle; T(eps) does)",
                                                  "eps_T": EPS_T, "cz_seeds": list(seeds), "step_cz_timeout_s": opts.step_cz_timeout, "dry_run": opts.dry_run}),
           "encoding": enc, "Lx": Lx, "variant": VARIANT, "n_qubits": codec.n_qubits, "terms": rows, "steps": [srow]}
    checks = {"provenance": not prov["provenance_errors"], "step_logical_additive": srow["logical_additive"],
              "shares_sum_to_step": srow["shares_cx_total_matches_step"], "n_rows": len(rows) == len(seq),
              "all_rows_variant_m7": all(r["variant"] == "m7" for r in rows) and all(c["variant"] == "m7" for c in srow["circuits"]),
              "never_worse_than_compressed_per_term": all(r["logical"]["cx"] <= r["cx_compressed"] for r in rows),
              "never_worse_than_compressed_step": srow["logical_whole_step"]["cx"] <= cx_comp_step or opts.dry_run}
    out["summary"] = {"checks": checks, "n_fallbacks": len(fb), "fallbacks": fb,
                      "n_terms_adopted": sum(1 for r in rows if r["m7_adopted"]), "n_terms": len(rows),
                      "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}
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
    rows, worst = [], 0.0
    for g2, m in points:
        theta = ks.reference(Lx, g2, 0)["dt"]
        for kind, index in seq:
            t1 = time.time()
            tc = terms.build_term(enc, Lx, kind, index, theta, g2, m, variant=VARIANT)
            n_label = len(verify.local_cover(Lx, kind, index, (0, 2)))
            cols = verify.pattern_cover(codec, tc, Lx, kind, index, (0, 2), limit=4 if opts.dry_run else None)
            err = verify.term_error(codec, tc, Lx, kind, index, theta, g2, m, cols)
            worst = max(worst, err)
            rows.append({"g2": g2, "m": m, "theta": theta, "term": m3.term_name(kind, index), "kind": kind, **m4._prov_meta(tc.meta), **m7_fields(tc.meta),
                         "n_columns": len(cols), "n_label_cover": n_label, "error": err, "cx": counts.logical(tc.circuit)["cx"],
                         "wall_s": round(time.time() - t1, 2)})
            print(f"[{enc} 2x{Lx}] verify g2={g2} {rows[-1]['term']:6s} cols {len(cols):5d} err {err:.2e}  cx {rows[-1]['cx']}  entry {rows[-1]['m7_entry']}  "
                  f"{rows[-1]['wall_s']} s", flush=True)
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
                step = terms.build_step(enc, Lx, k * dt, g2, variant=VARIANT)
                err, per = verify.step_error(codec, step, Lx, refs, k * dt, g2, m)
                worst = max(worst, err)
                step_rows.append({"g2": g2, "m": m, "twoB": twoB, "k": k, "theta": k * dt, "references": refs, "error": err,
                                  "error_per_reference": per, "wall_s": round(time.time() - t1, 1)})
                print(f"[{enc} 2x{Lx}] verify step g2={g2} 2B={twoB} k={k} refs {len(refs)} err {err:.2e}  {step_rows[-1]['wall_s']} s", flush=True)
    fb = _fallbacks(rows)
    checks = {"all_errors_within_tol": worst <= TOL_EXACT, "every_term_verified": len(rows) == len(seq) * len(points),
              "all_rows_variant_m7": all(r["variant"] == "m7" for r in rows), "provenance": not prov["provenance_errors"]}
    return {"provenance": derive(prov, parameters={"encoding": enc, "Lx": Lx, "variant": VARIANT, "points": {str(g): mm for g, mm in POINTS.items()},
                                                   "cover": m3.COVER if not opts.dry_run else "dry run: first 4 columns",
                                                   "terms_verified": "every term (diag, hop, plaq); the diagonal on every code word of both sectors",
                                                   "m7_entries": {t: (m7.entry(t) or {}).get("id") for t in TASK_OF[enc]},
                                                   "theta_rule": "term: dt of B = 0 at each point; step: k dt of the sector at each point, k = 1..%d" % kmax,
                                                   "tol": TOL_EXACT, "dry_run": opts.dry_run}),
            "encoding": enc, "Lx": Lx, "variant": VARIANT, "terms": rows, "steps": step_rows,
            "summary": {"max_error": worst, "tol": TOL_EXACT, "checks": checks, "n_fallbacks": len(fb), "fallbacks": fb,
                        "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}}


# --------------------------------------------------------------------------------------------- compress digest
def run_compress(task_id, opts, prov):
    t0 = time.time()
    ents = A.entries(task_id)
    loop_f = A.archive_dir(task_id) / "loop.json"
    loop = json.loads(loop_f.read_text()) if loop_f.is_file() else None
    problems = A.check(task_id)
    rows = []
    for e in ents:
        lat = e.get("lattice") or []
        rows.append({"id": e["id"], "round": e["round"], "family": e["family"], "parent": e["parent"], "valid": e["valid"], "reason": e["reason"],
                     "message": e.get("message", ""), "error": e["error"], "key": e["key"], "metrics": e["metrics"], "program": e["program"],
                     "program_sha256": e["program_sha256"], "summary": e["summary"], "discoveries": e["discoveries"], "mode": e["mode"],
                     "n_lattice_rows": len(lat), "lattice_cover": sorted({r.get("cover") for r in lat}),
                     "lattice_max_error": max([r["error"] for r in lat if r.get("error") is not None], default=None)})
    best = A.best(task_id)
    adopted = m7.entry(task_id)
    valid_rows = [r for r in rows if r["valid"]]
    checks = {"archive_consistent": not problems, "provenance": not prov["provenance_errors"], "has_entries": bool(rows),
              "valid_entries_have_lattice_rows_on_the_pattern_cover":
                  all(r["lattice_cover"] == ["pattern"] for r in valid_rows if r["n_lattice_rows"]) and all(r["n_lattice_rows"] for r in valid_rows),
              "adopted_entry_is_the_archive_best_or_pinned": adopted is None or fenc.params.M7_PIN.get(task_id) is not None or adopted["id"] == best["id"]}
    return {"provenance": derive(prov, parameters={"task": task_id, "archive": f"compress/archive/{task_id}", "m7_pin": fenc.params.M7_PIN.get(task_id)}),
            "task": task_id, "encoding": T.get(task_id).encoding, "loop": loop, "archive_problems": problems,
            "best": None if best is None else {"id": best["id"], "key": best["key"], "family": best["family"]},
            "adopted": None if adopted is None else {"id": adopted["id"], "key": adopted["key"], "program": adopted["program"],
                                                     "program_sha256": adopted["program_sha256"], "family": adopted["family"]},
            "entries": rows,
            "summary": {"n_entries": len(rows), "n_valid": len(valid_rows), "checks": checks, "status": "PASS" if all(checks.values()) else "FAIL",
                        "wall_s": round(time.time() - t0, 1)}}


# --------------------------------------------------------------------------------------------- main
def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", action="append", type=m4._only, help="restrict to one (encoding, lattice), e.g. --only twelve,2 (repeatable); default: all nine")
    ap.add_argument("--what", default="all", choices=["counts", "verify", "compress", "all"])
    ap.add_argument("--out", type=pathlib.Path, default=RESULTS, help="output root (counts/, verify/, compress/ below it); default results/")
    ap.add_argument("--step-cz-timeout", type=float, default=600.0, help="seconds per seed for the whole-step transpile (0 = skip)")
    ap.add_argument("--dry-run", action="store_true", help="tiny structural run: 3 terms, seed 7, first reference, k = 1, one point; needs --out != results/")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    opts = parse(argv)
    if opts.dry_run and opts.out.resolve() == RESULTS.resolve():
        raise SystemExit("--dry-run must not write into results/ (give --out)")
    selected = sorted(set(opts.only)) if opts.only else [(e, L) for L in (2, 3, 4) for e in ENCS]
    selected = sorted(selected, key=lambda t: (t[1], ENCS.index(t[0])))
    command = "python scripts/m7_counts.py " + " ".join(sys.argv[1:] if argv is None else argv)
    prov = provenance(command=command, parameters={"selected": [list(x) for x in selected], "what": opts.what},
                      seeds={"cz_transpiler_seeds": list(CZ_SEEDS)}, files=[pathlib.Path(__file__)])
    status = 0
    for enc, Lx in selected:
        if opts.what in ("counts", "all"):
            status |= m4._write(opts.out / "counts" / f"m7_{enc}_2x{Lx}.json", run_counts(enc, Lx, opts, prov))
        if opts.what in ("verify", "all"):
            status |= m4._write(opts.out / "verify" / f"m7_{enc}_2x{Lx}.json", run_verify(enc, Lx, opts, prov))
    if opts.what in ("compress", "all"):
        for task_id in T.TASKS:
            if opts.only and not any(task_id in TASK_OF[e] for e, _ in selected):
                continue
            status |= m4._write(opts.out / "compress" / f"{task_id}.json", run_compress(task_id, opts, prov))
    return status


if __name__ == "__main__":
    sys.exit(main())
