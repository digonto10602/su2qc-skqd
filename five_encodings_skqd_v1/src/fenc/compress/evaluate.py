"""Deterministic evaluator of candidate programs (plan 003 sections 3.3, 4.3).  Step 4.0: stub; plan 003 step 7.1."""
from __future__ import annotations


def evaluate_program(path, task_id: str, mode: str = "trial") -> dict:
    """Evaluate a program file on a task; keys: task, mode, program, program_sha256, valid, reason, message, error, cases,
    metrics, key, summary, family, parent, discoveries, wall_s."""
    raise NotImplementedError("fenc.compress.evaluate.evaluate_program: plan 003 step 7.1")
