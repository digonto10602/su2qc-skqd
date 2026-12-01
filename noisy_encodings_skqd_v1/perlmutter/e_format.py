"""Workstream E: exported-circuit format v2 for the duplicated-flux cells (numpy only).

Why: the duplicated-flux family IR contains one-qubit 'unitary' gates whose parameter is a complex128 2x2 matrix
(classA_v2 2x4: 162 per circuit, classB_v2 2x4: about 114).  Workstream C's format v1 (cpu_chunk.encode_circuit)
accepts only float / None parameters and raises TypeError on them (it was written for the m7 cells; C's report 005
says "dupflux is untested").  cpu_chunk.py is shared with the running twelve m7 Perlmutter package, so it is NOT
edited; this module adds v2 and the runner wrapper perlmutter/e_run_chunks.py installs it IN MEMORY:
    cpu_chunk.decode_circuit <- decode_any   (v1 files decode exactly as before; v2 files are recognised by 'ir_v2')
v2 = v1 with the gate list under the key 'ir_v2' (so C's unpatched decoder fails loudly with KeyError 'ir' instead of
mis-reading a v2 file) and a matrix parameter stored as {"re": [...], "im": [...], "shape": [2, 2]} with Python float
repr (exact float64 round trip); decoded back to a C-contiguous complex128 ndarray, i.e. A's object bit for bit.
"""
from __future__ import annotations

import gzip
import json

import numpy as np

FORMAT_V2 = "noisy_encodings_skqd_v1/perlmutter exported circuit v2 (workstream E: matrix parameters)"


def _enc_par(par, cid):
    if par is None:
        return None
    if isinstance(par, np.ndarray):
        if par.dtype != np.complex128:
            raise TypeError(f"{cid}: matrix parameter of dtype {par.dtype}")
        return {"shape": [int(x) for x in par.shape], "re": [float(x) for x in par.real.ravel()],
                "im": [float(x) for x in par.imag.ravel()]}
    if isinstance(par, (float, int, np.floating)):
        return float(par)
    raise TypeError(f"{cid}: IR parameter of type {type(par).__name__} is not exportable")


def _dec_par(p):
    if isinstance(p, dict):
        m = np.empty(len(p["re"]), dtype=np.complex128)        # set re / im separately: keeps signed zeros exact
        m.real = np.asarray(p["re"], dtype=np.float64)
        m.imag = np.asarray(p["im"], dtype=np.float64)
        return np.ascontiguousarray(m.reshape(p["shape"]))
    return p


def encode_circuit_v2(cell, cid, ir, n_wires, n_data, sector) -> bytes:
    gates = [[str(name), [int(q) for q in qs], _enc_par(par, cid)] for name, qs, par in ir]
    tk = sorted(int(x) for x in sector["target"])
    obj = {
        "format": FORMAT_V2, "cell": cell, "cid": cid, "n_wires": int(n_wires), "n_data": int(n_data),
        "ir_v2": gates,
        "sector": {
            "codes": [int(x) for x in sector["codes"]], "labels": [int(x) for x in sector["labels"]],
            "pc": [float(x) for x in sector["pc"]], "ref_code": int(sector["ref_code"]),
            "p_ref": float(sector["p_ref"]), "size": int(sector["size"]),
            "target": [[k, float(complex(sector["target"][k]).real), float(complex(sector["target"][k]).imag)]
                       for k in tk]},
    }
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return gzip.compress(raw, compresslevel=9, mtime=0)


def make_decode_any(decode_v1):
    """Decoder for v1 (delegated to C's decode_circuit, unchanged) and v2 files."""

    def decode_any(blob: bytes) -> dict:
        obj = json.loads(gzip.decompress(blob))
        if "ir_v2" not in obj:
            return decode_v1(blob)
        if obj.get("format") != FORMAT_V2:
            raise RuntimeError(f"unknown exported-circuit format {obj.get('format')!r}")
        ir = [(g[0], list(g[1]), _dec_par(g[2])) for g in obj["ir_v2"]]
        s = obj["sector"]
        sector = {"codes": np.asarray(s["codes"], dtype=np.int64), "labels": np.asarray(s["labels"], dtype=np.int64),
                  "pc": np.asarray(s["pc"], dtype=np.float64), "ref_code": int(s["ref_code"]),
                  "p_ref": float(s["p_ref"]), "size": int(s["size"]),
                  "target": {int(k): complex(re, im) for k, re, im in s["target"]}}
        return {"cell": obj["cell"], "cid": obj["cid"], "n_wires": obj["n_wires"], "n_data": obj["n_data"], "ir": ir,
                "sector": sector}

    return decode_any


def install(cpu_chunk_module):
    """Install the v2-aware decoder into an imported cpu_chunk module (in memory only).  Idempotent."""
    C = cpu_chunk_module
    if not getattr(C, "_e_v2_installed", False):
        C._e_decode_v1 = C.decode_circuit
        C.decode_circuit = make_decode_any(C._e_decode_v1)
        C._e_v2_installed = True
    return C
