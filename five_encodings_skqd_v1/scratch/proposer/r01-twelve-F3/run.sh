#!/bin/bash
ulimit -v 3000000
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r01-twelve-F3
env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src taskset -c 15 python "$@"
