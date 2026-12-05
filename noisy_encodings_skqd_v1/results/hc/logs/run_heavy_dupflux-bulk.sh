#!/bin/bash
# HC1c heavy part of (i-c): the dupflux-bulk seed program(s) in full mode, X1 jobs on cores 13-14 (Amendment A1.3, A1.5 item 5)
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 13-14 /home/digimonk/miniforge3/envs/coding/bin/python scripts/hc_selftest.py seed --task dupflux-bulk --mode full --jobs 2 --cores 13 14
echo "EXIT seed-dupflux-bulk $?"
