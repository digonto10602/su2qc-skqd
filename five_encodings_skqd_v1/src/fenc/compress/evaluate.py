"""Deterministic evaluator of candidate programs (plan 003 sections 3.3, 4.3; plan 004 sections 3.3, 4).  Step 7.0a: stubs that validate their
arguments; plan 003 step 7.1 / 7.2 implements them."""
from __future__ import annotations

from . import tasks

MODES = ("trial", "full")


def evaluate_program(path, task_id: str, mode: str = "trial") -> dict:
    """Evaluate a program file on a task; keys: task, mode, program, program_sha256, valid, reason, message, error, cases, lattice,
    metrics, key, summary, family, parent, discoveries, wall_s.  ValueError for an unknown task id (checked first, by `tasks.get`) and for a
    mode not in ("trial", "full")."""
    if task_id not in tasks.TASKS:
        tasks.get(task_id)                      # raises the ValueError that names tasks.TASKS
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}; modes = {MODES}")
    raise NotImplementedError("fenc.compress.evaluate.evaluate_program: plan 003 step 7.1")


def embedded_terms(path, task_id: str, mode: str = "full", theta=None) -> list:
    """The lattice term circuits built from a program for the cases of `mode`: [{case, encoding, Lx, kind, index, theta, g2, m, tc}]; theta None =
    the task's first angle (plan 004 section 4).  Step 7.0a: stub."""
    if task_id not in tasks.TASKS:
        tasks.get(task_id)
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}; modes = {MODES}")
    raise NotImplementedError("fenc.compress.evaluate.embedded_terms: plan 003 step 7.1")
