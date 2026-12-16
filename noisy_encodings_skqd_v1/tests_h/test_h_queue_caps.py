"""scripts/h_queue.py: per-group stops from queue/caps.json, the run-total stop, `uncap`, and the hc_v1 last-group rule
(prompts/001-h5-hc-v1-group-cap-ruling.md, part A: A1-A7).

Everything runs on a small synthetic plan in a sandbox (H_QUEUE_SANDBOX, hc_v1 trees only) with synthetic chunk and
export records (a .npz placeholder plus the .json with timing_s.total); no trajectory is simulated and no task is started.
The only real files read are results/h/noisy/queue/plan.json (+ the timing files make_plan reads) and
results/h/noisy/n6.json, both read-only.
"""
from __future__ import annotations

import argparse
import copy
import glob
import json
import os
import subprocess
import sys
import tempfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, os.path.join(STUDY, "scripts"))

import h_chunk as HK      # noqa: E402

ENV_KEYS = ("H_CIRCUITS", "H_QUEUE_SANDBOX", "H_QUEUE_TIMING", "H_QUEUE_N6", "H_HCV1_WMAX", "TMPDIR")
G_BIG = "dupflux__4__HPD__3"           # the group of the ruling (not last)
G_SMALL = "spinnet__3__HD__1"
G_LAST = "dupflux__4__HD__3"           # h_queue.LAST_GROUP
AUTH = "noisy_encodings_skqd_v1/prompts/001-h5-hc-v1-group-cap-ruling.md"
DEV = "quantinuum_h2_2"


def _reconfigure(env):
    import h_queue as Q
    for k in ENV_KEYS:
        os.environ.pop(k, None)
    os.environ.update(env)
    Q._configure()
    Q._TOTAL.clear()
    return Q


@pytest.fixture
def env_guard():
    saved = {k: os.environ.get(k) for k in ENV_KEYS}
    yield
    import h_queue as Q
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    Q._configure()                                  # module back to the default (h3) paths
    for k, v in saved.items():                      # _configure sets TMPDIR: restore it again
        if k == "TMPDIR":
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    tempfile.tempdir = None
    Q._TOTAL.clear()


@pytest.fixture
def Q(tmp_path, env_guard):
    """h_queue configured for hc_v1 inside a sandbox under tmp_path."""
    return _reconfigure({"H_CIRCUITS": "hc_v1", "H_QUEUE_SANDBOX": str(tmp_path)})


# ------------------------------------------------------------------------------------------------ synthetic plan
def _gkey(enc, Lx, var, L):
    return f"{enc}__{Lx}__{var}__{L}"


def synth_plan(Q, nchunks=3):
    """Three groups (the last one is LAST_GROUP), one cell each (B=0, one device), nchunks chunks per cell."""
    groups, exports, cells = [], [], []
    for enc, Lx, var, L in (("dupflux", 4, "HPD", 3), ("spinnet", 3, "HD", 1), ("dupflux", 4, "HD", 3)):
        gk = _gkey(enc, Lx, var, L)
        last = (enc, Lx, var, L) == Q.LAST_GROUP
        groups.append({"group": [enc, Lx, var, L], "key": gk, "engine": "block", "N_f": 2 * nchunks,
                       "predicted_core_h_timing": 1.0, "predicted_core_h_se_timing": 0.1, "timing_part": "synthetic",
                       "last": last, "cap_core_h": Q.CAP_CORE_H})
        cell, cid = HK.cell_name(enc, Lx), HK.cid_name(0, var, L)
        exports.append({"enc": enc, "Lx": Lx, "twoB": 0, "var": var, "L": L, "engine": "block", "cell": cell,
                        "cid": cid, "group": gk})
        cells.append({"enc": enc, "Lx": Lx, "twoB": 0, "var": var, "L": L, "device": DEV, "cell": cell, "cid": cid,
                      "group": gk, "N_f": 2 * nchunks, "chunk_size": 2,
                      "chunks": [[k, 2 * k, 2, 100.0] for k in range(nchunks)], "s_per_trajectory_timing": 50.0,
                      "trajectories_timed": 2, "path": Q.rel(Q.cell_path(enc, Lx, DEV, 0, var, L))})
    assert groups[-1]["last"] and not any(g["last"] for g in groups[:-1])
    return {"circuits": "hc_v1", "n6_mode": "inherit", "groups": groups, "group_order": [g["key"] for g in groups],
            "exports": exports, "cells": cells,
            "n6": {"cell": cells[0]["cell"], "cid": cells[0]["cid"], "device": DEV, "shots": 0, "chunks": [],
                   "group": "n6"},
            "predicted_desktop_core_h": 1.0}


