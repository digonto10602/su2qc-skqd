"""Step 8.4: structure and CLI of scripts/m8_angles.py (tiny dry runs; the production run is done on a clean worktree by the coordinator)."""
import copy
import importlib.util
import json
import pathlib

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("m8_angles_script", STUDY / "scripts" / "m8_angles.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def run(script, tmp_path_factory):
    out = tmp_path_factory.mktemp("m8out")
    rc = script.main(["--dry-run", "--out", str(out)])
    return rc, out


def _load(out, *p):
    return json.loads(out.joinpath(*p).read_text())


def test_dry_run_writes_angles_files_parts_and_the_merge(run):
    rc, out = run
    assert rc == 0
    files = sorted(str(p.relative_to(out)) for p in out.rglob("*.json"))
    assert files[:2] == ["angles/general_twelve_2x2.json", "angles/m7_twelve_2x2.json"]
    assert "rerank/lsh-transcoder.json" in files and len([f for f in files if f.startswith("rerank_parts/lsh-transcoder/")]) == 7


def test_angles_file_has_the_contract_keys_and_passes(run):
    _, out = run
    for v in ("general", "m7"):
        d = _load(out, "angles", f"{v}_twelve_2x2.json")
        assert set(d) == {"provenance", "encoding", "Lx", "variant", "eps_T", "protocol", "points", "rows", "stats", "sources", "summary"}
        assert d["summary"]["status"] == "PASS" and set(d["summary"]["checks"]) == {
            "cx_constant_over_points", "n_rot_constant_over_points", "sources_constant_over_points", "step_is_sum_of_circuits", "provenance", "clean_tree"}
        assert [p["id"] for p in d["points"]] == [r["point"] for r in d["rows"]] == ["gen:0.37", "gen:-0.91", "prod:g2=4:2B=0:k=1"]
        assert set(d["rows"][0]) == {"point", "step", "circuits", "terms"} and set(d["rows"][0]["step"]) == {"cx", "n_rot", "t_fixed", "T", "n_circuits"}
        assert set(d["stats"]["step"]) == {"cx", "T_min", "T_max", "T_sum", "n_points", "T_mean", "T_mean_production", "T_counting_point"}
        assert set(d["sources"]) == {"terms", "circuits", "constant_over_points", "n_circuits", "n_uncompressed_circuits", "cx_step", "cx_uncompressed",
                                     "n_fallbacks"}
        assert d["stats"]["step"]["T_counting_point"] == d["rows"][2]["step"]["T"]
    g, m = _load(out, "angles", "general_twelve_2x2.json"), _load(out, "angles", "m7_twelve_2x2.json")
    assert g["sources"]["n_uncompressed_circuits"] == g["sources"]["n_circuits"] and m["sources"]["n_uncompressed_circuits"] < m["sources"]["n_circuits"]
    assert m["sources"]["cx_step"] < g["sources"]["cx_step"] and m["sources"]["n_fallbacks"] == 0


def test_rerank_part_and_merge_have_the_contract_keys(run):
    _, out = run
    part = _load(out, "rerank_parts", "lsh-transcoder", "r00-seed-000.json")
    assert part["summary"]["status"] == "PASS" and part["points"] == ["gen:0.37", "gen:-0.91"]
    e = part["entry"]
    assert e["baseline_builds"] == e["baseline_same_builds"] == e["n_builds"] == 4 and e["reproduces_archive"] is True       # the seed: positive control
    d = _load(out, "rerank", "lsh-transcoder.json")
    assert set(d) == {"provenance", "task", "encoding", "aggregate", "eps_T", "points", "n_points", "entries", "ranking_single", "ranking_multi", "best_single",
                      "best_multi", "adopted", "adopted_rank_multi", "adopted_is_best_multi", "adopted_dominated_by", "summary"}
    assert d["summary"]["status"] == "PASS" and set(d["summary"]["checks"]) == {
        "every_entry_reproduces_its_archived_cases", "cx_is_the_same_at_every_point", "archive_consistent", "parts_from_one_clean_commit", "provenance"}
    assert [x["id"] for x in d["entries"]] == sorted(x["id"] for x in d["entries"]) and len(d["entries"]) == 7
    assert d["adopted"] == d["best_multi"] and d["adopted_rank_multi"] == 1 and d["adopted_dominated_by"] == []
    for x in d["entries"]:
        assert {"id", "round", "family", "program", "program_sha256", "key_single", "rows", "reproduces_archive", "key_multi", "T_by_point", "cases"} <= set(x)


def test_a_dry_run_is_refused_inside_results(script):
    res = script.RESULTS
    for out in (res, res / "angles", res / "x" / "y"):
        with pytest.raises(SystemExit, match="must not write into results"):
            script.main(["--dry-run", "--out", str(out)])


def test_argument_errors(script, tmp_path):
    for argv in ([], ["--what", "rerank"], ["--what", "angles", "--only", "twelve,9"], ["--what", "rerank", "--task", "nope"],
                 ["--what", "rerank", "--entry", "r00-seed-000"], ["--what", "angles", "--variant", "other"]):
        with pytest.raises(SystemExit) as ei:
            script.main(argv + ["--out", str(tmp_path)])
        assert ei.value.code == 2


def _prov(script, commit="abc1234"):
    return {"git_commit": commit, "provenance_errors": []}


def test_merge_refuses_parts_that_are_dirty_or_from_another_commit(script, run, tmp_path):
    _, out = run
    f = out / "rerank_parts" / "lsh-transcoder" / "r00-seed-000.json"
    good = json.loads(f.read_text())
    entry = {"id": good["entry"]["id"], "program_sha256": good["entry"]["program_sha256"]}
    good["provenance"].update(git_commit="abc1234", git_dirty_study=False, git_dirty_package_src=False, provenance_errors=[])
    p = tmp_path / "part.json"

    def refused(mutate, match):
        d = copy.deepcopy(good)
        mutate(d)
        p.write_text(json.dumps(d))
        with pytest.raises(script.PartError, match=match):
            script.read_part(p, "lsh-transcoder", entry, _prov(script))

    p.write_text(json.dumps(good))
    assert script.read_part(p, "lsh-transcoder", entry, _prov(script))["entry"]["id"] == "r00-seed-000"       # a clean part of the same commit is read
    refused(lambda d: d["provenance"].update(git_dirty_study=True), "dirty")
    refused(lambda d: d["provenance"].update(git_dirty_package_src=True), "dirty")
    refused(lambda d: d["provenance"].update(git_dirty_study=None), "dirty")
    refused(lambda d: d["provenance"].update(provenance_errors=["git: boom"]), "provenance errors")
    refused(lambda d: d["provenance"].update(git_commit="deadbee"), "commit")
    refused(lambda d: d["entry"].update(program_sha256="0" * 64), "not the part")
    refused(lambda d: d["summary"].update(status="FAIL"), "status FAIL")
    p.write_text(json.dumps(good))
    with pytest.raises(script.PartError, match="commit"):                          # the merge itself runs on another commit
        script.read_part(p, "lsh-transcoder", entry, _prov(script, "1111111"))
    dirty = copy.deepcopy(good)
    dirty["provenance"]["git_dirty_study"] = True
    p.write_text(json.dumps(dirty))
    assert script.read_part(p, "lsh-transcoder", entry, _prov(script), allow_dirty=True)["entry"]["id"] == "r00-seed-000"      # dry runs only


def test_the_merge_computes_a_missing_part_and_reads_an_existing_one(script, tmp_path):
    out = tmp_path / "o"
    assert script.main(["--dry-run", "--out", str(out), "--only", "twelve,2", "--variant", "general"]) == 0
    part = out / "rerank_parts" / "lsh-transcoder" / "r00-seed-000.json"
    stamp = part.stat().st_mtime_ns
    part.with_name("r01-F1-001.json").unlink()
    assert script.main(["--dry-run", "--out", str(out), "--only", "twelve,2", "--variant", "general"]) == 0
    assert part.stat().st_mtime_ns == stamp and part.with_name("r01-F1-001.json").is_file()


def test_a_production_merge_stops_at_a_part_from_another_commit(script, run, tmp_path, capsys):
    import shutil

    _, out = run
    parts = tmp_path / "rerank_parts"
    shutil.copytree(out / "rerank_parts", parts)
    f = parts / "lsh-transcoder" / "r00-seed-000.json"
    d = json.loads(f.read_text())
    d["provenance"]["git_commit"] = "deadbee"
    f.write_text(json.dumps(d))
    assert script.main(["--what", "rerank", "--task", "lsh-transcoder", "--out", str(tmp_path)]) == 2
    err = capsys.readouterr().err                           # refused for the commit, or for the dirty tree this test may run in
    assert not (tmp_path / "rerank").exists() and err.startswith("error: part ") and ("deadbee" in err or "dirty tree" in err)


def test_an_angles_file_made_on_a_dirty_tree_is_not_a_pass(script):
    """The same condition as `parts_from_one_clean_commit` of the rerank merge: a production angles file needs a clean tree (a dry run may be dirty)."""
    import argparse

    base = {"git_commit": "abc1234", "provenance_errors": [], "git_dirty_study": True, "git_dirty_package_src": False, "parameters": {}}
    d = script.run_angles("twelve", 2, "general", argparse.Namespace(dry_run=False), base)          # all 21 points, about 12 s
    assert d["summary"]["checks"]["clean_tree"] is False and d["summary"]["status"] == "FAIL"
    assert all(ok for k, ok in d["summary"]["checks"].items() if k != "clean_tree")                 # nothing else failed: the tree is the only cause
    dry = script.run_angles("twelve", 2, "general", argparse.Namespace(dry_run=True), base)
    assert dry["summary"]["checks"]["clean_tree"] is True and dry["summary"]["status"] == "PASS"
