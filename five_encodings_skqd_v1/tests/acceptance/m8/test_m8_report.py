"""M8 -- the final report (plan prompts/005 section 3.5, step 8.5): `python scripts/m6_report.py --with-m7` renders `results/report/` from the
result files only, now including results/angles/ and results/rerank/, and `--with-m7 --check` reproduces the committed render byte for byte.

New in the render (names are the contract of plan 005 section 4):
    section "### T9."   T(1e-6) at several rotation angles          tables/T9_angles_steps.csv, T9_angles_terms.csv, T9_angles_points.csv
    section "### T10."  where every circuit comes from               tables/T10_sources.csv, T10_step_sources.csv
    section "### T11."  the loop archive under the multi-angle key   tables/T11_rerank.csv, T11_baseline.csv
    section "## ... Owner decisions and open notes"                  one table row per owner question Q4..Q10 and per audit-006 note N1..N10
Every number of these sections is read from results/angles/*.json or results/rerank/*.json (CSV: raw values, floats by repr).
These tests read the committed render; they fail until step 8.5.  `FENC_RESULTS`: see test_m8_results.py (planner prototype only).
"""
import csv
import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

from conftest import ENCODINGS, STUDY

RESULTS = pathlib.Path(os.environ["FENC_RESULTS"]).resolve() if os.environ.get("FENC_RESULTS") else STUDY / "results"
REPORT = RESULTS / "report"
VARIANTS = ("general", "compressed", "m7")
TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")


def _md():
    f = REPORT / "five_encodings_report.md"
    assert f.is_file(), f"missing {f}"
    return f.read_text(encoding="utf-8")


