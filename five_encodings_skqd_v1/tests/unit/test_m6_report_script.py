"""Step 6.1: scripts/m6_report.py -- rendering from a tiny synthetic JSON set, --check determinism, refusal of dirty provenance,
absence of the non-rigorous `kato_temple` key, and the content rules of the report (LSH register named, totals, certificates)."""
import copy
import importlib.util
import json
import pathlib
import re

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[2]
ENCS = ("twelve", "spinnet", "lsh")
NQ = {"twelve": 20, "spinnet": 8, "lsh": 12}
LX = 2
SHOTS = (10, 100)
SEEDS = (1, 2)
POINTS = ((4.0, 0.75), (2.0, 0.375))
COVER = "pattern-complete cover (METHODS section 8), sectors 2B = 0 and 2"
NCIRC = {0: 20, 2: 8}


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("m6_report_script", STUDY / "scripts" / "m6_report.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def prov(**over):
    p = {"git_commit": "abc12345", "git_dirty_study": False, "git_dirty_package_src": False, "git_dirty_data": False,
         "package_commit": "pkg00001", "provenance_errors": [], "timestamp_utc": "2026-11-17T00:00:00Z", "parameters": {"eps_T": 1e-6}}
    p.update(over)
    return p


def put(root, rel, data):
    f = pathlib.Path(root) / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, indent=1, sort_keys=True))


def circuits(enc, variant):
    k = 1 if variant == "compressed" else 2
    out = []
    if enc == "lsh":
        out.append({"kind": "transcoder", "index": None, "logical": {"cx": 10}, "T_1e-6": 5})
    out += [{"kind": "diag", "index": 0, "logical": {"cx": 4}, "T_1e-6": 100},
            {"kind": "hop", "index": 0, "logical": {"cx": 30}, "T_1e-6": 400},
            {"kind": "hop", "index": 1, "logical": {"cx": 20}, "T_1e-6": 300},
            {"kind": "plaq", "index": 0, "logical": {"cx": 10 * k}, "T_1e-6": 50 * (3 - k)}]
    if enc == "lsh":
        out.append({"kind": "transcoder_dagger", "index": None, "logical": {"cx": 10}, "T_1e-6": 5})
    return out


def make_counts(enc, variant):
    terms = []
    specs = [("diag", "diag", 0, 4)] + [(f"hop{i}", "hop", i, 30 - 5 * (i % 2)) for i in range(4)] + [("plaq0", "plaq", 0, 10 if variant == "compressed" else 20)]
    for name, kind, idx, cx in specs:
        wires = 14 if (kind == "hop" and idx % 2 == 0) else 12                      # Ladder(2): links x y x y; twelve hop wires depend on the direction
        terms.append({"term": name, "kind": kind, "index": idx, "construction": ("package CircuitFactory.hop_gates" if (enc == "spinnet" and kind in ("hop", "diag")) else "c"), "default": True, "hop_construction": None,
                      "logical": {"cx": cx, "n_rot": 3, "t_fixed": 2, "depth": 7, "qubits": 5}, "T_1e-6": 10 * cx + 7, "ancillas": 1, "wires": wires, "data_qubits": 5,
                      "archive_id": ("r05-F4-005" if enc == "twelve" else "r02-F1-002") if (kind == "plaq" and variant == "compressed" and enc != "lsh") else None,
                      "derived": enc == "lsh" and kind == "plaq" and variant == "compressed",
                      "cz_all_to_all": {"per_seed": {"7": {"cz": cx}, "8": {"cz": cx}, "9": {"cz": cx + 1}}, "min": cx, "median": cx, "max": cx + 1}})
    cs = circuits(enc, variant)
    cx = sum(c["logical"]["cx"] for c in cs)
    T = sum(c["T_1e-6"] for c in cs)
    step = {"label": "step", "n_circuits": len(cs), "circuits": cs, "logical_whole_step": {"cx": cx, "n_rot": 9, "t_fixed": 3, "depth": 99, "qubits": 9},
            "logical_sum_of_circuits": {"cx": cx, "n_rot": 9, "t_fixed": 3}, "logical_additive": True, "T_1e-6": T, "wires": 9, "ancillas": 4,
            "cz_mode": "whole_step", "cz": {"per_seed": {"7": {"cz": cx}, "8": {"cz": cx}, "9": {"cz": cx + 1}}}}
    return {"provenance": prov(parameters={"eps_T": 1e-6, "g2": 4.0, "m": 0.75, "theta": 0.25}), "encoding": enc, "Lx": LX, "variant": variant, "n_qubits": NQ[enc], "terms": terms, "steps": [step],
            "summary": {"status": "PASS"}}


def shares(cs):
    out = {k: {"cx": 0, "T_1e-6": 0} for k in ("diag", "hop", "plaq", "transcoder")}
    for c in cs:
        k = "transcoder" if c["kind"].startswith("transcoder") else c["kind"]
        out[k]["cx"] += c["logical"]["cx"]
        out[k]["T_1e-6"] += c["T_1e-6"]
    return out


