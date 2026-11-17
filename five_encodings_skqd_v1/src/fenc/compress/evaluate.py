"""Deterministic evaluator of candidate programs (plan 003 sections 3.3, 4.3; plan 004 sections 3.3, 4; METHODS section 14).

`evaluate_program(path, task_id, mode)` scans a program (vendored `su2plaq.compress.evaluate._scan_source`: header, import whitelist; nothing is
executed), builds its circuit for every case of the mode and every angle of the mode IN A WORKER SUBPROCESS (wall limit `build_timeout_s`,
the vendored audit guard against file writes / process spawns / sockets, `BaseException` of the program reported as build_error; the parent never
executes proposer code, the circuits come back as QPY data), and decides validity in the parent:
  * contract / build errors / timeout / gate set (every op of the FINAL circuit, vendored `_gate_violations`; the Builder's own refusals too) /
    data wires and <= 62 wires / the entangling skeleton (multi-qubit gates) is the same at every angle;
  * exactness on the case's LOCAL basis states (pattern complete, see `tasks`): max over states of || U|s>|0> - e^{i phi} exp(-i theta h)|s>|0> ||
    + dirty-ancilla norm + pruning bound (`fenc.sim.apply`, `fenc.verify.column_errors`, one global phase) <= 1e-10;
  * every error is finite: a non-finite error (local or lattice, any case, any angle; NaN / inf in a circuit parameter or global phase) is
    `inexact` with the case listed -- the maxima propagate NaN (Python's max(0.0, nan) would silently drop it);
  * mode "full": at the first angle every embedded lattice term of the case through `fenc.verify.term_error` on `fenc.verify.pattern_cover`
    (never on the label cover), recorded under the key `lattice`.
`embedded_terms` builds those lattice term circuits (what mode "full" runs, and what the tester re-checks with the locked helpers).
The verdict is necessary, not sufficient: adoption needs the locked tests of tests/acceptance/m7 (METHODS section 14).

What the worker channel enforces and what it does not (plan 004 section 8.1 is the real protection: the coordinator compares `git status` and the
lock check before and after every proposer run).  The report files are opened by the worker BEFORE the audit guard goes up and the guard then
denies every write-open, so a program cannot write or replace them by path; the parent accepts a report only if it is complete and consistent
(one circuit per job when no failure is reported; failure index == number of circuits; types) and otherwise gives `build_error`.  KNOWN LIMITATIONS
(not closed; the guard is an audit hook inside the interpreter, as the vendored evaluate.py says: not a security sandbox): (N3) a program that
replaces `sys.audit` can spawn a process and so write files; (N1b) a program that finds the already-open report file descriptor (/proc/self/fd,
gc) can still write to it; reads, CPU and memory are limited only by the wall limit (`build_timeout_s`: BUILD_STARTUP_S + BUILD_PER_JOB_S per build)."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import types

import numpy as np
import scipy.linalg as sla

from .. import counts, sim, verify
from ..codecs import get_codec
from . import lsh_lattice
from . import tasks as T

MODES = T.MODES
REASONS = ("ok", "contract", "build_error", "timeout", "gate_set", "wires", "skeleton", "inexact")
TRIAL_ANGLES = 2             # mode trial evaluates the first TRIAL_ANGLES angles of the task (full: all)
BUILD_STARTUP_S = 30.0       # wall allowance of the worker for start-up, imports and context set-up
BUILD_PER_JOB_S = 5.0        # wall allowance per build (one build = one case at one angle); seed: ~0.4 s


def build_timeout_s(n_jobs: int) -> float:
    """Wall limit of the worker that imports and builds a program for `n_jobs` builds: BUILD_STARTUP_S + BUILD_PER_JOB_S * n_jobs (twelve-hop trial
    40 s, spinnet-hop trial 140 s, full 345 s).  The value used is recorded in every result as `build_timeout_s` (with `n_build_jobs`)."""
    return float(BUILD_STARTUP_S + BUILD_PER_JOB_S * int(n_jobs))


def _fmax(a, b):
    """max(a, b) that propagates a non-finite value (Python's max(0.0, nan) is 0.0): NaN if either argument is not finite."""
    return float("nan") if not (np.isfinite(a) and np.isfinite(b)) else max(float(a), float(b))


def _result(task_id, mode, path, sha, valid, reason, message="", **kw):
    out = dict(task=task_id, mode=mode, program=str(path), program_sha256=sha, valid=bool(valid), reason=reason, message=message,
               error=None, cases=[], lattice=[], metrics=None, key=None, summary="", family=None, parent=None, discoveries=[],
               build_timeout_s=None, n_build_jobs=None)
    out.update(kw)
    return out


def _check_arguments(task_id, mode):
    if task_id not in T.TASKS:
        T.get(task_id)                      # raises the ValueError that names TASKS
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}; modes = {MODES}")


