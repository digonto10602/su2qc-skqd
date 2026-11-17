"""Plan 003 step 7.1b: the three soundness defects D1-D3 of tester report 043 (programs: tests/unit/fixtures/compress/*.py, copies of the tester's
adversarial programs scratch/tester/043/progs/).  None of these may produce a valid verdict, an uncaught exception, a hang or a wrong exit code."""
import pathlib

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
    monkeypatch.setattr(evaluate, "BUILD_TIMEOUT_S", 10.0)
    r = evaluate.evaluate_program(FIX / "infinite_loop.py", "twelve-hop")
    assert r["valid"] is False and r["reason"] == "timeout" and "10" in r["message"] and r["build_timeout_s"] == 10.0
    assert 9.0 <= r["wall_s"] < 40.0


def test_D3_cli_returns_1_on_timeout(monkeypatch, capsys):
    monkeypatch.setattr(evaluate, "BUILD_TIMEOUT_S", 10.0)
    assert run_candidate.main([str(FIX / "infinite_loop.py"), "--task", "twelve-hop"]) == 1
    assert "reason timeout" in capsys.readouterr().out


def test_D3_embedded_terms_times_out_as_timeout_error(monkeypatch):
    monkeypatch.setattr(evaluate, "BUILD_TIMEOUT_S", 10.0)
    with pytest.raises(TimeoutError):
        evaluate.embedded_terms(FIX / "infinite_loop.py", "twelve-hop", "trial")


def test_timeout_constant_is_recorded_in_every_result(tmp_path):
    assert evaluate.BUILD_TIMEOUT_S == 120.0 and "timeout" in evaluate.REASONS
    p = tmp_path / "seed.py"
    p.write_text(SEED)
    assert evaluate.evaluate_program(p, "twelve-hop")["build_timeout_s"] == 120.0
    assert evaluate.evaluate_program(FIX / "exit_module.py", "twelve-hop")["build_timeout_s"] == 120.0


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