def make_record(enc, g2, m, twoB, shots, seed, gap=True, same=False):
    sha = f"{twoB}-{shots}-{seed}" if (same or enc != "twelve") else f"X{twoB}-{shots}-{seed}"
    err = 0.5 / shots + 0.01 * seed
    return {"ER": -1.0 + err, "E0": -1.0, "E1": -0.5, "error": err, "size": 10 + shots // 10 + (3 if enc == "twelve" else 0), "dim": 38 if twoB == 0 else 20,
            "recall": 0.9, "captured_weight": 0.99, "false_positives": 1, "exact_support_size": 16, "rH": 0.1, "weinstein": [-1.2, -0.9],
            "kato_temple": [-1.1, -0.9], "kato_temple_exact_E1": [-1.1, -0.9] if gap else None, "variational_ok": True,
            "weinstein_contains_E0": True, "gap_assumption_holds": gap, "indices_sha256": sha, "route": "dense", "name": enc, "Lx": LX, "g2": g2, "m": m,
            "twoB": twoB, "shots": shots, "seed": seed, "n_circuits": NCIRC[twoB], "shots_total": shots * NCIRC[twoB], "accepted": shots * NCIRC[twoB],
            "rejected": {"site": 0}, "strings": 12, "wall_s": 0.1}


def make_results(root, gap_b1=True):
    root = pathlib.Path(root)
    cells = {}
    for g2, m in POINTS:
        for twoB, dim in ((0, 38), (2, 20)):
            cells[f"2x{LX}|g2={g2:.1f}|2B={twoB}"] = {"lattice": f"2x{LX}", "Lx": LX, "g2": g2, "m": m, "twoB": twoB, "dim": dim, "dt": 0.25,
                                                     "energies": [-1.0, -1.0 + (2.0 if twoB == 0 else 0.005), 0.0, 0.5, 1.0, 1.5]}
    put(root, "models/ks_references.json", {"provenance": prov(), "summary": {"status": "PASS"}, "cells": cells})
    for enc in ENCS:
        for sk in (True, False):
            secs = {}
            for twoB in (0, 2):
                s = {"name": enc, "Lx": LX, "twoB": twoB, "mode": "exhaustive", "n_qubits": NQ[enc], "dim": 38, "n_strings": 38, "strings_tested": 38, "flips": 100,
                     "detected": 90 if enc == "spinnet" else 100, "detected_fraction": 0.9 if enc == "spinnet" else 1.0, "random_acceptance": 0.01 if sk else 0.02,
                     "detected_by_fraction": {"site": 0.5, "sector": 0.5 if sk else 0.0}, "detected_by": {"site": 50, "sector": 50 if sk else 0, "unknown": 0}}
                if not sk:
                    s["with_sector"] = {"detected": 90 if enc == "spinnet" else 100}
                    s["detected"] = 50 if enc == "spinnet" else 100
                    s["detected_fraction"] = 0.5 if enc == "spinnet" else 1.0
                secs[f"B={twoB // 2}"] = s
            d = {"provenance": prov(), "encoding": enc, "lattice": f"2x{LX}", "mode": "exhaustive", "sectors": secs, "status": "DONE"}
            if enc == "twelve":
                d["mode"] = "sampled"
                for s_ in secs.values():
                    s_.update({"mode": "sampled", "strings_tested": 2000, "n_strings": 2704486, "flips": 40000, "detected": 40000, "detected_fraction": 1.0,
                               "detected_fraction_stderr": 0.0})
                    if "with_sector" in s_:
                        s_["with_sector"]["detected"] = 40000
            if not sk:
                d["sector_known"] = False
            put(root, f"decoder/{enc}_2x{LX}{'' if sk else '_nosector'}.json", d)
    rows = []
    for enc in ENCS:
        row = {"encoding": enc, "Lx": LX}
        for v in ("general", "compressed"):
            c = make_counts(enc, v)
            put(root, f"counts/{v}_{enc}_2x{LX}.json", c)
            s = c["steps"][0]
            row[v] = {"cx": s["logical_sum_of_circuits"]["cx"], "T_1e-6": s["T_1e-6"], "shares": shares(s["circuits"])}
            terms = [{"term": "plaq0", "error": 1e-14, "n_columns": 7, "n_label_cover": 7}, {"term": "diag", "error": 2e-14, "n_columns": 5, "n_label_cover": 5}]
            if v == "general":
                terms.append({"term": "hop0", "error": 3e-14, "n_columns": 10, "n_label_cover": 8})                 # a hop term with two added columns
            vd = {"provenance": prov(parameters={"cover": COVER}), "encoding": enc, "Lx": LX, "variant": v, "terms": terms,
                  "summary": {"max_error": 2e-14, "tol": 1e-10, "status": "PASS"}}
            put(root, f"verify/{v}_{enc}_2x{LX}.json", vd)
        row["package_synthesis"] = ({"cx": 99, "ir_gates": {"cx": 99, "ry": 7, "p": 1, "cp": 3}} if enc == "spinnet" else None)
        rows.append(row)
    put(root, "counts/table_variants.json", {"provenance": prov(), "rows": rows, "summary": {"status": "PASS"}})
    put(root, f"verify/twelve_r05_F2_005_2x{LX}.json", {"provenance": prov(parameters={"cover": COVER}), "encoding": "twelve", "Lx": LX, "entry": "r05-F2-005", "summary": {"status": "PASS"},
        "rows": [{"term": "plaq0", "n_columns": 7, "n_label_cover": 7, "none": {"refused": True, "message": "outer wires"}, "zero": {"error": 0.04, "cx": 111},
                  "gauss": {"error": 1e-14, "cx": 113, "read_qubits_appended": 5, "wires": 20}}]})
    for enc in ENCS:
        for g2, m in POINTS:
            recs = [make_record(enc, g2, m, twoB, n, s, gap=(gap_b1 or twoB == 0)) for twoB in (0, 2) for n in SHOTS for s in SEEDS]
            put(root, f"skqd/{enc}_2x{LX}_g{int(g2)}.json", {"provenance": prov(), "job": {"encoding": enc}, "records": recs, "failures": [], "not_run": [],
                                                           "status": "DONE"})