def local_error(qc, n_data, states, h, theta):
    """(error, dirty-ancilla slack): max over the local basis states `states` of || U|s>|0> - e^{i phi} sum_s' [exp(-i theta h)]_{s's}|s'>|0> || +
    slack, with ONE global phase phi; `qc` has the data wires 0..n_data-1 (integer bit w = wire w) and clean ancillas after them."""
    tc = types.SimpleNamespace(circuit=qc, qubits=list(range(n_data)), n_anc=qc.num_qubits - n_data, meta={})
    states = np.asarray(states, dtype=np.int64)
    n = len(states)
    K, C, A, slack = sim.apply(tc, states, np.arange(n, dtype=np.int64), np.ones(n, dtype=complex), n)
    V = sla.expm(-1j * theta * np.asarray(h))
    V[np.abs(V) < 1e-15] = 0.0
    ii, jj = np.nonzero(V)
    err, _phi = verify.column_errors((K, C, A), (states[ii], jj.astype(np.int64), V[ii, jj]), n, slack)
    return float(err), float(slack.max())


def target_error(qc, n_data, inputs, outputs, amps):
    """(error, slack) for a "target" case: max over the inputs c of || U|inputs[c]>|0> - e^{i phi} amps[c] |outputs[c]>|0> || + slack, ONE global
    phase phi (`verify.column_errors`).  `qc` as for `local_error`."""
    tc = types.SimpleNamespace(circuit=qc, qubits=list(range(n_data)), n_anc=qc.num_qubits - n_data, meta={})
    inputs = np.asarray(inputs, dtype=np.int64)
    n = len(inputs)
    cols = np.arange(n, dtype=np.int64)
    K, C, A, slack = sim.apply(tc, inputs, cols, np.ones(n, dtype=complex), n)
    err, _phi = verify.column_errors((K, C, A), (np.asarray(outputs, dtype=np.int64), cols, np.asarray(amps, dtype=complex)), n, slack)
    return float(err), float(slack.max())


