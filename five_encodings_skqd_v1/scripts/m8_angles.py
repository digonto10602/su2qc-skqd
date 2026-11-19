#!/usr/bin/env python
"""Step 8.4 -- T(1e-6) at several rotation angles (results/angles/) and the re-evaluation of the 48 archive entries (results/rerank/)
(plan prompts/005 sections 3, 4, 5 row 8.4; METHODS sections 9 and 14; owner decisions of 2026-11-19 on Q10 and audit 006 N5).

  angles:  for one (encoding, lattice, variant): the step and every term counted at the 21 angle points of `fenc.angles.points(Lx)`, with the source of
           every circuit (`fenc.angles.classify`: "uncompressed" iff the circuit equals the circuit of variant "general" gate for gate).  general and
           compressed: all points in one process; m7: ONE FRESH INTERPRETER PER POINT (PYTHONHASHSEED=0; plan 005 D26) that builds the step and then
           the terms.  -> <out>/angles/<variant>_<enc>_2x<L>.json
  rerank:  one archive entry (one job): its program rebuilt at the points of the task in a fresh worker under the vendored audit guard, with
           `ctx.baseline` counted (`fenc.compress.rerank`).  -> <out>/rerank_parts/<task>/<entry>.json
           Without --entry: the four-element merge of the task -- every entry of the archive, read from its part (a missing part is computed), the
           multi-angle key' (CX, sum of T over the points, depth, wires), both rankings, the adopted entry's rank and the entries that dominate it.
           Parts that are dirty or from another commit than the merge are refused.  -> <out>/rerank/<task>.json
Everything is computed here or read from the archive; nothing is typed by hand.  Provenance is captured once at the start of the run.
The file formats are the contract of tests/acceptance/m8/test_m8_results.py (docstring).  results/rerank_parts/ is not committed.

  python scripts/m8_angles.py --what angles --only twelve,2 --variant m7 [--out DIR]
  python scripts/m8_angles.py --what rerank --task spinnet-hop --entry r05-F4-005 [--jobs N] [--out DIR]
  python scripts/m8_angles.py --what rerank --task spinnet-hop [--out DIR]
  python scripts/m8_angles.py --dry-run --out /tmp/x      # tiny structural run (never writes into results/)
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
import m4_counts as m4  # noqa: E402  (_only, _write)
from fenc import angles, params  # noqa: E402
from fenc.compress import archive as A  # noqa: E402
from fenc.compress import rerank  # noqa: E402
from fenc.compress import tasks as T  # noqa: E402
from fenc.paths import RESULTS  # noqa: E402
from fenc.provenance import derive, provenance  # noqa: E402

ENCS = m4.ENCS
VARIANTS = params.VARIANTS
SUMS = ("cx", "n_rot", "t_fixed", "T")
KEY_POINT = "gen:0.37"
PROTOCOL = {"general": "all points in one process", "compressed": "all points in one process",
            "m7": "one fresh interpreter per point (PYTHONHASHSEED=0) that builds the step first and then the terms"}
DRY_TASK = "lsh-transcoder"


class PartError(Exception):
    """A part file of a rerank merge that must not be merged (dirty, from another commit, of another entry or other points)."""


# --------------------------------------------------------------------------------------------- angles
def _label(x):
    return (x["term"], x["source"], x["parts"], x["why"], x["fallback"])


def _src(rows):
    return [{"term": x["term"], "source": x["source"], "parts": x["parts"], "why": x["why"], "fallback": x["fallback"], "cx": x["cx"]} for x in rows]


def run_angles(enc, Lx, variant, opts, prov):
    t0 = time.time()
    pts = angles.points(Lx)
    if opts.dry_run:                                   # first two generic points and the counting point
        pts = [p for p in pts if p["id"] in (KEY_POINT, "gen:-0.91", angles.COUNTING_POINT)]
    isolated = variant == "m7"
    rows = []
    for p in pts:
        t1 = time.time()
        cp = angles.count_point(enc, Lx, variant, p["theta"], p["g2"], p["m"], isolated=isolated)
        rows.append({"point": p["id"], "step": cp["step"], "circuits": cp["circuits"], "terms": cp["terms"]})
        print(f"[{variant} {enc} 2x{Lx}] {p['id']:22s} theta {p['theta']:+.6f}  cx {cp['step']['cx']:6d}  T {cp['step']['T']:7d}  "
              f"{cp['step']['n_circuits']} circuits  {time.time() - t1:.1f} s", flush=True)
    counting = {r["point"]: r for r in rows}[angles.COUNTING_POINT]
    T_all = [r["step"]["T"] for r in rows]
    T_prod = [r["step"]["T"] for r, p in zip(rows, pts) if p["origin"] == "production"]
    names = [x["term"] for x in rows[0]["terms"]]
    term_stats = []
    for i, name in enumerate(names):
        tt = [r["terms"][i]["T"] for r in rows]
        term_stats.append({"term": name, "cx": rows[0]["terms"][i]["cx"], "T_min": min(tt), "T_max": max(tt), "T_sum": sum(tt), "T_mean": sum(tt) / len(tt)})
    const = all([_label(x) for x in r["terms"]] == [_label(x) for x in counting["terms"]]
                and [_label(x) for x in r["circuits"]] == [_label(x) for x in counting["circuits"]] for r in rows)
    circ = _src(counting["circuits"])
    sources = {"terms": _src(counting["terms"]), "circuits": circ, "constant_over_points": const, "n_circuits": len(circ),
               "n_uncompressed_circuits": sum(1 for x in circ if x["source"] == "uncompressed"), "cx_step": sum(x["cx"] for x in circ),
               "cx_uncompressed": sum(x["cx"] for x in circ if x["source"] == "uncompressed"),
               "n_fallbacks": sum(1 for x in circ if x["fallback"]) + sum(1 for x in counting["terms"] if x["fallback"])}

    def constant(key):
        """`key` of the step, of every circuit of the step and of every term is the same at every point."""
        return (len({r["step"][key] for r in rows}) == 1 and len({tuple(x[key] for x in r["circuits"]) for r in rows}) == 1
                and len({tuple(x[key] for x in r["terms"]) for r in rows}) == 1)

    checks = {
        "cx_constant_over_points": constant("cx"),
        "n_rot_constant_over_points": constant("n_rot"),
        "sources_constant_over_points": const,
        "step_is_sum_of_circuits": all(r["step"] == {**{k: sum(x[k] for x in r["circuits"]) for k in SUMS}, "n_circuits": len(r["circuits"])} for r in rows),
        "provenance": not prov["provenance_errors"],
        # a production file is made on a clean tree (the same condition as `parts_from_one_clean_commit` of the rerank merge); a dry run may be dirty
        "clean_tree": opts.dry_run or (prov["git_dirty_study"] is False and prov["git_dirty_package_src"] is False),
    }
    doc = {"provenance": derive(prov, parameters={"encoding": enc, "Lx": Lx, "variant": variant, "eps_T": angles.EPS_T, "n_points": len(pts),
                                                  "isolated": isolated, "m7_pins": dict(params.M7_PIN), "dry_run": opts.dry_run}),
           "encoding": enc, "Lx": Lx, "variant": variant, "eps_T": angles.EPS_T, "protocol": PROTOCOL[variant], "points": pts, "rows": rows,
           "stats": {"step": {"cx": rows[0]["step"]["cx"], "T_min": min(T_all), "T_max": max(T_all), "T_sum": sum(T_all), "n_points": len(T_all),
                              "T_mean": sum(T_all) / len(T_all), "T_mean_production": sum(T_prod) / len(T_prod) if T_prod else None,
                              "T_counting_point": counting["step"]["T"]},
                     "terms": term_stats},
           "sources": sources,
           "summary": {"checks": checks, "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}}
    return doc


# --------------------------------------------------------------------------------------------- rerank
def _entry_points(task_id, opts):
    """The explicit point list of a dry run (first two generic points); None = the task's own points per case."""
    if not opts.dry_run:
        return None
    return [p for p in angles.points(2) if p["id"] in (KEY_POINT, "gen:-0.91")]


