#!/bin/bash
# HC1c (iii-c): second full evaluation of the spinnet-bulk seed with the X1 cache, then the merge
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 10-13 timeout 1800 $PY scripts/hc_selftest.py cache --task spinnet-bulk --jobs 4 --cores 10 11 12 13; echo "EXIT cache $?"
