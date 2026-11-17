#!/usr/bin/env bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
PS=$PWD/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe; T=$PWD/tests/acceptance
taskset -c 15-17 python scratch/builder4/peakrun.py $PS -n 2 -q -m slow $T/m5/test_skqd.py --durations=10 2>&1 | tail -25
echo SLOWDONE