def embed(task, case, qc, Lx, l):
    """(codec, term circuit) of the candidate circuit `qc` of `case` as the hopping term of link l on the 2 x Lx ladder.
    twelve-hop: C . core . C with C = prod_q CZ(q, x0) CZ(q, x1) over the mode qubits q of the sites strictly between the ends (Jordan-Wigner
    parity, METHODS section 4), data qubits = the 7 local qubits followed by the between modes; spinnet-hop: the circuit itself on `support`."""
    if task.id == "twelve-hop":
        from qiskit import QuantumCircuit

        codec = get_codec("twelve", Lx)
        lay = codec.layout()
        x, y, _ = codec.lat.links[l]
        local = lay["sites"][x]["modes"] + lay["sites"][y]["modes"] + [lay["links"][l][k] for k in ("qmp", "qm", "qj")]
        between = [q for z in range(x + 1, y) for q in lay["sites"][z]["modes"]]
        nb, na = len(between), qc.num_qubits - 7
        full = QuantumCircuit(7 + nb + na)
        for bq in range(7, 7 + nb):
            full.cz(bq, 0)
            full.cz(bq, 1)
        full.compose(qc, qubits=list(range(7)) + list(range(7 + nb, 7 + nb + na)), inplace=True)
        for bq in range(7, 7 + nb):
            full.cz(bq, 0)
            full.cz(bq, 1)
        return codec, types.SimpleNamespace(circuit=full, qubits=[int(q) for q in local + between], n_anc=na, meta={})
    if task.id == "lsh-diag":                  # the program's circuit IS the diagonal term of the lattice (data wires = the whole LSH register)
        return get_codec("lsh", Lx), types.SimpleNamespace(circuit=qc, qubits=list(range(case.n_data)), n_anc=qc.num_qubits - case.n_data, meta={})
    codec = get_codec("spinnet", Lx)
    return codec, types.SimpleNamespace(circuit=qc, qubits=[int(q) for q in case._fields["support"]], n_anc=qc.num_qubits - case.n_data, meta={})


def _term_kind(task):
    return "diag" if task.id == "lsh-diag" else "hop"


def _lattice_rows(task, case, qc, theta):
    """The embedded lattice terms of `case` on the PATTERN-COMPLETE cover of both sectors, one record per term (plan 004 section 3.3)."""
    rows = []
    kind = _term_kind(task)
    g2, m = T.diag_point(theta) if task.id == "lsh-diag" else (T.G2, T.MASS)
    for Lx, l in case.lattice:
        codec, tc = embed(task, case, qc, Lx, l)
        cols = verify.pattern_cover(codec, tc, Lx, kind, l, (0, 2))
        err = verify.term_error(codec, tc, Lx, kind, l, theta, g2, m, cols)
        rows.append(dict(case=case.key, encoding=codec.name, Lx=Lx, term="diag" if kind == "diag" else f"{kind}{l}", theta=theta, cover="pattern",
                         n_columns=len(cols), n_label_cover=len(verify.local_cover(Lx, kind, l, (0, 2))), error=float(err)))
    return rows


# ------------------------------------------------------------------------------------------------ the build worker
def _build_in_subprocess(source: bytes, task_id: str, mode: str, jobs, timeout: float):
    """Import and run the program `source` (a private copy of exactly the bytes that were hashed) in a worker process for `jobs` = [(case key,
    theta)] in order, stopping at the first failure.  -> (built, failure): built = [(QuantumCircuit, n_fixed)] of the jobs that succeeded;
    failure = None or {"index", "reason" (contract | build_error | gate_set), "message"}.  Raises subprocess.TimeoutExpired.
    Only data crosses the process boundary (QPY circuits, JSON); the parent never executes the program."""
    import fenc
    with tempfile.TemporaryDirectory(prefix="fenc-build-") as td:
        td = pathlib.Path(td)
        prog, spec, out, meta, work = td / "program.py", td / "jobs.json", td / "out.qpy", td / "meta.json", td / "cwd"
        prog.write_bytes(source)
        spec.write_text(json.dumps({"task": task_id, "mode": mode, "jobs": [[k, float(th)] for k, th in jobs]}))
        work.mkdir()
        env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(work),
               "PYTHONPATH": str(pathlib.Path(fenc.__file__).resolve().parents[1]) + os.pathsep + os.environ.get("PYTHONPATH", "")}
        p = subprocess.run([sys.executable, "-m", "fenc.compress.evaluate", "--worker", str(prog), str(spec), str(out), str(meta)],
                           capture_output=True, text=True, timeout=timeout, env=env, cwd=str(work))
        if not meta.exists() or meta.stat().st_size == 0:
            return [], {"index": 0, "reason": "build_error",
                        "message": f"build worker ended without a report (exit {p.returncode}): {(p.stderr or p.stdout).strip()[-600:]}"}
        try:
            return _read_report(meta, out, len(jobs))
        except Exception as exc:  # noqa: BLE001  (any failure to parse a worker-written file is a malformed report: reported, never a traceback)
            return [], {"index": 0, "reason": "build_error", "message": f"malformed build report: {type(exc).__name__}: {exc}"}


