"""M7 -- contract of the deterministic evaluator of the hopping-compression loop, plan prompts/003 section 5 (M7) and
section 4.3; METHODS section 14.

Interface under test:
    fenc.compress.tasks.TASKS                      ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
    fenc.compress.tasks.get(task_id) -> task       .id, .tol (1e-10), .eps (1e-6), .max_wires (62), .thetas (3 angles),
                                                   .cases(mode) -> [case]  (mode "trial" | "full");  case.key, case.n_data,
                                                   case.local() -> (states, h), case.context(theta) -> ctx
    ctx (what a program's build(ctx) receives)     .task, .case, .n_data, .theta, .states, .h  (target exp(-i theta h) on the
                                                   local basis states `states`), task fields (twelve-hop: .eta, .wires;
                                                   spinnet-hop: .Lx, .link, .support, .roles), .new_builder() -> vendored
                                                   su2plaq.compress.builder.Builder(n_qubits = n_data), .baseline(theta=None)
                                                   -> the production circuit lowered to the logical basis
    fenc.compress.evaluate.evaluate_program(path, task_id, mode="trial") -> dict
        valid, reason in ("ok", "contract", "build_error", "gate_set", "wires", "skeleton", "inexact"), message, error,
        cases [{key, error, cx, n_rot, t_fixed, t_eps, depth, qubits}], metrics {cx, t_eps, t_fixed, n_rot, depth, qubits},
        key [cx, t_eps, depth, qubits], program_sha256, summary, family, parent, discoveries, task, mode
A program is VALID iff, for every case and every angle of the mode, its circuit (data wires 0..n_data-1, ancillas |0> in)
equals exp(-i theta h) on the local basis states up to one global phase with error + dirty-ancilla norm <= 1e-10, uses only
the vendored Builder gate set, keeps the same entangling skeleton (sequence of multi-qubit gates) at all angles, and
(mode "full") the embedded lattice term
passes fenc.verify.term_error on the full local cover.  Cost key: (CX, T(1e-6), depth, wires), lexicographic; twelve-hop:
maximum over the cases; spinnet-hop: CX and T summed over the links.
The programs below are written by the test into a temporary folder.  Tolerances: plan 003 section 7 (T17).
"""
import hashlib
import textwrap

import numpy as np
import pytest

from conftest import fenc

