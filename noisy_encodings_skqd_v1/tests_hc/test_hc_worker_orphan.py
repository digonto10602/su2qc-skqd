"""Workstream HC: a build worker must not outlive its parent (fixer, 2026-12-10, reports/fixes "hc round5 startup").

Round 5 stopped on its first program with `BuildFrameworkTimeout: build worker 1: startup took 150.1 s > 150 s`.
Cause: an orphaned build worker of a proposer's `hc_run_candidate.py --counts` run (its parent ended by SIGTERM, exit
143) kept running at 100 % CPU, pinned to core 1, and the round's worker 1 was pinned to the same core.  _kill_workers
runs only on a Python exception in the parent, so a parent ended by a signal left its workers running.

The test starts a parent process that calls hc_evaluate._start_worker with `sys.executable` replaced by a stand-in
that only sleeps (the property under test is the process relation set up by _start_worker, not the build), kills the
parent with SIGKILL and requires the worker to be gone within a few seconds.  Before the fix the worker slept on.
"""
from __future__ import annotations

import os
import pathlib
import signal
import subprocess
import sys
import time

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]

PARENT = r'''
import os, sys, time
sys.path.insert(0, {src!r})
import hc_evaluate as E
E.sys.executable = {fake!r}            # the worker command becomes: <fake> hc_evaluate.py --worker ... (it sleeps)
h = E._start_worker({prog!r}, {{"kind": "segment"}}, "dupflux-bulk", [], core=None)
print(h["p"].pid, flush=True)
time.sleep(600)
'''


def _alive(pid) -> bool:
    try:
        st = pathlib.Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return False
    return st.rsplit(")", 1)[1].split()[0] != "Z"                 # a zombie has already died


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="PR_SET_PDEATHSIG is Linux-only")
@pytest.mark.parametrize("sig", [signal.SIGKILL, signal.SIGTERM])
def test_build_worker_dies_with_its_parent(tmp_path, sig):
    fake = tmp_path / "fake_python"
    fake.write_text("#!/bin/sh\nexec sleep 300\n")
    fake.chmod(0o755)
    prog = tmp_path / "prog.py"
    prog.write_text("# placeholder program\n")
    script = PARENT.format(src=str(STUDY / "src"), fake=str(fake), prog=str(prog))
    parent = subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE, text=True)
    worker = None
    try:
        worker = int(parent.stdout.readline())
        assert _alive(worker)
        os.kill(parent.pid, sig)
        parent.wait(timeout=30)
        t_end = time.time() + 10
        while _alive(worker) and time.time() < t_end:
            time.sleep(0.05)
        assert not _alive(worker), f"build worker {worker} outlived its parent (signal {sig.name})"
    finally:
        if parent.poll() is None:
            parent.kill()
            parent.wait()
        if worker is not None and _alive(worker):
            os.kill(worker, signal.SIGKILL)                          # the test's own process, never a foreign one
