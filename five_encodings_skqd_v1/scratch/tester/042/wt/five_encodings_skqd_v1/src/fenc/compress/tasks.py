"""Tasks of the compression loop (plan 003 section 4.3, amended by plan 004 sections 3.3, 4, 8.3).  Step 7.0a: `get` rejects an unknown id; the
tasks themselves are implemented in plan 003 steps 7.1-7.2."""
from __future__ import annotations

TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")


def get(task_id: str):
    """The task object (.id, .encoding, .tol, .eps, .max_wires, .thetas, .aggregate, .cases(mode)); ValueError (message names TASKS) for an
    unknown id; a known id raises NotImplementedError until plan 003 step 7.1 / 7.2."""
    if task_id not in TASKS:
        raise ValueError(f"unknown task id {task_id!r}; fenc.compress.tasks.TASKS = {TASKS}")
    raise NotImplementedError(f"fenc.compress.tasks.get({task_id!r}): plan 003 steps 7.1 / 7.2")
