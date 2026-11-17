#!/usr/bin/env bash
# Planner evidence runs for plan 004 (cores 15-17, one pytest call per acceptance folder, slow tests included).
set -u
P=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
L=$P/scratch/planner/p004/logs
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset FENC_SRC
T=$P/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe
run() { # log name, extra args...
  local log=$L/$1; shift
  ( echo "# $(date -u +%FT%TZ) HEAD $(git -C $P rev-parse --short HEAD) FENC_SRC=${FENC_SRC:-<unset>} args: $*"; taskset -c 15-17 $T -c $P/pytest.ini --rootdir $P -n 3 -q "$@"; echo "exit $?" ) > $log 2>&1
}
for m in m1 m2 m3 m4 m5; do run final_prod_${m}_full.log --durations=6 $P/tests/acceptance/$m; done
run final_prod_m7_full.log -rf --tb=line $P/tests/acceptance/m7
FENC_SRC=$P/scratch/planner/fenc_proto4 run final_proto4_m7_full.log --durations=12 $P/tests/acceptance/m7
echo ALLDONE > $L/final_done.marker
