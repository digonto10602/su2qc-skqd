"""Workstream HC, step HC7: the freeze (scripts/hc_freeze.py) refuses on any sha256 or count mismatch and writes
nothing; the frozen family (compress_h/frozen/hc_v1) and src/hc_circuits.py return circuits whose counts equal the
level record (compress_h/levels/assembly-r05.json, the record of round 5)."""
from __future__ import annotations

import copy
import json
import os
import pathlib
import sys

import numpy as np
import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_assemble as AS                                          # noqa: E402
import hc_circuits as HCC                                         # noqa: E402
import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_freeze as F                                             # noqa: E402
import hc_units as U                                              # noqa: E402

ROUND = 5
LEVEL, ASM = F.level_paths(ROUND)
CHEAP = ("spinnet", "U1 2x3 HD", "U2 2x3 HD")       # the two cheapest units of the record (build seconds)


def _records(tmp_path, edit):
    """Copies of the level and assembly records in tmp_path, the level record pointing at the copied assembly
    record, `edit(asm)` applied to the assembly copy."""
    lv, asm = json.loads(LEVEL.read_text()), json.loads(ASM.read_text())
    edit(asm)
    ap, lp = tmp_path / "assembly.json", tmp_path / "level.json"
    lv["sources"]["level_record"] = C.rel(ap)
    ap.write_text(json.dumps(asm))
    lp.write_text(json.dumps(lv))
    return lp, ap


def _run(tmp_path, lp, ap, units, enc="spinnet"):
    out, frozen = tmp_path / "freeze.json", tmp_path / "frozen"
    rc = F.main(["--round", str(ROUND), "--level", str(lp), "--assembly", str(ap), "--encodings", enc,
                 "--lattices", "3", "--units", *units, "--jobs", "1", "--frozen-dir", str(frozen),
                 "--out", str(out)])
    return rc, json.loads(out.read_text()), frozen


def test_freeze_refuses_on_ir_sha256_and_count_mismatch(tmp_path):
    enc, u1, u2 = CHEAP

    def edit(asm):
        asm["units"][enc][u1]["verification"]["costs"]["[]"]["ir_sha256"] = "0" * 64
        asm["units"][enc][u2]["verification"]["costs"]["[]"]["n_gates"] += 1
    lp, ap = _records(tmp_path, edit)
    rc, rec, frozen = _run(tmp_path, lp, ap, [u1, u2])
    assert rc != 0 and rec["status"] == "FAIL"
    assert not frozen.exists()                                    # nothing written
    mism = {r["unit"]: r["mismatch"] for r in rec["circuits"]}
    assert mism == {u1: ["ir_sha256"], u2: ["n_gates"]}
    assert all(not r["pass"] for r in rec["circuits"])


def test_freeze_refuses_on_program_sha256_mismatch_before_building(tmp_path):
    enc, u1, _ = CHEAP
    real = None

    def edit(asm):
        nonlocal real
        el = asm["units"][enc][u1]["spec"]["passes"][0]
        real = el["path"]
        fake = tmp_path / "changed_program.py"
        fake.write_bytes(pathlib.Path(real).read_bytes() + b"\n# changed\n")
        el["path"] = str(fake)                                    # same recorded sha256, different file content
    lp, ap = _records(tmp_path, edit)
    rc, rec, frozen = _run(tmp_path, lp, ap, [u1])
    assert rc != 0 and rec["status"] == "FAIL" and "sha256" in rec["reason"] and "preflight" in rec["reason"]
    assert rec["circuits"] == [] and not frozen.exists()


def test_freeze_refuses_on_record_inconsistency(tmp_path):
    enc, u1, _ = CHEAP

    def edit(asm):
        asm["units"][enc][u1]["verification"]["cost_key"][0] -= 1  # assembly cost key != level cost key
    lp, ap = _records(tmp_path, edit)
    rc, rec, frozen = _run(tmp_path, lp, ap, [u1])
    assert rc != 0 and rec["status"] == "FAIL" and "cost key" in rec["reason"]
    assert rec["circuits"] == [] and not frozen.exists()


def test_existing_frozen_folder_is_never_overwritten(tmp_path):
    hdr = {"family": F.FAMILY, "cases": {"x": 1}}
    files = {"circuits/a.json.gz": b"abc"}
    t = tmp_path / "fam"
    assert F.write_or_compare(t, hdr, files) == "written"
    assert F.write_or_compare(t, hdr, files) == "identical"
    with pytest.raises(F.Refusal):
        F.write_or_compare(t, dict(hdr, cases={"x": 2}), files)
    with pytest.raises(F.Refusal):
        F.write_or_compare(t, hdr, {"circuits/a.json.gz": b"abd"})
    assert (t / "circuits" / "a.json.gz").read_bytes() == b"abc"


# ------------------------------------------------------------------------------------------------ the frozen family
def _record():
    return json.loads(ASM.read_text())


