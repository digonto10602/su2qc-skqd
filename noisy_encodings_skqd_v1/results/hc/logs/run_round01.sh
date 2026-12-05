#!/bin/bash
# HC5 round 1: 11 proposer programs (wrapedit submitted nothing), full mode, adoption, assembly, A6, level record
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 10-13 $PY scripts/hc_round.py --round 1 --jobs 4 --cores 10 11 12 13; echo "EXIT round1 $?"
taskset -c 10 $PY scripts/hc_report.py --round 1; echo "EXIT report1 $?"
