#!/usr/bin/env bash
SP=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad; WT=$SP/wt_m2bench/five_encodings_skqd_v1
D=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
cd $D
for r in 1 2 3; do for enc in twelve spinnet lsh; do for L in 2 3 4; do
  s=$(date +%s.%N)
  taskset -c 9-17 $WT/vendor/su2qc-encoding-0eb4b72/tools/run-capped python bench_codec.py $WT main $enc $L raw2/main_${enc}_${L}_$r.json > raw2/main_${enc}_${L}_$r.log 2>&1
  e=$(date +%s.%N); echo "$enc $L $r rc=$? proc_wall=$(echo "$e - $s"|bc) load=$(cut -d' ' -f1 /proc/loadavg)" >> raw2/drive.log
done; done; done
for r in 1 2 3; do for L in 2 3 4; do
  s=$(date +%s.%N)
  taskset -c 9-17 $WT/vendor/su2qc-encoding-0eb4b72/tools/run-capped python bench_codec.py $WT big24 twelve $L raw2/big24_twelve_${L}_$r.json > raw2/big24_twelve_${L}_$r.log 2>&1
  e=$(date +%s.%N); echo "big24 twelve $L $r rc=$? proc_wall=$(echo "$e - $s"|bc) load=$(cut -d' ' -f1 /proc/loadavg)" >> raw2/drive.log
done; done
echo DONE >> raw2/drive.log
