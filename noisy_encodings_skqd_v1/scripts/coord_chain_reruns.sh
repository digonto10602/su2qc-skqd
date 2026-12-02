#!/usr/bin/env bash
# Coordinator chain (owner approval 2026-12-01 17:30 UTC): rerun the chunks that the kernel OOM killer took out.
#   1. wait until the D chain (pid $1, scripts/coord_chain_d.sh) exits;
#   2. D retry pass: scripts/d_queue.py run on the same plan (finished chunk files are skipped, so only the FAILED
#      jobs run again), 6 workers on 0-9,12-14 (results/d/queue/logs/queue.ctl);
#   3. A retry pass: scripts/a_queue.py run on A's main plan (only the 11 missing dupflux_classA_v2_2x4 Helios-1 chunks
#      of reference 6930 run), 4 workers on 0-9,12-14 (results/campaign/logs/queue.ctl; the 15-worker setting is
#      saved as queue.ctl.bak_20261201T1730Z).
# Cores 15-17 stay for agents, 18-19 are the owner's.  Stop: set "stop": true in either queue.ctl.
set -u
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
while kill -0 "$1" 2>/dev/null; do sleep 60; done
echo "RERUN D chain exited $(date -u +%FT%TZ)"
if grep -q '"stop": true' results/d/queue/logs/queue.ctl 2>/dev/null; then echo "RERUN stop set (D)"; exit 0; fi
echo "{\"workers\": ${D_WORKERS:-6}, \"cpus\": \"0-9,12-14\", \"stop\": false, \"include_optional\": false}" > results/d/queue/logs/queue.ctl
echo "RERUN D retry pass start $(date -u +%FT%TZ)"
$PY -u scripts/d_queue.py run --plan results/d/queue/queue_desktop5.json >> results/d/queue/logs/rerun_d.log 2>&1
echo "RERUN D retry pass done $(date -u +%FT%TZ): $(grep QUEUE_DONE results/d/queue/logs/rerun_d.log | tail -1 | cut -c1-300)"
if grep -q '"stop": true' results/campaign/logs/queue.ctl 2>/dev/null; then echo "RERUN stop set (A)"; exit 0; fi
cp results/campaign/logs/queue.ctl results/campaign/logs/queue.ctl.bak_20261201T1730Z
echo '{"workers": 4, "cpus": "0-9,12-14", "stop": false, "include_optional": false}' > results/campaign/logs/queue.ctl
echo "RERUN A retry pass start $(date -u +%FT%TZ)"
$PY -u scripts/a_queue.py run --plan results/campaign/queue_plan.json >> results/campaign/logs/rerun_a.log 2>&1
echo "RERUN A retry pass done $(date -u +%FT%TZ): $(grep QUEUE_DONE results/campaign/logs/rerun_a.log | tail -1 | cut -c1-300)"
echo "RERUN_DONE $(date -u +%FT%TZ)"