def cell_of(plan, gk):
    return next(c for c in plan["cells"] if c["group"] == gk)


def finish_chunk(Q, c, k, seconds):
    npz = HK.chunk_file(Q.CHUNKS, c["cell"], c["device"], c["cid"], k)
    os.makedirs(os.path.dirname(npz), exist_ok=True)
    open(npz, "wb").close()
    with open(npz[:-4] + ".json", "w") as fh:
        json.dump({"timing_s": {"total": seconds}}, fh)


def finish_export(Q, e, seconds):
    d = Q.xdir(e["cell"], e["cid"])
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "export.json"), "w") as fh:
        json.dump({"export_wall_s": seconds}, fh)


def write_plan(Q, plan):
    os.makedirs(Q.QDIR, exist_ok=True)
    Q.dump(plan, Q.PLAN)


def write_caps(Q, obj=None, text=None):
    os.makedirs(Q.QDIR, exist_ok=True)
    with open(Q.CAPS, "w") as fh:
        fh.write(text if text is not None else json.dumps(obj))


def fresh_state():
    return {"cells": {}, "groups": {}, "events": [], "worker_deaths": 0}


def all_exports_done(Q, plan, seconds=10.0):
    for e in plan["exports"]:
        finish_export(Q, e, seconds)


# ------------------------------------------------------------------------------------------------ A7.1
def test_no_caps_default_and_h3_plan_unchanged(env_guard, tmp_path):
    Q = _reconfigure({"H_CIRCUITS": "hc_v1", "H_QUEUE_SANDBOX": str(tmp_path)})
    plan = synth_plan(Q)
    assert not os.path.exists(Q.CAPS)
    assert Q.load_caps(plan) is None
    assert Q.CAP_CORE_H == 6.0
    for g in plan["groups"]:
        assert Q.cap_of(g["key"]) == 6.0 and Q.cap_source(g["key"]) == "default"
    # h3 (default source): the frozen plan is reproduced exactly (the caps never enter plan.json)
    Q = _reconfigure({})
    assert Q.CIRCUITS == "h3" and Q.CAPS == os.path.join(STUDY, "results", "h", "noisy", "queue", "caps.json")
    stored = Q.load(Q.PLAN)
    assert not os.path.exists(Q.CAPS), "an h3 caps.json exists: this check assumes the default"
    assert Q.load_caps(stored) is None
    assert all(Q.cap_of(g["key"]) == 6.0 for g in stored["groups"])
    made = json.loads(json.dumps(Q.make_plan()))
    made.pop("utc")
    stored.pop("utc")
    assert made == stored


# ------------------------------------------------------------------------------------------------ A7.2
def test_override_applies_to_the_named_group_only(Q):
    plan = synth_plan(Q)
    write_caps(Q, {"authority": AUTH, "group_cap_core_h": {G_BIG: 12.5}, "run_total_core_h": 22.0})
    caps = Q.load_caps(plan)
    assert caps["run_total_core_h"] == 22.0
    assert Q.cap_of(G_BIG) == 12.5 and Q.cap_source(G_BIG) == AUTH
    for gk in (G_SMALL, G_LAST):
        assert Q.cap_of(gk) == 6.0 and Q.cap_source(gk) == "default"
    write_caps(Q, {"authority": AUTH})                          # both number fields optional
    assert Q.load_caps(plan) == {"authority": AUTH}
    assert Q.cap_of(G_BIG) == 6.0
    os.remove(Q.CAPS)                                           # removed again: the default is back
    assert Q.load_caps(plan) is None and Q.cap_of(G_BIG) == 6.0


