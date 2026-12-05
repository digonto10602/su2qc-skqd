#!/bin/bash
# HC1c (ii): rerun of F11 only, three workers, one column per job (block_batches 1, block_columns 1)
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 14 timeout 1800 /home/digimonk/miniforge3/envs/coding/bin/python scripts/hc_selftest.py faults --only F11 --jobs 1 --cores 14; echo "EXIT faults-F11 $?"
