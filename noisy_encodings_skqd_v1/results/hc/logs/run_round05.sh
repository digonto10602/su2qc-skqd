#!/bin/bash
# HC5 round 5 (owner approval 2026-12-10, HC-D14).  Desktop shared with two other Claude sessions: su2qc-encoding on
# Owner 2026-12-10 ~11:50: leave 2 GiB for the owner, keep a chunk for this round, rest to the other sessions -> 10 GiB here.
# cores 10-17 (9 GiB slice), su2qc-agentic asked to use 7-9; cores 18-19 free for the owner.
# 5 workers on cores 0-4, round process on 0-5; scope MemoryMax=10G + MemorySwapMax=20G (heavy 2x4 X1 blocks need up
# to ~2 GiB per worker; swap absorbs a spike instead of an OOM kill, which in round 4 cost two programs and a stop).
# launched inside: systemd-run --user --scope -p MemoryMax=10G -p MemorySwapMax=20G -p OOMPolicy=continue
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 0-5 $PY scripts/hc_round.py --round 5 --jobs 5 --cores 0 1 2 3 4; echo "EXIT round5 $?"
taskset -c 5 $PY scripts/hc_report.py --round 5; echo "EXIT report5 $?"
