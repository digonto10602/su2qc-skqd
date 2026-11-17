#!/bin/bash
# 18 jobs, one at a time, pinned to one logical CPU ($1), peakrun for wall + peak RSS
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench004/env.sh
CPU=$1; OUT=$2; mkdir -p $OUT/skqd $B/raw
cd $WT
: > $B/raw/seq_status.txt
for lat in 2 3 4; do for g in 4 2; do for e in twelve spinnet lsh; do
  taskset -c $CPU python $PEAK python scripts/m5_skqd.py --enc $e --lattice $lat --g2 $g --out $OUT > $B/raw/seq_${e}_${lat}_${g}.log 2>&1
  echo "$e $lat $g $(tail -n1 $B/raw/seq_${e}_${lat}_${g}.log | grep peakrun)" >> $B/raw/seq_status.txt
done; done; done
echo DONE >> $B/raw/seq_status.txt
