"""Plan 003 step 7.1b: the three soundness defects D1-D3 of tester report 043 (programs: tests/unit/fixtures/compress/*.py, copies of the tester's
adversarial programs scratch/tester/043/progs/).  None of these may produce a valid verdict, an uncaught exception, a hang or a wrong exit code."""
import pathlib

import numpy as np
import pytest

from fenc.compress import evaluate, run_candidate

FIX = pathlib.Path(__file__).resolve().parent / "fixtures" / "compress"
SEED = '"""SUMMARY: seed\n"""\nFAMILY = "unit"\nPARENT = None\n' + '''
def build(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''


def _short_limit(monkeypatch):
    """Wall limit 10 s for a two-build (twelve-hop trial) run."""
    monkeypatch.setattr(evaluate, "BUILD_STARTUP_S", 8.0)
    monkeypatch.setattr(evaluate, "BUILD_PER_JOB_S", 1.0)


# ---------------------------------------------------------------------------------------------- D1: gate set of the final circuit
@pytest.mark.parametrize("prog,gate", [("gate_u_via_ops.py", "rzz"), ("gate_u_via_ops_u.py", "u"), ("subclass_builder.py", "rzz"),
                                       ("unitary_hack.py", "unitary"), ("reset_hack.py", "reset")])
def test_D1_gate_outside_the_set_is_refused_whatever_the_route(prog, gate):
    """Ops written into b._ops, a Builder subclass that adds a gate or returns a dense unitary, a non-unitary reset: verdict gate_set, naming the gate."""
    r = evaluate.evaluate_program(FIX / prog, "twelve-hop")
    assert r["valid"] is False and r["reason"] == "gate_set" and gate in r["message"], r["message"]
    assert r["error"] is None and r["key"] is None


def test_D1_embedded_terms_refuses_the_same_programs():
    with pytest.raises(RuntimeError, match="gate_set"):
        evaluate.embedded_terms(FIX / "gate_u_via_ops.py", "twelve-hop", "trial")


def test_D1_the_seed_is_not_refused(tmp_path):
    p = tmp_path / "seed.py"
    p.write_text(SEED)
    r = evaluate.evaluate_program(p, "twelve-hop")
    assert r["valid"] is True and r["reason"] == "ok"


# ---------------------------------------------------------------------------------------------- D2: SystemExit / BaseException
@pytest.mark.parametrize("prog,where", [("sysexit_build.py", "eta=i: SystemExit"), ("exit_module.py", "import: SystemExit")])
def test_D2_systemexit_is_a_build_error_and_the_cli_exits_1(prog, where, capsys):
    r = evaluate.evaluate_program(FIX / prog, "twelve-hop")
    assert r["valid"] is False and r["reason"] == "build_error" and where in r["message"]
    rc = run_candidate.main([str(FIX / prog), "--task", "twelve-hop", "--trial"])
    out = capsys.readouterr().out
    assert rc == 1 and "valid False" in out and "build_error" in out


@pytest.mark.parametrize("stmt", ["raise KeyboardInterrupt", "raise GeneratorExit"])
def test_D2_other_base_exceptions_are_reported_too(tmp_path, stmt):
    p = tmp_path / "x.py"
    p.write_text('"""SUMMARY: x\n"""\nFAMILY = "unit"\nPARENT = None\ndef build(ctx):\n    ' + stmt + "\n")
    r = evaluate.evaluate_program(p, "twelve-hop")
    assert r["valid"] is False and r["reason"] == "build_error", (r["reason"], r["message"])


# ---------------------------------------------------------------------------------------------- D3: timeout
def test_D3_infinite_loop_is_a_timeout_verdict_and_the_limit_is_recorded(monkeypatch):
    _short_limit(monkeypatch)
    r = evaluate.evaluate_program(FIX / "infinite_loop.py", "twelve-hop")
    assert r["valid"] is False and r["reason"] == "timeout" and "10" in r["message"] and r["build_timeout_s"] == 10.0
    assert 9.0 <= r["wall_s"] < 40.0


def test_D3_cli_returns_1_on_timeout(monkeypatch, capsys):
    _short_limit(monkeypatch)
    assert run_candidate.main([str(FIX / "infinite_loop.py"), "--task", "twelve-hop"]) == 1
    assert "reason timeout" in capsys.readouterr().out


def test_D3_embedded_terms_times_out_as_timeout_error(monkeypatch):
    _short_limit(monkeypatch)
    with pytest.raises(TimeoutError):
        evaluate.embedded_terms(FIX / "infinite_loop.py", "twelve-hop", "trial")


def test_wall_limit_scales_with_the_number_of_builds_and_is_recorded(tmp_path):
    assert evaluate.build_timeout_s(2) == evaluate.BUILD_STARTUP_S + 2 * evaluate.BUILD_PER_JOB_S
    assert evaluate.build_timeout_s(63) > evaluate.build_timeout_s(22) > evaluate.build_timeout_s(2) and "timeout" in evaluate.REASONS
    assert (evaluate.BUILD_STARTUP_S, evaluate.BUILD_PER_JOB_S) == (30.0, 5.0) and evaluate.build_timeout_s(63) == 345.0
    p = tmp_path / "seed.py"
    p.write_text(SEED)
    r = evaluate.evaluate_program(p, "twelve-hop")                     # trial: 1 case x 2 angles
    assert r["n_build_jobs"] == 2 and r["build_timeout_s"] == evaluate.build_timeout_s(2) == 40.0
    r = evaluate.evaluate_program(FIX / "exit_module.py", "twelve-hop")
    assert r["n_build_jobs"] == 2 and r["build_timeout_s"] == 40.0


# ---------------------------------------------------------------------------------------------- optional (b) and the worker's data-only interface
def test_failure_reports_the_cases_completed_before_it():
    r = evaluate.evaluate_program(FIX / "fail_on_2x3_only.py", "spinnet-hop")
    assert r["valid"] is False and r["reason"] == "build_error" and "only here" in r["message"] and r["message"].startswith("2x3-hop0")
    assert [c["key"] for c in r["cases"]] == [f"2x2-hop{l}" for l in range(4)] and all(c["error"] <= 1e-10 for c in r["cases"])


def test_worker_returns_circuits_as_data(tmp_path):
    from qiskit import QuantumCircuit

    built, failure = evaluate._build_in_subprocess(SEED.encode(), "twelve-hop", "trial", [("eta=i", 0.37), ("eta=i", -0.91)], 120.0)
    assert failure is None and len(built) == 2
    assert all(isinstance(qc, QuantumCircuit) and n == 7 for qc, n in built)
    built, failure = evaluate._build_in_subprocess((FIX / "sysexit_build.py").read_bytes(), "twelve-hop", "trial", [("eta=i", 0.37)], 120.0)
    assert built == [] and failure["reason"] == "build_error" and failure["index"] == 0


# ---------------------------------------------------------------------------------------------- step 7.1b attempt 2: N1 forged report, N2 NaN
def _spinnet_trial_keys():
    return [f"2x{L}-hop{l}" for L in (2, 3) for l in range(3 * L - 2)]


@pytest.mark.parametrize("prog", ["forge_partial_spinnet.py", "forge_partial_wrong_rest.py"])
def test_N1_a_program_cannot_forge_a_short_report(prog):
    """The program writes meta.json / out.qpy itself for case 2x2-hop0 only and exits.  The files cannot be opened for writing any more (the
    guard denies every write-open); even a report that did get through must cover every job.  Never valid, never rc 0."""
    r = evaluate.evaluate_program(FIX / prog, "spinnet-hop")
    assert r["valid"] is False and r["reason"] == "build_error", (r["reason"], r["message"])
    assert "write" in r["message"] or "report" in r["message"]
    assert run_candidate.main([str(FIX / prog), "--task", "spinnet-hop"]) == 1


def test_N1_a_program_cannot_forge_a_full_report_with_other_circuits():
    """Same, with one (empty) circuit per job and failure null: the circuits the parent would check are NOT the ones build() returned."""
    r = evaluate.evaluate_program(FIX / "forge_empty_circuit.py", "twelve-hop")
    assert r["valid"] is False and r["reason"] == "build_error" and "write" in r["message"], (r["reason"], r["message"])


def test_N1_forged_nok_zero_is_not_a_traceback():
    r = evaluate.evaluate_program(FIX / "forge_nok_zero.py", "twelve-hop")
    assert r["valid"] is False and r["reason"] == "build_error"


def _report(tmp_path, meta, circuits=0):
    import json

    from qiskit import QuantumCircuit, qpy

    (tmp_path / "meta.json").write_text(meta if isinstance(meta, str) else json.dumps(meta))
    with open(tmp_path / "out.qpy", "wb") as fh:
        qpy.dump([QuantumCircuit(3) for _ in range(circuits)], fh)
    return tmp_path / "meta.json", tmp_path / "out.qpy"


GOOD_FAIL = {"index": 1, "reason": "build_error", "message": "boom"}


@pytest.mark.parametrize("meta,circuits", [
    ({"n_ok": 1, "n_fixed": [3], "failure": None}, 1),                                   # one circuit for 2 jobs, no failure
    ({"n_ok": 0, "n_fixed": [], "failure": None}, 0),                                    # empty report
    ({"n_ok": 3, "n_fixed": [3, 3, 3], "failure": None}, 3),                             # more circuits than jobs
    ({"n_ok": 2, "n_fixed": [3, 3], "failure": GOOD_FAIL}, 2),                           # a failure although every job is covered
    ({"n_ok": 1, "n_fixed": [3], "failure": dict(GOOD_FAIL, index=0)}, 1),               # failure index does not follow the circuits
    ({"n_ok": 1, "n_fixed": [3], "failure": dict(GOOD_FAIL, reason="inexact")}, 1),      # a reason only the parent may give
    ({"n_ok": 1, "n_fixed": [3], "failure": {"index": 1}}, 1),                           # missing fields
    ({"n_ok": "1", "n_fixed": [3], "failure": GOOD_FAIL}, 1),                            # wrong types
    ({"n_ok": True, "n_fixed": [3], "failure": GOOD_FAIL}, 1),
    ({"n_ok": 1, "n_fixed": [3, 3], "failure": GOOD_FAIL}, 1),
    ({"n_ok": 1, "failure": GOOD_FAIL}, 1),
    ([1, 2, 3], 0), ("not json {", 0),
    ({"n_ok": 2, "n_fixed": [3, 3], "failure": None}, 1),                                # QPY file holds fewer circuits than reported
])
def test_N1_malformed_reports_are_rejected(tmp_path, meta, circuits):
    with pytest.raises((ValueError, KeyError, TypeError)):
        evaluate._read_report(*_report(tmp_path, meta, circuits), 2)


def test_N1_consistent_reports_are_accepted(tmp_path):
    built, failure = evaluate._read_report(*_report(tmp_path, {"n_ok": 2, "n_fixed": [3, 3], "failure": None}, 2), 2)
    assert len(built) == 2 and failure is None
    built, failure = evaluate._read_report(*_report(tmp_path, {"n_ok": 1, "n_fixed": [3], "failure": GOOD_FAIL}, 1), 2)
    assert len(built) == 1 and failure["reason"] == "build_error"


def test_N1_a_malformed_report_becomes_a_build_error_not_a_traceback(monkeypatch, tmp_path):
    def bad_read(meta, out, n_jobs):
        raise ValueError("forged")

    monkeypatch.setattr(evaluate, "_read_report", bad_read)
    p = tmp_path / "seed.py"
    p.write_text(SEED)
    r = evaluate.evaluate_program(p, "twelve-hop")
    assert r["valid"] is False and r["reason"] == "build_error" and "malformed build report" in r["message"] and "forged" in r["message"]


@pytest.mark.parametrize("prog", ["nan_global_phase.py", "inf_global_phase.py", "nan_angle_ops.py"])
def test_N2_non_finite_circuits_are_inexact_not_valid(prog):
    r = evaluate.evaluate_program(FIX / prog, "twelve-hop")
    assert r["valid"] is False and r["reason"] == "inexact" and not np.isfinite(r["error"]), (r["reason"], r["error"])
    assert [c["key"] for c in r["cases"]] == ["eta=i"] and "eta=i" in r["message"]
    assert run_candidate.main([str(FIX / prog), "--task", "twelve-hop"]) == 1


def test_N2_one_bad_case_among_eleven_is_listed():
    r = evaluate.evaluate_program(FIX / "nan_phase_one_case_only.py", "spinnet-hop")
    assert r["valid"] is False and r["reason"] == "inexact" and "2x3-hop2" in r["message"]
    assert [c["key"] for c in r["cases"]] == _spinnet_trial_keys()
    bad = [c["key"] for c in r["cases"] if not np.isfinite(c["error"])]
    assert bad == ["2x3-hop2"] and all(c["error"] <= 1e-10 for c in r["cases"] if c["key"] != "2x3-hop2")


def test_N2_the_maximum_propagates_non_finite_values():
    f = evaluate._fmax
    assert not np.isfinite(f(0.0, float("nan"))) and not np.isfinite(f(float("nan"), 1.0)) and not np.isfinite(f(1.0, float("inf")))
    assert f(1e-14, 3e-14) == 3e-14 and f(0.0, 0.0) == 0.0


# ---------------------------------------------------------------------------------------------- step 7.2: R1 malformed delivered circuits
def _deliver(monkeypatch, qc, n_fixed=7):
    monkeypatch.setattr(evaluate, "_build_in_subprocess", lambda source, task, mode, jobs, timeout: ([(qc, n_fixed)] * len(jobs), None))


def test_R1_a_circuit_with_fewer_wires_than_n_data_is_a_verdict_not_a_traceback(monkeypatch, tmp_path):
    from qiskit import QuantumCircuit

    _deliver(monkeypatch, QuantumCircuit(2))
    p = tmp_path / "seed.py"
    p.write_text(SEED)
    r = evaluate.evaluate_program(p, "twelve-hop")
    assert r["valid"] is False and r["reason"] == "wires" and "2 wires" in r["message"]


@pytest.mark.parametrize("make", ["unbound", "string_param", "bad_global_phase"])
def test_R1_other_malformed_circuits_are_build_errors(monkeypatch, tmp_path, make):
    from qiskit import QuantumCircuit
    from qiskit.circuit import Parameter

    qc = QuantumCircuit(7)
    if make == "unbound":
        qc.rz(Parameter("a"), 0)
    elif make == "string_param":
        qc.global_phase = Parameter("g")
        qc.x(0)
    else:
        qc.rz(0.1, 0)
        qc.cx(0, 1)
        qc.cx(0, 1)
        qc.global_phase = Parameter("g") * 2
    _deliver(monkeypatch, qc)
    p = tmp_path / "seed.py"
    p.write_text(SEED)
    r = evaluate.evaluate_program(p, "twelve-hop")
    assert r["valid"] is False and r["reason"] == "build_error" and "malformed circuit" in r["message"] and "eta=i" in r["message"]
    assert run_candidate.main([str(p), "--task", "twelve-hop"]) == 1


def test_contract_failures_record_the_wall_limit_and_the_number_of_builds(tmp_path):
    """Report 046 N3: every result carries build_timeout_s and n_build_jobs, a contract failure included."""
    p = tmp_path / "bad.py"
    p.write_text("def build(ctx):\n    return None\n")
    for task, mode, n in (("twelve-hop", "trial", 2), ("lsh-diag", "trial", 4)):
        r = evaluate.evaluate_program(p, task, mode)
        assert r["reason"] == "contract" and r["n_build_jobs"] == n and r["build_timeout_s"] == evaluate.build_timeout_s(n)
    p.write_text("def build(ctx:\n")
    r = evaluate.evaluate_program(p, "twelve-hop", "full")
    assert r["reason"] == "contract" and r["n_build_jobs"] == 9 and r["build_timeout_s"] == 75.0