HEAD = '"""SUMMARY: {summary}\n"""\nFAMILY = "test"\nPARENT = None\n'
SEED_BODY = '''
def build(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''


def _program(tmp_path, name, body, summary="test program", head=HEAD):
    p = tmp_path / name
    p.write_text(head.format(summary=summary) + textwrap.dedent(body))
    return p


def _eval(path, task, mode="trial"):
    return fenc("compress.evaluate").evaluate_program(path, task, mode)


def test_M7_E0_tasks():
    tasks = fenc("compress.tasks")
    assert tuple(tasks.TASKS) == ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
    with pytest.raises(ValueError):
        tasks.get("no-such-task")
    t = tasks.get("twelve-hop")
    assert t.tol == 1e-10 and t.eps == 1e-6 and t.max_wires == 62 and len(t.thetas) == 3 and len(set(t.thetas)) == 3
    cases = t.cases("full")
    assert [c.n_data for c in cases] == [7, 7, 7] and len({c.key for c in cases}) == 3
    states, h = cases[0].local()
    assert len(states) == 80 and np.asarray(h).shape == (80, 80)
    assert np.max(np.abs(np.asarray(h) - np.asarray(h).conj().T)) <= 1e-14
    w = np.linalg.eigvalsh(np.asarray(h))
    assert np.max(np.abs(np.abs(w) - np.round(2 * np.abs(w)) / 2)) <= 1e-12 and abs(w.max() - 1.0) <= 1e-12   # {0, +-1/2, +-1}
    s = fenc("compress.tasks").get("spinnet-hop")
    assert [c.key for c in s.cases("trial")] == [f"2x{L}-hop{l}" for L in (2, 3) for l in range(3 * L - 2)]
    assert [c.key for c in s.cases("full")] == [f"2x{L}-hop{l}" for L in (2, 3, 4) for l in range(3 * L - 2)]


@pytest.mark.parametrize("task", ("twelve-hop", "spinnet-hop"))
def test_M7_E1_seed_program_is_valid_and_costs_what_production_costs(tmp_path, task):
    """The seed (the production circuit through ctx.baseline()) is valid; its key is the production count: twelve-hop =
    CX of fenc.terms.twelve_hop_structured.hop_core; spinnet-hop (trial) = sum over the 2x2 and 2x3 hopping terms."""
    r = _eval(_program(tmp_path, "000-seed.py", SEED_BODY), task)
    assert r["valid"] is True and r["reason"] == "ok", r["message"]
    assert r["error"] <= 1e-10
    counts = fenc("counts"); theta = fenc("compress.tasks").get(task).thetas[0]
    if task == "twelve-hop":
        want = counts.logical(fenc("terms.twelve_hop_structured").hop_core(1j, theta))["cx"]
    else:
        want = sum(counts.logical(fenc("terms").build_term("spinnet", L, "hop", l, theta, 4.0).circuit)["cx"]
                   for L in (2, 3) for l in range(3 * L - 2))
    assert r["metrics"]["cx"] == want and r["key"][0] == want
    assert r["key"] == [r["metrics"]["cx"], r["metrics"]["t_eps"], r["metrics"]["depth"], r["metrics"]["qubits"]]
    assert r["program_sha256"] == hashlib.sha256((tmp_path / "000-seed.py").read_bytes()).hexdigest()
    assert r["summary"] == "test program" and r["family"] == "test" and r["parent"] is None
    again = _eval(tmp_path / "000-seed.py", task)
    assert again["key"] == r["key"] and again["valid"] is True


def test_M7_E2_wrong_angle_is_inexact(tmp_path):
    body = SEED_BODY.replace("ctx.baseline()", "ctx.baseline(1.3 * ctx.theta)")
    r = _eval(_program(tmp_path, "001-wrong-angle.py", body), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "inexact" and r["error"] >= 1e-3


def test_M7_E3_dirty_ancilla_is_inexact(tmp_path):
    body = SEED_BODY.replace("    return b\n", "    a = b.alloc(1)\n    b.cx(0, a[0])\n    return b\n")
    r = _eval(_program(tmp_path, "002-dirty.py", body), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "inexact" and r["error"] >= 1e-3


def test_M7_E4_gate_outside_the_set_is_refused(tmp_path):
    body = '''
    from qiskit import QuantumCircuit
    def build(ctx):
        b = ctx.new_builder()
        qc = QuantumCircuit(ctx.n_data)
        qc.ry(ctx.theta, 0)
        b.append_qiskit(qc, list(range(ctx.n_data)))
        return b
    '''
    r = _eval(_program(tmp_path, "003-ry.py", body), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "gate_set"


def test_M7_E5_contract_violations(tmp_path):
    r = _eval(_program(tmp_path, "004-nosummary.py", SEED_BODY, head='"""no summary line"""\nFAMILY = "test"\nPARENT = None\n'), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "contract"
    r = _eval(_program(tmp_path, "005-import.py", "import os\n" + SEED_BODY), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "contract"
    r = _eval(_program(tmp_path, "006-notbuilder.py", "\ndef build(ctx):\n    return ctx.baseline()\n"), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "contract"
    r = _eval(_program(tmp_path, "007-raises.py", "\ndef build(ctx):\n    raise RuntimeError('boom')\n"), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "build_error" and "boom" in r["message"]


def test_M7_E6_entangling_skeleton_must_not_depend_on_the_angle(tmp_path):
    """The sequence of multi-qubit gates (names and qubits) must be the same at every angle of the task; one-qubit
    gates may differ (a numerically decomposed rotation drops zero angles: the production circuits do)."""
    body = SEED_BODY.replace("    return b\n", "    if ctx.theta < 0:\n        b.cx(0, 1)\n        b.cx(0, 1)\n    return b\n")
    r = _eval(_program(tmp_path, "008-skeleton.py", body), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "skeleton"
    body = SEED_BODY.replace("    return b\n", "    if ctx.theta < 0:\n        b.x(0)\n        b.x(0)\n    return b\n")
    r = _eval(_program(tmp_path, "008b-oneq.py", body), "twelve-hop")
    assert r["valid"] is True, r["message"]


def test_M7_E7_dont_care_on_invalid_codes_and_identity_padding(tmp_path):
    """A program may do anything on local strings that are not valid codes: an X on a mode qubit controlled on the
    invalid link pattern (q_j = 0, q_m' = 1) keeps the program valid; so does a cancelling pair of gates, at equal CX."""
    seed = _eval(_program(tmp_path, "000-seed.py", SEED_BODY), "twelve-hop")
    body = SEED_BODY.replace("    return b\n", "    w = ctx.wires\n    b.x(w['qj'])\n    b.ccx(w['qmp'], w['qj'], w['x0'])\n    b.x(w['qj'])\n"
                                                 "    b.h(w['y0'])\n    b.h(w['y0'])\n    return b\n")
    r = _eval(_program(tmp_path, "009-dontcare.py", body), "twelve-hop")
    assert r["valid"] is True, r["message"]
    assert r["metrics"]["cx"] == seed["metrics"]["cx"] + 6
    body = SEED_BODY.replace("    return b\n", "    w = ctx.wires\n    b.ccx(w['qm'], w['qj'], w['x0'])\n    return b\n")
    r = _eval(_program(tmp_path, "010-touches-valid.py", body), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "inexact"


def test_M7_E8_wrong_number_of_data_wires(tmp_path):
    body = '''
    from su2plaq.compress.builder import Builder
    def build(ctx):
        return Builder(n_qubits=ctx.n_data + 1)
    '''
    r = _eval(_program(tmp_path, "011-wires.py", body), "twelve-hop")
    assert r["valid"] is False and r["reason"] == "wires"


@pytest.mark.slow
@pytest.mark.parametrize("task", ("twelve-hop", "spinnet-hop"))
def test_M7_E9_full_mode_on_the_seed(tmp_path, task):
    """Full mode: all cases (twelve-hop: eta = i, +1, -1; spinnet-hop: the 21 links of the three lattices), three
    angles, and the lattice-level check; spinnet-hop key = the M3 hopping sums 232 + 1480 + 3884 = 5596 CX."""
    r = _eval(_program(tmp_path, "000-seed.py", SEED_BODY), task, "full")
    assert r["valid"] is True and r["reason"] == "ok", r["message"]
    assert r["mode"] == "full" and r["error"] <= 1e-10
    n = {"twelve-hop": 3, "spinnet-hop": 21}[task]
    assert len(r["cases"]) == n and all(c["error"] <= 1e-10 for c in r["cases"])
    if task == "spinnet-hop":
        counts = fenc("counts"); theta = fenc("compress.tasks").get(task).thetas[0]
        want = sum(counts.logical(fenc("terms").build_term("spinnet", L, "hop", l, theta, 4.0).circuit)["cx"]
                   for L in (2, 3, 4) for l in range(3 * L - 2))
        assert r["metrics"]["cx"] == want