# ------------------------------------------------------------------------------------------------ A7.3
BAD_CAPS = {
    "unknown_group": json.dumps({"authority": AUTH, "group_cap_core_h": {"dupflux__4__HPD__9": 12.5}}),
    "zero": json.dumps({"authority": AUTH, "group_cap_core_h": {G_BIG: 0}}),
    "negative": json.dumps({"authority": AUTH, "group_cap_core_h": {G_BIG: -1.0}}),
    "nan": '{"authority": "a", "group_cap_core_h": {"%s": NaN}}' % G_BIG,
    "inf": '{"authority": "a", "group_cap_core_h": {"%s": Infinity}}' % G_BIG,
    "string_number": json.dumps({"authority": AUTH, "group_cap_core_h": {G_BIG: "12.5"}}),
    "bool": json.dumps({"authority": AUTH, "group_cap_core_h": {G_BIG: True}}),
    "null_number": json.dumps({"authority": AUTH, "run_total_core_h": None}),
    "run_total_zero": json.dumps({"authority": AUTH, "run_total_core_h": 0.0}),
    "run_total_negative": json.dumps({"authority": AUTH, "run_total_core_h": -22.0}),
    "run_total_inf": '{"authority": "a", "run_total_core_h": Infinity}',
    "run_total_nan": '{"authority": "a", "run_total_core_h": NaN}',
    "empty_authority": json.dumps({"authority": "", "group_cap_core_h": {G_BIG: 12.5}}),
    "blank_authority": json.dumps({"authority": "   ", "group_cap_core_h": {G_BIG: 12.5}}),
    "missing_authority": json.dumps({"group_cap_core_h": {G_BIG: 12.5}}),
    "authority_not_string": json.dumps({"authority": 1, "group_cap_core_h": {G_BIG: 12.5}}),
    "unknown_top_key": json.dumps({"authority": AUTH, "group_caps": {G_BIG: 12.5}}),
    "groups_not_object": json.dumps({"authority": AUTH, "group_cap_core_h": [12.5]}),
    "not_object": json.dumps([AUTH]),
    "json_null": "null",
    "not_json": "{authority: x",
}


@pytest.mark.parametrize("name", sorted(BAD_CAPS))
def test_bad_caps_file_raises(Q, name):
    plan = synth_plan(Q)
    write_caps(Q, text=BAD_CAPS[name])
    with pytest.raises(ValueError):
        Q.load_caps(plan)


# ------------------------------------------------------------------------------------------------ A7.4
def _capped_big_group(Q, plan):
    """G_BIG capped at 6.026 core-hours: 2 chunks of 3 h and its export (93.6 s); BLOCKED.json of that group."""
    c = cell_of(plan, G_BIG)
    finish_chunk(Q, c, 0, 10800.0)
    finish_chunk(Q, c, 1, 10800.0)
    finish_export(Q, next(e for e in plan["exports"] if e["group"] == G_BIG), 93.6)
    st = fresh_state()
    st["groups"][G_BIG] = {"capped": True, "capped_at_core_h": 6.03, "cap_handled": True, "note": "kept"}
    st["groups"][G_SMALL] = {"capped": True, "capped_at_core_h": 6.1, "cap_handled": True}
    st["events"].append({"utc": "2026-12-15T23:18:40Z", "event": "BLOCKED", "reason": "desktop group exceeded 6 "
                                                                                      "core-hours"})
    Q.dump(st, Q.STATE)
    Q.dump({"step": "H5", "reason": "desktop group exceeded 6 core-hours",
            "detail": {"group": G_BIG, "used_core_h": 6.026}}, Q.BLOCKED)
    return st


