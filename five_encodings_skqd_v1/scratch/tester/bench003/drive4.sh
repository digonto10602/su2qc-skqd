#!/bin/bash
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench003/env.sh
cd $WT; RC=$WT/vendor/su2qc-encoding-0eb4b72/tools/run-capped
run() { PER_JOB_MEM=8G taskset -c $1 timeout 1500 $RC python $B3/bench_sim.py $2 4 $3 $4 $5 > $B3/raw/sim_$2_B$3_k$4_ref$5_r$6.out 2> $B3/raw/sim_$2_B$3_k$4_ref$5_r$6.err; }
for e in twelve spinnet lsh; do
  for r in 1 2 3; do run $1 $e 0 1 0 $r; done
  for r in 1 2 3; do run $1 $e 2 1 0 $r; done
  for k in 2 3 4; do run $1 $e 0 $k 0 1; done
  run $1 $e 0 1 5 1
  run $1 $e 2 4 0 1
done
echo done > $B3/raw/drive4.done
