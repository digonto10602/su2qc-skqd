"""Prototype of `fenc.terms.archive` (plan 003 section 4.1): the su2qc-encoding archive circuits on the ladder."""
from __future__ import annotations

import functools
import hashlib
import importlib.util
import json

from .. import paths

paths.ensure()

ARCHIVE = {"twelve": "r05-F4-005", "spinnet": "r02-F1-002"}


@functools.lru_cache(maxsize=None)
def entry(encoding: str, entry_id: str) -> dict:
    f = paths.VENDOR / "compress" / "archive" / encoding / "entries" / f"{entry_id}.json"
    if not f.exists():
        raise ValueError(f"no archive entry {encoding}/{entry_id}")
    e = json.loads(f.read_text())
    path = paths.VENDOR / e["program_path"]
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != e["program_sha256"]:
        raise ValueError(f"archive program {path} has sha256 {sha}, the entry says {e['program_sha256']}")
    if not e.get("valid"):
        raise ValueError(f"archive entry {entry_id} is not a valid entry")
    return dict(e, path=str(path))


@functools.lru_cache(maxsize=None)
def _module(path: str):
    spec = importlib.util.spec_from_file_location("fenc_archive_" + hashlib.sha256(path.encode()).hexdigest()[:12], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def program_circuit(encoding: str, entry_id: str, alpha: float, beta: float):
    """(circuit, n_data, n_outer): the archive step program built at (alpha, beta); wires data, outer, ancillas."""
    from su2plaq.compress.spec import default_spec, get_encoding

    e = entry(encoding, entry_id)
    enc = get_encoding(encoding)
    qc = _module(e["path"]).build(default_spec(encoding, "step").with_angles(float(alpha), float(beta))).circuit()
    return qc, int(enc.n_data), int(enc.n_outer)


def strip_outer(qc, n_data: int, n_outer: int, outer_map=None, n_extra: int = 0):
    """(circuit, n_anc): the circuit without its outer wires.  New wires: 0..n_data-1 data, then `n_extra` extra data wires,
    then the program's ancillas.  outer_map = None: a gate on an outer wire raises ValueError (the program must be
    outer-blind).  outer_map = {outer wire: [extra indices]}: only `cx(outer, target)` reads are allowed, each replaced by
    one cx from every listed extra wire (the outer bit is the XOR of those wires)."""
    from qiskit import QuantumCircuit

    n_anc = qc.num_qubits - n_data - n_outer
    out = QuantumCircuit(n_data + n_extra + n_anc, global_phase=qc.global_phase)
    new = {q: q for q in range(n_data)}
    new.update({n_data + n_outer + a: n_data + n_extra + a for a in range(n_anc)})
    for inst in qc.data:
        qs = [qc.find_bit(q).index for q in inst.qubits]
        touched = [q for q in qs if n_data <= q < n_data + n_outer]
        if not touched:
            out.append(inst.operation, [new[q] for q in qs])
            continue
        if outer_map is None:
            raise ValueError(f"archive circuit touches outer wire(s) {touched}: not outer-blind")
        if inst.operation.name != "cx" or qs[0] not in outer_map or qs[1] in touched:
            raise ValueError(f"unsupported outer access {inst.operation.name} on {qs}")
        for w in outer_map[qs[0]]:
            out.cx(n_data + w, new[qs[1]])
    return out, n_anc
