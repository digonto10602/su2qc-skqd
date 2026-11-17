#!/bin/bash
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench003/env.sh
PR=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/builder4/peakrun.py
PS=$WT/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe
cd $WT
for m in m3 m4; do
  echo "[$(date +%T)] start $m" >> $B3/logs/drive3.log
  taskset -c 9-14 python $PR $PS -n 3 -q -rfE --durations=10 -m "slow or not slow" $WT/tests/acceptance/$m > $B3/raw/pytest_$m.log 2>&1
  echo "[$(date +%T)] end $m: $(tail -2 $B3/raw/pytest_$m.log | tr '\n' ' ')" >> $B3/logs/drive3.log
done
echo done > $B3/raw/drive3.done
