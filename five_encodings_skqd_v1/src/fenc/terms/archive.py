"""M4 -- vendored su2qc-encoding archive entries and programs (plan 003 section 4.1, METHODS sections 4-5, 7).

The archive lives in `vendor/su2qc-encoding-0eb4b72/compress/archive/<encoding>/entries/<id>.json` (read-only).  `entry`
reads one JSON and checks that the program file it names has the recorded sha256.  `program_circuit` executes exactly the
bytes whose hash was checked (read once, hashed, compiled from memory), so that no `__pycache__` is written into the vendored
tree and no file can change between check and use.
"""
from __future__ import annotations

import hashlib
import json
import types

from ..paths import VENDOR


def entry(encoding: str, entry_id: str) -> dict:
    """The vendored archive JSON of `entry_id` with the absolute program path under "path".  ValueError if the entry or
    program file is missing, the entry is not a valid one of that id, or the program's sha256 differs from the entry's."""
    f = VENDOR / "compress" / "archive" / str(encoding) / "entries" / f"{entry_id}.json"
    if not f.is_file():
        raise ValueError(f"no archive entry {encoding}/{entry_id} at {f}")
    e = json.loads(f.read_text())
    if e.get("id") != entry_id or e.get("valid") is not True:
        raise ValueError(f"archive entry {encoding}/{entry_id}: id {e.get('id')!r}, valid {e.get('valid')!r}")
    path = VENDOR / e["program_path"]
    if not path.is_file():
        raise ValueError(f"archive program of {encoding}/{entry_id} missing: {path}")
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != e["program_sha256"]:
        raise ValueError(f"archive program {path} has sha256 {got}, the entry {encoding}/{entry_id} records {e['program_sha256']}")
    return dict(e, path=str(path))


def _load_program(encoding: str, entry_id: str):
    """Module object of the archive program (bytes hashed and executed are the same)."""
    e = entry(encoding, entry_id)
    from pathlib import Path

    raw = Path(e["path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != e["program_sha256"]:
        raise ValueError(f"archive program {e['path']} changed while loading")
    mod = types.ModuleType("fenc_archive_" + entry_id.replace("-", "_"))
    mod.__file__ = e["path"]
    exec(compile(raw, e["path"], "exec"), mod.__dict__)
    return mod


def program_circuit(encoding: str, entry_id: str, alpha: float, beta: float):
    """(QuantumCircuit, n_data, n_outer) of the archive STEP program at (alpha, beta), built by the vendored compression API
    `module.build(default_spec(encoding, "step").with_angles(alpha, beta)).circuit()`.  Wires: 0..n_data-1 data, then n_outer
    outer wires, then the program's ancillas."""
    from su2plaq.compress.spec import default_spec, get_encoding

    mod = _load_program(encoding, entry_id)
    enc = get_encoding(encoding)
    qc = mod.build(default_spec(encoding, "step").with_angles(float(alpha), float(beta))).circuit()
    return qc, int(enc.n_data), int(enc.n_outer)


def strip_outer(qc, n_data: int, n_outer: int):
    """(circuit on n_data + n_ancillas wires, n_ancillas): `qc` without its outer wires n_data .. n_data + n_outer - 1; the
    program's ancillas follow the data wires in order, instruction order and global phase are kept.  ValueError if any
    instruction touches an outer wire."""
    from qiskit import QuantumCircuit

    out = QuantumCircuit(qc.num_qubits - n_outer, global_phase=qc.global_phase)
    for inst in qc.data:
        idx = [qc.find_bit(q).index for q in inst.qubits]
        if any(n_data <= i < n_data + n_outer for i in idx):
            raise ValueError(f"program has a {inst.operation.name!r} instruction on an outer wire; it is not outer-blind")
        out.append(inst.operation, [i if i < n_data else i - n_outer for i in idx], [])
    return out, qc.num_qubits - n_data - n_outer
