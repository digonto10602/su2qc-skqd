"""Provenance block for every results JSON (docs/METHODS.md section 12).

Capture ONCE per script run, at the start and before any output is written (the dirty flags describe the tree the run
started from; a later call would see the run's own earlier outputs as modifications), and reuse the dict for every
output of the run with `derive` (per-output parameters).  Git failures are never silent: a failing git call stores None for the field and the error text in
`provenance_errors`; callers (scripts) must treat a non-empty list as a failure of their PASS.
"""
from __future__ import annotations

import datetime
import hashlib
import os
import pathlib
import platform
import socket
import subprocess
import sys

from . import paths

EIGENSOLVER_NOTE = (
    "sectors with dim <= 4000 (2x2, 2x3): the package's dense numpy eigh (deterministic for a fixed BLAS thread count); "
    "larger sectors (2x4): fenc.ks.reference calls scipy eigsh (ARPACK) itself with a FIXED start vector "
    "v0 = default_rng(20261116).standard_normal(dim) and tol 1e-12 (E_0 and 6 lowest levels: which=SA; E_max: which=LA), "
    "bit-identical across processes at a FIXED BLAS thread count (OMP/OPENBLAS/MKL_NUM_THREADS=1 in every reproducible run; "
    "other thread counts change the last bits, audit 003 O2). The package route (skqd.exact.sector_reference, rng=None, an unseeded "
    "start vector) differs from it by <= 3e-15 relative in dt; the package is not edited"
)


def _git(args, errors: list, cwd=None):
    """Output of `git <args>` or None; failures are appended to `errors`."""
    try:
        r = subprocess.run(["git", *args], cwd=str(cwd or paths.REPO), capture_output=True, text=True)
    except OSError as e:
        errors.append(f"git {' '.join(args)}: {e}")
        return None
    if r.returncode != 0:
        errors.append(f"git {' '.join(args)}: exit {r.returncode}: {r.stderr.strip()}")
        return None
    return r.stdout.strip()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(pathlib.Path(path), "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _dirty(rel: str, errors: list):
    out = _git(["status", "--porcelain", "--", rel], errors)
    return None if out is None else bool(out)


def derive(prov: dict, parameters=None, seeds=None) -> dict:
    """A deep copy of a start-of-run provenance dict with `parameters` (and `seeds`) replaced for one output; everything
    else, in particular the git status and the timestamp of the start of the run, is kept."""
    import copy

    out = copy.deepcopy(prov)
    if parameters is not None:
        out["parameters"] = parameters
    if seeds is not None:
        out["seeds"] = seeds
    return out


def _threads() -> dict:
    """Thread settings that decide the last bits of dense/ARPACK results: the three environment variables and, if threadpoolctl
    is installed, the pools it sees (library, user_api, num_threads)."""
    out = {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}
    try:
        from threadpoolctl import threadpool_info
        out["threadpoolctl"] = [{"library": d.get("internal_api"), "user_api": d.get("user_api"), "num_threads": d.get("num_threads")}
                                for d in threadpool_info()]
    except Exception as e:                                           # threadpoolctl missing or failing: say so, do not hide it
        out["threadpoolctl"] = f"unavailable ({type(e).__name__})"
    return out


def provenance(command=None, parameters=None, seeds=None, files=None) -> dict:
    """git commit (+dirty flags), package commit, sha256 of data/references.json and of `files` (extra paths, e.g. the
    producing script), versions, machine, timestamp, eigensolver note.  Call once at the start of a run (see module docstring)."""
    import numpy
    import scipy

    errors: list = []
    study = paths.STUDY.name
    sha = {"data/references.json": sha256_file(paths.DATA / "references.json")}
    for f in files or []:
        f = pathlib.Path(f).resolve()
        try:
            key = str(f.relative_to(paths.REPO))
        except ValueError:
            key = str(f)
        sha[key] = sha256_file(f)
    return {
        "git_commit": _git(["rev-parse", "--short", "HEAD"], errors),
        "git_dirty_study": _dirty(study, errors),
        "git_dirty_package_src": _dirty("src", errors),
        "git_dirty_data": _dirty("data", errors),
        "package_commit": _git(["log", "-1", "--format=%h", "--", "src"], errors),
        "package_path": str(paths.PACKAGE_SRC),
        "vendor": paths.VENDOR.name,
        "sha256": sha,
        "eigensolver": EIGENSOLVER_NOTE,
        "threads": _threads(),
        "command": command if command is not None else " ".join(sys.argv),
        "parameters": parameters or {},
        "seeds": seeds,
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "provenance_errors": errors,
    }
