#!/usr/bin/env bash
# Planner (plan 005): once the 27 prototype angle files exist, run the results-level and report-level locked tests against the prototype
# files (FENC_RESULTS) and the overlay (FENC_SRC).  Logs: logs/overlay_m8_results_*.log
set -u
P=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
cd "$P"
export PATH=~/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export FENC_SRC=$P/scratch/planner/fenc_proto5 FENC_RESULTS=$P/scratch/planner/p005/results
until [ "$(ls $FENC_RESULTS/angles 2>/dev/null | wc -l)" -ge 27 ]; do sleep 10; done
sleep 5
L=$P/scratch/planner/p005/logs
(cd scratch/planner/p005 && python analyse_sources.py > /dev/null && python proto_report.py results)
T="taskset -c 9-11,13-17 vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -c $P/pytest.ini --rootdir $P -q"
$T -m "not slow" -n 4 $P/tests/acceptance/m8/test_m8_results.py > $L/overlay_m8_results_fast.log 2>&1
$T -m "slow" -n 4 --durations=6 -k "G1 or G5" $P/tests/acceptance/m8/test_m8_results.py > $L/overlay_m8_results_slow.log 2>&1
$T -n 2 $P/tests/acceptance/m8/test_m8_report.py > $L/overlay_m8_report_standin.log 2>&1
echo "--- results fast"; tail -4 $L/overlay_m8_results_fast.log
echo "--- results slow"; tail -10 $L/overlay_m8_results_slow.log
echo "--- report stand-in"; tail -6 $L/overlay_m8_report_standin.log
