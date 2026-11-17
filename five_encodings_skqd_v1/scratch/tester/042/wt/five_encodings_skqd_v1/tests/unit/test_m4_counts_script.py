"""Step 4.6: structure and CLI of scripts/m4_counts.py (tiny dry runs; the full run is a gate job)."""
import importlib.util
import json
import pathlib

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("m4_counts_script", STUDY / "scripts" / "m4_counts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def run(script, tmp_path_factory):
    out = tmp_path_factory.mktemp("m4out")
    rc = script.main(["--dry-run", "--out", str(out), "--only", "twelve,2", "--only", "lsh,2"])
    return rc, out


def _load(out, *p):
    return json.load(open(out.joinpath(*p)))


def test_dry_run_writes_exactly_the_selected_files(run):
    rc, out = run
    assert rc == 0
    files = sorted(str(p.relative_to(out)) for p in out.rglob("*.json"))
    assert files == ["counts/compressed_lsh_2x2.json", "counts/compressed_twelve_2x2.json", "counts/table_variants.json",
                     "verify/compressed_lsh_2x2.json", "verify/compressed_twelve_2x2.json", "verify/twelve_r05_F2_005_2x2.json"]


def test_counts_row_format(run):
    _, out = run
    c = _load(out, "counts", "compressed_twelve_2x2.json")
    assert c["variant"] == "compressed" and c["summary"]["status"] == "PASS"
    assert c["provenance"]["parameters"]["dry_run"] is True and "git_commit" in c["provenance"]
    plaq = [r for r in c["terms"] if r["kind"] == "plaq"][0]
    for k in ("term", "kind", "construction", "logical", "ancillas", "T_1e-6", "cz_all_to_all", "wires", "data_qubits", "archive_id",
              "program_sha256", "derived", "variant"):
        assert k in plaq
    assert set(plaq["logical"]) == {"cx", "n_rot", "t_fixed", "depth", "qubits"}
    assert set(plaq["cz_all_to_all"]) >= {"per_seed", "min", "median", "max"}
    assert plaq["archive_id"] == "r05-F4-005" and plaq["variant"] == "compressed" and plaq["logical"]["cx"] == 111
    st = c["steps"][0]
    assert st["label"] == "step" and st["logical_additive"] and st["cz_mode"] == "sum_of_terms" and "cz_attempt" in st
    assert set(st["shares"]) == {"diag", "hop", "plaq", "transcoder"} and st["shares_cx_total_matches_step"]
    assert {x["kind"] for x in st["circuits"]} == {"diag", "hop", "plaq"} and st["n_circuits"] == 6      # the whole 2x2 step, not reduced


def test_lsh_step_has_transcoder_share_and_derived_plaquette(run):
    _, out = run
    c = _load(out, "counts", "compressed_lsh_2x2.json")
    st = c["steps"][0]
    assert st["shares"]["transcoder"]["n_circuits"] == 2 and st["shares"]["transcoder"]["cx"] > 0
    plaq = [r for r in c["terms"] if r["kind"] == "plaq"][0]
    assert plaq["derived"] is True and plaq["archive_id"] is None


def test_verify_row_format(run):
    _, out = run
    v = _load(out, "verify", "compressed_twelve_2x2.json")
    assert v["summary"]["status"] == "PASS" and v["summary"]["max_error"] <= v["summary"]["tol"]
    assert len(v["steps"]) == 2 and all(r["k"] == 1 for r in v["steps"])
    assert v["terms"] and all(r["term"].startswith("plaq") for r in v["terms"])
    assert v["identity_to_general"] and all(r["identical_to_general"] for r in v["identity_to_general"])
    for k in ("g2", "m", "theta", "n_columns", "n_label_cover", "error", "cx", "archive_id", "program_sha256"):
        assert k in v["terms"][0]
    assert v["provenance"]["parameters"]["cover"] == "dry run: first 4 columns"


def test_f2005_row_format(run):
    _, out = run
    f = _load(out, "verify", "twelve_r05_F2_005_2x2.json")
    assert f["encoding"] == "twelve" and f["entry"] == "r05-F2-005" and f["summary"]["status"] == "PASS"
    r = f["rows"][0]
    assert r["none"]["refused"] is True and "message" in r["none"]
    assert set(r["zero"]) >= {"error", "cx", "ancillas", "wires"} and set(r["gauss"]) >= {"error", "cx", "read_qubits_appended"}
    assert f["provenance"]["parameters"]["zero_check"] == "skipped (dry run)" and "n_label_cover" in r


def test_table_row_format(run):
    _, out = run
    t = _load(out, "counts", "table_variants.json")
    assert t["summary"]["checks"]["no_missing_sources"] and not t["missing_sources"]
    assert [(r["encoding"], r["Lx"]) for r in t["rows"]] == [("twelve", 2), ("lsh", 2)]
    r = t["rows"][0]
    assert r["general"]["cx"] > r["compressed"]["cx"]
    assert r["difference_general_minus_compressed"]["cx"] == r["general"]["cx"] - r["compressed"]["cx"]
    assert set(r["compressed"]["shares"]) == {"diag", "hop", "plaq", "transcoder"} and r["package_synthesis"] is None
    assert all(s["sha256"] and "git_commit" in s for s in t["sources"])


def test_dry_run_refuses_results_dir(script):
    with pytest.raises(SystemExit):
        script.main(["--dry-run", "--only", "twelve,2"])


def test_only_option_is_validated(script):
    with pytest.raises(SystemExit):
        script.parse(["--only", "twelve"])
    with pytest.raises(SystemExit):
        script.parse(["--only", "nope,2"])
    with pytest.raises(SystemExit):
        script.parse(["--only", "twelve,5"])
    assert script.parse(["--only", "lsh,3", "--only", "twelve,2"]).only == [("lsh", 3), ("twelve", 2)]


def test_missing_general_source_is_reported_not_hidden(script, tmp_path):
    rc = script.main(["--dry-run", "--what", "table", "--only", "twelve,2", "--out", str(tmp_path), "--general-dir", str(tmp_path / "nowhere")])
    t = json.load(open(tmp_path / "counts" / "table_variants.json"))
    assert rc == 1 and t["summary"]["status"] == "FAIL" and len(t["missing_sources"]) == 2


# ------------------------------------------------------------------------------------------------ audit 003 N6
class _Opts:
    dry_run = True


def test_refusal_helper_accepts_only_the_outer_wire_message(script):
    assert script.is_outer_wire_refusal(ValueError("archive program r05-F2-005 has a 'cx' instruction on outer wires [13]; "
                                                   "use outer='zero' or 'gauss'"))
    assert not script.is_outer_wire_refusal(ValueError("unknown archive entry 'x'"))
    assert not script.is_outer_wire_refusal(RuntimeError("instruction on outer wires"))


PROV = {"git_dirty_study": False, "provenance_errors": []}


def test_f2005_records_the_real_outer_wire_refusal(script):
    doc = script.run_f2005(2, _Opts, PROV)
    assert all(r["none"]["refused"] and script.OUTER_REFUSAL in r["none"]["message"] for r in doc["rows"])


def test_f2005_reraises_any_other_value_error(script, monkeypatch):
    from fenc.terms import twelve

    def other(*a, **k):
        raise ValueError("archive entry 'r05-F2-005' is missing")

    monkeypatch.setattr(twelve, "plaquette_archive", other)
    with pytest.raises(ValueError, match="missing"):
        script.run_f2005(2, _Opts, PROV)


def test_verify_and_f2005_use_the_pattern_complete_cover(script, tmp_path):
    """Plan 004 step 7.0c (not a dry run): plaquette covers are complete under the label cover, so n_columns == n_label_cover; the field and the
    cover description are present in the compressed and the r05 files."""
    from fenc import verify

    assert script.main(["--only", "lsh,2", "--what", "verify", "--out", str(tmp_path)]) == 0
    assert script.main(["--only", "twelve,2", "--what", "f2005", "--out", str(tmp_path)]) == 0
    v = _load(tmp_path, "verify", "compressed_lsh_2x2.json")
    f = _load(tmp_path, "verify", "twelve_r05_F2_005_2x2.json")
    for doc, rows in ((v, v["terms"]), (f, f["rows"])):
        assert doc["summary"]["status"] == "PASS" and doc["provenance"]["parameters"]["cover"].startswith("pattern-complete")
        assert rows and all(r["n_columns"] == r["n_label_cover"] == len(verify.local_cover(2, "plaq", int(r["term"][4:]))) for r in rows)
