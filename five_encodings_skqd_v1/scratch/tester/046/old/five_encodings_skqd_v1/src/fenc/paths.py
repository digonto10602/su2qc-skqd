"""Roots of the study and the import paths (plan 002 section 4).

STUDY  = five_encodings_skqd_v1/        REPO = the su2qc-skqd repository (package `skqd` in REPO/src, read-only)
VENDOR = vendor/su2qc-encoding-0eb4b72  (package `su2plaq` in VENDOR/src, read-only)
"""
from __future__ import annotations

import pathlib
import sys

STUDY = pathlib.Path(__file__).resolve().parents[2]
REPO = STUDY.parent
VENDOR = STUDY / "vendor" / "su2qc-encoding-0eb4b72"
PACKAGE_SRC = REPO / "src"
VENDOR_SRC = VENDOR / "src"
DATA = REPO / "data"
RESULTS = STUDY / "results"


def ensure() -> None:
    """Put the package source and the vendored su2plaq source on sys.path (idempotent, appended at the front)."""
    for p in (VENDOR_SRC, PACKAGE_SRC):
        s = str(p)
        if s not in sys.path:
            sys.path.insert(0, s)
