#!/bin/bash
# Workstream H tests (PLAN-H-vqe.md steps H1, H3, H4, H5/H6 chunk unit, H7 SPSA).  One command:
#   bash noisy_encodings_skqd_v1/tests_h/run_tests.sh [extra pytest args]
# Desktop rule for H: one thread, one core (default core 9; override with H_TEST_CORE).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${H_PYTHON:-/home/digimonk/miniforge3/envs/coding/bin/python}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$HERE" && exec taskset -c "${H_TEST_CORE:-9}" "$PY" -m pytest -q -p no:cacheprovider --durations=5 "$@" test_h_ansatz.py test_h_circuits.py test_h_noisy.py test_h_chunk.py test_h_spsa.py test_h_report.py test_h_hc_v1.py test_h_queue_caps.py 2>&1
