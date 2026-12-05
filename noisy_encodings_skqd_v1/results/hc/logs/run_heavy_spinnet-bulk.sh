#!/bin/bash
# HC1c heavy part of (i-c): the spinnet-bulk seed program(s) in full mode, X1 jobs on cores 10-13 (owner HC-D12: cores 10-14; Amendment A1.3, A1.5 item 5)
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 10-13 /home/digimonk/miniforge3/envs/coding/bin/python scripts/hc_selftest.py seed --task spinnet-bulk --mode full --jobs 4 --cores 10 11 12 13
echo "EXIT seed-spinnet-bulk $?"
