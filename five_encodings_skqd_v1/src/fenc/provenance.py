"""Provenance block for every results JSON (docs/METHODS.md section 12)."""
from __future__ import annotations

import datetime
import platform
import socket
import subprocess
import sys

from . import paths


def _git(*args, cwd=None) -> str:
    try:
        return subprocess.run(["git", *args], cwd=str(cwd or paths.REPO), capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def provenance(command=None, parameters=None, seeds=None) -> dict:
    """git commit (+dirty flag) of HEAD, last commit that touched the package source, versions, machine, timestamp."""
    import numpy
    import scipy

    study = paths.STUDY.name
    dirty_lines = _git("status", "--porcelain", "--", study).splitlines()
    return {
        "git_commit": _git("rev-parse", "--short", "HEAD"),
        "git_dirty_study": bool(dirty_lines),
        "git_dirty_package_src": bool(_git("status", "--porcelain", "--", "src")),
        "package_commit": _git("log", "-1", "--format=%h", "--", "src"),
        "package_path": str(paths.PACKAGE_SRC),
        "vendor": paths.VENDOR.name,
        "command": command if command is not None else " ".join(sys.argv),
        "parameters": parameters or {},
        "seeds": seeds,
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
