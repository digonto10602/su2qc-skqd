#!/bin/bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r03-spinnet-F2
ulimit -v 3000000
exec env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src taskset -c 17 python "$@"
