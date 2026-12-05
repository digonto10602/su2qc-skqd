"""Workstream HC (notes/PLAN-HC-vqe-compression.md): shared paths, provenance and JSON helpers.

Everything outside noisy_encodings_skqd_v1/{src/hc_*.py, scripts/hc_*.py, tests_hc/, compress_h/, lean/, results/hc/} is
read-only for HC; this module only reads.  Every JSON written by HC carries `provenance()` (git commit and dirty flag of
the HC files, command, UTC time, machine, cores, thread variables) and is written atomically (tmp + os.replace) as
strict JSON (a non-finite float is refused, never written as NaN).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)                                     # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)                                     # su2qc-skqd
C2X4_STUDY = os.path.join(ROOT, "2x4_compression_using_ai_v1")
FENC_STUDY = os.path.join(ROOT, "five_encodings_skqd_v1")
RESULTS = os.path.join(STUDY, "results", "hc")
COMPRESS = os.path.join(STUDY, "compress_h")
LEAN = os.path.join(STUDY, "lean")
PLAN = os.path.join(STUDY, "notes", "PLAN-HC-vqe-compression.md")
HC_PATHS = ("noisy_encodings_skqd_v1/src", "noisy_encodings_skqd_v1/scripts", "noisy_encodings_skqd_v1/tests_hc",
            "noisy_encodings_skqd_v1/lean", "noisy_encodings_skqd_v1/compress_h")


def git_commit() -> dict:
    try:
        h = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
        st = subprocess.check_output(["git", "-C", ROOT, "status", "--porcelain", "--", *HC_PATHS], text=True)
        return {"commit": h, "hc_code_untracked_or_dirty": bool(st.strip())}
    except (subprocess.CalledProcessError, OSError) as exc:      # recorded, never swallowed silently
        return {"commit": f"unavailable: {exc}"}


def provenance(**extra) -> dict:
    d = {"git": git_commit(), "command": " ".join([sys.executable] + sys.argv),
         "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "machine": {"node": platform.node(), "python": platform.python_version(), "numpy": np.__version__,
                     "cpu_model": [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo")
                                   if l.startswith("model name")][0]},
         "cores": sorted(os.sched_getaffinity(0)),
         "threads": {v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}}
    d.update(extra)
    return d


def strictify(obj, _path="$", _bad=None):
    """(copy of obj with numpy types converted and every non-finite float replaced by None, json paths replaced)."""
    bad = [] if _bad is None else _bad
    if isinstance(obj, dict):
        out = {str(k): strictify(v, f"{_path}.{k}", bad)[0] for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        out = [strictify(v, f"{_path}[{i}]", bad)[0] for i, v in enumerate(obj)]
    elif isinstance(obj, np.ndarray):
        out = strictify(obj.tolist(), _path, bad)[0]
    elif isinstance(obj, (np.floating, float)):
        out = float(obj)
        if not math.isfinite(out):
            bad.append(_path)
            out = None
    elif isinstance(obj, (np.integer, np.bool_)):
        out = obj.item()
    elif isinstance(obj, complex):
        out = [strictify(obj.real, _path, bad)[0], strictify(obj.imag, _path, bad)[0]]
    else:
        out = obj
    return out, bad


def dump(obj, path) -> list:
    """Atomic strict-JSON write; returns the json paths of non-finite values that were replaced by null (also stored
    under the key `nonfinite_fields` when obj is a dict)."""
    out, bad = strictify(obj)
    if isinstance(out, dict):
        out["nonfinite_fields"] = bad
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(out, fh, indent=1, allow_nan=False)
        fh.write("\n")
    os.replace(tmp, path)
    return bad


def load(path):
    with open(path) as fh:
        return json.load(fh)


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def rel(path) -> str:
    """Path relative to the study folder (for JSON records)."""
    return os.path.relpath(os.path.abspath(path), STUDY)