def _cli(tmp_path, *args):
    e = {k: v for k, v in os.environ.items() if k not in ENV_KEYS}
    e.update({"H_QUEUE_SANDBOX": str(tmp_path), "H_CIRCUITS": "hc_v1"})    # the module configures itself at import
    return subprocess.run([sys.executable, os.path.join(STUDY, "scripts", "h_queue.py"), *args, "--circuits", "hc_v1"],
                          cwd=STUDY, env=e, capture_output=True, text=True)


def test_uncap_refuses_then_clears(Q, tmp_path):
    plan = synth_plan(Q)
    write_plan(Q, plan)
    st0 = _capped_big_group(Q, plan)
    used = Q.group_used_s(plan, st0, G_BIG) / 3600
    assert used == pytest.approx(6.026, abs=1e-12)
    blocked_before = open(Q.BLOCKED).read()
    state_before = open(Q.STATE).read()

    def refused(caps):
        if caps is None:
            if os.path.exists(Q.CAPS):
                os.remove(Q.CAPS)
        else:
            write_caps(Q, caps)
        st = json.loads(state_before)
        assert Q.uncap(plan, st, G_BIG) == 2
        assert st == json.loads(state_before)                    # in-memory state untouched
        assert open(Q.STATE).read() == state_before              # state.json untouched
        assert open(Q.BLOCKED).read() == blocked_before          # BLOCKED.json in place
        assert not glob.glob(os.path.join(os.path.dirname(Q.BLOCKED), "BLOCKED.resolved-*.json"))

    refused(None)                                                       # no caps.json
    refused({"authority": AUTH, "group_cap_core_h": {G_SMALL: 12.5}})   # override for another group only
    refused({"authority": AUTH, "run_total_core_h": 22.0})              # no group override at all
    refused({"authority": AUTH, "group_cap_core_h": {G_BIG: 6.0}})      # below the used 6.026
    refused({"authority": AUTH, "group_cap_core_h": {G_BIG: used}})     # equal to the used core-hours
    # the command line refuses too (non-zero exit, nothing changed)
    p = _cli(tmp_path, "uncap", "--group", G_BIG)
    assert p.returncode == 2, p.stderr
    assert open(Q.STATE).read() == state_before and open(Q.BLOCKED).read() == blocked_before
    p = _cli(tmp_path, "uncap")                                         # --group is required
    assert p.returncode != 0 and open(Q.STATE).read() == state_before

    # valid override, through the command line (the way part C runs it)
    write_caps(Q, {"authority": AUTH, "group_cap_core_h": {G_BIG: 12.5}, "run_total_core_h": 22.0})
    p = _cli(tmp_path, "uncap", "--group", G_BIG)
    assert p.returncode == 0, p.stdout + p.stderr
    st = Q.load(Q.STATE)
    assert st["groups"][G_BIG] == {"note": "kept"}                      # exactly the three keys cleared
    assert st["groups"][G_SMALL] == st0["groups"][G_SMALL]              # other groups untouched
    assert st["cells"] == st0["cells"] and st["events"][:-1] == st0["events"]
    ev = st["events"][-1]
    assert set(ev) == {"utc", "event", "group", "used_core_h", "new_cap_core_h", "authority"}
    assert (ev["event"], ev["group"], ev["new_cap_core_h"], ev["authority"]) == ("uncap", G_BIG, 12.5, AUTH)
    assert ev["used_core_h"] == pytest.approx(used, rel=1e-15)
    assert not os.path.exists(Q.BLOCKED)
    res = glob.glob(os.path.join(os.path.dirname(Q.BLOCKED), "BLOCKED.resolved-*.json"))
    assert len(res) == 1 and open(res[0]).read() == blocked_before      # kept, content unchanged


