"""Workstream E: perlmutter/run_chunks.py with the v2 exported-circuit decoder (perlmutter/e_format.py) installed.

  python perlmutter/e_run_chunks.py PART.json [...] --out OUT [same options as run_chunks.py]

Identical to run_chunks.py (which it imports and calls unchanged) except that cpu_chunk.decode_circuit also reads the
v2 files of the duplicated-flux cells (complex 2x2 'unitary' parameters).  The patch is made at import time of THIS
file, which the spawned worker processes import as their __mp_main__ before running any chunk, so every worker uses
it too.  v1 cells (lsh / spinnet / twelve) decode exactly as with run_chunks.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import cpu_chunk  # noqa: E402
import e_format  # noqa: E402

e_format.install(cpu_chunk)
import run_chunks  # noqa: E402

if __name__ == "__main__":
    tel = run_chunks.main()
    sys.exit(0 if tel["status_complete"] else (2 if not tel["failures"] else 1))