def _read_report(meta, out, n_jobs):
    """Parse and validate the worker's report: -> (built, failure).  Raises on anything inconsistent (the caller turns it into a build_error):
    `n_ok` / `n_fixed` / `failure` of the right types; no failure => exactly one circuit per job; a failure => its index equals the number of
    circuits and is < n_jobs, its reason one of contract / build_error / gate_set; as many circuits in the QPY file as `n_ok`."""
    from qiskit import QuantumCircuit, qpy

    m = json.loads(pathlib.Path(meta).read_text())
    if not isinstance(m, dict) or set(m) != {"n_ok", "n_fixed", "failure"}:
        raise ValueError("report is not a dict with the keys n_ok, n_fixed, failure")
    n_ok, n_fixed, failure = m["n_ok"], m["n_fixed"], m["failure"]
    if type(n_ok) is not int or not 0 <= n_ok <= n_jobs:
        raise ValueError(f"n_ok = {n_ok!r} is not an integer in 0..{n_jobs}")
    if not isinstance(n_fixed, list) or len(n_fixed) != n_ok or any(type(x) is not int for x in n_fixed):
        raise ValueError("n_fixed is not a list of n_ok integers")
    if failure is None:
        if n_ok != n_jobs:
            raise ValueError(f"no failure reported but only {n_ok} of {n_jobs} builds are covered")
    else:
        if (not isinstance(failure, dict) or set(failure) != {"index", "reason", "message"} or type(failure["index"]) is not int
                or failure["reason"] not in ("contract", "build_error", "gate_set") or not isinstance(failure["message"], str)):
            raise ValueError("failure is not {index, reason, message} with a known reason")
        if failure["index"] != n_ok or n_ok >= n_jobs:
            raise ValueError(f"failure index {failure['index']} does not follow the {n_ok} circuits of {n_jobs} builds")
    circuits = []
    if n_ok:
        with open(out, "rb") as fh:
            circuits = qpy.load(fh)
    if len(circuits) != n_ok or not all(isinstance(c, QuantumCircuit) for c in circuits):
        raise ValueError(f"the circuit file holds {len(circuits)} objects, the report says {n_ok} circuits")
    return list(zip(circuits, n_fixed)), failure