def run_entry(task_id, entry_id, opts, prov):
    """One archive entry rebuilt at the points of the task -> the part file (the `entries` element of the merged file, with its own summary)."""
    t0 = time.time()
    task = T.get(task_id)
    arch = {e["id"]: e for e in A.entries(task_id)}
    if entry_id not in arch:
        raise SystemExit(f"no archive entry {task_id}/{entry_id}")
    e = arch[entry_id]
    rows = rerank.entry_rows(task_id, entry_id, points=_entry_points(task_id, opts), jobs=opts.jobs)
    stat = rerank.statistic(rows, task.aggregate)
    at_key = {r["case"]: r for r in rows if r["point"] == KEY_POINT}
    reproduces = bool(e["cases"]) and all(c["key"] in at_key and (at_key[c["key"]]["cx"], at_key[c["key"]]["T"], at_key[c["key"]]["depth"],
                                                                  at_key[c["key"]]["qubits"]) == (c["cx"], c["t_eps"], c["depth"], c["qubits"])
                                          for c in e["cases"])
    entry = {"id": e["id"], "round": e["round"], "family": e["family"], "program": e["program"], "program_sha256": e["program_sha256"],
             "key_single": e["key"], "rows": rows, "reproduces_archive": reproduces, **stat}
    ids = [r["point"] for r in rows if r["case"] == rows[0]["case"]]
    checks = {"reproduces_archive": reproduces, "cx_is_the_same_at_every_point": True,        # statistic() raised otherwise
              "provenance": not prov["provenance_errors"]}
    print(f"[{task_id}/{entry_id}] {len(rows)} builds, {len(ids)} points: key' {stat['key_multi']}  T {stat['T_min']}..{stat['T_max']}  "
          f"baseline calls in {stat['baseline_builds']} builds, baseline circuit in {stat['baseline_same_builds']}  reproduces archive {reproduces}", flush=True)
    return {"provenance": derive(prov, parameters={"task": task_id, "entry": entry_id, "jobs": opts.jobs, "isolate_builds": list(rerank.ISOLATE_BUILDS),
                                                   "dry_run": opts.dry_run}),
            "task": task_id, "entry": entry, "points": ids,
            "summary": {"checks": checks, "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}}


def _part_path(out, task_id, entry_id):
    return out / "rerank_parts" / task_id / f"{entry_id}.json"


def read_part(path, task_id, entry, prov, allow_dirty=False):
    """A part file, or PartError: dirty tree (unless `allow_dirty`: dry runs), provenance errors, another commit than this run, another task / entry /
    program, status not PASS."""
    d = json.loads(pathlib.Path(path).read_text())
    p = d["provenance"]
    tag = f"part {path}"
    if p["provenance_errors"] or (not allow_dirty and (p["git_dirty_study"] is not False or p["git_dirty_package_src"] is not False)):
        raise PartError(f"{tag} was made on a dirty tree or with provenance errors (git_dirty_study {p['git_dirty_study']}, "
                        f"git_dirty_package_src {p['git_dirty_package_src']}, errors {p['provenance_errors']})")
    if p["git_commit"] != prov["git_commit"]:
        raise PartError(f"{tag} is from commit {p['git_commit']}, this run is on {prov['git_commit']}")
    if d["task"] != task_id or d["entry"]["id"] != entry["id"] or d["entry"]["program_sha256"] != entry["program_sha256"]:
        raise PartError(f"{tag} is not the part of {task_id}/{entry['id']} with the archived program")
    if d["summary"]["status"] != "PASS":
        raise PartError(f"{tag} has status {d['summary']['status']}")
    return d


def merge_task(task_id, opts, prov):
    """The merged file of `task_id`: every entry of the archive, from its part (missing parts are computed and written)."""
    t0 = time.time()
    task = T.get(task_id)
    arch = A.entries(task_id)
    parts, points = [], None
    for e in arch:
        f = _part_path(opts.out, task_id, e["id"])
        if f.is_file():
            part = read_part(f, task_id, e, prov, allow_dirty=opts.dry_run)
        else:
            part = run_entry(task_id, e["id"], opts, prov)
            m4._write(f, part)
        if points is None:
            points = part["points"]
        elif part["points"] != points:
            raise PartError(f"part of {task_id}/{e['id']} has other points than the first part")
        parts.append(part)
    ents = [p["entry"] for p in parts]
    stats = {x["id"]: x for x in ents}
    multi = rerank.rank(stats)
    single = sorted(stats, key=lambda i: (stats[i]["key_single"], i))
    from fenc.terms import m7

    ad = m7.entry(task_id)
    adopted = ad["id"] if ad else None
    dominated_by = [] if adopted is None else sorted(i for i in stats if i != adopted and rerank.dominates(stats[i], stats[adopted]))
    cx_same = all(len({r["cx"] for r in x["rows"] if r["case"] == c["case"]}) == 1 for x in ents for c in x["cases"])
    checks = {"every_entry_reproduces_its_archived_cases": all(x["reproduces_archive"] for x in ents) and len(ents) == len(arch),
              "cx_is_the_same_at_every_point": cx_same, "archive_consistent": not A.check(task_id),
              # a dry run is a structural run and may be made on a dirty tree; a production merge never is
              "parts_from_one_clean_commit": all(p["provenance"]["git_commit"] == prov["git_commit"]
                                                 and (opts.dry_run or (p["provenance"]["git_dirty_study"] is False
                                                                       and p["provenance"]["git_dirty_package_src"] is False)) for p in parts),
              "provenance": not prov["provenance_errors"]}
    print(f"[{task_id}] merged {len(ents)} entries: best single {single[0]}, best multi {multi[0]}, adopted {adopted}, "
          f"adopted rank under key' {None if adopted is None else multi.index(adopted) + 1}, dominated by {dominated_by}", flush=True)
    return {"provenance": derive(prov, parameters={"task": task_id, "n_entries": len(ents), "parts": str(opts.out / "rerank_parts" / task_id),
                                                   "dry_run": opts.dry_run}),
            "task": task_id, "encoding": task.encoding, "aggregate": task.aggregate, "eps_T": T.EPS_T, "points": points, "n_points": len(points),
            "entries": ents, "ranking_single": single, "ranking_multi": multi, "best_single": single[0], "best_multi": multi[0], "adopted": adopted,
            "adopted_rank_multi": None if adopted is None else multi.index(adopted) + 1,
            "adopted_is_best_multi": None if adopted is None else multi[0] == adopted, "adopted_dominated_by": dominated_by,
            "summary": {"checks": checks, "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}}


# --------------------------------------------------------------------------------------------- main
def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--what", choices=["angles", "rerank"], help="angles: one file per (encoding, lattice, variant); rerank: one entry job, or the merge of a task")
    ap.add_argument("--only", action="append", type=m4._only, help="angles: restrict to one (encoding, lattice), e.g. --only twelve,2 (repeatable); default: all nine")
    ap.add_argument("--variant", action="append", choices=VARIANTS, help="angles: variant (repeatable); default: all three")
    ap.add_argument("--task", help="rerank: the loop task (%s)" % ", ".join(T.TASKS))
    ap.add_argument("--entry", help="rerank: the archive entry id of one job; without it the task is merged (missing parts are computed)")
    ap.add_argument("--jobs", type=int, default=1, help="rerank: build workers of an lsh-diag entry run at a time (the rows do not depend on it)")
    ap.add_argument("--out", type=pathlib.Path, default=RESULTS, help="output root (angles/, rerank_parts/, rerank/ below it); default results/")
    ap.add_argument("--dry-run", action="store_true", help="tiny structural run (twelve 2x2 at three points; the lsh-transcoder archive at two points); needs --out != results/")
    opts = ap.parse_args(argv)
    if not opts.dry_run and opts.what is None:
        ap.error("--what is required (or --dry-run)")
    if opts.what == "rerank" and not opts.dry_run and not opts.task:
        ap.error("--what rerank needs --task")
    if opts.entry and not opts.task:
        ap.error("--entry needs --task")
    if opts.task and opts.task not in T.TASKS:
        ap.error(f"unknown task {opts.task!r}; known: {', '.join(T.TASKS)}")
    return opts


def _inside_results(out):
    out, res = out.resolve(), RESULTS.resolve()
    return out == res or res in out.parents


def main(argv=None) -> int:
    opts = parse(argv)
    if opts.dry_run and _inside_results(opts.out):
        raise SystemExit("--dry-run must not write into results/ (give --out)")
    command = "python scripts/m8_angles.py " + " ".join(sys.argv[1:] if argv is None else argv)
    selected = sorted(set(opts.only)) if opts.only else [(e, L) for L in (2, 3, 4) for e in ENCS]
    selected = sorted(selected, key=lambda t: (t[1], ENCS.index(t[0])))
    variants = list(dict.fromkeys(opts.variant)) if opts.variant else list(VARIANTS)
    if opts.dry_run:
        selected, variants = (selected if opts.only else [("twelve", 2)]), (variants if opts.variant else ["general", "m7"])
    prov = provenance(command=command, parameters={"what": opts.what, "selected": [list(x) for x in selected], "variants": variants, "task": opts.task,
                                                   "entry": opts.entry, "dry_run": opts.dry_run},
                      files=[pathlib.Path(__file__), pathlib.Path(angles.__file__), pathlib.Path(rerank.__file__)])
    status = 0
    try:
        if opts.dry_run or opts.what == "angles":
            for enc, Lx in selected:
                for v in variants:
                    status |= m4._write(opts.out / "angles" / f"{v}_{enc}_2x{Lx}.json", run_angles(enc, Lx, v, opts, prov))
        if opts.dry_run or opts.what == "rerank":
            task_id = opts.task or DRY_TASK
            if opts.entry:
                status |= m4._write(_part_path(opts.out, task_id, opts.entry), run_entry(task_id, opts.entry, opts, prov))
            else:
                status |= m4._write(opts.out / "rerank" / f"{task_id}.json", merge_task(task_id, opts, prov))
    except PartError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except rerank.RerankError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    return status


if __name__ == "__main__":
    sys.exit(main())
