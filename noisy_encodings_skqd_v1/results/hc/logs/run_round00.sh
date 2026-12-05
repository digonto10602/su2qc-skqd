#!/bin/bash
# HC3: round 0 = the seed programs archived in full mode, adoption, assembly of the 80 unit cases, A6, level record
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 10-14 $PY scripts/hc_round.py --round 0 --jobs 5 --cores 10 11 12 13 14; echo "EXIT round0 $?"
taskset -c 10 $PY scripts/hc_report.py --round 0; echo "EXIT report0 $?"
