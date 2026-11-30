"""Workstream C: run ONE chunk of workstream A's noisy trajectory sampling from an EXPORTED cell (numpy/scipy only).

Why this exists: A's sampler (scripts/a_sample.run) loads its circuits from pickles of qiskit circuits (qiskit 2.5.2 on
the desktop) and builds the sector tables with fenc / skqd.exact.  Perlmutter's env `skqd` has qiskit 1.4.3, so the
pickles cannot be read there.  The desktop therefore exports, per cell, the two things a chunk needs
(scripts/c_export.py):
  * the IR gate list the engine runs (A's in-order IR, exactly the list a_common.load_circuit returns), and
  * the sector tables of a_sample.Sector (codes, labels, target distribution, reference code, encoded target).
Noise parameters are NOT re-implemented: the engine reads them from the repo's committed device-spec JSON through
noise_models.params, and the manifest's sha256 of that file is checked before any chunk runs.

Engines: the cell manifest's engine.engine selects the chunk unit.  'fast' = workstream A's src/a_chunk.py (cells
exported by scripts/c_export.py, described below); 'block' = workstream D's src/d_chunk.py, whose run_chunk_to has this
module's run_chunk signature and is called unchanged with export_root = perlmutter/cells (cells byte-copied from D's
export by scripts/c_import_d.py; D's function checks D's code hashes, the noise spec and the export sha256 itself).

How a chunk is run (engine 'fast'): A's exposed chunk unit src/a_chunk.py is called UNCHANGED: a_chunk.run_chunk(...) then
a_chunk.write_chunk(...) to OUT/<cell>/<device>[/<tag>]/<cid>/cNNN.npz (+ .json), the layout of A's samples tree.
Only two module attributes are replaced inside the worker process (never on disk):
  a_common.load_circuit -> returns the exported IR record          (instead of unpickling a qiskit circuit)
  a_chunk.Sector        -> ExportedSector, a subclass of A's Sector  (only __init__ differs; A's quantities() is used)
Seeds (a_chunk.chunk_seed), the fault sampler (a_engine.FastEngine), checkpoints (ck_every / ck_mb from the manifest =
a_chunk.CK_EVERY / CK_MB = A's queue values), readout flips and the output format are therefore A's, bit for bit.  Before the first chunk of a process the sha256
of every engine source file is compared with the manifest; a mismatch is an error (re-export on the desktop), never
a silent fallback.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"          # one thread per worker process (RUNBOOK: never oversubscribe)

import gzip  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))          # noisy_encodings_skqd_v1/perlmutter
STUDY = os.path.dirname(HERE)                              # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)                              # repo root
CELLS_DIR = os.path.join(HERE, "cells")

# Every source file whose code decides the sampled numbers.  Paths relative to the repo root.
CODE_FILES = [
    "noisy_encodings_skqd_v1/src/a_chunk.py",
    "noisy_encodings_skqd_v1/src/a_engine.py",
    "noisy_encodings_skqd_v1/src/a_common.py",
    "2x4_compression_using_ai_v1/noise/src/traj_sparse.py",
    "2x4_compression_using_ai_v1/noise/src/noise_models.py",
    "2x4_compression_using_ai_v1/noise/src/circuits.py",
    "src/skqd/sparse_sim.py",
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: str) -> str:
    with open(p, "rb") as fh:
        return sha256_bytes(fh.read())


# Engine 'block' (workstream D, src/d_chunk.py): the files d_chunk.CODE_FILES lists and checks itself.
CODE_FILES_BLOCK = [
    "noisy_encodings_skqd_v1/src/d_chunk.py",
    "noisy_encodings_skqd_v1/src/d_block.py",
    "noisy_encodings_skqd_v1/src/d_push.py",
    "2x4_compression_using_ai_v1/noise/src/traj_sparse.py",
    "2x4_compression_using_ai_v1/noise/src/noise_models.py",
    "2x4_compression_using_ai_v1/noise/src/circuits.py",
    "src/skqd/sparse_sim.py",
]


def code_hashes(engine: str | None = None) -> dict:
    """sha256 of the engine's source files: engine 'fast' (A) -> CODE_FILES, 'block' (D) -> CODE_FILES_BLOCK,
    None -> both (telemetry)."""
    files = {"block": CODE_FILES_BLOCK, "fast": CODE_FILES}.get(engine, sorted(set(CODE_FILES) | set(CODE_FILES_BLOCK)))
    return {rel: sha256_file(os.path.join(ROOT, rel)) for rel in files if os.path.exists(os.path.join(ROOT, rel))}


def engine_of(man: dict) -> str:
    """'fast' = A's a_chunk (manifests of scripts/c_export.py), 'block' = D's d_chunk (scripts/c_import_d.py)."""
    e = man.get("engine", {}).get("engine")
    if e not in ("fast", "block"):
        raise RuntimeError(f"unknown engine {e!r} in the manifest of {man.get('cell')} {man.get('device')}")
    return e


def manifest_path(cell: str, device: str) -> str:
    return os.path.join(CELLS_DIR, cell, device, "manifest.json")


def circuit_path(cell: str, cid: str) -> str:
    return os.path.join(CELLS_DIR, cell, "circuits", cid + ".json.gz")


def load_manifest(cell: str, device: str) -> dict:
    with open(manifest_path(cell, device)) as fh:
        return json.load(fh)


# ------------------------------------------------------------------------------------------------ exported format
def encode_circuit(cell, cid, ir, n_wires, n_data, sector) -> bytes:
    """Deterministic gzip-JSON bytes of one exported circuit (mtime 0, sorted keys; floats as Python repr, which
    round-trips float64 exactly)."""
    gates = []
    for name, qs, par in ir:
        if par is not None and not isinstance(par, (float, int)):
            raise TypeError(f"{cid}: IR parameter of type {type(par).__name__} is not exportable as JSON")
        gates.append([str(name), [int(q) for q in qs], None if par is None else float(par)])
    tk = sorted(int(x) for x in sector["target"])
    obj = {
        "format": "noisy_encodings_skqd_v1/perlmutter exported circuit v1",
        "cell": cell, "cid": cid, "n_wires": int(n_wires), "n_data": int(n_data),
        "ir": gates,
        "sector": {
            "codes": [int(x) for x in sector["codes"]],
            "labels": [int(x) for x in sector["labels"]],
            "pc": [float(x) for x in sector["pc"]],
            "ref_code": int(sector["ref_code"]), "p_ref": float(sector["p_ref"]), "size": int(sector["size"]),
            "target": [[k, float(complex(sector["target"][k]).real), float(complex(sector["target"][k]).imag)]
                       for k in tk],
        },
    }
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return gzip.compress(raw, compresslevel=9, mtime=0)


def decode_circuit(blob: bytes) -> dict:
    obj = json.loads(gzip.decompress(blob))
    ir = [(g[0], list(g[1]), g[2]) for g in obj["ir"]]          # same tuple shape as A's IR: (str, [int], float|None)
    s = obj["sector"]
    sector = {"codes": np.asarray(s["codes"], dtype=np.int64), "labels": np.asarray(s["labels"], dtype=np.int64),
              "pc": np.asarray(s["pc"], dtype=np.float64), "ref_code": int(s["ref_code"]), "p_ref": float(s["p_ref"]),
              "size": int(s["size"]), "target": {int(k): complex(re, im) for k, re, im in s["target"]}}
    return {"cell": obj["cell"], "cid": obj["cid"], "n_wires": obj["n_wires"], "n_data": obj["n_data"], "ir": ir,
            "sector": sector}


# ------------------------------------------------------------------------------------------------ A's code, patched
_A_LOADED = None
_D_LOADED = None
_CHECKED = set()


def _import_d():
    global _D_LOADED
    if _D_LOADED is None:
        sp = os.path.join(STUDY, "src")
        if sp not in sys.path:
            sys.path.insert(0, sp)
        import d_chunk
        _D_LOADED = d_chunk
    return _D_LOADED


def _import_a():
    global _A_LOADED
    if _A_LOADED is None:
        sp = os.path.join(STUDY, "src")
        if sp not in sys.path:
            sys.path.insert(0, sp)
        import a_common          # noqa: F401  (puts noise/src and ROOT/src on sys.path)
        import a_chunk
        _A_LOADED = a_chunk
    return _A_LOADED


def verify(cell: str, device: str, man: dict | None = None) -> dict:
    """Code, spec and circuit-file hashes of this checkout against the manifest; raises on any mismatch."""
    man = man or load_manifest(cell, device)
    key = (cell, device)
    if key in _CHECKED:
        return man
    if engine_of(man) == "block":
        d = _import_d()
        d.verify_manifest(cell, device, CELLS_DIR)        # D's own check: D's code hashes and the noise spec
        if d.code_hashes() != code_hashes("block"):
            raise RuntimeError("cpu_chunk.CODE_FILES_BLOCK no longer matches d_chunk.CODE_FILES")
        _CHECKED.add(key)
        return man
    have = code_hashes("fast")
    bad = {k: (man["code_sha256"].get(k), v) for k, v in have.items() if man["code_sha256"].get(k) != v}
    if bad:
        raise RuntimeError(f"engine source differs from the export (re-run scripts/c_export.py on the desktop): {bad}")
    a = _import_a()
    nm = a.nm
    if nm.spec_sha256(device) != man["noise"]["spec_sha256"]:
        raise RuntimeError(f"device spec {nm.spec_path(device)} differs from the export")
    if json.loads(json.dumps(nm.params(device))) != man["noise"]["params"]:
        raise RuntimeError(f"noise_models.params({device}) differs from the export")
    _CHECKED.add(key)
    return man


class _Holder:
    rec = None


def _make_sector_class(base):
    class ExportedSector(base):
        """a_sample.Sector with the tables read from the export (A's quantities() unchanged)."""

        def __init__(self, cell, twoB, ref, k):
            s = _Holder.rec["sector"]
            if (cell, int(twoB), int(ref), int(k)) != _Holder.key:
                raise RuntimeError(f"sector request {(cell, twoB, ref, k)} != loaded circuit {_Holder.key}")
            self.codes, self.labels, self.pc = s["codes"], s["labels"], s["pc"]
            self.target, self.ref_code, self.p_ref, self.size = s["target"], s["ref_code"], s["p_ref"], s["size"]

    return ExportedSector


def run_chunk(cell: str, device: str, cid: str, chunk: int, start: int, shots: int, out_root: str, tag: str = ""):
    """One chunk with the engine the cell's manifest names.  'fast': A's a_chunk.run_chunk + write_chunk with exported
    inputs; 'block': D's d_chunk.run_chunk_to (same signature and return) with export_root = perlmutter/cells.
    Returns the meta dict, or None if the chunk file already exists (the .npz is written last, atomically)."""
    man = verify(cell, device)
    if engine_of(man) == "block":
        return _import_d().run_chunk_to(cell, device, cid, int(chunk), int(start), int(shots), out_root=out_root,
                                        tag=tag, export_root=CELLS_DIR)
    a = _import_a()
    ent = man["circuits"][cid]
    p = circuit_path(cell, cid)
    with open(p, "rb") as fh:
        blob = fh.read()
    if sha256_bytes(blob) != ent["sha256"]:
        raise RuntimeError(f"{p}: sha256 differs from the manifest")
    out = chunk_file(out_root, cell, device, cid, chunk, tag)
    if os.path.exists(out):
        return None
    rec = decode_circuit(blob)
    twoB, ref, k = a.A.parse(cid)
    _Holder.rec, _Holder.key = rec, (cell, twoB, ref, k)

    def load_circuit(c, i):
        if (c, i) != (cell, cid):
            raise RuntimeError(f"load_circuit({c}, {i}) while running {cell} {cid}")
        return {"ir": rec["ir"], "n_wires": rec["n_wires"], "n_data": rec["n_data"]}

    a.A.load_circuit = load_circuit
    if not hasattr(a, "_c_orig_Sector"):
        a._c_orig_Sector = a.Sector
    a.Sector = _make_sector_class(a._c_orig_Sector)
    eng = man["engine"]
    arrays, meta = a.run_chunk(cell, device, cid, int(chunk), start=int(start), shots=int(shots),
                               engine=eng["engine"], tag=tag, seed=None, ck_every=eng["ck_every"],
                               ck_mb=eng["ck_mb"], time_limit=None)
    a.write_chunk(arrays, meta, out)
    return meta


def chunk_file(out_root, cell, device, cid, chunk, tag=""):
    return os.path.join(out_root, cell, device + (f"/{tag}" if tag else ""), cid, f"c{int(chunk):03d}.npz")
