"""Workstream HC, steps HC3 / HC5 / HC11: the level printout of a round (plan section 5).

  python scripts/hc_report.py --round N [--print]
  python scripts/hc_report.py --final --out <report path> [--check-out <json>] [--print]

--final (step HC11, plan section 7): the final report, rendered by src/hc_final_report.py from JSON under
results/hc/, compress_h/ and results/h/ only; every number traced to a file + JSON pointer (or a derivation from such
keys) in results/hc/final/report_check.json; verdict wording of plan section 1; nothing written if a check fails.

Reads ONLY JSON: compress_h/levels/assembly-r<NN>.json (and r<NN-1>, the level before), the archive entries and
loop.json of the four tasks, compress_h/lean_rules.json (rule registry of a clean Lean build, with its log sha256),
results/hc/structure/splits_2x*.json (start-circuit lower bound of plan section 1) and, for round 0,
results/h/circuits/gate_counts.json (the H3 baseline table).  Writes
  compress_h/levels/round-<NN>.json   every number of the printout, with its source file;
  compress_h/levels/round-<NN>.md     rendered from round-<NN>.json only;
  compress_h/levels/LEVELS.md         all round-*.md in order;
  compress_h/levels/out_of_scope.md   every DISCOVERY: line so far (the proposers' words).
Round 0: the level must equal the baseline table (U1 = finished layer counts, U3 / U4 = finished ansatz circuits
L = 1..3 with skeleton sha256; U2 has no baseline entry and is printed as computed); `baseline_check` says PASS or
FAIL and the exit code is 1 on FAIL.  Labels "inside a term", "term boundary", "layer boundary", "start" attribute
a saving to the kind of the segment that replaced its parent (plan section 5 item 2c).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import hc_archive as A                                            # noqa: E402
import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

LEVELS = pathlib.Path(C.COMPRESS) / "levels"
GATE_COUNTS = pathlib.Path(C.STUDY) / "results" / "h" / "circuits" / "gate_counts.json"
RULES_FILE = pathlib.Path(C.COMPRESS) / "lean_rules.json"
STRUCT = pathlib.Path(C.RESULTS) / "structure"


def _load(p):
    return json.loads(pathlib.Path(p).read_text())


def _p0(costs) -> dict:
    out = {}
    for c in (costs or {}).values():
        for dev, v in (c.get("P0") or {}).items():
            out[dev] = max(out.get(dev, float("-inf")), v["minus_ln_P0"])
    return out


def _unit_row(u) -> dict:
    v = u["verification"]
    return {"cost_key": v.get("cost_key"), "minus_ln_P0": _p0(v.get("costs")), "valid": v["valid"],
            "reason": v["reason"], "X1_max_error": v.get("X1_max_error"), "X5": v.get("X5"),
            "n_pieces": len(u["spec"]["pieces"]), "pieces": [[p["case"], p["entry"]] for p in u["spec"]["pieces"]],
            "passes": u["spec"]["pass_entries"], "verified_in_round": u["verified_in_round"],
            "skeleton_sha256": next(iter((v.get("costs") or {}).values()), {}).get("skeleton_sha256")}


def _segment_kind(key: str) -> str:
    seg = key.split(":")[-1]
    if seg.startswith("start"):
        return "start"
    if "|" in seg:
        return "layer boundary"
    return "inside a term" if ">" not in seg else "term boundary"


def baseline(enc, Lx) -> dict:
    """{unit id: (n_2q, skeleton sha256 or None)} of the H3 baseline table (gate_counts.json)."""
    cell = _load(GATE_COUNTS)["per_cell"][f"{enc} 2x{Lx}"]
    out = {}
    for V in U.VARIANTS:
        out[f"U1 2x{Lx} {V}"] = (cell["layers"][V]["n_2q_finished"], None)
    for key, a in cell["ansatz_circuits"].items():
        b, order, _, Lp = key.split(" ")
        L = int(Lp.split("=")[1])
        if order not in U.VARIANTS or L not in U.UNIT_L:
            continue
        st = "B0" if b == "B=0" else "B1"
        out[f"{'U3' if L == 1 else 'U4'} 2x{Lx} {st} {order} L={L}"] = (a["n_2q_finished"], a["skeleton_sha256"])
    return out


def build(rnd: int) -> dict:
    rec = _load(LEVELS / f"assembly-r{rnd:02d}.json")
    prev = _load(LEVELS / f"assembly-r{rnd - 1:02d}.json") if rnd > 0 else None
    reg = _load(RULES_FILE) if RULES_FILE.exists() else {"rules": {}}
    out = {"round": rnd, "sources": {"level_record": C.rel(LEVELS / f"assembly-r{rnd:02d}.json"),
                                     "rule_registry": C.rel(RULES_FILE),
                                     "build_log_sha256": reg.get("build_log_sha256")},
           "level": {}, "adopted": [], "rejected": [], "build_times": [], "loop": rec.get("loop"),
           "revocations": rec["revocations"]}
    # 1. level table
    for enc, units in rec["units"].items():
        rows = {}
        for uid, u in units.items():
            r = {"after": _unit_row(u)}
            if prev is not None:
                r["before"] = _unit_row(prev["units"][enc][uid])
            rows[uid] = r
        if rnd == 0:
            out["sources"]["baseline"] = C.rel(GATE_COUNTS)
            for Lx in U.LATTICES:
                for uid, (n, sk) in baseline(enc, Lx).items():
                    rows[uid]["before"] = {"cost_key": [n, None, None], "skeleton_sha256": sk, "source": "H3"}
        out["level"][enc] = rows
    # start-circuit lower bound (plan section 1 (i)), with the start piece's count
    bounds = {}
    for Lx in U.LATTICES:
        sp = _load(STRUCT / f"splits_2x{Lx}.json")
        for enc, e in sp["encodings"].items():
            lbs = {r["connectivity_lower_bound_2q"] for r in e["records"]}
            best = A.best_per_case(f"{enc}-start").get(f"2x{Lx}:B1:start")
            bounds[f"{enc} 2x{Lx}"] = {"B1_start_lower_bound_2q": sorted(lbs), "source": C.rel(STRUCT /
                                       f"splits_2x{Lx}.json"), "B1_start_best_key": best[1] if best else None,
                                       "proof": "argument on paper, not Lean (product_over_components)"}
    out["start_bounds"] = bounds
    # 2./3. candidates of this round
    for task, tr in rec["tasks"].items():
        ents = {e["id"]: e for e in A.entries(task)}
        for eid in tr["entries"]:
            e = ents[eid]
            dec = tr["decisions"][eid]
            if e.get("build_worker_s") is not None:           # Amendment A2.7 records (entries of round 4 on)
                out["build_times"].append({"entry": eid, "task": task, "build_worker_s": e["build_worker_s"],
                                           "max_job_s": max((v["max_s"] for v in (e.get("build_job_s") or {}).values()),
                                                            default=None)})
            ad = [d for d in dec if d["decision"] == "adopted"]
            if not ad:
                worst = max((r for r in e["cases"] if r["checks"].get("X1")),
                            key=lambda r: r["checks"]["X1"].get("max_error") or 0, default=None)
                kinds = sorted({d["decision"] for d in dec})
                out["rejected"].append({"entry": eid, "task": task, "family": e["family"], "reason": e["reason"],
                                        "decisions": kinds, "worst_case": worst["key"] if worst else None,
                                        "worst_error": worst["checks"]["X1"].get("max_error") if worst else None,
                                        "message": (e.get("message") or "")[:300], "timeout": e.get("timeout")})
                continue
            rules = []
            for rid in e.get("rules") or []:
                r = reg["rules"][rid]
                rules.append({"id": rid, "theorems": r["theorems"], "file": r["file"],
                              "statement": r["statement_one_line"],
                              "numerical_hypotheses": r["hypotheses_numerical_for_an_instance"]})
            trace = pathlib.Path(C.STUDY) / e["program"].replace(".py", ".trace.json")
            cases = []
            for d in ad:
                row = next(r for r in e["cases"] if r["key"] == d["case"])
                x1 = row["checks"]["X1"]
                before_gh = None
                if d.get("best_before"):
                    be = next(x for x in A.entries(task) if x["id"] == d["best_before"]["entry"])
                    br = next(x for x in be["cases"] if x["key"] == d["case"])
                    before_gh = next(iter(br["costs"].values()))["gate_hist"]
                cases.append({"case": d["case"], "key_before": (d.get("best_before") or {}).get("key"),
                              "key_after": d["key"], "saving_n_2q": (d["best_before"]["key"][0] - d["key"][0])
                              if d.get("best_before") else None, "where": _segment_kind(d["case"]),
                              "gate_hist_before": before_gh,
                              "gate_hist_after": next(iter(row["costs"].values()))["gate_hist"],
                              "X1_max_error": x1["max_error"], "n_angle_sets": len(x1["per_set"]),
                              "n_columns": sum(s.get("n_columns") or 0 for s in x1["per_set"]),
                              "max_prune_bound": max((s.get("max_prune_bound") or 0) for s in x1["per_set"]),
                              "rounding_bound": max((s.get("rounding_bound") or 0) for s in x1["per_set"]),
                              "global_phase_set0": (x1["per_set"][0].get("global_phases") if x1["per_set"]
                                                    else None),
                              "X5": row["checks"].get("X5", {}).get("max_outside_weight"),
                              "skeleton_sha256": next(iter(row["costs"].values()))["skeleton_sha256"],
                              "affine_max_residual": row["checks"].get("affine", {}).get("max_residual"),
                              "coverage_min": row.get("coverage", {}).get("min_amplitude"),
                              "minus_ln_P0": d.get("P0")})
            out["adopted"].append({"entry": eid, "task": task, "family": e["family"], "parent": e["parent"],
                                   "segments": e["segments"], "summary": e["summary"], "why": e["why"],
                                   "certificate_level": "T" if trace.exists() else "N", "rules": rules,
                                   "cases": cases})
    # round 0: baseline check
    if rnd == 0:
        bad, n = [], 0
        for enc, rows in out["level"].items():
            for uid, r in rows.items():
                b = r.get("before")
                if b is None:
                    continue
                n += 1
                ok = r["after"]["cost_key"][0] == b["cost_key"][0] and r["after"]["valid"] and \
                    (b["skeleton_sha256"] is None or b["skeleton_sha256"] == r["after"]["skeleton_sha256"])
                if not ok:
                    bad.append({"encoding": enc, "unit": uid, "baseline": b, "after": r["after"]["cost_key"],
                                "skeleton_after": r["after"]["skeleton_sha256"], "valid": r["after"]["valid"]})
        out["baseline_check"] = {"n_compared": n, "mismatches": bad, "status": "PASS" if not bad else "FAIL"}
    out["provenance"] = C.provenance(round=rnd)
    return out


def _f(x, fmt=".3g"):
    return "n/a" if x is None else (format(x, fmt) if isinstance(x, float) else str(x))


def render(d) -> str:
    rnd = d["round"]
    L = [f"# Level after round {rnd}", "",
         f"Source: `{d['sources']['level_record']}`; rules from `{d['sources']['rule_registry']}` (build log sha256 "
         f"`{_f(d['sources']['build_log_sha256'])}`).  Every number below is read from "
         f"`compress_h/levels/round-{rnd:02d}.json`.", ""]
    if "baseline_check" in d:
        b = d["baseline_check"]
        L += [f"Round 0 against the H3 baseline (`{d['sources']['baseline']}`): {b['status']} "
              f"({b['n_compared'] - len(b['mismatches'])} of {b['n_compared']} units equal).", ""]
    L += ["## 1. Level table", "",
          "| encoding | unit | key before | key after | -ln P0 after (H2-2 / Helios-1) | pieces | X1 | valid |",
          "|---|---|---|---|---|---|---|---|"]
    for enc, rows in d["level"].items():
        for uid, r in rows.items():
            a, b = r["after"], r.get("before") or {}
            p0 = a["minus_ln_P0"]
            L.append(f"| {enc} | {uid} | {_f(b.get('cost_key'))} | {_f(a['cost_key'])} | "
                     + " / ".join(_f(p0.get(dev), '.4f') for dev in E.DEVICES)
                     + f" | {a['n_pieces']} | {_f(a['X1_max_error'])} | {a['valid']} |")
    L += ["", "Proven lower bounds (plan section 1): start circuit of the B=1 start only; layers have only trivial "
          "bounds.", "", "| cell | B=1 start bound (two-qubit gates) | best B=1 start key | proof |", "|---|---|---|---|"]
    for cell, b in d["start_bounds"].items():
        L.append(f"| {cell} | {_f(b['B1_start_lower_bound_2q'])} | {_f(b['B1_start_best_key'])} | {b['proof']} |")
    L += ["", "## 2. Adopted candidates", ""]
    if not d["adopted"]:
        L.append("None.")
    for a in d["adopted"]:
        L += [f"### `{a['entry']}` ({a['task']}, family {a['family']}, parent {_f(a['parent'])}, certificate level "
              f"{a['certificate_level']})", "",
              f"- (a) SUMMARY (proposer's words): \"{a['summary']}\"; segments {a['segments']}",
              f"- (b) WHY (proposer's words): \"{a['why']}\""]
        for r in a["rules"]:
            L.append(f"  - rule `{r['id']}`: {', '.join(r['theorems'])} (`{r['file']}`): {r['statement']}; "
                     f"stays numerical: {r['numerical_hypotheses'] or 'none'}")
        L += ["- (c) cases:", "",
              "| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | "
              "coverage min |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for c in a["cases"]:
            L.append(f"| `{c['case']}` | {c['where']} | {_f(c['key_before'])} | {_f(c['key_after'])} | "
                     f"{_f(c['X1_max_error'])} | {c['n_angle_sets']} | {c['n_columns']} | "
                     f"{_f(c['max_prune_bound'])} / {_f(c['rounding_bound'])} | {_f(c['X5'])} | "
                     f"{_f(c['affine_max_residual'])} | {_f(c['coverage_min'])} |")
        L.append("")
    L += ["## 3. Rejected candidates", ""]
    if not d["rejected"]:
        L.append("None.")
    for r in d["rejected"]:
        L.append(f"- `{r['entry']}` ({r['task']}, {r['family']}): reason `{r['reason']}`, decisions "
                 f"{r['decisions']}, worst case `{_f(r['worst_case'])}` error {_f(r['worst_error'])}"
                 + (f", build time limit hit: {json.dumps(r['timeout'])}" if r.get("timeout") else ""))
    if d["build_times"]:
        L += ["", "Build time of the candidates (worker-seconds in all; longest single build job):"]
        L += [f"- `{b['entry']}`: {_f(b['build_worker_s'])} worker-s, longest job {_f(b['max_job_s'])} s"
              for b in d["build_times"]]
    if d["revocations"]:
        L += ["", "Revoked by A6:"] + [f"- `{v['entry']}`: units {v['failing_units']}" if "failing_units" in v
                                          else f"- `{v['entry']}`: {v['kind']} in {v['unit']}: {v['message']}"
                                          for v in d["revocations"]]
    L += ["", "## 4. Loop state", ""]
    for t, s in (d["loop"] or {}).items():
        live = [f for f, x in s["families"].items() if not x["retired"]]
        ret = [f for f, x in s["families"].items() if x["retired"]]
        L.append(f"- {t}: verdict {_f(s['verdict'])}; runs used {s['runs_used']}; live families {live}; "
                 f"retired {ret}")
    L.append("")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--round", type=int)
    mode.add_argument("--final", action="store_true", help="step HC11: the final report (needs --out)")
    ap.add_argument("--out", help="--final: report path (from ~/.claude/bin/next-num)")
    ap.add_argument("--check-out", default=None, help="--final: number-check record (default "
                    "results/hc/final/report_check.json)")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    if a.final:
        import hc_final_report as FR
        if not a.out:
            ap.error("--final needs --out")
        text, facts, check, _ = FR.generate(a.out, a.check_out or FR.CHECK_OUT)
        if a.print:
            print(text)
        print(f"wrote {a.out} ({check['n_records']} numbers traced, status {check['status']}); "
              f"check record {a.check_out or FR.CHECK_OUT}")
        for line in facts["verdict_lines"]:
            print(line)
        return 0
    d = build(a.round)
    C.dump(d, LEVELS / f"round-{a.round:02d}.json")
    d = _load(LEVELS / f"round-{a.round:02d}.json")
    md = render(d)
    (LEVELS / f"round-{a.round:02d}.md").write_text(md)
    allmd = [p.read_text() for p in sorted(LEVELS.glob("round-[0-9][0-9].md"))]
    (LEVELS / "LEVELS.md").write_text("\n\n".join(allmd))
    disc = []
    for t in sorted(U.TASKS):
        for e in A.entries(t):
            for x in e.get("discoveries") or []:
                disc.append(f"- `{e['id']}` ({t}): \"{x}\"")
    (LEVELS / "out_of_scope.md").write_text("# DISCOVERY lines (proposers' words; out of scope of HC)\n\n"
                                            + ("\n".join(disc) if disc else "None so far.") + "\n")
    if a.print:
        print(md)
    print(f"wrote {C.rel(LEVELS / f'round-{a.round:02d}.md')}")
    return 1 if d.get("baseline_check", {}).get("status") == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
