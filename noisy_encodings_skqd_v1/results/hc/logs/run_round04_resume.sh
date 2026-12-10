#!/bin/bash
# HC5 round 4 RESUME (after the low-memory stop of 2026-12-08 ~10:15; archived entries are skipped, X1 cache reused), on the per-job-isolated evaluator (fixer 2026-12-08), parallel assembly, and the Amendment A2 wall limits
# (per-job 1800 s, candidate total 48 worker-hours; a time limit never revokes an accepted entry, exit 3 instead).
# 14 workers on cores 0-13, round process on 0-17 (18-19 left free).
# launched inside: systemd-run --user --scope -p MemoryMax=17G -p MemorySwapMax=0 -p OOMPolicy=continue
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 0-17 $PY scripts/hc_round.py --round 4 --jobs 14 --cores 0 1 2 3 4 5 6 7 8 9 10 11 12 13; echo "EXIT round4 $?"
taskset -c 14 $PY scripts/hc_report.py --round 4; echo "EXIT report4 $?"
