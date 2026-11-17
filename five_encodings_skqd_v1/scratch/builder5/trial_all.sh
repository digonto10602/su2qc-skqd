#!/usr/bin/env bash
# usage: trial_all.sh ENC CORES   -- six jobs (L = 2,3,4 x g2 = 4,2) of one encoding, each under peakrun
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for L in 2 3 4; do for g in 4 2; do
  echo "== $1 2x$L g2=$g"
  taskset -c $2 timeout 1750 python scratch/builder4/peakrun.py python scripts/m5_skqd.py --enc $1 --lattice $L --g2 $g --out scratch/builder5/m5_out --time-limit-s 1500 2>&1 | grep -E "^wrote|peakrun"
done; done
echo JOBSDONE
