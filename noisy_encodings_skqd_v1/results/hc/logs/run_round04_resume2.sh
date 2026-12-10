#!/bin/bash
# HC5 round 4 RESUME 2 (2026-12-08): after the OOM re-run of spinnet-bulk finish-004 / termresynth-004 (X1 cache filled
# with 4 workers; heavy 2x4 HPD|HPD X1 blocks measured at 1.3-2.0 GiB per worker, so 14 workers do not fit in 17 GiB).
# 5 workers on cores 0-4 (round process on 0-5), 12 GiB scope (the desktop holds ~15 GiB); 18-19 left free.
# Archived entries are skipped; the two re-archived programs read their X1 results from the cache; then assembly + A6.
# launched inside: systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=0 -p OOMPolicy=continue
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 0-5 $PY scripts/hc_round.py --round 4 --jobs 5 --cores 0 1 2 3 4; echo "EXIT round4 $?"
taskset -c 5 $PY scripts/hc_report.py --round 4; echo "EXIT report4 $?"
