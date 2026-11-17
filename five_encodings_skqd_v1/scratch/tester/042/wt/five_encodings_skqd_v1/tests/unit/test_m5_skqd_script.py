"""Step 5.5: scripts/m5_skqd.py -- CLI, record format, parts and merging, summary aggregation, missing-record listing."""
import importlib.util
import json
import pathlib

import pytest

from fenc.params import ENCODINGS, SEEDS, SHOTS

STUDY = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("m5_skqd_script", STUDY / "scripts" / "m5_skqd.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load(out, name):
    return json.load(open(pathlib.Path(out) / "skqd" / name))


def test_cli_tiny_part_file_name_and_record_format(script, tmp_path):
    rc = script.main(["--enc", "lsh", "--lattice", "2", "--g2", "4", "--sector", "1", "--shots", "10", "30",
                      "--seeds", "20261116", "20261117", "--out", str(tmp_path)])
    assert rc == 0
    files = sorted(p.name for p in (tmp_path / "skqd").iterdir())
    assert files == ["lsh_2x2_g4_B1_s10-30_r20261116-20261117.json"]               # a part: every restriction is in the name
    d = _load(tmp_path, files[0])
    assert d["status"] == "DONE" and d["failures"] == [] and d["not_run"] == [] and d["n_expected"] == len(d["records"]) == 4
    assert d["job"]["sectors_twoB"] == [2] and d["job"]["shots"] == [10, 30]
    r = d["records"][0]
    need = {"name", "Lx", "g2", "m", "twoB", "shots", "seed", "n_circuits", "ER", "E0", "error", "size", "recall", "rH", "route",
            "indices_sha256", "variational_ok", "accepted", "rejected", "wall_s"}
    assert need <= set(r) and "indices" not in r and r["wall_s"] >= 0 and r["twoB"] == 2 and r["g2"] == 4.0 and r["m"] == 0.75
    p = d["provenance"]
    assert p["provenance_errors"] == [] and "threads" in p and p["seeds"] == [20261116, 20261117]
    assert p["parameters"]["part"] is True and any(k.endswith("m5_skqd.py") for k in p["sha256"])
    assert json.dumps(d)


def test_full_job_name_and_order_of_records(script, tmp_path):
    assert script.job_name("twelve", 4, 2.0) == "twelve_2x4_g2"
    assert script.job_name("twelve", 4, 4.0, sectors=(0,)) == "twelve_2x4_g4_B0"
    assert script.job_name("spinnet", 3, 4.0, sectors=(0, 2), shots=SHOTS, seeds=SEEDS) == "spinnet_2x3_g4"
    assert script.main(["--enc", "spinnet", "--lattice", "2", "--g2", "2", "--out", str(tmp_path)]) == 0
    d = _load(tmp_path, "spinnet_2x2_g2.json")
    assert len(d["records"]) == 2 * len(SHOTS) * len(SEEDS) == d["n_expected"] and d["status"] == "DONE"
    assert [(r["twoB"], r["shots"], r["seed"]) for r in d["records"]] == [(t, n, s) for t in (0, 2) for n in SHOTS for s in SEEDS]


def test_nothing_written_outside_out(script, tmp_path):
    def snap():
        return (set(p.name for p in STUDY.iterdir()), set(str(p) for p in (STUDY / "results").rglob("*")))
    before = snap()
    script.main(["--enc", "lsh", "--lattice", "2", "--g2", "4", "--sector", "0", "--shots", "10", "--seeds", "1", "--out", str(tmp_path)])
    assert snap() == before and (tmp_path / "skqd").is_dir()


def test_failure_is_listed_not_swallowed(script, tmp_path, monkeypatch):
    from fenc import skqd_run

    def boom(name, Lx, g2, twoB, shots, seed, m=None, keep=False):
        if shots == 30:
            raise ValueError("synthetic failure")
        return real(name, Lx, g2, twoB, shots, seed, m=m, keep=keep)

    real = skqd_run.run_cell
    monkeypatch.setattr(skqd_run, "run_cell", boom)
    rc = script.main(["--enc", "lsh", "--lattice", "2", "--g2", "4", "--sector", "0", "--shots", "10", "30", "--seeds", "1",
                      "--out", str(tmp_path)])
    d = _load(tmp_path, "lsh_2x2_g4_B0_s10-30_r1.json")
    assert rc == 1 and d["status"] == "FAIL" and len(d["records"]) == 1
    assert d["failures"][0]["shots"] == 30 and "ValueError: synthetic failure" in d["failures"][0]["reason"]


def test_time_limit_lists_every_record_not_run(script, tmp_path):
    rc = script.main(["--enc", "lsh", "--lattice", "2", "--g2", "4", "--sector", "0", "--shots", "10", "30", "--seeds", "20261116", "20261117",
                      "--out", str(tmp_path), "--time-limit-s", "0"])
    d = _load(tmp_path, "lsh_2x2_g4_B0_s10-30_r20261116-20261117.json")
    assert rc == 1 and d["status"] == "INCOMPLETE" and d["records"] == [] and len(d["not_run"]) == 4
    assert all("time limit" in x["reason"] for x in d["not_run"])
    s = script.summarise(tmp_path / "skqd")
    keys = {(m["encoding"], m["Lx"], m["g2"], m["twoB"], m["shots"], m["seed"]) for m in s["missing"]}
    assert ("lsh", 2, 4.0, 0, 10, 20261116) in keys
    reasons = {(m["encoding"], m["Lx"], m["g2"], m["twoB"], m["shots"], m["seed"]): m["reason"] for m in s["missing"]}
    assert reasons[("lsh", 2, 4.0, 0, 30, 20261117)].startswith("not_run: time limit")
    assert reasons[("lsh", 2, 4.0, 0, 100, 20261116)].startswith("no record")              # outside this job: no measured reason
    assert s["checks"]["records_missing"] == s["checks"]["records_expected"] - 0 == 1620 and s["status"] == "FAIL"


@pytest.fixture(scope="module")
def run2x2(script, tmp_path_factory):
    out = tmp_path_factory.mktemp("m5out")
    for e in ENCODINGS:
        assert script.main(["--enc", e, "--lattice", "2", "--g2", "4", "--out", str(out)]) == 0
    return out


def test_summary_aggregation_and_machine_checks(script, run2x2):
    import numpy as np
    assert script.main(["--what", "summary", "--out", str(run2x2)]) == 1             # incomplete grid: not PASS
    s = _load(run2x2, "summary.json")
    c = s["checks"]
    assert c["records_expected"] == 1620 and c["records_present"] == 3 * 2 * 9 * 5 and c["records_missing"] == 1620 - 270
    assert c["every_record_variational_ok"] and c["zero_rejected_shots_everywhere"]
    assert c["spinnet_lsh_indices_sha256_equal"] and c["n_spinnet_lsh_pairs_compared"] == 90
    assert c["twelve_spinnet_lsh_equal_at_2x2"] and c["n_2x2_triples_compared"] == 90
    assert c["duplicates_consistent"] and s["status"] == "FAIL" and not c["missing_have_measured_reasons"]
    cell = s["cells"]["spinnet|2x2|g2=4|2B=0"]
    d = _load(run2x2, "spinnet_2x2_g4.json")
    rows = [r for r in d["records"] if r["twoB"] == 0 and r["shots"] == 300]
    st = cell["per_shots"]["300"]
    assert st["n_seeds"] == 5 and abs(st["error"]["mean"] - np.mean([r["error"] for r in rows])) <= 1e-15
    assert st["error"]["max"] == max(r["error"] for r in rows) and st["size"]["min"] == min(r["size"] for r in rows)
    assert st["recall"]["max"] == max(r["recall"] for r in rows)
    for lv, first in cell["first_shots_max_error_le"].items():
        ok = [n for n in SHOTS if max(r["error"] for r in d["records"] if r["twoB"] == 0 and r["shots"] == n) <= float(lv)]
        assert first == (ok[0] if ok else None)
    assert len(s["files"]) == 3 and s["files"][0]["threads"] is not None


def test_summary_sees_split_parts_and_detects_conflicts(script, tmp_path):
    base = ["--enc", "lsh", "--lattice", "2", "--g2", "2", "--shots", "10", "100", "--seeds", "20261116", "20261117"]
    for b in ("0", "1"):
        assert script.main(base + ["--sector", b, "--out", str(tmp_path)]) == 0
    s = script.summarise(tmp_path / "skqd")
    assert s["checks"]["records_present"] == 8 and s["duplicates"] == 0 and len(s["files"]) == 2
    assert set(s["cells"]) == {"lsh|2x2|g2=2|2B=0", "lsh|2x2|g2=2|2B=2"}
    # a repeated part is a consistent duplicate; a part with another subspace under the same key is a conflict
    src = tmp_path / "skqd" / "lsh_2x2_g2_B0_s10-100_r20261116-20261117.json"
    (tmp_path / "skqd" / "lsh_2x2_g2_B0_copy.json").write_text(src.read_text())
    s = script.summarise(tmp_path / "skqd")
    assert s["duplicates"] == 4 and s["checks"]["duplicates_consistent"] and s["checks"]["records_present"] == 8
    d = json.load(open(src)); d["records"][0]["indices_sha256"] = "0" * 64
    (tmp_path / "skqd" / "lsh_2x2_g2_B0_copy.json").write_text(json.dumps(d))
    s = script.summarise(tmp_path / "skqd")
    assert not s["checks"]["duplicates_consistent"] and s["status"] == "FAIL"


def test_summary_flags_unit_codec_mismatch(script, run2x2, tmp_path):
    import shutil
    (tmp_path / "skqd").mkdir()
    for f in ("spinnet_2x2_g4.json", "lsh_2x2_g4.json"):
        shutil.copy(run2x2 / "skqd" / f, tmp_path / "skqd" / f)
    p = tmp_path / "skqd" / "lsh_2x2_g4.json"
    d = json.load(open(p)); d["records"][3]["indices_sha256"] = "f" * 64
    p.write_text(json.dumps(d))
    s = script.summarise(tmp_path / "skqd")
    assert not s["checks"]["spinnet_lsh_indices_sha256_equal"] and len(s["failed"]["unit_codec_sha_mismatch"]) == 1
