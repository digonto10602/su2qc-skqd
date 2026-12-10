"""Workstream HC, plan Amendment A2.4 (2026-12-08): what a build time limit means in scripts/hc_round.py.

A time limit carries no information about exactness: it may reject the candidate being built, it never revokes an
entry.  T7: choose() raises AssemblyTimeout; T8: the end-to-end verification returns units that were not evaluated
because of a timeout, in a round that has an adopted entry of its own (the case that used to revoke it).  The round
runs in a sandbox: C.STUDY and R.LEVELS point to a temporary folder, choose / verify are replaced.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_archive as A                                            # noqa: E402
import hc_assemble as AS                                          # noqa: E402
import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_round as R                                              # noqa: E402
import hc_units as U                                              # noqa: E402

ENTRY = "r01-flagflow-001"


class _LoopDetected(Exception):
    """The fake verify() was called a third time: the round is revoking and re-verifying (the pre-A2 behaviour)."""


def _sandbox(tmp_path, monkeypatch):
    """A study folder with loop.json files in which round 1 has an adopted entry of its own; returns (root, bytes)."""
    monkeypatch.setattr(C, "STUDY", str(tmp_path))
    levels = tmp_path / "compress_h" / "levels"
    levels.mkdir(parents=True)
    monkeypatch.setattr(R, "LEVELS", levels)
    C.dump({"round": 0, "units": {enc: {} for enc in U.ENCODINGS}}, levels / "assembly-r00.json")
    for task in U.TASKS:
        rr = {"round": 1, "entries": [ENTRY], "decisions": {ENTRY: []}}
        loop = {"task": task, "rounds": [rr], "adopted": {"2x3:hop0": ["r00-seed-000", ENTRY]},
                "families": {"flagflow": {"rounds_without_adoption": 0, "retired": False, "entries": [ENTRY]}},
                "runs_used": 1, "verdict": None}
        (tmp_path / "compress_h" / "archive" / task).mkdir(parents=True)
        C.dump(loop, tmp_path / "compress_h" / "archive" / task / "loop.json")
    return tmp_path, _loop_bytes(tmp_path)


def _loop_bytes(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.glob("compress_h/archive/*/loop.json"))}


def _fake_specs(enc, units, **kw):
    return {u["id"]: {"signature": "sig-" + u["id"], "pieces": [{"entry": ENTRY}], "pass_entries": []}
            for u in units[:3]}


def test_T7_assembly_timeout_stops_the_round_without_revocation(tmp_path, monkeypatch):
    root, before = _sandbox(tmp_path, monkeypatch)
    rec = {"kind": "job", "index": 3, "case": "2x4:hop0>diag", "tag": "assemble U1 2x4 HPD covering 2",
           "elapsed_s": 1800.2, "limit_s": 1800.0}

    def choose(enc, units, **kw):
        raise E.AssemblyTimeout(rec)

    def forbidden(*a, **k):
        raise AssertionError("withdraw_assembly_crasher must not be called for a time limit")

    monkeypatch.setattr(AS, "choose", choose)
    monkeypatch.setattr(R, "withdraw_assembly_crasher", forbidden)
    assert R.main(["--round", "1"]) == 3
    failed = json.loads((R.LEVELS / "assembly-r01-FAILED.json").read_text())
    assert failed["round"] == 1 and failed["assembly_timeout"] == rec and "provenance" in failed
    assert "revoked" not in json.dumps(failed) and "failing_units" not in failed
    assert _loop_bytes(root) == before                                   # nothing revoked, nothing rewritten
    assert not (R.LEVELS / "assembly-r01.json").exists()                 # and no level record


def test_T8_verification_timeout_stops_the_round_without_revocation(tmp_path, monkeypatch):
    root, before = _sandbox(tmp_path, monkeypatch)
    calls = []

    def verify(enc, specs, units, **kw):
        calls.append(enc)
        if len(calls) > 2:                                               # the old code revokes and asks again
            raise _LoopDetected()
        return {uid: {"valid": False, "reason": "timeout", "evaluated": False,
                      "message": "build job 2x4:hop0>diag assemble U1 2x4 HPD exceeded 1800 s"} for uid in specs}

    monkeypatch.setattr(AS, "choose", _fake_specs)
    monkeypatch.setattr(AS, "verify", verify)
    try:
        rc = R.main(["--round", "1"])
    except _LoopDetected:
        rc = "revoked and verified again"
    after = _loop_bytes(root)
    assert not any(b'"revoked"' in b for b in after.values()), "an entry was revoked for a time limit"
    assert after == before
    assert rc == 3
    failed = json.loads((R.LEVELS / "assembly-r01-FAILED.json").read_text())
    vt = failed["verification_timeout"]
    assert failed["round"] == 1 and "provenance" in failed and "failing_units" not in failed
    assert len(vt["units"]) == 3 and vt["message"].startswith("build job 2x4:hop0>diag")
    assert len(calls) == 1                                               # verified once, then the round stopped
    assert not (R.LEVELS / "assembly-r01.json").exists()
    assert not [p for p in root.rglob("*") if "revok" in p.name]


def test_a_failed_unit_that_was_evaluated_still_goes_through_rule_A6(tmp_path, monkeypatch):
    """Unchanged behaviour: a unit that WAS evaluated and failed a check revokes the newest entry of the round."""
    root, before = _sandbox(tmp_path, monkeypatch)
    calls = []

    def verify(enc, specs, units, **kw):
        calls.append(enc)
        if len(calls) > 1:
            raise _LoopDetected()
        return {uid: {"valid": False, "reason": "inexact", "evaluated": True, "message": "x"} for uid in specs}

    monkeypatch.setattr(AS, "choose", _fake_specs)
    monkeypatch.setattr(AS, "verify", verify)
    with pytest.raises(_LoopDetected):
        R.main(["--round", "1"])
    after = _loop_bytes(root)
    assert after != before and any(b'"revoked"' in b for b in after.values())