def test_frozen_family_holds_every_unit_with_the_record_counts():
    """Every unit case of both encodings and lattices, every sign pattern: the header counts and the stored
    reference circuit equal the level record (counts, skeleton and IR sha256)."""
    asm = _record()
    n = 0
    for enc in U.ENCODINGS:
        for u in AS.unit_cases(enc):
            h = HCC.header(enc, u["Lx"])
            assert h["complete"] and h["source"]["assembly_record_sha256"] == C.sha256_file(ASM)
            cs = h["cases"][u["id"]]
            ver = asm["units"][enc][u["id"]]["verification"]
            assert cs["cost_key"] == ver["cost_key"]
            assert sorted(cs["sign_patterns"]) == sorted(str(list(sp)) for sp in u["case"].sign_patterns())
            for sk, sp in cs["sign_patterns"].items():
                rc = ver["costs"][sk]
                for k in F.COUNT_FIELDS + ("skeleton_sha256", "ir_sha256"):
                    assert sp[k] == rc[k], (enc, u["id"], sk, k)
                ir = HCC.reference_ir(enc, u["Lx"], u["id"], sp["signs"])
                assert F.compare(ir, rc)["pass"], (enc, u["id"], sk)
                n += 1
    assert n == sum(len(u["case"].sign_patterns()) for enc in U.ENCODINGS for u in AS.unit_cases(enc))


def _ansatz(Lx, twoB, variant, L, start_spec, mode="tied"):
    import h_ansatz as HA
    import h_noiseless as HN
    sec = HA.Sector(Lx, twoB, eig=False)
    return HA.Ansatz(sec, variant, mode, L, HN.start_of(sec, start_spec))


def _x_of(ans, angles):
    return np.array([angles["a"] if lab == "start_a" else angles[lab] for lab in ans.param_labels])


def test_resolve_maps_every_u3_u4_case_and_refuses_uncovered():
    import h_circuits as HC
    b = HC.get_builder("spinnet", 3)
    for twoB, st, spec in ((0, "B0", ["vac"]), (2, "B1", ["sym", [-1]])):
        for V in U.VARIANTS:
            for L in U.UNIT_L:
                ans = _ansatz(3, twoB, V, L, spec)
                x = np.arange(ans.n_params, dtype=float) * 0.1 + 0.05
                r = HCC.resolve(b, ans, x)
                assert r["unit"] == HCC.unit_id(V, L, st, 3)
                assert r["case"].key == HCC.header("spinnet", 3)["cases"][r["unit"]]["case"]
                assert r["signs"] == ([] if st == "B0" else [-1])
                assert np.array_equal(_x_of(ans, r["angles"]), x)          # the angle map is a relabelling
    with pytest.raises(ValueError):
        HCC.resolve(b, _ansatz(3, 0, "HD", 1, ["vac"], mode="perterm"), np.zeros(8))
    with pytest.raises(ValueError):
        ans = _ansatz(3, 0, "PKG", 1, ["vac"])
        HCC.resolve(b, ans, np.zeros(ans.n_params))
    vac = int(U.start_object(3, "B0").r)
    other = next(int(r) for r in U.sector(3, 0).refs if int(r) != vac)  # single-reference contrast start
    with pytest.raises(ValueError):
        ans = _ansatz(3, 0, "HD", 1, ["ref", other])
        HCC.resolve(b, ans, np.zeros(ans.n_params))


@pytest.mark.parametrize("enc,uid,twoB,spec", [("spinnet", "U3 2x3 B1 HD L=1", 2, ["sym", [-1]]),
                                               ("dupflux", "U3 2x3 B0 HD L=1", 0, ["vac"])])
def test_hc_circuits_ansatz_ir_counts_equal_level_record(tmp_path, monkeypatch, enc, uid, twoB, spec):
    """hc_circuits.ansatz_ir on H's own ansatz object: at the record's angles the rebuilt circuit IS the recorded one
    (counts, skeleton, IR sha256); at other angles the counts and the skeleton are the frozen ones; the cache returns
    the same circuit."""
    import h_circuits as HC
    monkeypatch.setenv(HCC.CACHE_ENV, str(tmp_path / "cache"))
    rc = _record()["units"][enc][uid]["verification"]["costs"]
    b = HC.get_builder(enc, 3)
    ans = _ansatz(3, twoB, "HD", 1, spec)
    sk = str(list(spec[1])) if twoB else "[]"
    x = _x_of(ans, HCC.header(enc, 3)["cases"][uid]["sign_patterns"][sk]["angles"])
    ir, info = HCC.ansatz_ir(b, ans, x)
    assert info["unit"] == uid and info["at_reference_angles"] and not info["cached"]
    assert info["ir_sha256_hc"] == rc[sk]["ir_sha256"] and info["skeleton_sha256"] == rc[sk]["skeleton_sha256"]
    c = E.counts(ir)
    assert {k: c[k] for k in F.COUNT_FIELDS} == {k: rc[sk][k] for k in F.COUNT_FIELDS}
    assert info["total_n_2q"] == rc[sk]["n_2q"] == HC.n2q(ir)
    if enc == "spinnet":
        x2 = x + 0.3
        ir2, info2 = HCC.ansatz_ir(b, ans, x2)
        assert not info2["at_reference_angles"] and info2["skeleton_sha256"] == rc[sk]["skeleton_sha256"]
        assert info2["ir_sha256"] != info["ir_sha256"]
        c2 = E.counts(ir2)
        assert {k: c2[k] for k in F.COUNT_FIELDS} == {k: rc[sk][k] for k in F.COUNT_FIELDS}
        ir3, info3 = HCC.ansatz_ir(b, ans, x2)
        assert info3["cached"] and info3["ir_sha256"] == info2["ir_sha256"]
