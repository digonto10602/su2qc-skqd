#!/usr/bin/env python
"""Step 5.5 -- noiseless SKQD records of the three encodings (plan prompts/003 section 5, M5; METHODS section 11).

A JOB is one (encoding, lattice, point g^2): for every sector 2B in {0, 2} (B = 0, 1), every shot value of `fenc.params.SHOTS` and
every seed of `fenc.params.SEEDS` one `fenc.skqd_run.run_cell` record with its wall time.

  python scripts/m5_skqd.py --enc E --lattice L --g2 G [--sector B ...] [--shots N ...] [--seeds S ...] [--out DIR]
                            [--time-limit-s T]
      -> <out>/skqd/<enc>_2x<L>_g<g2>.json                      (all sectors, shots and seeds: the whole job)
         <out>/skqd/<enc>_2x<L>_g<g2>_B0_s1000-3000.json       (a restricted run: a PART of the job; the name lists every restriction)
      Parts are mergeable: the summary reads every file of <out>/skqd/ and merges the records by (enc, L, g2, 2B, shots, seed).
      The file is rewritten after every record (status "PARTIAL" until the run ends), so a killed job loses at most one record.
      --time-limit-s: no new record is started after that many seconds of the run; the records not run are listed under
      "not_run" with the measured reason (never dropped silently).  A record that raises is listed under "failures" (with the
      exception) and the exit code is 1.

  python scripts/m5_skqd.py --what summary [--out DIR]
      -> <out>/skqd/summary.json from every record file in <out>/skqd/: per cell (enc, L, g2, 2B) and shots the mean / min / max
         over seeds of error, size and recall, the first grid value whose maximum error over seeds is <= 1e-2 and <= 1e-3, and the
         machine checks of plan 003 step 5.5 (1620 records present or missing ones listed with a measured reason; every record
         variational_ok with zero rejected shots; spinnet and lsh indices_sha256 equal record by record; all three equal at 2x2;
         duplicates consistent; provenance clean) and a status: PASS / INCOMPLETE (records missing, each with a measured reason,
         everything present is correct) / FAIL.

Nothing is written outside --out.  Provenance (including the thread settings) is captured once at the start of the run
(fenc.provenance.provenance + derive).  Reproducible runs need OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1 (METHODS 11).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
import traceback

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))

import fenc  # noqa: E402,F401
from fenc.params import ENCODINGS, LATTICES, POINTS, SECTORS, SEEDS, SHOTS  # noqa: E402
from fenc.paths import RESULTS  # noqa: E402
from fenc.provenance import derive, provenance  # noqa: E402

ERR_LEVELS = (1e-2, 1e-3)
SUMMARY = "summary.json"


# --------------------------------------------------------------------------------------------------------------- names
def gtag(g2) -> str:
    return f"g{float(g2):g}"


def job_name(enc, Lx, g2, sectors=None, shots=None, seeds=None) -> str:
    """File stem of a job (all sectors, shots, seeds) or of a part (a restriction tag for every restricted axis)."""
    stem = f"{enc}_2x{int(Lx)}_{gtag(g2)}"
    if sectors is not None and tuple(sectors) != tuple(SECTORS):
        stem += "_B" + "-".join(str(t // 2) for t in sectors)
    if shots is not None and tuple(shots) != tuple(SHOTS):
        stem += "_s" + "-".join(str(s) for s in shots)
    if seeds is not None and tuple(seeds) != tuple(SEEDS):
        stem += "_r" + "-".join(str(s) for s in seeds)
    return stem


def key_of(r: dict):
    return (r["name"], int(r["Lx"]), float(r["g2"]), int(r["twoB"]), int(r["shots"]), int(r["seed"]))


def expected_keys(encs=ENCODINGS, lattices=LATTICES, points=None, sectors=SECTORS, shots=SHOTS, seeds=SEEDS):
    points = tuple(POINTS) if points is None else points
    return [(e, L, float(g), t, n, s) for e in encs for L in lattices for g in points for t in sectors for n in shots for s in seeds]


# ------------------------------------------------------------------------------------------------------------------ run
def _write(path: pathlib.Path, doc: dict) -> None:
    tmp = path.with_suffix(".json.tmp")
    with open(tmp, "w") as fh:
        json.dump(doc, fh, indent=1)
    os.replace(tmp, path)


def run_job(opts, argv_text: str) -> int:
    from fenc import skqd_run

    enc, Lx, g2 = opts.enc, int(opts.lattice), float(opts.g2)
    sectors = tuple(2 * b for b in opts.sector) if opts.sector else tuple(SECTORS)
    shots = tuple(opts.shots) if opts.shots else tuple(SHOTS)
    seeds = tuple(opts.seeds) if opts.seeds else tuple(SEEDS)
    stem = job_name(enc, Lx, g2, sectors, shots, seeds)
    out_dir = pathlib.Path(opts.out) / "skqd"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{stem}.json"
    t0 = time.time()
    prov0 = provenance(command=argv_text, seeds=list(seeds), files=[pathlib.Path(__file__)],
                       parameters={"encoding": enc, "Lx": Lx, "g2": g2, "sectors_twoB": list(sectors), "shots": list(shots),
                                   "seeds": list(seeds), "time_limit_s": opts.time_limit_s, "part": stem != job_name(enc, Lx, g2)})
    records, failures, not_run = [], [], []
    todo = [(t, n, s) for t in sectors for n in shots for s in seeds]
    limit_hit = False

    def dump(status):
        _write(path, {"provenance": derive(prov0), "job": {"encoding": enc, "lattice": f"2x{Lx}", "Lx": Lx, "g2": g2,
                                                           "sectors_twoB": list(sectors), "shots": list(shots), "seeds": list(seeds)},
                      "records": records, "failures": failures, "not_run": not_run, "status": status,
                      "n_expected": len(todo), "wall_s_total": round(time.time() - t0, 2)})

    dump("PARTIAL")
    for i, (t, n, s) in enumerate(todo):
        if opts.time_limit_s is not None and time.time() - t0 > opts.time_limit_s:
            limit_hit = True
            not_run = [{"twoB": tt, "shots": nn, "seed": ss,
                        "reason": f"time limit {opts.time_limit_s} s of the run reached after {round(time.time() - t0, 1)} s"}
                       for tt, nn, ss in todo[i:]]
            break
        tc = time.time()
        try:
            r = skqd_run.run_cell(enc, Lx, g2, t, n, s)
        except Exception as e:                                       # listed, never swallowed: status FAIL and exit code 1
            failures.append({"twoB": t, "shots": n, "seed": s, "reason": f"{type(e).__name__}: {e}",
                             "traceback": traceback.format_exc(limit=6), "wall_s": round(time.time() - tc, 2)})
            print(f"[{stem}] 2B={t} shots={n} seed={s}: FAILED {type(e).__name__}: {e}", flush=True)
        else:
            r["wall_s"] = round(time.time() - tc, 3)
            records.append(r)
            print(f"[{stem}] 2B={t} shots={n} seed={s}: |B|={r['size']} route={r['route']} error={r['error']:.3e} "
                  f"recall={r['recall']:.4f} [{r['wall_s']} s]", flush=True)
        dump("PARTIAL")
    status = "FAIL" if failures else ("INCOMPLETE" if limit_hit else ("FAIL" if prov0["provenance_errors"] else "DONE"))
    dump(status)
    print(f"wrote {path}: {status} ({len(records)} records, {len(failures)} failures, {len(not_run)} not run, "
          f"{round(time.time() - t0, 1)} s)", flush=True)
    return 0 if status == "DONE" else 1


# ------------------------------------------------------------------------------------------------------------------ summary
def _stats(vals):
    return {"mean": sum(vals) / len(vals), "min": min(vals), "max": max(vals)}


def load_records(skqd_dir: pathlib.Path):
    """(records {key: record}, files [info], duplicates [key], conflicts [key], reasons {key: reason}) of every record file."""
    recs, files, dups, conflicts, reasons = {}, [], [], [], {}
    for f in sorted(skqd_dir.glob("*_2x*_g*.json")):
        if f.name == SUMMARY:
            continue
        d = json.load(open(f))
        p = d["provenance"]
        files.append({"file": f.name, "status": d["status"], "n_records": len(d["records"]), "n_failures": len(d["failures"]),
                      "n_not_run": len(d["not_run"]), "git_commit": p["git_commit"], "git_dirty_study": p["git_dirty_study"],
                      "provenance_errors": p["provenance_errors"], "threads": p.get("threads"), "wall_s_total": d["wall_s_total"]})
        job = d["job"]
        for r in d["records"]:
            k = key_of(r)
            if k in recs:
                dups.append(k)
                if recs[k]["indices_sha256"] != r["indices_sha256"] or recs[k]["ER"] != r["ER"]:
                    conflicts.append(k)
                continue
            recs[k] = r
        for kind in ("failures", "not_run"):
            for x in d[kind]:
                reasons[(job["encoding"], int(job["Lx"]), float(job["g2"]), int(x["twoB"]), int(x["shots"]), int(x["seed"]))] = \
                    f"{kind}: {x['reason']}"
    return recs, files, dups, conflicts, reasons


def summarise(skqd_dir: pathlib.Path) -> dict:
    recs, files, dups, conflicts, reasons = load_records(skqd_dir)
    expected = expected_keys()
    missing = [k for k in expected if k not in recs]
    unexpected = sorted(k for k in recs if k not in set(expected))
    missing_rows = [{"encoding": k[0], "Lx": k[1], "g2": k[2], "twoB": k[3], "shots": k[4], "seed": k[5],
                     "reason": reasons.get(k, "no record and no failure / time-limit entry")} for k in missing]
    unexplained = [m for m in missing_rows if m["reason"].startswith("no record")]

    cells = {}
    for (e, L, g, t, n, s), r in sorted(recs.items()):
        c = cells.setdefault(f"{e}|2x{L}|g2={g:g}|2B={t}", {"encoding": e, "lattice": f"2x{L}", "g2": g, "twoB": t, "shots": {}})
        c["shots"].setdefault(n, []).append(r)
    cell_out = {}
    for name, c in cells.items():
        per, first = {}, {f"{lv:g}": None for lv in ERR_LEVELS}
        for n in SHOTS:
            rs = c["shots"].get(n)
            if not rs:
                continue
            per[str(n)] = {"n_seeds": len(rs), "error": _stats([r["error"] for r in rs]), "size": _stats([r["size"] for r in rs]),
                           "recall": _stats([r["recall"] for r in rs]), "wall_s_mean": sum(r["wall_s"] for r in rs) / len(rs)}
            for lv in ERR_LEVELS:
                if first[f"{lv:g}"] is None and len(rs) == len(SEEDS) and max(r["error"] for r in rs) <= lv:
                    first[f"{lv:g}"] = n
        cell_out[name] = {"encoding": c["encoding"], "lattice": c["lattice"], "g2": c["g2"], "twoB": c["twoB"], "per_shots": per,
                          "first_shots_max_error_le": first}

    allr = list(recs.values())
    bad_var = [key_of(r) for r in allr if r["variational_ok"] is not True]
    bad_rej = [key_of(r) for r in allr if sum(r["rejected"].values()) != 0 or r["accepted"] != r["shots_total"]]
    cmp_unit = [(k, recs[("spinnet",) + k[1:]], recs[("lsh",) + k[1:]]) for k in recs if k[0] == "spinnet" and ("lsh",) + k[1:] in recs]
    unit_bad = [k for k, a, b in cmp_unit if a["indices_sha256"] != b["indices_sha256"]]
    two = [k for k in recs if k[0] == "twelve" and k[1] == 2 and ("spinnet",) + k[1:] in recs and ("lsh",) + k[1:] in recs]
    two_bad = [k for k in two if not (recs[k]["indices_sha256"] == recs[("spinnet",) + k[1:]]["indices_sha256"]
                                      == recs[("lsh",) + k[1:]]["indices_sha256"])]
    dirty = [f["file"] for f in files if f["git_dirty_study"] or f["provenance_errors"]]
    commits = sorted({f["git_commit"] for f in files})
    checks = {
        "records_expected": len(expected), "records_present": len(expected) - len(missing), "records_missing": len(missing),
        "all_present": not missing, "missing_have_measured_reasons": not unexplained,
        "no_unexpected_records": not unexpected,
        "every_record_variational_ok": not bad_var, "zero_rejected_shots_everywhere": not bad_rej,
        "spinnet_lsh_indices_sha256_equal": not unit_bad, "n_spinnet_lsh_pairs_compared": len(cmp_unit),
        "twelve_spinnet_lsh_equal_at_2x2": not two_bad, "n_2x2_triples_compared": len(two),
        "duplicates_consistent": not conflicts, "provenance_clean": not dirty, "single_git_commit": len(commits) <= 1,
        "no_failed_or_partial_files": all(f["status"] in ("DONE", "INCOMPLETE") for f in files),
    }
    correct = all(v for k, v in checks.items() if isinstance(v, bool) and k not in ("all_present",))
    status = "PASS" if (correct and checks["all_present"]) else ("INCOMPLETE" if correct else "FAIL")
    return {"cells": cell_out, "checks": checks,
            "failed": {"not_variational_ok": bad_var, "rejected_shots": bad_rej, "unit_codec_sha_mismatch": unit_bad,
                       "two_by_two_mismatch": two_bad, "duplicate_conflicts": conflicts, "unexpected_records": unexpected,
                       "dirty_or_error_files": dirty},
            "missing": missing_rows, "duplicates": len(dups), "files": files, "git_commits": commits, "status": status,
            "grid": {"encodings": list(ENCODINGS), "lattices": list(LATTICES), "points": list(POINTS), "sectors_twoB": list(SECTORS),
                     "shots": list(SHOTS), "seeds": list(SEEDS), "error_levels": list(ERR_LEVELS)}}


def run_summary(opts, argv_text: str) -> int:
    skqd_dir = pathlib.Path(opts.out) / "skqd"
    if not skqd_dir.is_dir():
        raise SystemExit(f"{skqd_dir} does not exist")
    prov0 = provenance(command=argv_text, parameters={"what": "summary", "dir": str(skqd_dir)}, seeds=list(SEEDS),
                       files=[pathlib.Path(__file__)])
    doc = summarise(skqd_dir)
    doc["provenance"] = prov0
    if prov0["provenance_errors"]:
        doc["status"] = "FAIL"
    _write(skqd_dir / SUMMARY, doc)
    c = doc["checks"]
    print(f"wrote {skqd_dir / SUMMARY}: {doc['status']}  records {c['records_present']}/{c['records_expected']}, "
          f"variational_ok {c['every_record_variational_ok']}, zero rejected {c['zero_rejected_shots_everywhere']}, "
          f"spinnet=lsh {c['spinnet_lsh_indices_sha256_equal']} ({c['n_spinnet_lsh_pairs_compared']} pairs), "
          f"2x2 triples {c['twelve_spinnet_lsh_equal_at_2x2']} ({c['n_2x2_triples_compared']})", flush=True)
    return 0 if doc["status"] == "PASS" else 1


# ------------------------------------------------------------------------------------------------------------------ CLI
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--what", choices=["run", "summary"], default="run")
    ap.add_argument("--enc", choices=list(ENCODINGS))
    ap.add_argument("--lattice", type=int, choices=list(LATTICES))
    ap.add_argument("--g2", type=float, choices=list(POINTS), help="coupling point (the mass is the study's: fenc.params.POINTS)")
    ap.add_argument("--sector", type=int, nargs="+", choices=[t // 2 for t in SECTORS], help="B values (default: all)")
    ap.add_argument("--shots", type=int, nargs="+", help="shots per circuit (default: fenc.params.SHOTS)")
    ap.add_argument("--seeds", type=int, nargs="+", help="seeds (default: fenc.params.SEEDS)")
    ap.add_argument("--out", type=pathlib.Path, default=RESULTS, help="output root (skqd/ below it); default results/ of the study")
    ap.add_argument("--time-limit-s", type=float, default=None, help="start no new record after this many seconds; list the rest")
    return ap


def main(argv=None) -> int:
    ap = build_parser()
    opts = ap.parse_args([] if argv is None else argv)
    text = "python scripts/m5_skqd.py" + ("" if argv is None else "".join(" " + a for a in argv))
    if opts.what == "summary":
        return run_summary(opts, text)
    for need in ("enc", "lattice", "g2"):
        if getattr(opts, need) is None:
            ap.error(f"--{need} is required for --what run")
    return run_job(opts, text)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
