#!/bin/bash
# item 1: 3 fresh processes per (enc, L, variant, mode); core $1
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench003/env.sh
cd $WT
for L in 2 3 4; do for enc in twelve spinnet lsh; do for var in general compressed; do for mode in term step; do for r in 1 2 3; do
  taskset -c $1 python $B3/bench_build.py $enc $L $var $mode > $B3/raw/build_${enc}_${L}_${var}_${mode}_$r.out 2> $B3/raw/build_${enc}_${L}_${var}_${mode}_$r.err
done; done; done; done; done
echo done > $B3/raw/drive1.done
