#!/bin/bash
# HC5 round 4: re-run X1 of the two spinnet-bulk programs whose X1 workers were OOM-killed (signal 9) in the 14-worker
# 17 GiB scope (finish-004, termresynth-004).  4 workers in a 12 GiB scope (about 3 GiB each), cores 0-3; the X1 results go to the
# cache (results/hc/cache/x1), which the resumed round then reads.  Nothing is archived here.
# launched inside: systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=0 -p OOMPolicy=continue
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
for P in compress_h/programs/spinnet-bulk/finish/004-commute-depth-schedule.py \
         compress_h/programs/spinnet-bulk/termresynth/004-diag-phase-fold.py; do
  taskset -c 0-3 $PY scripts/hc_run_candidate.py $P --task spinnet-bulk --full --count-gate --jobs 4 --cores 0 1 2 3 \
    --json results/hc/logs/oom_rerun_$(basename $P .py).json
  echo "EXIT $P $?"
done