@pytest.fixture
def results(tmp_path):
    make_results(tmp_path / "results")
    return tmp_path / "results"


def read_tree(p):
    return {str(x.relative_to(p)): x.read_bytes() for x in sorted(pathlib.Path(p).rglob("*")) if x.is_file()}


def test_render_outline_tables_and_figures(script, results, tmp_path):
    out = tmp_path / "out"
    assert script.main(["--results", str(results), "--out", str(out)]) == 0
    md = (out / "five_encodings_report.md").read_text()
    heads = [m.group(0) for m in re.finditer(r"^## .*$", md, re.M)]
    assert [h.split(".")[0] for h in heads] == ["## 1", "## 2", "## 3", "## 4", "## 5"]
    assert "What was asked" in heads[0] and "What was done" in heads[1] and "What it means" in heads[2] and "Problems" in heads[3]
    for t in ("T1.", "T2.", "T3.", "T4.", "T5.", "T6.", "T7."):
        assert f"### {t}" in md
    csvs = sorted(p.name for p in (out / "tables").iterdir())
    for name in ("T1_qubits", "T2_decoder", "T3_terms", "T3_term_types", "T4_steps", "T4_step_shares", "T5_package_baseline", "T6_plaquettes",
                 "T6_r05_F2_005", "T7_shots_needed", "T7_skqd_by_shots", "T7_twelve_vs_unit", "T7_certificates", "provenance"):
        assert f"{name}.csv" in csvs
    figs = sorted(p.name for p in (out / "figures").iterdir())
    assert figs == ["error_vs_shots.pdf", "stacked_cx_per_step.pdf", "subspace_size_vs_shots.pdf"]
    for f in figs:
        assert (out / "figures" / f).read_bytes()[:5] == b"%PDF-"
    # the provenance table lists every source file with its sha256
    n_src = sum(1 for _ in results.rglob("*.json"))
    prov_csv = (out / "tables" / "provenance.csv").read_text().splitlines()
    assert len(prov_csv) == n_src + 1 and all(len(r.split(",")[1]) == 64 for r in prov_csv[1:])


def test_lsh_register_named_in_every_lsh_table_row(script, results, tmp_path):
    out = tmp_path / "out"
    script.main(["--results", str(results), "--out", str(out)])
    md = (out / "five_encodings_report.md").read_text()
    rows = [ln for ln in md.splitlines() if ln.startswith("| lsh")]
    assert rows and all("-qubit unsolved register" in ln for ln in rows)
    assert "12-qubit unsolved register" in md


def test_no_kato_temple_key_anywhere(script, results, tmp_path):
    out = tmp_path / "out"
    script.main(["--results", str(results), "--out", str(out)])
    pat = re.compile(r"kato_temple(?!_exact_E1)")
    for name, b in read_tree(out).items():
        if name.endswith(".pdf"):
            continue
        assert not pat.search(b.decode()), name
    md = (out / "five_encodings_report.md").read_text()
    assert "kato_temple_exact_E1" in md and "simulator only" in md                 # the allowed key, labelled


def test_check_is_deterministic_and_detects_a_change(script, results, tmp_path, capsys):
    a, b = tmp_path / "a", tmp_path / "b"
    assert script.main(["--results", str(results), "--out", str(a)]) == 0
    assert script.main(["--results", str(results), "--out", str(b)]) == 0
    assert read_tree(a) == read_tree(b)                                           # byte-identical incl. the PDFs
    assert script.main(["--results", str(results), "--check", "--out", str(a)]) == 0
    assert script.main(["--results", str(results), "--check", "--out", str(a)]) == 0
    assert "CHECK PASS" in capsys.readouterr().out
    (a / "tables" / "T1_qubits.csv").write_text("changed\n")
    assert script.main(["--results", str(results), "--check", "--out", str(a)]) == 1
    assert "differs: tables/T1_qubits.csv" in capsys.readouterr().out
    assert script.main(["--results", str(results), "--check", "--out", str(tmp_path / "missing")]) == 1


def test_dirty_provenance_is_refused(script, results, tmp_path, capsys):
    f = results / "counts" / "general_spinnet_2x2.json"
    d = json.loads(f.read_text())
    d["provenance"]["git_dirty_study"] = True
    f.write_text(json.dumps(d))
    assert script.main(["--results", str(results), "--out", str(tmp_path / "o")]) == 2
    err = capsys.readouterr().err
    assert "general_spinnet_2x2.json" in err and "git_dirty_study" in err
    assert not (tmp_path / "o" / "five_encodings_report.md").exists()
    d["provenance"]["git_dirty_study"] = False
    d["provenance"]["provenance_errors"] = ["git failed"]
    f.write_text(json.dumps(d))
    assert script.main(["--results", str(results), "--out", str(tmp_path / "o")]) == 2
    d["provenance"].pop("git_dirty_study")
    d["provenance"]["provenance_errors"] = []
    f.write_text(json.dumps(d))
    assert script.main(["--results", str(results), "--out", str(tmp_path / "o")]) == 2               # a missing flag is not "clean"


