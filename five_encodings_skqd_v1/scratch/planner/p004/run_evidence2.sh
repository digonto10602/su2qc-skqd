#!/usr/bin/env bash
# Planner evidence runs for plan 004, final state of tests/acceptance/m7 (after E13 was added): production and overlay.
set -u
P=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
L=$P/scratch/planner/p004/logs
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset FENC_SRC
T=$P/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe
run() { local log=$L/$1; shift
  ( echo "# $(date -u +%FT%TZ) HEAD $(git -C $P rev-parse --short HEAD) FENC_SRC=${FENC_SRC:-<unset>} args: $*"; taskset -c 15-17 $T -c $P/pytest.ini --rootdir $P -n 3 -q "$@"; echo "exit $?" ) > $log 2>&1
}
run final2_collect_all.log --collect-only $P/tests/acceptance
run final2_collect_slow.log --collect-only -m slow $P/tests/acceptance
run final2_prod_m7_full.log -rf --tb=line $P/tests/acceptance/m7
FENC_SRC=$P/scratch/planner/fenc_proto4 run final2_proto4_m7_full.log --durations=12 $P/tests/acceptance/m7
echo ALLDONE > $L/final2_done.marker
