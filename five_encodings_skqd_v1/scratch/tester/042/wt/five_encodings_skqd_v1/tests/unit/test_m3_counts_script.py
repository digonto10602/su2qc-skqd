"""Step 3.9: structure of scripts/m3_counts.py (tiny dry run; the full run is a gate job)."""
import importlib.util
import json
import pathlib

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("m3_counts_script", STUDY / "scripts" / "m3_counts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_dry_run_writes_both_files_with_the_documented_structure(script, tmp_path):
    rc = script.main(["--dry-run", "--out", str(tmp_path), "--enc", "spinnet", "twelve", "--lattice", "2"])
    assert rc == 0
    c = json.load(open(tmp_path / "counts" / "general_spinnet_2x2.json"))
    v = json.load(open(tmp_path / "verify" / "general_spinnet_2x2.json"))
    assert c["summary"]["status"] == "PASS" and v["summary"]["status"] == "PASS"
    assert c["provenance"]["parameters"]["dry_run"] is True and "git_commit" in c["provenance"]
    for r in v["terms"]:                         # plan 004 section 4: every term row names its label cover; a dry run keeps its 4-column cap
        assert r["n_label_cover"] >= 1 and r["n_columns"] <= 4
    assert v["provenance"]["parameters"]["cover"] == "dry run: first 4 columns"
    row = c["terms"][1]
    for k in ("term", "kind", "construction", "logical", "ancillas", "T_1e-6", "cz_all_to_all", "wires", "data_qubits"):
        assert k in row
    assert set(row["logical"]) == {"cx", "n_rot", "t_fixed", "depth", "qubits"}
    assert set(row["cz_all_to_all"]) >= {"per_seed", "min", "median", "max"}
    st = c["steps"][0]
    assert st["label"] == "step" and st["logical_additive"] and st["cz_mode"] == "sum_of_terms" and "cz_attempt" in st
    assert c["baseline_package_synthesis"]["match"] is True          # read from data/enc_compare/dedup_ir_counts.json
    assert v["summary"]["max_error"] <= v["summary"]["tol"] and len(v["steps"]) == 2          # 2B = 0 and 2, k = 1, one reference
    t = json.load(open(tmp_path / "counts" / "general_twelve_2x2.json"))
    assert [r["hop_construction"] for r in t["terms"] if r["kind"] == "hop"] == ["structured", "block"]
    assert [s["label"] for s in t["steps"]] == ["step", "step_hop_block"]


def test_dry_run_refuses_results_dir(script):
    with pytest.raises(SystemExit):
        script.main(["--dry-run", "--out", str(STUDY / "results")])


def test_assemble_shares_ancillas_and_timed_cz_reports_timeout(script):
    from qiskit import QuantumCircuit
    from fenc import counts, terms

    step = terms.build_step("twelve", 2, 0.3, 4.0)
    qc = script.assemble(step, 20)
    assert qc.num_qubits == 20 + max(t.n_anc for t in step)
    assert counts.logical(qc)["cx"] == sum(counts.logical(t.circuit)["cx"] for t in step)
    big = QuantumCircuit(14)
    for _ in range(300):
        for q in range(13):
            big.cx(q, q + 1)
            big.rz(0.1 * (q + 1), q + 1)
    res, status, _ = script.timed_cz(big, 7, 0.001)
    assert res is None and status == "timeout"
    res, status, _ = script.timed_cz(step[1].circuit, 7, 120)
    assert status == "ok" and res["cz"] > 0


def test_verify_helpers_detect_a_wrong_angle_and_a_wrong_term():
    from fenc import ks, terms, verify
    from fenc.codecs import get_codec

    th = ks.reference(2, 4.0, 0)["dt"]
    codec = get_codec("lsh", 2)
    cols = verify.local_cover(2, "hop", 0)
    tc = terms.build_term("lsh", 2, "hop", 0, th, 4.0)
    assert verify.term_error(codec, tc, 2, "hop", 0, th, 4.0, 0.75, cols) <= 1e-10
    assert verify.term_error(codec, tc, 2, "hop", 0, 1.5 * th, 4.0, 0.75, cols) >= 1e-3
    assert verify.term_error(codec, tc, 2, "hop", 1, th, 4.0, 0.75, verify.local_cover(2, "hop", 1)) >= 1e-3
    assert len(verify.local_cover(2, "plaq", 0)) >= 1 and verify.local_cover(2, "diag", 0, limit=3) == verify.local_cover(2, "diag", 0)[:3]


def test_chunked_step_error_equals_the_joined_distance():
    import numpy as np
    from fenc import ks, terms, verify
    from fenc.codecs import get_codec
    from skqd.krylov import references

    Lx, g2, m = 2, 4.0, 0.75
    dt = ks.reference(Lx, g2, 0)["dt"]
    refs = [int(r) for r in references(ks.model(Lx).basis, 0)][:5]
    codec = get_codec("spinnet", Lx)
    good = terms.build_step("spinnet", Lx, 2 * dt, g2)
    e1, per1 = verify.step_error(codec, good, Lx, refs, 2 * dt, g2, m, chunk=1)
    e5, per5 = verify.step_error(codec, good, Lx, refs, 2 * dt, g2, m, chunk=5)
    assert e1 <= 1e-10 and np.allclose(per1, per5, atol=1e-13)
    bad = terms.build_step("spinnet", Lx, 1.5 * dt, g2)             # wrong angle: must be detected, identically for any chunking
    b1, _ = verify.step_error(codec, bad, Lx, refs, 2 * dt, g2, m, chunk=1)
    b5, _ = verify.step_error(codec, bad, Lx, refs, 2 * dt, g2, m, chunk=5)
    assert b1 >= 1e-3 and abs(b1 - b5) <= 1e-9


def test_verify_uses_the_pattern_complete_cover(script, tmp_path):
    """Plan 004 step 7.0c (not a dry run): lsh 2x2 -- hop0 / hop2 show patterns the label cover misses (50 -> 52 / 56, prototype of plan 004)."""
    from fenc import verify
    from fenc.codecs import get_codec
    from fenc.terms import term_sequence

    rc = script.main(["--enc", "lsh", "--lattice", "2", "--what", "verify", "--out", str(tmp_path)])
    v = json.load(open(tmp_path / "verify" / "general_lsh_2x2.json"))
    assert rc == 0 and v["summary"]["status"] == "PASS"
    assert v["provenance"]["parameters"]["cover"].startswith("pattern-complete")
    seq = [(f"hop{i}" if k == "hop" else f"plaq{i}" if k == "plaq" else "diag", k, i) for k, i in term_sequence(2)]
    codec = get_codec("lsh", 2)
    got = {(r["term"], r["g2"]): (r["n_label_cover"], r["n_columns"]) for r in v["terms"]}
    for name, kind, index in seq:
        tc = script.build_one("lsh", 2, kind, index, 0.1, 4.0)
        want = (len(verify.local_cover(2, kind, index)), len(verify.pattern_cover(codec, tc, 2, kind, index)))
        assert got[(name, 4.0)] == want and got[(name, 2.0)] == want, name
    assert got[("hop0", 4.0)] == (50, 52) and got[("hop2", 4.0)] == (50, 56)
    assert all(r["n_columns"] >= r["n_label_cover"] and r["error"] <= 1e-10 for r in v["terms"])