def test_shots_needed_is_a_max_over_seeds_and_totals_are_circuits_times_shots(script, results, tmp_path):
    out = tmp_path / "out"
    script.main(["--results", str(results), "--out", str(out)])
    rows = list(__import__("csv").DictReader((out / "tables" / "T7_shots_needed.csv").open()))
    # error = 0.5/shots + 0.01*seed with seeds 1, 2: the max over seeds is 0.5/shots + 0.02, so 1e-2 is never reached, 1e-1 is not a level
    assert all(r["shots per circuit (max over 5 seeds <= threshold)"] == "" for r in rows)
    # make seed-2 records reach the level at 100 shots: error at 100 shots = 0.005 + ... -> set all errors below 1e-2 at 100 shots
    for f in (results / "skqd").glob("*.json"):
        d = json.loads(f.read_text())
        for r in d["records"]:
            r["error"] = 0.02 if r["shots"] == 10 else (0.004 if r["seed"] == 1 else 0.009)
        f.write_text(json.dumps(d))
    script.main(["--results", str(results), "--out", str(out)])
    rows = list(__import__("csv").DictReader((out / "tables" / "T7_shots_needed.csv").open()))
    got = [r for r in rows if r["error threshold"] == "0.01"]
    assert got and all(r["shots per circuit (max over 5 seeds <= threshold)"] == "100" for r in got)
    for r in got:
        assert int(r["total shots (circuits x shots)"]) == 100 * int(r["circuits per cell"])
    md = (out / "five_encodings_report.md").read_text()
    assert "not a confidence level" in md and "per circuit" in md


def test_certificates_only_where_the_gap_holds_and_the_missing_bound_is_stated(script, tmp_path):
    root = tmp_path / "results"
    make_results(root, gap_b1=False)
    out = tmp_path / "out"
    assert script.main(["--results", str(root), "--out", str(out)]) == 0
    md = (out / "five_encodings_report.md").read_text()
    assert "has no certified lower bound on $E_0$ anywhere in this grid" in md
    rows = list(__import__("csv").DictReader((out / "tables" / "T7_certificates.csv").open()))
    b1 = [r for r in rows if r["sector"] == "$B=1$"]
    assert b1 and all(r["gap_assumption_holds"] == "0" and r["weinstein contains E0 (among gap holds)"] == "0" for r in b1)
    assert all(r["largest shots: largest certified width r_H over those"] == "" for r in b1)
    b0 = [r for r in rows if r["sector"] == "$B=0$"]
    assert all(int(r["gap_assumption_holds"]) == int(r["records"]) for r in b0)


def test_t_counts_error_bound_and_cz_spread_present(script, results, tmp_path):
    out = tmp_path / "out"
    script.main(["--results", str(results), "--out", str(out)])
    rows = list(__import__("csv").DictReader((out / "tables" / "T4_steps.csv").open()))
    for r in rows:
        assert abs(float(r["synthesis error bound (rotations × 1e-6)"]) - 9e-6) < 1e-18          # 9 rotations x 1e-6
        assert r["CZ min"] and r["CZ max"] and int(r["CZ max"]) == int(r["CZ min"]) + 1            # spread over seeds 7/8/9
    md = (out / "five_encodings_report.md").read_text()
    assert "per rotation" in md and "audit 003 N5" in md
    terms = list(__import__("csv").DictReader((out / "tables" / "T3_terms.csv").open()))
    assert {"CZ all-to-all, mean of seeds", "CZ min over seeds", "CZ max over seeds"} <= set(terms[0])


def test_unit_codec_equality_is_computed_not_asserted(script, results, tmp_path):
    out = tmp_path / "out"
    script.main(["--results", str(results), "--out", str(out)])
    md = (out / "five_encodings_report.md").read_text()
    # synthetic data: spinnet and lsh share every indices_sha256 (name-independent), twelve differs
    m = re.search(r"equal `indices_sha256` in (\d+) of (\d+) records", md)
    assert m and m.group(1) == m.group(2) and int(m.group(1)) > 0
    # break one record of lsh: the report must say so
    f = results / "skqd" / "lsh_2x2_g4.json"
    d = json.loads(f.read_text())
    d["records"][0]["indices_sha256"] = "different"
    f.write_text(json.dumps(d))
    script.main(["--results", str(results), "--out", str(out)])
    m = re.search(r"equal `indices_sha256` in (\d+) of (\d+) records", (out / "five_encodings_report.md").read_text())
    assert int(m.group(1)) == int(m.group(2)) - 1


def test_inconsistent_sources_stop_the_run(script, results, tmp_path, capsys):
    f = results / "counts" / "table_variants.json"
    d = json.loads(f.read_text())
    d["rows"][0]["general"]["cx"] += 1
    f.write_text(json.dumps(d))
    assert script.main(["--results", str(results), "--out", str(tmp_path / "o")]) == 2
    assert "table_variants.json disagrees" in capsys.readouterr().err


