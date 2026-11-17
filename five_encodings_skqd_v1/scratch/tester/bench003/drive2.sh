#!/bin/bash
# item 2: one run per (script, enc, L), strictly sequential, core $1; peakrun gives wall + largest-descendant peak RSS
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench003/env.sh
PR=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/builder4/peakrun.py
cd $WT
for sc in m3 m4; do for L in 2 3 4; do for enc in twelve spinnet lsh; do
  o=$B3/out/${sc}_${enc}_$L; mkdir -p $o
  if [ $sc = m3 ]; then cmd="python scripts/m3_counts.py --enc $enc --lattice $L --what both --out $o"; else cmd="python scripts/m4_counts.py --only $enc,$L --what all --out $o"; fi
  echo "[$(date +%T)] $sc $enc $L" >> $B3/logs/drive2.log
  taskset -c $1 python $PR $cmd > $B3/raw/script_${sc}_${enc}_$L.out 2> $B3/raw/script_${sc}_${enc}_$L.err
  tail -1 $B3/raw/script_${sc}_${enc}_$L.out >> $B3/logs/drive2.log
done; done; done
echo done > $B3/raw/drive2.done
