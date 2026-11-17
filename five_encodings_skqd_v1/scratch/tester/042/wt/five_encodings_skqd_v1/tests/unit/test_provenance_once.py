"""Step 2.6: provenance is captured once per run, before any output is written."""
import importlib.util
import json
import pathlib
import subprocess

import pytest

import fenc.paths as P
from fenc.provenance import derive, provenance


def _git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def temp_repo(tmp_path, monkeypatch):
    """A clean git repo laid out like the real one: src/, data/references.json, study/ (with results/), vendor name."""
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "data").mkdir()
    (repo / "study" / "results").mkdir(parents=True)
    (repo / "src" / "a.py").write_text("x = 1\n")
    (repo / "data" / "references.json").write_text("{}")
    (repo / "study" / "README.md").write_text("study\n")
    (repo / "study" / "results" / ".keep").write_text("")
    _git(repo, "init", "-q")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    monkeypatch.setattr(P, "REPO", repo)
    monkeypatch.setattr(P, "STUDY", repo / "study")
    monkeypatch.setattr(P, "DATA", repo / "data")
    monkeypatch.setattr(P, "PACKAGE_SRC", repo / "src")
    return repo


def test_a_second_call_after_writing_an_output_would_be_dirty_but_derive_is_not(temp_repo):
    prov0 = provenance(command="x")
    assert prov0["git_dirty_study"] is False and prov0["provenance_errors"] == []
    (temp_repo / "study" / "results" / "out1.json").write_text("{}")           # the run's own first output
    again = provenance(command="x")
    assert again["git_dirty_study"] is True                                      # the bug that capture-once avoids
    d = derive(prov0, parameters={"which": 2})
    assert d["git_dirty_study"] is False and d["parameters"] == {"which": 2}
    assert d["timestamp_utc"] == prov0["timestamp_utc"] and d["git_commit"] == prov0["git_commit"]
    d["sha256"]["new"] = "z"
    assert "new" not in prov0["sha256"]                                          # a deep copy
    assert prov0["parameters"] == {}


def test_a_really_dirty_start_state_is_kept_for_every_output(temp_repo):
    (temp_repo / "study" / "README.md").write_text("edited\n")                   # dirty before the run starts
    prov0 = provenance(command="x")
    assert prov0["git_dirty_study"] is True
    assert derive(prov0, parameters={})["git_dirty_study"] is True


def test_m2_decoder_script_writes_eighteen_outputs_with_the_start_of_run_status(temp_repo, monkeypatch):
    real = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "m2_decoder.py"
    spec = importlib.util.spec_from_file_location("m2_decoder", real)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def dummy(name, Lx, twoB, sample=None, seed=0, sector_known=True):
        return {"n_qubits": 1, "strings_tested": 1, "flips": 1, "detected": 1, "detected_fraction": 1.0,
                "random_acceptance": 0.5, "detected_by": {"x": 1}, "n_strings": 1}

    monkeypatch.setattr(mod, "single_flip", dummy)
    monkeypatch.setattr(mod, "OUT", temp_repo / "study" / "results" / "decoder")
    assert mod.main() == 0
    files = sorted((temp_repo / "study" / "results" / "decoder").glob("*.json"))
    assert len(files) == 18                                                      # 9 with the sector + 9 *_nosector
    docs = [json.load(open(f)) for f in files]
    assert all(d["provenance"]["git_dirty_study"] is False for d in docs)
    assert len({d["provenance"]["timestamp_utc"] for d in docs}) == 1
    assert {d["provenance"]["parameters"]["encoding"] for d in docs} == {"twelve", "spinnet", "lsh"}
    assert sorted(f.name for f in files if f.name.endswith("_nosector.json")) == sorted(
        f"{n}_2x{L}_nosector.json" for n in ("twelve", "spinnet", "lsh") for L in (2, 3, 4))
    assert all(d["provenance"]["seeds"] == [20261116] for d in docs)
    assert all(any(k.endswith("m2_decoder.py") for k in d["provenance"]["sha256"]) for d in docs)