def test_uncap_keeps_blocked_of_another_group(Q):
    plan = synth_plan(Q)
    write_plan(Q, plan)
    st = _capped_big_group(Q, plan)
    Q.dump({"step": "H5", "reason": "x", "detail": {"group": G_SMALL}}, Q.BLOCKED)
    write_caps(Q, {"authority": AUTH, "group_cap_core_h": {G_BIG: 12.5}})
    assert Q.uncap(plan, st, G_BIG) == 0
    assert Q.load(Q.BLOCKED)["detail"]["group"] == G_SMALL
    assert not glob.glob(os.path.join(os.path.dirname(Q.BLOCKED), "BLOCKED.resolved-*.json"))
    assert Q.load(Q.STATE)["events"][-1]["event"] == "uncap"


# ------------------------------------------------------------------------------------------------ A7.5
def _run(Q, plan, state, workers=1):
    write_plan(Q, plan)
    Q.dump(state, Q.STATE)
    Q.dump({"workers": workers}, Q.CTL)
    return Q.run(argparse.Namespace(workers=workers, no_perlmutter_hook=True))


def _chunk_files(Q):
    return sorted(glob.glob(os.path.join(Q.CHUNKS, "**", "*.npz"), recursive=True))


def test_run_total_stop_blocks(Q, capsys):
    plan = synth_plan(Q)
    all_exports_done(Q, plan, 36.0)                             # 3 x 0.01 core-h
    finish_chunk(Q, cell_of(plan, G_BIG), 0, 3600.0)
    finish_chunk(Q, cell_of(plan, G_SMALL), 0, 3600.0)          # total 2.03 core-h; chunks of every group pending
    write_caps(Q, {"authority": AUTH, "group_cap_core_h": {G_BIG: 12.5}, "run_total_core_h": 2.0})
    before = _chunk_files(Q)
    assert _run(Q, plan, fresh_state()) == 0
    out = capsys.readouterr().out
    assert " start " not in out                                 # no task was started
    assert _chunk_files(Q) == before
    b = Q.load(Q.BLOCKED)
    assert b["reason"] == "run total core-hours reached"
    assert b["detail"]["used_core_h"] == pytest.approx(2.03, abs=1e-12)
    assert b["detail"]["run_total_core_h"] == 2.0 and b["detail"]["authority"] == AUTH
    st = Q.load(Q.STATE)
    assert st["events"][-1]["event"] == "BLOCKED" and st["events"][-1]["reason"] == "run total core-hours reached"
    assert not any(g.get("capped") for g in st["groups"].values())
    S = Q.load(Q.SUMMARY)
    assert S["caps"]["run_total_core_h"] == 2.0 and S["core_hours_used_this_tree"] == pytest.approx(2.03, abs=1e-12)


def _stub_cell_record():
    """The keys write_summary reads from a merged cell file (values irrelevant here)."""
    return {"status": "COMPLETE", "E_PS": -1.0, "se_E_PS": 0.01, "E0_exact": -1.1, "E_PS_minus_E0": 0.1,
            "E_noiseless_minus_E0": 0.01, "Y": 0.5, "P0": 0.1, "N_f": 2, "n_2q": 10,
            "sigma_shot": {"at_skqd_plan_shots": None},
            "checks": {"N4": {"status": "PASS"}, "N5": {"status": "PASS"}, "N7": {"status": "PASS"}},
            "core_hours_chunks": 1.0}


