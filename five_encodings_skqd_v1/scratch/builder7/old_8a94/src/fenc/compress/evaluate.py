"""Deterministic evaluator of candidate programs (plan 003 sections 3.3, 4.3; plan 004 sections 3.3, 4; METHODS section 14).

`evaluate_program(path, task_id, mode)` loads a program (vendored `su2plaq.compress.evaluate.load_program`: header, imports, `build(ctx)`), builds
its circuit for every case of the mode and every angle of the mode, and decides validity:
  * contract / build errors / gate set (vendored Builder) / data wires and <= 62 wires / the entangling skeleton (multi-qubit gates) is the same
    at every angle;
  * exactness on the case's LOCAL basis states (pattern complete, see `tasks`): max over states of || U|s>|0> - e^{i phi} exp(-i theta h)|s>|0> ||
    + dirty-ancilla norm + pruning bound (`fenc.sim.apply`, `fenc.verify.column_errors`, one global phase) <= 1e-10;
  * mode "full": at the first angle every embedded lattice term of the case through `fenc.verify.term_error` on `fenc.verify.pattern_cover`
    (never on the label cover), recorded under the key `lattice`.
`embedded_terms` builds those lattice term circuits (what mode "full" runs, and what the tester re-checks with the locked helpers).
The verdict is necessary, not sufficient: adoption needs the locked tests of tests/acceptance/m7 (METHODS section 14)."""
from __future__ import annotations

import hashlib
import pathlib
import time
import types

import numpy as np
import scipy.linalg as sla

from .. import counts, sim, verify
from ..codecs import get_codec
from . import tasks as T

MODES = T.MODES
REASONS = ("ok", "contract", "build_error", "gate_set", "wires", "skeleton", "inexact")


def _result(task_id, mode, path, sha, valid, reason, message="", **kw):
    out = dict(task=task_id, mode=mode, program=str(path), program_sha256=sha, valid=bool(valid), reason=reason, message=message,
               error=None, cases=[], lattice=[], metrics=None, key=None, summary="", family=None, parent=None, discoveries=[])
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
    codec = get_codec("spinnet", Lx)
    return codec, types.SimpleNamespace(circuit=qc, qubits=[int(q) for q in case._fields["support"]], n_anc=qc.num_qubits - case.n_data, meta={})


def _lattice_rows(task, case, qc, theta):
    """The embedded lattice terms of `case` on the PATTERN-COMPLETE cover of both sectors, one record per term (plan 004 section 3.3)."""
    rows = []
    for Lx, l in case.lattice:
        codec, tc = embed(task, case, qc, Lx, l)
        cols = verify.pattern_cover(codec, tc, Lx, "hop", l, (0, 2))
        err = verify.term_error(codec, tc, Lx, "hop", l, theta, T.G2, T.MASS, cols)
        rows.append(dict(case=case.key, encoding=codec.name, Lx=Lx, term=f"hop{l}", theta=theta, cover="pattern", n_columns=len(cols),
                         n_label_cover=len(verify.local_cover(Lx, "hop", l, (0, 2))), error=float(err)))
    return rows


def embedded_terms(path, task_id: str, mode: str = "full", theta=None) -> list:
    """The lattice term circuits built from the program for the cases of `mode` (theta None = the task's first angle):
    [{case, encoding, Lx, kind, index, theta, g2, m, tc}] with tc.qubits the data qubits of the production term (same set)."""
    from su2plaq.compress.evaluate import load_program

    _check_arguments(task_id, mode)
    task = T.get(task_id)
    mod = load_program(pathlib.Path(path))
    theta = float(task.thetas[0] if theta is None else theta)
    out = []
    for case in task.cases(mode):
        qc = mod.build(case.context(theta)).circuit()
        for Lx, l in case.lattice:
            codec, tc = embed(task, case, qc, Lx, l)
            out.append(dict(case=case.key, encoding=codec.name, Lx=Lx, kind="hop", index=l, theta=theta, g2=T.G2, m=T.MASS, tc=tc))
    return out