def _worker(prog, spec, out, meta):
    """Entry point of the build worker (`python -m fenc.compress.evaluate --worker ...`): everything heavy is imported, every job context is
    prepared and the two report files are OPENED before the vendored audit guard goes up; the guard allows no write-open at all, so the program
    cannot create or replace a report by path.  Any BaseException of the program is a build_error.  The report is written by this function after
    the program has returned."""
    import traceback

    from qiskit import qpy
    from su2plaq.compress import builder as B
    from su2plaq.compress.evaluate import _install_audit_guard, load_program

    out_fh, meta_fh = open(out, "wb"), open(meta, "w")
    built, failure = [], None
    try:
        job = json.loads(pathlib.Path(spec).read_text())
        task = T.get(job["task"])
        cases = {c.key: c for c in task.cases(job["mode"])}
        ctxs = [cases[k].context(th) for k, th in job["jobs"]]
        _install_audit_guard([])
        try:
            mod = load_program(prog)
        except BaseException as exc:  # noqa: BLE001  (module-level code of a proposer's program may do anything, SystemExit included)
            raise _Failure("build_error", f"import: {type(exc).__name__}: {exc}", 0) from exc
        for i, ctx in enumerate(ctxs):
            try:
                b = mod.build(ctx)
                if not isinstance(b, B.Builder):
                    raise _Failure("contract", f"{ctx.case}: build must return a Builder", i)
                built.append((b.circuit(), int(b.n_fixed)))
            except _Failure:
                raise
            except B.BuilderError as exc:
                raise _Failure("gate_set", f"{ctx.case}: {exc}", i) from exc
            except BaseException as exc:  # noqa: BLE001  (reported, never hidden)
                raise _Failure("build_error", f"{ctx.case}: {type(exc).__name__}: {exc}", i) from exc
    except _Failure as exc:
        failure = {"index": exc.index, "reason": exc.reason, "message": str(exc)}
    except BaseException as exc:  # noqa: BLE001  (a failure of the worker itself, e.g. of the job file or of a context)
        failure = {"index": len(built), "reason": "build_error", "message": f"worker: {type(exc).__name__}: {exc}\n{traceback.format_exc()[-500:]}"}
    if failure is not None:
        failure["index"] = len(built)                        # the failing job is the first one without a circuit
    try:
        if built:
            qpy.dump([qc for qc, _ in built], out_fh)
        out_fh.close()
        meta_fh.write(json.dumps({"n_ok": len(built), "n_fixed": [n for _, n in built], "failure": failure}))
        meta_fh.close()
    except BaseException as exc:  # noqa: BLE001  (e.g. a circuit QPY cannot serialize: the whole report becomes one failure)
        meta_fh.seek(0)
        meta_fh.truncate()
        meta_fh.write(json.dumps({"n_ok": 0, "n_fixed": [], "failure": {
            "index": 0, "reason": "build_error", "message": f"circuit not serializable: {type(exc).__name__}: {exc}"}}))
        meta_fh.close()


class _Failure(Exception):
    def __init__(self, reason, message, index):
        super().__init__(message)
        self.reason, self.index = reason, index


def _nonfinite_circuit(qc) -> bool:
    """True iff the global phase or a numeric parameter of any op of `qc` is NaN or infinite."""
    vals = [qc.global_phase] + [p for inst in qc.data for p in inst.operation.params]
    return any(isinstance(v, (int, float, complex, np.number)) and not np.isfinite(v) for v in vals)


def _gate_violations(qc):
    """Names of the ops of the FINAL circuit outside the Builder's gate set (vendored check: class identity, not names)."""
    from su2plaq.compress.evaluate import _gate_violations as gv

    return gv(qc)


def _scan(source: bytes):
    """Header of the program (static scan, nothing is executed): the vendored contract + import whitelist.  ContractError / SyntaxError."""
    from su2plaq.compress.evaluate import _scan_source

    return _scan_source(source.decode())


def embedded_terms(path, task_id: str, mode: str = "full", theta=None) -> list:
    """The lattice term circuits built from the program for the cases of `mode` (theta None = the task's first angle):
    [{case, encoding, Lx, kind, index, theta, g2, m, tc}] with tc.qubits the data qubits of the production term (same set).  The program is built in
    the worker like in `evaluate_program`; a program that does not build, is out of gate set or has the wrong number of data wires is a RuntimeError
    (a timeout a TimeoutError)."""
    _check_arguments(task_id, mode)
    task = T.get(task_id)
    source = pathlib.Path(path).read_bytes()
    _scan(source)
    theta = float(task.thetas[0] if theta is None else theta)
    cases = task.cases(mode)
    try:
        limit = build_timeout_s(len(cases))
        built, failure = _build_in_subprocess(source, task_id, mode, [(c.key, theta) for c in cases], limit)
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(f"build exceeded {limit:g} s") from exc
    if failure is not None:
        raise RuntimeError(f"{failure['reason']}: {failure['message']}")
    out, circuits = [], {}
    kind = _term_kind(task)
    g2, m = T.diag_point(theta) if task.id == "lsh-diag" else (T.G2, T.MASS)
    for case, (qc, n_fixed) in zip(cases, built):
        bad = _gate_violations(qc)
        if bad:
            raise RuntimeError(f"gate_set: {case.key}: gates outside the allowed set: {bad}")
        if n_fixed != case.n_data or qc.num_qubits < case.n_data or qc.num_qubits > task.max_wires:
            raise RuntimeError(f"wires: {case.key}: {n_fixed} data wires, {qc.num_qubits} wires")
        circuits[case.key] = qc
        if not task.task_level_lattice:
            for Lx, l in case.lattice:
                codec, tc = embed(task, case, qc, Lx, l)
                out.append(dict(case=case.key, encoding=codec.name, Lx=Lx, kind=kind, index=l, theta=theta, g2=g2, m=m, tc=tc))
    if task.task_level_lattice:
        out += lsh_lattice.transcoder_terms(circuits, theta, mode)
    return out


