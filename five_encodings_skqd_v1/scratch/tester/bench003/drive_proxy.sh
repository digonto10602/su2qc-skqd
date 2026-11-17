#!/bin/bash
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench003/env.sh
cd $WT
for L in 3 4; do for g2 in 4.0 2.0; do for B in 0 2; do
  taskset -c $1 python $B3/proxy_m5.py $L $g2 $B > $B3/raw/proxy_${L}_${g2}_${B}.out 2> $B3/raw/proxy_${L}_${g2}_${B}.err
done; done; done
echo done > $B3/raw/proxy.done
