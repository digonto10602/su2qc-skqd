#!/bin/bash
# same 6-chain schedule as scratch/coordinator/m5prod/run_m5prod.sh (cores 9-14), my clean worktree, my out dir
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench004/env.sh
OUT=$B/out_par; mkdir -p $OUT; cd $WT; : > $B/raw/par_status.txt
run(){ c=$1; shift; for j in "$@"; do set -- ${j//,/ }; s=$(date +%s.%N)
  taskset -c $c python $PEAK python scripts/m5_skqd.py --enc $1 --lattice $2 --g2 $3 --out $OUT > $B/raw/par_$1_$2_$3.log 2>&1
  echo "$j cpu=$c $(tail -n1 $B/raw/par_$1_$2_$3.log) wall_total=$(echo "$(date +%s.%N)-$s" | bc)" >> $B/raw/par_status.txt; done; }
T0=$(date +%s.%N)
run 9  twelve,4,2 twelve,2,4 twelve,2,2 &
run 10 twelve,4,4 twelve,3,4 twelve,3,2 &
run 11 spinnet,4,2 spinnet,2,4 spinnet,2,2 &
run 12 spinnet,4,4 spinnet,3,4 spinnet,3,2 &
run 13 lsh,4,2 lsh,2,4 lsh,2,2 &
run 14 lsh,4,4 lsh,3,4 lsh,3,2 &
wait
echo "makespan_s $(echo "$(date +%s.%N)-$T0" | bc)" >> $B/raw/par_status.txt