def test_fixes_after_tester_036(script, results, tmp_path):
    out = tmp_path / "out"
    assert script.main(["--results", str(results), "--out", str(out)]) == 0
    md = (out / "five_encodings_report.md").read_text()
    assert "fraction of all single flips caught by each check" in md and "fraction of detected flips" not in md          # 6.1
    assert "`twelve` at 2x2, $B=0$: 2000 of 2704486 strings; $B=1$: 2000 of 2704486 strings" in md                        # 6.2 (read from the JSON)
    assert "$g^2=4$, $m=0.75$" in md and "$\\theta=0.25$" in md and "were not costed" not in md and "was not costed" in md     # 6.3 (theta from the counts JSON)
    assert "per sector ($B=0$, $B=1$): 0 of 2000 sampled strings had an undetected flip (no undetected flip among 40000 flips per sector" in md                # 6.4, R2
    assert "the fraction of strings with an undetected flip is below $3/2000=0.0015$ at 95 % confidence, assuming independent strings" in md
    assert md.count("rule of three") == 1                                                                                   # stated once
    assert "This is an association over three encodings, not a cause" in md and "qubits per basis state" not in md          # R1
    assert "weight in the exact ground state is below $1\\cdot10^{-8}$ each" in md and "at least $1-1\\cdot10^{-3}$" in md and "`skqd.skqd.support_metrics`" in md  # R3
    assert "Records at the rounding floor" in md or "How good the certificates are" in md                                  # R4 (synthetic errors are above the floor)
    assert "is a sample" in md
    assert "| outer wires kept at zero: smallest error |" in md and "Used as it is" in md                                  # r05 table in the markdown
    assert "data qubits at 2x2" in md and "reports/audits/004-m5-gate.md" in md                                             # 6.5, 6.11
    assert "lattice units" in md and "do not depend on whether the `general` or the `compressed`" in md                     # 6.10, 6.13
    assert "unsolved register by lattice" in md                                                                             # 6.9
    assert "How fast SKQD converges" in md and "How good the certificates are" in md                                        # 6.6
    assert "identical CZ counts" not in md                                                                                 # synthetic spread is 1 CZ
    assert "The largest difference between the best and the worst transpiler seed" in md


def test_zero_cz_spread_columns_are_replaced_by_a_sentence(script, results, tmp_path):
    for f in (results / "counts").glob("*_2x2.json"):
        d = json.loads(f.read_text())
        for t in d["terms"]:
            for x in t["cz_all_to_all"]["per_seed"].values():
                x["cz"] = 5
        for st in d["steps"]:
            for x in st["cz"]["per_seed"].values():
                x["cz"] = 7
        f.write_text(json.dumps(d))
    out = tmp_path / "out"
    assert script.main(["--results", str(results), "--out", str(out)]) == 0
    md = (out / "five_encodings_report.md").read_text()
    assert "identical CZ counts" in md and "largest seed spread" not in md and "| CZ min |" not in md


def test_link_direction_cross_check_fails_loudly(script, results, tmp_path, capsys):
    f = results / "counts" / "general_twelve_2x2.json"
    d = json.loads(f.read_text())
    for t in d["terms"]:
        if t["kind"] == "hop":
            t["wires"] = 12                                              # x and y links with the same wire count: the geometry does not match
    f.write_text(json.dumps(d))
    assert script.main(["--results", str(results), "--out", str(tmp_path / "o")]) == 2
    assert "Ladder" in capsys.readouterr().err


def test_support_constants_are_read_from_the_package(script):
    eps, thr = script.support_constants()
    from skqd.skqd import support_metrics
    import inspect
    assert eps == inspect.signature(support_metrics).parameters["eps"].default and thr == 1e-8 and eps == 1e-3


def test_certificate_ratio_exclusion_is_counted(script, results, tmp_path):
    for f in (results / "skqd").glob("*_2x2_g4.json"):
        d = json.loads(f.read_text())
        for r in d["records"]:
            if r["shots"] == 100:
                r["error"] = 1e-15
        f.write_text(json.dumps(d))
    out = tmp_path / "out"
    assert script.main(["--results", str(results), "--out", str(out)]) == 0
    md = (out / "five_encodings_report.md").read_text()
    assert "Records at the rounding floor (error below $1\\cdot10^{-12}$) are left out of the ratio because it is then undefined: 2x2: 12 of 24" in md


def test_step_6_3_audit_005_notes(script, results, tmp_path):
    out = tmp_path / "out"
    assert script.main(["--results", str(results), "--out", str(out)]) == 0
    md = (out / "five_encodings_report.md").read_text()
    import hashlib
    sha = hashlib.sha256((STUDY / "scripts" / "m6_report.py").read_bytes()).hexdigest()
    assert sha in md and "python scripts/m6_report.py --out results/report" in md and "Nothing else." in md and "from nothing else" not in md      # N6
    assert "`skqd.lattice.Ladder`" in md and "`skqd.skqd.support_metrics`" in md
    assert "**Different constructions are being compared.**" in md and "package CircuitFactory.hop_gates" in md                          # N1
    assert "**T5 compares plaquettes only**" in md and "Implied package plaquette CX" in md and "baseline rather than a competitor" not in md
    assert "**Spectral gaps**" in md                                                                                                     # N2
    gaps = list(__import__("csv").DictReader((out / "tables" / "T7_spectral_gaps.csv").open()))
    assert gaps and all(abs(float(r["gap E1-E0"]) - (2.0 if r["sector"] == "$B=0$" else 0.005)) < 1e-12 for r in gaps)
    assert "gap E1-E0 of the sector" in (out / "tables" / "T7_shots_needed.csv").read_text() and "gap E1-E0 of the sector" in (out / "tables" / "T7_certificates.csv").read_text()
    assert "threshold $1\\cdot10^{-2}$ exceeds the gap in 2x2 $g^2=4$ $B=1$ ($5.00\\cdot10^{-3}$)" in md
    assert "**SKQD protocol**" in md and "plus the reference states, which are always in it" in md                                      # N3
    assert "Decoder strength plays no part in these SKQD results" in md and "rejected 0 of the" in md                                     # study question
    assert "no SKQD answer" in md
    assert "Which check rejects the flips first" in md and "(order: twelve: sector → site;" in md                                       # N5 (synthetic keys)
    assert "**every** single flip of each drawn string is tested (`twelve` 2x2: 2000 strings $\\times$ 20 bits = 40000 flips per sector)" in md
    assert "under the sampling distribution" in md
    assert "a flag or the intertwiner label" in md and "Notes cited as" in md                                                           # N9


