"""Prototype of `fenc.compress.evaluate` (plan 003 section 4.3 + plan 004): deterministic evaluator of one proposer program.
Plan 004: full mode runs every embedded lattice term on `verify.pattern_cover` and records it under `lattice`."""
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

REASONS = ("ok", "contract", "build_error", "gate_set", "wires", "skeleton", "inexact")


def _result(task_id, mode, path, sha, valid, reason, message="", **kw):
    out = dict(task=task_id, mode=mode, program=str(path), program_sha256=sha, valid=bool(valid), reason=reason, message=message,
               error=None, cases=[], lattice=[], metrics=None, key=None, summary="", family=None, parent=None, discoveries=[])
    out.update(kw)
    return out


def _local_error(qc, n_data, states, h, theta):
    """max over the local basis states of || U|s>|0> - e^{i phi} sum_s' [exp(-i theta h)]_{s's} |s'>|0> || + dirty norm."""
    tc = types.SimpleNamespace(circuit=qc, qubits=list(range(n_data)), n_anc=qc.num_qubits - n_data, meta={})
    n = len(states)
    cols = np.arange(n, dtype=np.int64)
    K, C, A, slack = sim.apply(tc, states, cols, np.ones(n, dtype=complex), n)
    V = sla.expm(-1j * theta * h)
    V[np.abs(V) < 1e-15] = 0.0
    ii, jj = np.nonzero(V)
    err, _phi = verify.column_errors((K, C, A), (states[ii], jj.astype(np.int64), V[ii, jj]), n, slack)
    return float(err), float(slack.max())


def embed(task, case, qc, Lx, l):
    """(codec, term circuit) of the candidate circuit `qc` of `case` as the hopping term of link l on the 2 x Lx ladder."""
    if task.id == "twelve-hop":
        from qiskit import QuantumCircuit

        codec = get_codec("twelve", Lx)
        x, y, _ = codec.lat.links[l]
        local = [codec.mode0 + 2 * x, codec.mode0 + 2 * x + 1, codec.mode0 + 2 * y, codec.mode0 + 2 * y + 1, 3 * l, 3 * l + 1, 3 * l + 2]
        between = [codec.mode0 + 2 * z + i for z in range(x + 1, y) for i in range(2)]
        nb, na = len(between), qc.num_qubits - 7
        full = QuantumCircuit(7 + nb + na)
        for bq in range(7, 7 + nb):
            full.cz(bq, 0); full.cz(bq, 1)
        full.compose(qc, qubits=list(range(7)) + list(range(7 + nb, 7 + nb + na)), inplace=True)
        for bq in range(7, 7 + nb):
            full.cz(bq, 0); full.cz(bq, 1)
        return codec, types.SimpleNamespace(circuit=full, qubits=local + between, n_anc=na, meta={})
    codec = get_codec("spinnet", Lx)
    return codec, types.SimpleNamespace(circuit=qc, qubits=list(case._fields["support"]), n_anc=qc.num_qubits - case.n_data, meta={})


def _lattice_rows(task, case, qc, theta):
    """Plan 004: the embedded lattice terms on the PATTERN-COMPLETE cover (both sectors), one record per term."""
    rows = []
    for Lx, l in case.lattice or []:
        codec, tc = embed(task, case, qc, Lx, l)
        cols = verify.pattern_cover(codec, tc, Lx, "hop", l, (0, 2))
        err = verify.term_error(codec, tc, Lx, "hop", l, theta, 4.0, 0.75, cols)
        rows.append(dict(case=case.key, encoding=codec.name, Lx=Lx, term=f"hop{l}", theta=theta, cover="pattern", n_columns=len(cols),
                         n_label_cover=len(verify.local_cover(Lx, "hop", l, (0, 2))), error=float(err)))
    return rows


def embedded_terms(path, task_id: str, mode: str = "full", theta=None) -> list:
    """Plan 004: the lattice term circuits built from the program, one dict per lattice term of the cases of `mode`:
    {case, encoding, Lx, kind, index, theta, g2, m, tc}.  This is what mode "full" runs on `verify.pattern_cover`."""
    from su2plaq.compress.evaluate import load_program

    task = T.get(task_id)
    mod = load_program(pathlib.Path(path))
    theta = float(task.thetas[0] if theta is None else theta)
    out = []
    for case in task.cases(mode):
        qc = mod.build(case.context(theta)).circuit()
        for Lx, l in case.lattice:
            codec, tc = embed(task, case, qc, Lx, l)
            out.append(dict(case=case.key, encoding=codec.name, Lx=Lx, kind="hop", index=l, theta=theta, g2=4.0, m=0.75, tc=tc))
    return out


def evaluate_program(path, task_id: str, mode: str = "trial") -> dict:
    from su2plaq.compress import builder as B
    from su2plaq.compress.evaluate import ContractError, load_program, skeleton

    t0 = time.time()
    path = pathlib.Path(path)
    task = T.get(task_id)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        mod = load_program(path)
    except ContractError as exc:
        return _result(task_id, mode, path, sha, False, "contract", str(exc), wall_s=time.time() - t0)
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
            except Exception as exc:  # noqa: BLE001  (a program may raise anything; it is reported, never hidden)
                return _result(task_id, mode, path, sha, False, "build_error", f"{case.key}: {type(exc).__name__}: {exc}",
                               wall_s=time.time() - t0, **common)
            if not isinstance(b, B.Builder):
                return _result(task_id, mode, path, sha, False, "contract", f"{case.key}: build must return a Builder",
                               wall_s=time.time() - t0, **common)
            qc = b.circuit()
            if b.n_fixed != case.n_data or qc.num_qubits > task.max_wires:
                return _result(task_id, mode, path, sha, False, "wires", f"{case.key}: {b.n_fixed} data wires, {qc.num_qubits} wires",
                               wall_s=time.time() - t0, **common)
            sk = [g for g in skeleton(qc) if len(g[1]) >= 2]        # entangling skeleton: multi-qubit gates only
            if skel is None:
                skel = sk
            elif sk != skel:
                return _result(task_id, mode, path, sha, False, "skeleton", f"{case.key}: gate skeleton differs at theta = {theta}",
                               wall_s=time.time() - t0, **common)
            states, h = case.local()
            err, slack = _local_error(qc, case.n_data, states, h, theta)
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
                   error=worst, cases=rows, lattice=lattice, metrics=metrics, key=[metrics["cx"], metrics["t_eps"], metrics["depth"], metrics["qubits"]],
                   wall_s=time.time() - t0, **common)
