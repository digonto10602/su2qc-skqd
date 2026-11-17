#!/bin/bash
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset FENC_SRC
D=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_gate6/five_encodings_skqd_v1; PS=$D/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe
cd $D
: > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/gate6/status.txt
for t in unit acceptance/m1 acceptance/m2 acceptance/m3 acceptance/m4 acceptance/m5; do
  n=${t//\//_}; n=${n%.py}; s=$(date +%s)
  taskset -c 9-14 $PS -n 4 -q -rfE --durations=10 -m "slow or not slow" $D/tests/$t > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/gate6/$n.log 2>&1
  echo "$t rc=$? $(($(date +%s)-s))s $(tail -1 /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/gate6/$n.log)" >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/gate6/status.txt
done
echo DONE >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/gate6/status.txt