def test_paired_twelve_unit_counts_rounding_ties_as_equal(script):
    from types import SimpleNamespace as NS

    def rec(er):
        return {"ER": er, "E0": -1.0, "error": er + 1.0, "size": 10}
    cells = {("twelve", 3, 4.0, 0, 10): [rec(-0.5), rec(-0.4), rec(-0.3), rec(-0.2)],
             ("spinnet", 3, 4.0, 0, 10): [rec(-0.4), rec(-0.4 + 1e-16), rec(-0.4), rec(-0.2)]}
    D = NS(lattices=[2, 3], cells=cells)
    lower, higher, equal, ratios, grow = script.paired_twelve_unit(D)
    assert (lower, higher, equal) == (1, 1, 2) and len(ratios) == 1 and grow == [0.0]


def test_package_plaquette_uses_one_cx_counting_for_both_terms(script, results, tmp_path):
    """D1: the package step CX is raw (cp not lowered), the general step CX is lowered; the implied package plaquette CX must lower the cp
    gates of the package step before subtracting (a mixed count would undercount by 2 per cp)."""
    D = script.load(results)
    f = script.package_plaquette_facts(D)[0]
    row = next(r for r in D.table_variants["rows"] if r["encoding"] == "spinnet")
    cp = row["package_synthesis"]["ir_gates"]["cp"]
    assert cp == 3 and script.CX_PER_CP == 2
    assert f["lowered"] == 99 + 2 * cp
    assert f["implied"] == (99 + 2 * cp) - (row["general"]["cx"] - row["general"]["shares"]["plaq"]["cx"])
    assert f["implied"] != 99 - (row["general"]["cx"] - row["general"]["shares"]["plaq"]["cx"])        # the mixed counting differs by 2 cp = 6
    out = tmp_path / "out"
    assert script.main(["--results", str(results), "--out", str(out)]) == 0
    md = (out / "five_encodings_report.md").read_text()
    assert f"{f['implied']} CX (" in md and "with its `cp` gates lowered to 2 CX each" in md
    t5 = list(__import__("csv").DictReader((out / "tables" / "T5_package_baseline.csv").open()))[0]
    assert int(t5["package CX, cp lowered to CX (counting of the other columns)"]) == 99 + 6
    assert int(t5["package CX (cp lowered) minus general CX"]) == 99 + 6 - row["general"]["cx"]


def test_pattern_complete_wording_and_computed_cover_numbers(script, results, tmp_path):
    out = tmp_path / "out"
    assert script.main(["--results", str(results), "--out", str(out)]) == 0
    md = (out / "five_encodings_report.md").read_text()
    assert "pattern-complete cover" in md and "METHODS §8" in md and "tests/acceptance/m7/test_verify_patterns.py" in md
    assert "exact on every data-qubit pattern of the term circuit that occurs in the sectors $2B=0,2$" in md
    assert "a **step** circuit is exact on the reference states" in md
    # synthetic: per encoding 1 hop row with 2 added columns out of 3 + 2 term rows
    for e in ENCS:
        assert f"{e}: 1 of 5 term rows, 2 added columns" in md
    assert "local-cover caveat" not in md and "full local cover" not in md and "the local-cover errors" not in md
    assert "pattern-complete cover of every plaquette" in md


def _edit_verify(results, name, fn):
    f = results / "verify" / name
    d = json.loads(f.read_text())
    fn(d)
    f.write_text(json.dumps(d))


def test_old_or_mixed_verify_files_are_refused(script, results, tmp_path, capsys):
    out = tmp_path / "o"
    # (1) one file declares the old cover
    _edit_verify(results, "general_spinnet_2x2.json", lambda d: d["provenance"]["parameters"].__setitem__("cover", "FULL local cover, sectors 2B = 0 and 2"))
    assert script.main(["--results", str(results), "--out", str(out)]) == 2
    assert "general_spinnet_2x2.json" in capsys.readouterr().err
    _edit_verify(results, "general_spinnet_2x2.json", lambda d: d["provenance"]["parameters"].__setitem__("cover", COVER))
    assert script.main(["--results", str(results), "--out", str(out)]) == 0
    # (2) a term row without n_label_cover (also in an r05 file)
    _edit_verify(results, "general_lsh_2x2.json", lambda d: d["terms"][2].pop("n_label_cover"))
    assert script.main(["--results", str(results), "--out", str(out)]) == 2
    assert "without n_label_cover" in capsys.readouterr().err
    _edit_verify(results, "general_lsh_2x2.json", lambda d: d["terms"][2].__setitem__("n_label_cover", 8))
    _edit_verify(results, "twelve_r05_F2_005_2x2.json", lambda d: d["rows"][0].pop("n_label_cover"))
    assert script.main(["--results", str(results), "--out", str(out)]) == 2
    _edit_verify(results, "twelve_r05_F2_005_2x2.json", lambda d: d["rows"][0].__setitem__("n_label_cover", 7))
    # (3) a missing cover key altogether
    _edit_verify(results, "compressed_twelve_2x2.json", lambda d: d["provenance"]["parameters"].pop("cover"))
    assert script.main(["--results", str(results), "--out", str(out)]) == 2