def test_run_total_with_nothing_pending(Q, capsys):
    """All work done (3.03 core-h): a run total above it, or no caps.json, ends without BLOCKED.json; a run total at
    or below it blocks even then (A3 read literally: at or above the stop the queue blocks)."""
    plan = synth_plan(Q, nchunks=1)
    all_exports_done(Q, plan, 36.0)
    for c in plan["cells"]:
        finish_chunk(Q, c, 0, 3600.0)
        Q.dump(_stub_cell_record(), os.path.join(STUDY, c["path"]))     # merged earlier
    for caps in ({"authority": AUTH, "run_total_core_h": 3.5}, None):
        if caps is None:
            os.remove(Q.CAPS)
        else:
            write_caps(Q, caps)
        assert _run(Q, plan, fresh_state()) == 0
        assert not os.path.exists(Q.BLOCKED)
        assert Q.load(Q.SUMMARY)["caps"] == caps
    write_caps(Q, {"authority": AUTH, "run_total_core_h": 3.0})
    assert _run(Q, plan, fresh_state()) == 0
    b = Q.load(Q.BLOCKED)
    assert b["reason"] == "run total core-hours reached"
    assert b["detail"]["used_core_h"] == pytest.approx(3.03, abs=1e-12)
    assert b["rule"].startswith("prompts/001-h5-hc-v1-group-cap-ruling.md R6")
    assert " start " not in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------ A7.6
def test_hc_v1_capped_last_group_blocks(Q, capsys, monkeypatch):
    plan = synth_plan(Q)
    all_exports_done(Q, plan)
    c_last = cell_of(plan, G_LAST)
    finish_chunk(Q, c_last, 0, 6.5 * 3600)                     # over its 6 core-hour stop, two chunks left
    st = fresh_state()
    st["groups"][G_LAST] = {"capped": True, "capped_at_core_h": 6.5}
    calls = []
    monkeypatch.setattr(Q, "merge_cell", lambda plan, state, c, final_reason=None: calls.append(
        (c["path"], final_reason)))
    assert _run(Q, plan, st) == 0
    assert " start " not in capsys.readouterr().out
    b = Q.load(Q.BLOCKED)
    assert b["reason"] == "desktop group exceeded 6 core-hours"
    assert b["detail"]["group"] == G_LAST and b["detail"]["cap_core_h"] == 6.0
    assert b["detail"]["cap_source"] == "default"
    assert b["detail"]["used_core_h"] == pytest.approx(6.5 + 10 / 3600, abs=1e-12)
    assert not any(r == "PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER" for _, r in calls)
    s = Q.load(Q.STATE)
    assert s["groups"][G_LAST]["cap_handled"] is True
    assert not any("Perlmutter" in f for cs in s["cells"].values() for f in cs.get("flags", []))
    assert not any(e.get("event") in ("cap", "perlmutter_hook_skipped", "perlmutter_remaining") for e in s["events"])
    assert s["events"][-1]["event"] == "BLOCKED"
    for p in glob.glob(os.path.join(Q.CELLS, "**", "*.json"), recursive=True):
        assert "PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER" not in open(p).read()


def test_hc_v1_capped_last_group_blocks_with_override_source(Q, monkeypatch):
    plan = synth_plan(Q)
    all_exports_done(Q, plan)
    write_caps(Q, {"authority": AUTH, "group_cap_core_h": {G_LAST: 7.0}})
    st = fresh_state()
    monkeypatch.setattr(Q, "merge_cell", lambda *a, **k: pytest.fail("merge_cell called"))
    assert Q.handle_cap(plan, st, G_LAST, argparse.Namespace(no_perlmutter_hook=True)) is True
    b = Q.load(Q.BLOCKED)
    assert b["reason"] == "desktop group exceeded 7 core-hours"
    assert (b["detail"]["cap_core_h"], b["detail"]["cap_source"]) == (7.0, AUTH)


