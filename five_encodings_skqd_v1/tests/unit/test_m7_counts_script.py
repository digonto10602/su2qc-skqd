"""Step 7.6: structure and CLI of scripts/m7_counts.py (tiny dry runs; the full run is done on a clean worktree by the coordinator)."""
import importlib.util
import json
import pathlib

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("m7_counts_script", STUDY / "scripts" / "m7_counts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def run(script, tmp_path_factory):
    out = tmp_path_factory.mktemp("m7out")
    rc = script.main(["--dry-run", "--out", str(out), "--only", "twelve,2", "--only", "lsh,2"])
    return rc, out


def _load(out, *p):
    return json.load(open(out.joinpath(*p)))


def test_dry_run_writes_the_selected_files_and_the_task_digests(run):
    rc, out = run
    assert rc == 0
    files = sorted(str(p.relative_to(out)) for p in out.rglob("*.json"))
    assert files == ["compress/lsh-diag.json", "compress/lsh-transcoder.json", "compress/spinnet-hop.json", "compress/twelve-hop.json",
                     "counts/m7_lsh_2x2.json", "counts/m7_twelve_2x2.json", "verify/m7_lsh_2x2.json", "verify/m7_twelve_2x2.json"]


def test_counts_rows_name_the_loop_entry_and_never_exceed_compressed(run):
    _, out = run
    c = _load(out, "counts", "m7_twelve_2x2.json")
    assert c["variant"] == "m7" and c["summary"]["status"] == "PASS" and c["summary"]["n_fallbacks"] == 0
    hop = next(r for r in c["terms"] if r["kind"] == "hop")
    assert hop["m7_adopted"] and hop["m7_task"] == "twelve-hop" and hop["m7_entry"] and len(hop["m7_program_sha256"]) == 64
    assert hop["logical"]["cx"] < hop["cx_compressed"] and hop["m7_all"] == [f"twelve-hop/{hop['m7_entry']}"]
    plaq = next(r for r in c["terms"] if r["kind"] == "plaq")
    assert not plaq["m7_adopted"] and plaq["m7_entry"] is None and plaq["logical"]["cx"] == plaq["cx_compressed"]
    st = c["steps"][0]
    assert st["logical_whole_step"]["cx"] < st["cx_compressed_step"] and all(x["variant"] == "m7" for x in st["circuits"])
    l = _load(out, "counts", "m7_lsh_2x2.json")
    assert {x["kind"] for x in l["steps"][0]["circuits"]} >= {"diag", "transcoder", "transcoder_dagger", "hop", "plaq"}
    assert l["steps"][0]["circuits"][0]["kind"] == "diag"                       # the loop's diagonal acts on the LSH register before the transcoder
    assert sorted(r["m7_task"] for r in l["terms"] if r["m7_entry"]) and {r["m7_task"] for r in l["terms"] if r["m7_entry"]} >= {"lsh-diag"}


def test_verify_rows_cover_every_term_on_the_pattern_cover(run):
    _, out = run
    v = _load(out, "verify", "m7_lsh_2x2.json")
    assert v["summary"]["status"] == "PASS" and v["provenance"]["parameters"]["cover"].startswith("dry run")      # the real cover string is m3.COVER
    assert {r["kind"] for r in v["terms"]} == {"diag", "hop", "plaq"}
    for r in v["terms"]:
        assert {"n_columns", "n_label_cover", "error", "cx", "m7_entry"} <= set(r)


def test_compress_digest_has_every_entry_with_hash_and_loop(run):
    _, out = run
    d = _load(out, "compress", "spinnet-hop.json")
    assert d["summary"]["status"] == "PASS" and d["archive_problems"] == [] and d["adopted"]["id"] == d["best"]["id"]
    assert d["loop"]["stop_reason"] in ("a", "b", "c")
    assert d["entries"] and all(len(e["program_sha256"]) == 64 and "discoveries" in e and e["n_lattice_rows"] > 0 for e in d["entries"])


def test_dry_run_refuses_results_dir_and_only_is_validated(script):
    with pytest.raises(SystemExit):
        script.main(["--dry-run", "--only", "twelve,2"])
    with pytest.raises(SystemExit):
        script.main(["--only", "nope,2"])