def test_plaquette_rows_must_have_no_added_columns(script, results, tmp_path, capsys):
    _edit_verify(results, "compressed_lsh_2x2.json", lambda d: d["terms"][0].__setitem__("n_columns", 9))
    assert script.main(["--results", str(results), "--out", str(tmp_path / "o")]) == 2
    err = capsys.readouterr().err
    assert "plaquette row plaq0" in err and "n_columns 9 != n_label_cover 7" in err


# ------------------------------------------------------------------------------------------------ step 7.6: --with-m7
M7_TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
SHA = {t: (str(i) * 64)[:64] for i, t in enumerate(M7_TASKS)}


def _entry(task, eid, rnd, fam, key, valid=True, reason="ok", summary="SUMMARY: s", disc=()):
    return {"id": eid, "round": rnd, "family": fam, "parent": None if fam == "seed" else "000", "valid": valid, "reason": reason, "message": "" if valid else "wrong angle at case x",
            "error": 1e-14 if valid else 0.3, "key": key if valid else None, "metrics": {"cx": key[0]}, "program": f"compress/programs/{task}/{fam}/{eid}.py",
            "program_sha256": SHA[task], "summary": summary, "discoveries": list(disc), "mode": "full", "n_lattice_rows": 3, "lattice_cover": ["pattern"],
            "lattice_max_error": 1e-14}


M7_POINT = (4.0, 0.75)


def add_m7(root, loop=True):
    root = pathlib.Path(root)
    for enc in ENCS:
        c = make_counts(enc, "compressed")
        c["variant"] = "m7"
        c["provenance"] = dict(c["provenance"], parameters=dict(c["provenance"].get("parameters", {}), theta=0.25, g2=M7_POINT[0], m=M7_POINT[1],
                                                                  theta_rule="dt of the B = 0 sector at g2 = 4 (counts do not depend on the angle; T(eps) does)"))
        task = {"twelve": "twelve-hop", "spinnet": "spinnet-hop", "lsh": "lsh-transcoder"}[enc]
        for t in c["terms"]:
            t["variant"] = "m7"
            t["m7_adopted"] = t["kind"] == "hop"
            t["m7_entry"] = "r02-F1-002" if t["kind"] == "hop" else None
            t["m7_task"] = task if t["kind"] == "hop" else None
            t["m7_program"] = "p.py" if t["kind"] == "hop" else None
            t["m7_program_sha256"] = SHA[task] if t["kind"] == "hop" else None
            t["m7_all"] = [f"{task}/r02-F1-002"] if t["kind"] == "hop" else []
            t["cx_compressed"] = t["logical"]["cx"]
            t["m7_fallback"] = None
            if t["kind"] == "hop":
                t["logical"]["cx"] //= 2
                t["wires"] += 1
        for cc in c["steps"][0]["circuits"]:
            cc["variant"] = "m7"
            cc["m7_entry"], cc["m7_task"], cc["m7_program_sha256"], cc["m7_all"] = None, None, None, []
            if cc["kind"] == "hop":
                cc["logical"]["cx"] //= 2
                cc["m7_entry"], cc["m7_task"], cc["m7_program_sha256"], cc["m7_all"] = "r02-F1-002", task, SHA[task], [f"{task}/r02-F1-002"]
        s = c["steps"][0]
        cx = sum(x["logical"]["cx"] for x in s["circuits"])
        s["logical_whole_step"]["cx"] = s["logical_sum_of_circuits"]["cx"] = cx
        c["summary"] = {"status": "PASS", "n_terms_adopted": 4, "n_terms": len(c["terms"]), "n_fallbacks": 0, "fallbacks": []}
        put(root, f"counts/m7_{enc}_2x{LX}.json", c)
        terms = [{"term": "plaq0", "error": 1e-14, "n_columns": 7, "n_label_cover": 7}, {"term": "diag", "error": 2e-14, "n_columns": 9, "n_label_cover": 5},
                 {"term": "hop0", "error": 3e-14, "n_columns": 10, "n_label_cover": 8}]
        put(root, f"verify/m7_{enc}_2x{LX}.json", {"provenance": prov(parameters={"cover": COVER}), "encoding": enc, "Lx": LX, "variant": "m7", "terms": terms,
                                                   "summary": {"max_error": 3e-14, "tol": 1e-10, "status": "PASS", "n_fallbacks": 0}})
    for t in M7_TASKS:
        ents = [_entry(t, "r00-seed-000", 0, "seed", [100, 5000, 50, 9]), _entry(t, "r01-F1-001", 1, "F1", [60, 5000, 40, 9]),
                _entry(t, "r01-F2-001", 1, "F2", [0, 0, 0, 0], valid=False, reason="inexact"),
                _entry(t, "r02-F1-002", 2, "F1", [50, 4900, 30, 9], disc=["DISCOVERY: a thing found"])]
        put(root, f"compress/{t}.json", {"provenance": prov(), "task": t, "encoding": "x", "loop": ({"task": t, "stop_reason": "b", "stop_reason_text": "round maximum reached", "proposer_runs": 8,
                                                                                                        "rounds": 2, "families": ["F1", "F2"]} if loop else None),
                                         "archive_problems": [], "best": {"id": "r02-F1-002"}, "adopted": {"id": "r02-F1-002", "key": [50, 4900, 30, 9], "program": "p.py", "program_sha256": SHA[t], "family": "F1"},
                                         "entries": ents, "summary": {"status": "PASS"}})


