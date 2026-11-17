#!/bin/bash
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench004/env.sh
SP=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad
WT_HEAD=$SP/wt_bench004/five_encodings_skqd_v1; WT_TAG=$SP/wt_bench004_m4/five_encodings_skqd_v1
CPU=$1; : > $B/raw/ab_build.jsonl
for rep in 1 2 3; do
 for combo in "twelve 4 general" "twelve 4 compressed" "spinnet 4 general" "spinnet 4 compressed" "lsh 4 compressed" "twelve 3 compressed" "spinnet 3 compressed" "spinnet 2 compressed"; do
  set -- $combo
  for which in head tag; do
    if [ $which = head ]; then W=$WT_HEAD; else W=$WT_TAG; fi
    line=$(cd $W && WT=$W taskset -c $CPU python $B/bench_build.py $1 $2 $3 step | grep '^JSON ')
    echo "{\"which\":\"$which\",\"rep\":$rep,\"r\":${line#JSON }}" >> $B/raw/ab_build.jsonl
  done
 done
done
echo done > $B/raw/ab_build_done
