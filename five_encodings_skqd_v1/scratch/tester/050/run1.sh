#!/bin/bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
unset FENC_SRC
ulimit -v 3000000
exec taskset -c ${CORE:-12} env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python "$@"