def test_m7_files_are_ignored_without_the_flag(script, results, tmp_path):
    script.render(results, tmp_path / "a")
    add_m7(results)
    script.render(results, tmp_path / "b")
    assert read_tree(tmp_path / "a") == read_tree(tmp_path / "b")
    assert "m7" not in (tmp_path / "b" / "five_encodings_report.md").read_text().split("## 5. Provenance")[1]


def test_with_m7_renders_rows_loop_section_and_the_command(script, results, tmp_path, capsys):
    add_m7(results)
    script.render(results, tmp_path / "m", with_m7=True)
    md = (tmp_path / "m" / "five_encodings_report.md").read_text()
    assert "python scripts/m6_report.py --with-m7 --out results/report" in md and "python scripts/m6_report.py --with-m7 --check" in md
    assert "### T8. The compression loop and variant `m7`" in md and "Hopping-compression loop (M7) results" not in md
    assert "| m7 |" in md and "loop: twelve-hop/r02-F1-002" in md or "loop: twelve-hop/r02-F1-002" in (tmp_path / "m" / "tables" / "T3_terms.csv").read_text()
    for name in ("T8_loop_tasks", "T8_loop_rounds", "T8_loop_entries"):
        assert (tmp_path / "m" / "tables" / f"{name}.csv").is_file()
    assert "r01-F2-001" in md and "inexact" in md                                    # what failed is named
    assert script.check(results, tmp_path / "m", with_m7=True) == 0
    assert script.check(results, tmp_path / "m", with_m7=False) == 1                  # the check re-renders in the given mode only
    capsys.readouterr()


def test_with_m7_stops_on_an_untraceable_loop_circuit_or_a_missing_digest(script, results, tmp_path):
    add_m7(results)
    f = results / "counts" / "m7_twelve_2x2.json"
    d = json.loads(f.read_text())
    next(t for t in d["terms"] if t["kind"] == "hop")["m7_program_sha256"] = "f" * 64
    f.write_text(json.dumps(d))
    with pytest.raises(script.ReportError, match="not a valid entry"):
        script.render(results, tmp_path / "x", with_m7=True)
    d["terms"][1]["m7_program_sha256"] = SHA["twelve-hop"]
    f.write_text(json.dumps(d))
    (results / "compress" / "lsh-diag.json").unlink()
    with pytest.raises(script.ReportError, match="compress/lsh-diag.json is missing"):
        script.render(results, tmp_path / "y", with_m7=True)


def test_with_m7_reports_a_loop_that_is_not_closed(script, results, tmp_path):
    add_m7(results, loop=False)
    script.render(results, tmp_path / "m", with_m7=True)
    assert "not closed" in (tmp_path / "m" / "five_encodings_report.md").read_text()


def test_t8_states_angles_the_line_and_the_families(script, results, tmp_path):
    add_m7(results)
    script.render(results, tmp_path / "m", with_m7=True)
    md = (tmp_path / "m" / "five_encodings_report.md").read_text()
    thetas, eps, dpts, _ = script.evaluator_constants()
    assert f"first angle only**, $\\theta={thetas[0]:g}$" in md                      # read from the code, not typed in the renderer
    assert "$\\theta=0.2500$" in md and "counts do not depend on the angle" in md      # the m7 angle comes from the counts files
    assert "all lie on the package line $m=\\tfrac{3}{16}g^2$" in md and "$m/g^2=0.1875$" in md and "**understates** the cost" in md
    assert "reports/tests/055" in md and "reports/tests/056" in md and "reports/tests/060" in md and "reports/tests/061" in md
    # families per round: the synthetic archive has F2 only in round 1 (invalid) and F1 in round 2
    assert "round 2: F1 (no entry from F2)" in md
    rounds = (tmp_path / "m" / "tables" / "T8_loop_rounds.csv").read_text().splitlines()
    assert rounds[0].startswith("task,round,entries,valid,invalid,families with an entry,families of the task with no entry,")
    assert any(r.startswith("twelve-hop,2,1,1,0,F1,F2,") for r in rounds)


def test_t8_says_so_when_a_point_is_off_the_line(script, results, tmp_path):
    add_m7(results)
    for f in sorted((results / "counts").glob("*.json")):
        d = json.loads(f.read_text())
        if "terms" in d:
            d["provenance"]["parameters"]["m"] = 0.3
            f.write_text(json.dumps(d))
    script.render(results, tmp_path / "y", with_m7=True)
    md = (tmp_path / "y" / "five_encodings_report.md").read_text()
    assert "Points off the package line" in md and "$m=0.3$" in md and "all lie on the package line" not in md
