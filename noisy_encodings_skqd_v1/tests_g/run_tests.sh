#!/bin/bash
# skqd-auto (workstream G) tests: fake Slurm + local bare git repo + sandbox study.  One command:
#   bash noisy_encodings_skqd_v1/tests_g/run_tests.sh [unittest args, e.g. -k scrontab]
# Desktop rule: cores 15-17 at nice 10.  The autopilot side runs under `python3 -I -S` (standard library only);
# the desktop side (c_merge) under G_TEST_DESKTOP_PYTHON (default: the coding env).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export TMPDIR="${G_TEST_TMP:-${TMPDIR:-/tmp}}"
cd "$HERE" && exec taskset -c 15-17 nice -n 10 python3 -W ignore::ResourceWarning -m unittest -v "$@" test_g 2>&1
