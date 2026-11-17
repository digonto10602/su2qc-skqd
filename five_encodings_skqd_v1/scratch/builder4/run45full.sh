#!/usr/bin/env bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for L in 2 3 4; do for e in twelve spinnet lsh; do
  echo "=== JOB $e $L"; taskset -c 15-17 python scratch/builder4/peakrun.py python scripts/m4_counts.py --only $e,$L --what all --out scratch/builder4/m4_out > scratch/builder4/m4_logs_$e$L.log 2>&1
  tail -1 scratch/builder4/m4_logs_$e$L.log; grep -E "^wrote" scratch/builder4/m4_logs_$e$L.log
done; done
echo ALLDONE
