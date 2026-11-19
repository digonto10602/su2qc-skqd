"""Planner prototype (plan 005): a MINIMAL stand-in for the new report sections, written only to exercise tests/acceptance/m8/test_m8_report.py
(P2-P5) against prototype result files.  NOT the report, NOT production code.   python proto_report.py <results_root>"""
import csv, io, json, pathlib, sys
R = pathlib.Path(sys.argv[1])
ENC, VAR, TASKS = ("twelve", "spinnet", "lsh"), ("general", "compressed", "m7"), ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
A = {(v, e, L): json.loads((R / "angles" / f"{v}_{e}_2x{L}.json").read_text()) for v in VAR for e in ENC for L in (2, 3, 4)}
RR = {t: json.loads((R / "rerank" / f"{t}.json").read_text()) for t in TASKS}

def val(v):
    return "" if v is None else ("true" if v else "false") if isinstance(v, bool) else repr(v) if isinstance(v, float) else str(v)

def table(name, cols, rows):
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n"); w.writerow(cols)
    for r in rows:
        w.writerow([val(x) for x in r])
    (R / "report" / "tables").mkdir(parents=True, exist_ok=True)
    (R / "report" / "tables" / f"{name}.csv").write_text(buf.getvalue())

rows = []
for L in (2, 3, 4):
    for e in ENC:
        for v in VAR:
            s = A[(v, e, L)]["stats"]["step"]
            rows.append((e, f"2x{L}", v, s["n_points"], s["cx"], s["T_min"], s["T_mean"], s["T_max"], s["T_mean_production"], s["T_counting_point"], (s["T_max"] - s["T_min"]) / s["T_mean"]))
table("T9_angles_steps", ["encoding", "lattice", "variant", "points", "CX", "T min", "T mean", "T max", "T mean (production angles)", "T at the counting angle", "(max - min) / mean"], rows)
rows = []
for L in (2, 3, 4):
    for e in ENC:
        for a, b in (("general", "compressed"), ("compressed", "m7")):
            ta, tb = [r["step"]["T"] for r in A[(a, e, L)]["rows"]], [r["step"]["T"] for r in A[(b, e, L)]["rows"]]
            rows.append((e, f"2x{L}", a, b, len(ta), sum(ta) / len(ta), sum(tb) / len(tb), sum(y < x for x, y in zip(ta, tb)), sum(y > x for x, y in zip(ta, tb)), sum(y == x for x, y in zip(ta, tb))))
table("T9_angles_pairs", ["encoding", "lattice", "from", "to", "points", "T mean (from)", "T mean (to)", "points with fewer T", "points with more T", "points with equal T"], rows)
rows, trows = [], []
for (v, e, L), d in A.items():
    pts = {p["id"]: p for p in d["points"]}
    for r in d["rows"]:
        p = pts[r["point"]]
        rows.append((e, f"2x{L}", v, r["point"], p["origin"], p["theta"], p["g2"], p["m"], r["step"]["cx"], r["step"]["T"]))
    for x in d["stats"]["terms"]:
        trows.append((e, f"2x{L}", v, x["term"], x["cx"], x["T_min"], x["T_mean"], x["T_max"]))
table("T9_angles_points", ["encoding", "lattice", "variant", "point", "origin", "theta", "g2", "m", "CX", "T"], rows)
table("T9_angles_terms", ["encoding", "lattice", "variant", "term", "CX", "T min", "T mean", "T max"], trows)
rows, srows = [], []
for (v, e, L), d in A.items():
    if v == "general":
        continue
    src = d["sources"]
    for scope, key in (("term", "terms"), ("step", "circuits")):
        for x in src[key]:
            rows.append((e, f"2x{L}", v, scope, x["term"], x["source"], "; ".join(x["parts"]), x["why"], x["fallback"], x["cx"]))
    srows.append((e, f"2x{L}", v, src["n_circuits"], src["n_uncompressed_circuits"], src["cx_step"], src["cx_uncompressed"], src["cx_uncompressed"] / src["cx_step"], src["n_fallbacks"]))
table("T10_sources", ["encoding", "lattice", "variant", "scope", "term", "source", "parts", "why", "fallback", "CX"], rows)
table("T10_step_sources", ["encoding", "lattice", "variant", "circuits", "uncompressed circuits", "CX", "CX in uncompressed circuits", "share", "fallbacks to ctx.baseline"], srows)
rows, brows = [], []
for t, d in RR.items():
    for x in d["entries"]:
        rows.append((t, x["id"], x["family"], x["round"], x["cx"], x["key_single"][1], x["T_sum"], x["n_points"], x["T_mean"], x["T_min"], x["T_max"], x["depth"], x["qubits"],
                     d["ranking_single"].index(x["id"]) + 1, d["ranking_multi"].index(x["id"]) + 1, x["id"] == d["adopted"], x["n_builds"], x["baseline_builds"], x["baseline_same_builds"]))
        for c in x["cases"]:
            brows.append((t, x["id"], c["case"], c["n_points"], c["baseline_builds"], c["baseline_same_builds"], c["cx"]))
table("T11_rerank", ["task", "entry", "family", "round", "CX", "T(1e-6) at 0.37", "T sum", "points", "T mean", "T min", "T max", "depth", "wires", "rank (key at 0.37)",
                     "rank (multi-angle key)", "adopted by m7", "builds", "builds that called ctx.baseline", "builds that returned the baseline circuit"], rows)
table("T11_baseline", ["task", "entry", "case", "builds", "builds that called ctx.baseline", "builds that returned the baseline circuit", "CX"], brows)
table("provenance", ["file", "sha256"], [(f"angles/{v}_{e}_2x{L}.json", "-") for (v, e, L) in A] + [(f"rerank/{t}.json", "-") for t in TASKS])
md = ["# stand-in", "", "### T9. T count at several rotation angles", "", "angles 0.37 ...; arXiv:1403.2975; results/angles", "",
      "### T10. Where every circuit comes from", "", "uncompressed ... ctx.baseline", "", "### T11. The loop archive under the multi-angle key", "", "results/rerank"]
for t, d in RR.items():
    md.append(f"- {t}: best at 0.37 {d['best_single']}, best under the multi-angle key {d['best_multi']}")
md += ["", "## 5. Owner decisions and open notes", "", "prompts/005, reports/audits/006", "", "| id | item | decision | where |", "|---|---|---|---|"]
for i in range(4, 11):
    md.append(f"| Q{i} | question {i} | {'owner decision 2026-11-19' if i == 10 else 'default kept'} | T9 |")
for i in range(1, 11):
    md.append(f"| N{i} | note {i} | resolution | T10 |")
md += ["", "## 6. Provenance", ""]
(R / "report" / "five_encodings_report.md").write_text("\n".join(md) + "\n")
print("stand-in written")
