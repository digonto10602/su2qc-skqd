#!/bin/bash
# HC5 round 3 resume (fourth), after the assembly-crasher withdrawal rule (owner decision 2026-12-07); 14 workers on cores 0-13,
# round process on 0-17 (18-19 left free); X1 cache and finished scratch blocks are reused.  Assembly, A6, level record.
# launched inside: systemd-run --user --scope -p MemoryMax=17G -p MemorySwapMax=0 -p OOMPolicy=continue
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 0-17 $PY scripts/hc_round.py --round 3 --jobs 14 --cores 0 1 2 3 4 5 6 7 8 9 10 11 12 13; echo "EXIT round3 $?"
taskset -c 14 $PY scripts/hc_report.py --round 3; echo "EXIT report3 $?"
