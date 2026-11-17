"""CZ all-to-all count of one circuit under a wall-clock limit (step 3.9): `counts.cz_all_to_all` in a SPAWNED child process.

A spawned (not forked) child is used because the parent may already own threads (BLAS, the sparse simulator); forking such a process can
deadlock.  On a timeout the child is terminated and the caller falls back to the sum over the circuits of the step.
"""
from __future__ import annotations

import multiprocessing as mp
import time


def _worker(conn, circuit, seed):
    from fenc import counts

    try:
        conn.send(("ok", counts.cz_all_to_all(circuit, seed)))
    except BaseException as e:  # reported to the parent, never swallowed
        conn.send(("error", f"{type(e).__name__}: {e}"))
    finally:
        conn.close()


def timed_cz(circuit, seed, timeout):
    """(result dict of counts.cz_all_to_all or None, status 'ok' | 'timeout' | 'error: ...', seconds)."""
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_worker, args=(child, circuit, seed), daemon=True)
    t0 = time.time()
    p.start()
    child.close()
    if parent.poll(timeout):
        kind, payload = parent.recv()
        p.join()
        return (payload, "ok", time.time() - t0) if kind == "ok" else (None, f"error: {payload}", time.time() - t0)
    p.terminate()
    p.join()
    return None, "timeout", time.time() - t0
