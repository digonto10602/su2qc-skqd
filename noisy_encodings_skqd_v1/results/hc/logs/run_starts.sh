#!/bin/bash
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
for t in dupflux-start spinnet-start; do
  taskset -c 10-12 timeout 3000 $PY scripts/hc_selftest.py seed --task $t --mode full --jobs 3 --cores 10 11 12
  echo "EXIT $t $?"
done
echo ALLDONE
