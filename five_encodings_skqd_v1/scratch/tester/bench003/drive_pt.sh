#!/bin/bash
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench003/env.sh
cd $WTB; RC=$WTB/vendor/su2qc-encoding-0eb4b72/tools/run-capped
for L in 3 4; do for g2 in 4.0 2.0; do for B in 0 2; do
  PER_JOB_MEM=8G taskset -c $1 timeout 1700 $RC python $B3/proxy_twelve.py $L $g2 $B > $B3/raw/proxytw_${L}_${g2}_${B}.out 2> $B3/raw/proxytw_${L}_${g2}_${B}.err
done; done; done
echo done > $B3/raw/proxytw.done