def evaluate_program(path, task_id: str, mode: str = "trial") -> dict:
    """Evaluate a program file on a task; keys: task, mode, program, program_sha256, valid, reason (one of REASONS), message, error, cases
    [{key, error, cx, n_rot, t_fixed, t_eps, depth, qubits}], lattice (mode "full": see `_lattice_rows`; [] in "trial"), metrics, key
    [cx, t_eps, depth, qubits], summary, family, parent, discoveries, build_timeout_s, wall_s.  ValueError for an unknown task id (checked first)
    or mode.  `cases` lists every case of the mode when the program is inexact (no early exit); a failure of any other kind stops at the first
    case it shows on, and `cases` then holds the cases completed before it."""
    from su2plaq.compress.evaluate import ContractError, skeleton

    _check_arguments(task_id, mode)
    t0 = time.time()
    path = pathlib.Path(path)
    task = T.get(task_id)
    source = path.read_bytes()
    sha = hashlib.sha256(source).hexdigest()
    thetas = task.thetas[:TRIAL_ANGLES] if mode == "trial" else task.thetas
    cases = task.cases(mode)
    jobs = [(c.key, th) for c in cases for th in thetas]
    limit = build_timeout_s(len(jobs))
    limits = dict(build_timeout_s=limit, n_build_jobs=len(jobs))             # recorded in every result, also for a contract failure
    try:
        head = _scan(source)
    except (ContractError, SyntaxError, UnicodeDecodeError) as exc:
        return _result(task_id, mode, path, sha, False, "contract", f"{type(exc).__name__}: {exc}", wall_s=time.time() - t0, **limits)
    common = dict(summary=head["summary"], family=head["family"], parent=head["parent"], discoveries=head["discoveries"], **limits)
    try:
        built, failure = _build_in_subprocess(source, task_id, mode, jobs, limit)
    except subprocess.TimeoutExpired:
        return _result(task_id, mode, path, sha, False, "timeout", f"build exceeded {limit:g} s", wall_s=time.time() - t0, **common)
    rows, worst, lattice, first_qc = [], 0.0, [], {}

    def fail(reason, message):
        return _result(task_id, mode, path, sha, False, reason, message, cases=rows, lattice=lattice, wall_s=time.time() - t0, **common)

    for ci, case in enumerate(cases):
        skel = None
        for it, theta in enumerate(thetas):
            j = ci * len(thetas) + it
            if j >= len(built):
                break                                                     # the worker stopped at job j: its failure is reported below
            qc, n_fixed = built[j]
            try:                                                          # a delivered circuit is untrusted data: whatever is wrong with it is a build_error
                bad = _gate_violations(qc)
                if bad:
                    return fail("gate_set", f"{case.key}: gates outside the allowed set: {bad}")
                if n_fixed != case.n_data or qc.num_qubits < case.n_data or qc.num_qubits > task.max_wires:
                    return fail("wires", f"{case.key}: {n_fixed} data wires, {qc.num_qubits} wires")
                sk = [g for g in skeleton(qc) if len(g[1]) >= 2]          # the entangling skeleton: multi-qubit gates only
                if skel is None:
                    skel = sk
                elif sk != skel:
                    return fail("skeleton", f"{case.key}: gate skeleton differs at theta = {theta}")
                nf = _nonfinite_circuit(qc)
                if nf:                                                    # NaN / inf in a parameter or the global phase: inexact, never simulated
                    err = float("nan")
                else:
                    if case.kind == "h":
                        states, h = case.local()
                        err, _slack = local_error(qc, case.n_data, states, h, theta)
                    else:
                        err, _slack = target_error(qc, case.n_data, *case.target(theta))
                    if it == 0 and mode == "full" and case.lattice and not task.task_level_lattice:
                        lr = _lattice_rows(task, case, qc, theta)
                        lattice += lr
                        for r in lr:
                            err = _fmax(err, r["error"])
                worst = _fmax(worst, err)
                if it == 0:
                    first_qc[case.key] = None if nf else qc
                    if not nf:
                        lg = counts.logical(qc)
                        cost = dict(cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"], t_eps=counts.t_count(qc, task.eps), depth=lg["depth"])
                    else:
                        cost = dict(cx=None, n_rot=None, t_fixed=None, t_eps=None, depth=None)
                    rows.append(dict(key=case.key, error=err, **cost, qubits=qc.num_qubits))
                else:
                    rows[-1]["error"] = _fmax(rows[-1]["error"], err)
            except Exception as exc:  # noqa: BLE001  (reported with its type and text; the offending case is named)
                return fail("build_error", f"{case.key}: malformed circuit: {type(exc).__name__}: {exc}")
        else:
            continue
        break                                                             # (the case loop is left when the worker's failure index is reached)
    if failure is not None:
        return fail(failure["reason"], failure["message"])
    if task.task_level_lattice and mode == "full" and np.isfinite(worst) and worst <= task.tol:
        # the lattice run needs the circuits of ALL cases together; it runs only when every case is locally valid (a wrong site map would
        # cost minutes of lattice simulation to say what the local check already said)
        try:
            for t in lsh_lattice.transcoder_terms(first_qc, task.thetas[0], mode):
                row = lsh_lattice.check_term(t)
                lattice.append(row)
                worst = _fmax(worst, row["error"])
        except Exception as exc:  # noqa: BLE001
            return fail("build_error", f"lattice run: malformed circuit: {type(exc).__name__}: {exc}")
    if not np.isfinite(worst):                                            # a non-finite error anywhere: inexact, the offending cases listed
        bad = [r["key"] for r in rows if not np.isfinite(r["error"])] + [f"lattice {r['term']} 2x{r['Lx']}" for r in lattice if not np.isfinite(r["error"])]
        return _result(task_id, mode, path, sha, False, "inexact", f"non-finite error in {len(bad)} case(s): {bad}", error=worst, cases=rows,
                       lattice=lattice, wall_s=time.time() - t0, **common)
    agg = (lambda k: sum(r[k] for r in rows)) if task.aggregate == "sum" else (lambda k: max(r[k] for r in rows))
    metrics = dict(cx=agg("cx"), t_eps=agg("t_eps"), t_fixed=agg("t_fixed"), n_rot=agg("n_rot"),
                   depth=max(r["depth"] for r in rows), qubits=max(r["qubits"] for r in rows))
    valid = worst <= task.tol
    if not valid:
        badl = [f"{r['term']} 2x{r['Lx']}" for r in lattice if r["error"] > task.tol]
        msg = f"error {worst:.3e} > {task.tol:g}" + (f" (lattice: {badl})" if badl else "")
    return _result(task_id, mode, path, sha, valid, "ok" if valid else "inexact", "" if valid else msg,
                   error=worst, cases=rows, lattice=lattice, metrics=metrics,
                   key=[metrics["cx"], metrics["t_eps"], metrics["depth"], metrics["qubits"]], wall_s=time.time() - t0, **common)


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--worker":
        _worker(*sys.argv[2:])
    else:
        raise SystemExit("usage: python -m fenc.compress.evaluate --worker <program> <jobs.json> <out.qpy> <meta.json>")