def test_h3_last_group_takes_the_old_branch(Q, monkeypatch):
    """Paths stay in the sandbox; only the circuit-source switch is h3 (merge_cell stubbed: no cell file written)."""
    plan = synth_plan(Q)
    all_exports_done(Q, plan)
    c_last = cell_of(plan, G_LAST)
    finish_chunk(Q, c_last, 0, 6.5 * 3600)
    monkeypatch.setattr(Q, "CIRCUITS", "h3")
    calls = []
    monkeypatch.setattr(Q, "merge_cell", lambda plan, state, c, final_reason=None: calls.append(
        (c["path"], final_reason)))
    st = fresh_state()
    a = argparse.Namespace(no_perlmutter_hook=True)
    assert Q.handle_cap(plan, st, G_LAST, a) is False
    assert calls == [(c_last["path"], "PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER")]
    assert not os.path.exists(Q.BLOCKED)
    flags = st["cells"][c_last["path"]]["flags"]
    assert len(flags) == 1 and "(cap 6.0, coordinator rule for the last group)" in flags[0]
    assert "2 chunks left -> Perlmutter package" in flags[0]
    ev = [e for e in st["events"] if e.get("event") == "cap"]
    assert len(ev) == 1 and ev[0]["missing"] == [{"device": DEV, "cid": c_last["cid"], "chunks": [1, 2]}]
    # a non-last group still blocks under h3, with the reason text of before
    st2 = fresh_state()
    assert Q.handle_cap(plan, st2, G_BIG, a) is True
    b = Q.load(Q.BLOCKED)
    assert b["reason"] == "desktop group exceeded 6 core-hours" and b["detail"]["group"] == G_BIG
    assert b["rule"] == "PLAN-H-vqe.md section 6 escalation: stop, return to the planner"


# ------------------------------------------------------------------------------------------------ A7.7
def test_summary_keys_and_core_hours_used_formula(Q, monkeypatch):
    plan = synth_plan(Q)
    all_exports_done(Q, plan, 36.0)
    finish_chunk(Q, cell_of(plan, G_BIG), 0, 7200.0)
    finish_chunk(Q, cell_of(plan, G_SMALL), 1, 1800.0)
    st = fresh_state()
    n6 = Q.load(os.path.join(Q.H3_NOISY, "n6.json"))
    assert n6 is not None and n6["status"] in ("PASS", "FAIL")
    caps = {"authority": AUTH, "group_cap_core_h": {G_BIG: 12.5}, "run_total_core_h": 22.0}
    write_caps(Q, caps)
    S = Q.write_summary(plan, st)
    used = {G_BIG: 2.01, G_SMALL: 0.51, G_LAST: 0.01}
    for gk, u in used.items():
        assert S["groups"][gk]["used_core_h"] == pytest.approx(u, abs=1e-12)
    assert (S["groups"][G_BIG]["cap_core_h"], S["groups"][G_BIG]["cap_source"]) == (12.5, AUTH)
    for gk in (G_SMALL, G_LAST):
        assert (S["groups"][gk]["cap_core_h"], S["groups"][gk]["cap_source"]) == (6.0, "default")
    assert S["caps"] == caps
    tree = sum(g["used_core_h"] for g in S["groups"].values())
    assert S["core_hours_used_this_tree"] == tree
    assert S["n6_inherited_core_hours"] == n6["core_hours"]
    assert S["core_hours_used"] == tree + n6["core_hours"]          # the old formula, unchanged
    assert Q.load(Q.SUMMARY)["caps"] == caps
    os.remove(Q.CAPS)
    S = Q.write_summary(plan, st)
    assert S["caps"] is None and all(g["cap_core_h"] == 6.0 and g["cap_source"] == "default"
                                     for g in S["groups"].values())
    # N6 run on this tree (h3's mode): no inherited split, core_hours_used as before
    monkeypatch.setattr(Q, "N6_MODE", "run")
    S = Q.write_summary(plan, st)
    assert "core_hours_used_this_tree" not in S and "n6_inherited_core_hours" not in S
    assert S["core_hours_used"] == sum(g["used_core_h"] for g in S["groups"].values())
    assert copy.deepcopy(S["groups"][G_BIG]["state"]) == {}
