"""Workstream HC, owner decision 2026-12-07 "withdraw the crasher": a program that raises while the final circuits are
combined is named by the assembly worker (failure["program"]), surfaced by E.run_assembly as E.AssemblyError, and
withdrawn by scripts/hc_round.py when it is an entry of the current round (planner matter otherwise)."""
from __future__ import annotations

import os
import pathlib
import sys

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_archive as A                                            # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_round as R                                              # noqa: E402
import hc_units as U                                              # noqa: E402

TASK = "dupflux-bulk"
CRASHER = '''"""assembly crasher

SUMMARY: test
WHY: test
"""
FAMILY = "test"
PARENT = None
KIND = "pass"
RULES = []


def rewrite(ir, ctx):
    if any(g[0] == "cx" for g in ir):                   # the crafted input: a circuit with a CX
        raise RuntimeError("test-crasher: structural rccx at 414 has a phase -0.52 != 0.79")
    return ir
'''
IDENT = CRASHER.replace("raise RuntimeError", "pass  # raise RuntimeError")


def _case():
    return next(c for c in U.task_cases(TASK, 3) if len(c.factors) == 1)


def _job(case, chain, passes):
    spec = {"pieces": [{"task": TASK, "case": case.key, "lo": 0, "hi": 1, "start": False, "chain": chain}],
            "passes": passes}
    return E.assembly_job({"case": case.key, "tag": "assemble test", "signs": [], "angles": U.angle_set(case, 0)},
                          case, spec)


def _element(path):
    return E.chain_element(path, "pass")


def test_raising_element_is_the_innermost_program_frame(tmp_path):
    a, b = tmp_path / "a.py", tmp_path / "b.py"
    a.write_text("def f(x):\n    return g(x)\n")
    b.write_text("def g(x):\n    raise ValueError('inner')\n")
    ns = {}
    exec(compile(a.read_text(), str(a), "exec"), ns)
    exec(compile(b.read_text(), str(b), "exec"), ns)
    with pytest.raises(ValueError) as ei:
        ns["f"](1)
    els = [{"path": str(a), "sha256": "A", "kind": "pass"}, {"path": str(b), "sha256": "B", "kind": "pass"}]
    assert E.raising_element(ei.value, els)["sha256"] == "B"
    assert E.raising_element(ei.value, els[:1])["sha256"] == "A"
    assert E.raising_element(ei.value, []) is None


@pytest.mark.parametrize("where", ["pass", "chain"])
def test_run_assembly_names_the_raising_program(tmp_path, where):
    case = _case()
    ok, bad = tmp_path / "ok.py", tmp_path / "bad.py"
    ok.write_text(IDENT)
    bad.write_text(CRASHER)
    if where == "pass":
        job = _job(case, [], [_element(ok), _element(bad)])
    else:
        job = _job(case, [_element(ok), _element(bad)], [])
    with pytest.raises(E.AssemblyError) as ei:
        E.run_assembly([job])
    f = ei.value.failure
    assert f["reason"] == "build_error" and "test-crasher" in f["message"]
    assert f["program"] == {"path": str(bad), "sha256": _element(bad)["sha256"], "kind": "pass"}
    assert isinstance(ei.value, RuntimeError) and str(ei.value).startswith("assembly failed: build_error: ")


def test_run_assembly_success_is_unchanged(tmp_path):
    case = _case()
    ok = tmp_path / "ok.py"
    ok.write_text(IDENT)
    irs, stats = E.run_assembly([_job(case, [], [_element(ok)])])
    assert len(irs) == 1 and any(g[0] == "cx" for g in irs[0])


# ---------------------------------------------------------------- the round-loop helper

def _setup(monkeypatch, entries, adopted):
    """A fake archive: index rows {task: [rows]} and loops {task: loop}; save_loop is recorded, not written."""
    monkeypatch.setattr(A, "_read_index", lambda t, root=None: entries.get(t, []))
    saved = []
    monkeypatch.setattr(R, "save_loop", lambda t, lp: saved.append(t))
    loops = {t: {"adopted": {}} for t in U.TASKS}
    for t, ad in adopted.items():
        loops[t]["adopted"] = ad
    return loops, saved


def _err(sha, reason="build_error", program=True):
    f = {"index": 0, "reason": reason,
         "message": "2x4:hop0>diag assemble U1 2x4 HPD covering 0: RuntimeError: boom\ntrace"}
    if program:
        f["program"] = {"path": "/x.py", "sha256": sha, "kind": "pass"}
    return E.AssemblyError(f)


def test_round_loop_revokes_a_this_round_entry(monkeypatch):
    entries = {"spinnet-bulk": [{"id": "r03-native2q-003", "program_sha256": "S3"},
                                {"id": "r02-native2q-001", "program_sha256": "S2"}]}
    loops, saved = _setup(monkeypatch, entries, {"spinnet-bulk": {"2x3:hop0": ["r00-seed-000", "r03-native2q-003"]}})
    record, log = {"revocations": []}, []
    got = R.withdraw_assembly_crasher("spinnet", _err("S3"), 3, loops, record, log.append)
    assert got == "r03-native2q-003"
    assert loops["spinnet-bulk"]["adopted"]["2x3:hop0"] == ["r00-seed-000"]
    assert loops["spinnet-bulk"]["revoked"][0]["reason"].startswith("assembly build_error: 2x4:hop0>diag assemble")
    assert record["revocations"] == [{"entry": "r03-native2q-003", "kind": "assembly_build_error",
                                      "unit": "2x4:hop0>diag assemble U1 2x4 HPD covering 0",
                                      "message": "2x4:hop0>diag assemble U1 2x4 HPD covering 0: RuntimeError: boom"}]
    assert log == ["A6: assembly build error in 2x4:hop0>diag assemble U1 2x4 HPD covering 0; "
                   "revoking r03-native2q-003"] and saved == ["spinnet-bulk"]
    # a second call for the same entry (already revoked, nothing adopted): planner matter, no endless loop
    assert R.withdraw_assembly_crasher("spinnet", _err("S3"), 3, loops, record, log.append) is None
    assert len(record["revocations"]) == 1


def test_round_loop_refuses_an_earlier_round_unknown_or_unidentified_program(monkeypatch):
    entries = {"spinnet-bulk": [{"id": "r02-native2q-001", "program_sha256": "S2"},
                                {"id": "r03-native2q-003", "program_sha256": "S3"}]}
    adopted = {"spinnet-bulk": {"2x3:hop0": ["r02-native2q-001", "r03-native2q-003"]}}
    loops, saved = _setup(monkeypatch, entries, adopted)
    record, log = {"revocations": []}, []
    for e in (_err("S2"),                                    # entry of an earlier round
              _err("NOPE"),                                  # not an archive entry
              _err("S3", program=False),                     # raiser not identified
              _err("S3", reason="timeout")):                 # not a build error
        assert R.withdraw_assembly_crasher("spinnet", e, 3, loops, record, log.append) is None
    assert record["revocations"] == [] and log == [] and saved == []
    assert loops["spinnet-bulk"]["adopted"] == adopted["spinnet-bulk"] and "revoked" not in loops["spinnet-bulk"]
    # an entry of the encoding's other family is not looked up under this encoding
    assert R.entry_of_program("dupflux", {"sha256": "S3"}) is None
