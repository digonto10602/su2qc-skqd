#!/bin/bash
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 14 nice -n 10 timeout 1800 /home/digimonk/miniforge3/envs/coding/bin/python -m pytest -q tests_hc; echo "EXIT pytest $?"