def evaluate_program(path, task_id: str, mode: str = "trial") -> dict:
    """Evaluate a program file on a task; keys: task, mode, program, program_sha256, valid, reason (one of REASONS), message, error, cases
    [{key, error, cx, n_rot, t_fixed, t_eps, depth, qubits}], lattice (mode "full": see `_lattice_rows`; [] in "trial"), metrics, key
    [cx, t_eps, depth, qubits], summary, family, parent, discoveries, wall_s.  ValueError for an unknown task id (checked first) or mode.
    `cases` lists every case of the mode when the program is inexact (no early exit); any other failure stops at the first case it shows on."""
    from su2plaq.compress import builder as B
    from su2plaq.compress.evaluate import ContractError, load_program, skeleton

    _check_arguments(task_id, mode)
    t0 = time.time()
    path = pathlib.Path(path)
    task = T.get(task_id)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        mod = load_program(path)
    except (ContractError, SyntaxError) as exc:
        return _result(task_id, mode, path, sha, False, "contract", f"{type(exc).__name__}: {exc}", wall_s=time.time() - t0)
    except Exception as exc:  # noqa: BLE001  (module-level code of a proposer's program may raise anything: reported, never hidden)
        return _result(task_id, mode, path, sha, False, "build_error", f"import: {type(exc).__name__}: {exc}", wall_s=time.time() - t0)
    head = mod.HEADER
    common = dict(summary=head["summary"], family=head["family"], parent=head["parent"], discoveries=head["discoveries"])
    thetas = task.thetas[:2] if mode == "trial" else task.thetas
    rows, worst, lattice = [], 0.0, []
    for case in task.cases(mode):
        skel = None
        for it, theta in enumerate(thetas):
            try:
                b = mod.build(case.context(theta))
            except B.BuilderError as exc:
                return _result(task_id, mode, path, sha, False, "gate_set", f"{case.key}: {exc}", wall_s=time.time() - t0, **common)
            except Exception as exc:  # noqa: BLE001  (a proposer's program may raise anything; it is reported as build_error, never hidden)
                return _result(task_id, mode, path, sha, False, "build_error", f"{case.key}: {type(exc).__name__}: {exc}",
                               wall_s=time.time() - t0, **common)
            if not isinstance(b, B.Builder):
                return _result(task_id, mode, path, sha, False, "contract", f"{case.key}: build must return a Builder",
                               wall_s=time.time() - t0, **common)
            qc = b.circuit()
            if b.n_fixed != case.n_data or qc.num_qubits > task.max_wires:
                return _result(task_id, mode, path, sha, False, "wires", f"{case.key}: {b.n_fixed} data wires, {qc.num_qubits} wires",
                               wall_s=time.time() - t0, **common)
            sk = [g for g in skeleton(qc) if len(g[1]) >= 2]        # the entangling skeleton: multi-qubit gates only
            if skel is None:
                skel = sk
            elif sk != skel:
                return _result(task_id, mode, path, sha, False, "skeleton", f"{case.key}: gate skeleton differs at theta = {theta}",
                               wall_s=time.time() - t0, **common)
            states, h = case.local()
            err, _slack = local_error(qc, case.n_data, states, h, theta)
            if it == 0 and mode == "full":
                lr = _lattice_rows(task, case, qc, theta)
                lattice += lr
                err = max([err] + [r["error"] for r in lr])
            worst = max(worst, err)
            if it == 0:
                lg = counts.logical(qc)
                rows.append(dict(key=case.key, error=err, cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"],
                                 t_eps=counts.t_count(qc, task.eps), depth=lg["depth"], qubits=qc.num_qubits))
            else:
                rows[-1]["error"] = max(rows[-1]["error"], err)
    agg = (lambda k: sum(r[k] for r in rows)) if task.aggregate == "sum" else (lambda k: max(r[k] for r in rows))
    metrics = dict(cx=agg("cx"), t_eps=agg("t_eps"), t_fixed=agg("t_fixed"), n_rot=agg("n_rot"),
                   depth=max(r["depth"] for r in rows), qubits=max(r["qubits"] for r in rows))
    valid = worst <= task.tol
    return _result(task_id, mode, path, sha, valid, "ok" if valid else "inexact", "" if valid else f"error {worst:.3e} > {task.tol:g}",
                   error=worst, cases=rows, lattice=lattice, metrics=metrics,
                   key=[metrics["cx"], metrics["t_eps"], metrics["depth"], metrics["qubits"]], wall_s=time.time() - t0, **common)
