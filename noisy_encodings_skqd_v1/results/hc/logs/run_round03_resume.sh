#!/bin/bash
# HC5 round 3 resume (second) after the assembly gphase fix in src/hc_evaluate.py (apply_passes_keeping_gphase): assembly, A6, level record
# launched inside: systemd-run --user --scope -p MemoryMax=15G -p MemorySwapMax=0 -p OOMPolicy=continue
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 10-14 $PY scripts/hc_round.py --round 3 --jobs 5 --cores 10 11 12 13 14; echo "EXIT round3 $?"
taskset -c 10 $PY scripts/hc_report.py --round 3; echo "EXIT report3 $?"
