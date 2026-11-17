"""Plan 003 step 7.1 / plan 004: internals of fenc.compress.tasks / evaluate and the run_candidate CLI (small cases, fixed angles)."""
import json
import textwrap

import numpy as np
import pytest

from fenc import ks, verify
from fenc.compress import evaluate, run_candidate, tasks

HEAD = '"""SUMMARY: {summary}\n"""\nFAMILY = "unit"\nPARENT = None\n'
SEED = '''
def build(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''


def _prog(tmp_path, body=SEED, name="p.py", summary="unit"):
    p = tmp_path / name
    p.write_text(HEAD.format(summary=summary) + textwrap.dedent(body))
    return p


def test_task_objects():
    t = tasks.get("twelve-hop")
    assert (t.id, t.encoding, t.aggregate, t.tol, t.eps, t.max_wires) == ("twelve-hop", "twelve", "max", 1e-10, 1e-6, 62)
    assert t.thetas == (0.37, -0.91, 1.7)
    assert [c.key for c in t.cases("trial")] == ["eta=i"] and [c.key for c in t.cases("full")] == ["eta=i", "eta=+1", "eta=-1"]
    s = tasks.get("spinnet-hop")
    assert s.aggregate == "sum" and len(s.cases("trial")) == 11 and len(s.cases("full")) == 21
    with pytest.raises(ValueError):
        t.cases("nope")


def test_twelve_cases_partition_the_links_of_2x2_and_2x3_by_eta():
    seen = []
    for c in tasks.get("twelve-hop").cases("full"):
        assert c.n_data == 7 and c.lattice
        seen += c.lattice
    assert sorted(seen) == sorted((Lx, l) for Lx in (2, 3) for l in range(ks.model(Lx).lat.n_links))
    assert [(Lx, l) for Lx, l in tasks.get("twelve-hop").cases("trial")[0].lattice] == [
        (Lx, l) for Lx in (2, 3) for l, (_, _, d) in enumerate(ks.model(Lx).lat.links) if d == "x"]


def test_context_fields():
    c = tasks.get("spinnet-hop").cases("trial")[2]                       # 2x2-hop2
    ctx = c.context(0.37)
    assert ctx.theta == 0.37 and ctx.Lx == 2 and ctx.link == 2 and ctx.task == "spinnet-hop" and ctx.case == "2x2-hop2"
    assert len(ctx.support) == ctx.n_data and ctx.states.dtype == np.int64 and ctx.h.shape == (len(ctx.states),) * 2
    assert ctx.roles["direction"] == "x" and len(ctx.roles["between"]) == 1
    assert ctx.new_builder().n_fixed == ctx.n_data
    assert ctx.baseline().num_qubits >= ctx.n_data and ctx.baseline(0.5) is not None
    t = tasks.get("twelve-hop").cases("trial")[0].context(-0.91)
    assert t.eta == 1j and t.wires["qj"] == 6 and len(t.states) == 80


def test_local_error_sees_a_wrong_angle_and_a_dirty_ancilla():
    case = tasks.get("twelve-hop").cases("trial")[0]
    states, h = case.local()
    good = case.context(0.37).baseline()
    assert evaluate.local_error(good, 7, states, h, 0.37)[0] <= 1e-10
    assert evaluate.local_error(good, 7, states, h, 0.37 * 1.3)[0] >= 1e-3
    from qiskit import QuantumCircuit
    dirty = QuantumCircuit(good.num_qubits + 1)
    dirty.compose(good, qubits=range(good.num_qubits), inplace=True)
    dirty.cx(0, good.num_qubits)
    err, slack = evaluate.local_error(dirty, 7, states, h, 0.37)
    assert err >= 1e-3 and slack >= 1e-3


def test_embed_twelve_adds_the_between_modes_and_keeps_the_data_qubit_set(tmp_path):
    case = tasks.get("twelve-hop").cases("trial")[0]
    qc = case.context(0.37).baseline()
    from fenc.codecs import get_codec
    from fenc.terms import build_term
    task = tasks.get("twelve-hop")
    for Lx, l in ((2, 0), (3, 2), (3, 5)):           # x-links jump over one site (2 mode qubits between)
        codec, tc = evaluate.embed(task, case, qc, Lx, l)
        ref = build_term("twelve", Lx, "hop", l, 0.37, 4.0)
        assert codec.name == "twelve" and sorted(tc.qubits) == sorted(int(q) for q in ref.qubits)
        assert len(tc.qubits) == 9 and tc.circuit.num_qubits == len(tc.qubits) + tc.n_anc == 9 + (qc.num_qubits - 7)
    _, tcy = evaluate.embed(task, case, qc, 2, 1)       # y-link: nothing between
    assert len(tcy.qubits) == 7


def test_evaluate_trial_on_the_twelve_seed_and_the_verdict_keys(tmp_path):
    r = evaluate.evaluate_program(_prog(tmp_path), "twelve-hop")
    assert r["valid"] and r["reason"] == "ok" and r["lattice"] == [] and r["mode"] == "trial"
    assert r["summary"] == "unit" and r["family"] == "unit" and r["parent"] is None and r["discoveries"] == []
    assert [c["key"] for c in r["cases"]] == ["eta=i"] and r["wall_s"] > 0
    assert set(r["cases"][0]) == {"key", "error", "cx", "n_rot", "t_fixed", "t_eps", "depth", "qubits"}


def test_inexact_program_still_lists_every_case(tmp_path):
    """Sign flip of one local basis state pattern on 2x2-hop1 only: inexact, but every case of the mode is listed and only that one is wrong."""
    body = SEED.replace("    return b\n", "    if ctx.case == '2x2-hop1':\n        b.z(0)\n    return b\n")
    r = evaluate.evaluate_program(_prog(tmp_path, body), "spinnet-hop")
    assert not r["valid"] and r["reason"] == "inexact"
    assert len(r["cases"]) == 11
    bad = [c["key"] for c in r["cases"] if c["error"] > 1e-10]
    assert bad == ["2x2-hop1"]


def test_unreadable_program_is_a_contract_or_build_error(tmp_path):
    r = evaluate.evaluate_program(_prog(tmp_path, "def build(ctx:\n", name="s.py"), "twelve-hop")
    assert r["reason"] == "contract" and not r["valid"] and r["cases"] == []
    r = evaluate.evaluate_program(_prog(tmp_path, "raise RuntimeError('at import')\n" + SEED, name="r.py"), "twelve-hop")
    assert r["reason"] == "build_error" and "at import" in r["message"]


def test_lattice_rows_use_the_pattern_cover_and_record_the_label_cover():
    task = tasks.get("twelve-hop")
    case = task.cases("trial")[0]
    rows = evaluate._lattice_rows(task, case, case.context(0.37).baseline(), 0.37)
    assert [(r["Lx"], r["term"]) for r in rows] == [(Lx, f"hop{l}") for Lx, l in case.lattice]
    r = rows[0]                                                          # 2x2 hop0
    assert r["cover"] == "pattern" and r["case"] == "eta=i" and r["encoding"] == "twelve" and r["error"] <= 1e-10
    assert r["n_label_cover"] == len(verify.local_cover(2, "hop", 0)) and r["n_columns"] > r["n_label_cover"]


# ------------------------------------------------------------------------------------------------ CLI
def test_cli_valid_program_exit_0_and_json(tmp_path, capsys):
    out = tmp_path / "r.json"
    rc = run_candidate.main([str(_prog(tmp_path)), "--task", "twelve-hop", "--trial", "--json", str(out)])
    text = capsys.readouterr().out
    d = json.loads(out.read_text())
    assert rc == 0 and d["valid"] is True and d["key"] == [544, 1932, 975, 12] and "valid True" in text and "eta=i" in text


def test_cli_full_mode_flag_and_invalid_program_exit_1(tmp_path, capsys):
    body = SEED.replace("ctx.baseline()", "ctx.baseline(1.3 * ctx.theta)")
    rc = run_candidate.main([str(_prog(tmp_path, body)), "--task", "twelve-hop", "--full"])
    text = capsys.readouterr().out
    assert rc == 1 and "mode full" in text and "reason inexact" in text and sum(1 for ln in text.splitlines() if ln.startswith("  eta=")) == 3


def test_cli_usage_errors_exit_2(tmp_path, capsys):
    p = _prog(tmp_path)
    assert run_candidate.main([str(p), "--task", "no-such-task"]) == 2
    err = capsys.readouterr().err
    assert "no-such-task" in err and "twelve-hop" in err and "lsh-diag" in err        # the message names the known ids
    assert run_candidate.main([str(tmp_path / "missing.py"), "--task", "twelve-hop"]) == 2
    assert "does not exist" in capsys.readouterr().err
    with pytest.raises(SystemExit) as e:
        run_candidate.main([str(p), "--task", "twelve-hop", "--trial", "--full"])
    assert e.value.code == 2
    with pytest.raises(SystemExit) as e:
        run_candidate.main([str(p)])
    assert e.value.code == 2