def _csv(name):
    f = REPORT / "tables" / f"{name}.csv"
    assert f.is_file(), f"missing table {f} (plan 005 step 8.5)"
    with open(f, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _json(*rel):
    f = RESULTS.joinpath(*rel)
    assert f.is_file(), f"missing result file {f} (plan 005 step 8.4)"
    return json.loads(f.read_text())


def _section(md, start_pattern):
    """Text from the first heading line matching `start_pattern` to the next heading of the same or a higher level."""
    lines = md.splitlines()
    for i, ln in enumerate(lines):
        if re.match(start_pattern, ln):
            level = len(ln) - len(ln.lstrip("#"))
            for j in range(i + 1, len(lines)):
                m = re.match(r"^(#+) ", lines[j])
                if m and len(m.group(1)) <= level:
                    return "\n".join(lines[i:j])
            return "\n".join(lines[i:])
    raise AssertionError(f"no heading matching {start_pattern!r} in the report")


def test_M8_P1_the_committed_report_is_a_fresh_render_of_the_committed_results():
    env = {k: v for k, v in os.environ.items() if k not in ("FENC_SRC",)}
    p = subprocess.run([sys.executable, str(STUDY / "scripts" / "m6_report.py"), "--with-m7", "--check", "--results", str(RESULTS), "--out", str(REPORT)],
                       capture_output=True, text=True, env=env, cwd=str(STUDY))
    assert p.returncode == 0 and "CHECK PASS" in p.stdout, (p.stdout + p.stderr)[-1500:]
    md = _md()
    for pat in (r"^### T9\.", r"^### T10\.", r"^### T11\.", r"^## .*Owner decisions and open notes"):
        _section(md, pat)
    assert "results/angles" in md and "results/rerank" in md        # the new source folders are named (and listed in the provenance table)
    prov = _csv("provenance")
    files = {r[next(iter(r))] for r in prov} | {v for r in prov for v in r.values()}
    assert any("angles/m7_lsh_2x4.json" in str(x) for x in files) and any("rerank/spinnet-hop.json" in str(x) for x in files)


def test_M8_P2_T9_steps_table_is_the_angles_files():
    rows = _csv("T9_angles_steps")
    assert len(rows) == 27
    need = ("encoding", "lattice", "variant", "points", "CX", "T min", "T mean", "T max", "T mean (production angles)", "T at the counting angle")
    assert all(k in rows[0] for k in need), list(rows[0])
    seen = set()
    for r in rows:
        v, e, L = r["variant"], r["encoding"], int(r["lattice"][2:])
        s = _json("angles", f"{v}_{e}_2x{L}.json")["stats"]["step"]
        assert (int(r["points"]), int(r["CX"]), int(r["T min"]), int(r["T max"]), int(r["T at the counting angle"])) == \
            (s["n_points"], s["cx"], s["T_min"], s["T_max"], s["T_counting_point"]), (v, e, L)
        assert float(r["T mean"]) == pytest.approx(s["T_mean"], rel=1e-12) and float(r["T mean (production angles)"]) == pytest.approx(s["T_mean_production"], rel=1e-12)
        seen.add((v, e, L))
    assert seen == {(v, e, L) for v in VARIANTS for e in ENCODINGS for L in (2, 3, 4)}


def test_M8_P2_T9_points_and_terms_tables_are_complete():
    pts = _csv("T9_angles_points")
    assert len(pts) == 27 * 21 and all(k in pts[0] for k in ("encoding", "lattice", "variant", "point", "theta", "g2", "m", "CX", "T"))
    want = {}
    for v in VARIANTS:
        for e in ENCODINGS:
            for L in (2, 3, 4):
                d = _json("angles", f"{v}_{e}_2x{L}.json")
                for r in d["rows"]:
                    want[(v, e, L, r["point"])] = (r["step"]["cx"], r["step"]["T"])
    got = {(r["variant"], r["encoding"], int(r["lattice"][2:]), r["point"]): (int(r["CX"]), int(r["T"])) for r in pts}
    assert got == want
    terms = _csv("T9_angles_terms")
    assert all(k in terms[0] for k in ("encoding", "lattice", "variant", "term", "CX", "T min", "T mean", "T max"))
    n = 0
    for v in VARIANTS:
        for e in ENCODINGS:
            for L in (2, 3, 4):
                st = {x["term"]: x for x in _json("angles", f"{v}_{e}_2x{L}.json")["stats"]["terms"]}
                mine = {r["term"]: r for r in terms if (r["variant"], r["encoding"], r["lattice"]) == (v, e, f"2x{L}")}
                assert set(mine) == set(st)
                for t, x in st.items():
                    assert (int(mine[t]["CX"]), int(mine[t]["T min"]), int(mine[t]["T max"])) == (x["cx"], x["T_min"], x["T_max"])
                n += len(st)
    assert len(terms) == n


def test_M8_P2_T9_variant_comparisons_are_made_at_every_point():
    """A statement "variant B needs fewer T than variant A" is made with the mean over the points and with the number of points at which it
    holds -- never from one angle (owner decision on Q10)."""
    rows = _csv("T9_angles_pairs")
    need = ("encoding", "lattice", "from", "to", "points", "T mean (from)", "T mean (to)", "points with fewer T", "points with more T", "points with equal T")
    assert all(k in rows[0] for k in need), list(rows[0])
    assert len(rows) == 18
    seen = set()
    for r in rows:
        e, L, a, b = r["encoding"], int(r["lattice"][2:]), r["from"], r["to"]
        assert (a, b) in (("general", "compressed"), ("compressed", "m7"))
        da, db = _json("angles", f"{a}_{e}_2x{L}.json"), _json("angles", f"{b}_{e}_2x{L}.json")
        assert [x["point"] for x in da["rows"]] == [x["point"] for x in db["rows"]]
        ta, tb = [x["step"]["T"] for x in da["rows"]], [x["step"]["T"] for x in db["rows"]]
        assert (int(r["points"]), int(r["points with fewer T"]), int(r["points with more T"]), int(r["points with equal T"])) == \
            (len(ta), sum(y < x for x, y in zip(ta, tb)), sum(y > x for x, y in zip(ta, tb)), sum(y == x for x, y in zip(ta, tb))), (e, L, a, b)
        assert float(r["T mean (from)"]) == pytest.approx(sum(ta) / len(ta), rel=1e-12) and float(r["T mean (to)"]) == pytest.approx(sum(tb) / len(tb), rel=1e-12)
        seen.add((e, L, a, b))
    assert len(seen) == 18
    sec = _section(_md(), r"^### T9\.")
    assert "0.37" in sec and "1403.2975" in sec            # the generic angles and the source of the T count are stated in the section


def test_M8_P3_T10_says_where_every_circuit_comes_from():
    rows = _csv("T10_sources")
    need = ("encoding", "lattice", "variant", "scope", "term", "source", "parts", "why", "fallback", "CX")
    assert all(k in rows[0] for k in need), list(rows[0])
    for v in ("compressed", "m7"):
        for e in ENCODINGS:
            for L in (2, 3, 4):
                src = _json("angles", f"{v}_{e}_2x{L}.json")["sources"]
                for scope, key in (("term", "terms"), ("step", "circuits")):
                    mine = [r for r in rows if (r["variant"], r["encoding"], r["lattice"], r["scope"]) == (v, e, f"2x{L}", scope)]
                    assert [(r["term"], r["source"], r["why"], r["fallback"], int(r["CX"])) for r in mine] == \
                        [(x["term"], x["source"], x["why"] or "", "true" if x["fallback"] else "false", x["cx"]) for x in src[key]], (v, e, L, scope)
                    assert [r["parts"] for r in mine] == ["; ".join(x["parts"]) for x in src[key]]
    steps = _csv("T10_step_sources")
    assert len(steps) == 18 and all(k in steps[0] for k in ("encoding", "lattice", "variant", "circuits", "uncompressed circuits", "CX", "CX in uncompressed circuits",
                                                              "fallbacks to ctx.baseline"))
    for r in steps:
        src = _json("angles", f"{r['variant']}_{r['encoding']}_{r['lattice']}.json")["sources"]
        assert (int(r["circuits"]), int(r["uncompressed circuits"]), int(r["CX"]), int(r["CX in uncompressed circuits"]), int(r["fallbacks to ctx.baseline"])) == \
            (src["n_circuits"], src["n_uncompressed_circuits"], src["cx_step"], src["cx_uncompressed"], src["n_fallbacks"])
    sec = _section(_md(), r"^### T10\.")
    assert "uncompressed" in sec and "ctx.baseline" in sec


def test_M8_P4_T11_is_the_rerank_files():
    rows = _csv("T11_rerank")
    need = ("task", "entry", "CX", "T(1e-6) at 0.37", "T sum", "points", "T mean", "T min", "T max", "depth", "wires", "rank (key at 0.37)",
            "rank (multi-angle key)", "adopted by m7", "builds", "builds that called ctx.baseline", "builds that returned the baseline circuit")
    assert all(k in rows[0] for k in need), list(rows[0])
    n = 0
    for t in TASKS:
        d = _json("rerank", f"{t}.json")
        mine = {r["entry"]: r for r in rows if r["task"] == t}
        assert set(mine) == {e["id"] for e in d["entries"]}
        for e in d["entries"]:
            r = mine[e["id"]]
            assert (int(r["CX"]), int(r["T(1e-6) at 0.37"]), int(r["T sum"]), int(r["points"]), int(r["T min"]), int(r["T max"]), int(r["depth"]), int(r["wires"])) == \
                (e["cx"], e["key_single"][1], e["T_sum"], e["n_points"], e["T_min"], e["T_max"], e["depth"], e["qubits"]), (t, e["id"])
            assert float(r["T mean"]) == pytest.approx(e["T_mean"], rel=1e-12)
            assert int(r["rank (key at 0.37)"]) == d["ranking_single"].index(e["id"]) + 1 and int(r["rank (multi-angle key)"]) == d["ranking_multi"].index(e["id"]) + 1
            assert r["adopted by m7"] == ("true" if e["id"] == d["adopted"] else "false")
            assert (int(r["builds"]), int(r["builds that called ctx.baseline"]), int(r["builds that returned the baseline circuit"])) == \
                (e["n_builds"], e["baseline_builds"], e["baseline_same_builds"])
        n += len(d["entries"])
    assert len(rows) == n
    base = _csv("T11_baseline")
    assert all(k in base[0] for k in ("task", "entry", "case", "builds", "builds that called ctx.baseline", "builds that returned the baseline circuit"))
    want = {}
    for t in TASKS:
        for e in _json("rerank", f"{t}.json")["entries"]:
            for c in e["cases"]:
                want[(t, e["id"], c["case"])] = (c["n_points"], c["baseline_builds"], c["baseline_same_builds"])
    got = {(r["task"], r["entry"], r["case"]): (int(r["builds"]), int(r["builds that called ctx.baseline"]), int(r["builds that returned the baseline circuit"])) for r in base}
    assert got == want
    sec = _section(_md(), r"^### T11\.")
    for t in TASKS:                                         # the section states, per task, the best entry under each key and the adopted one
        d = _json("rerank", f"{t}.json")
        assert d["best_multi"] in sec and d["best_single"] in sec and t in sec


def test_M8_P5_owner_decisions_and_open_notes_are_all_listed():
    sec = _section(_md(), r"^## .*Owner decisions and open notes")
    cells = {}
    for ln in sec.splitlines():
        m = re.match(r"^\|\s*(Q\d+|N\d+)\s*\|(.*)\|\s*$", ln)
        if m:
            cells[m.group(1)] = [c.strip() for c in m.group(2).split("|")]
    for k in [f"Q{i}" for i in range(4, 11)] + [f"N{i}" for i in range(1, 11)]:
        assert k in cells, f"{k} has no row in the section"
        assert len(cells[k]) >= 2 and all(cells[k][:2]), f"{k}: the row needs the question / note and its decision / resolution"
    assert "2026-11-19" in " ".join(cells["Q10"]) and "default" in " ".join(cells["Q4"]).lower()
    assert "prompts/005" in sec and "reports/audits/006" in sec
