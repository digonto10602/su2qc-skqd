"""Tasks of the compression loop (plan 003 section 4.3).  Step 4.0: stubs; implemented in plan 003 steps 7.1-7.2."""
from __future__ import annotations

TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")


def get(task_id: str):
    """The task object (.id, .encoding, .tol, .eps, .max_wires, .thetas, .aggregate, .cases(mode)); ValueError for an unknown id."""
    raise NotImplementedError("fenc.compress.tasks.get: plan 003 step 7.1")
