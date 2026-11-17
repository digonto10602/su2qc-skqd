#!/usr/bin/env bash
# tester 034: all 18 jobs, 6 in parallel on cores 9-14
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
job() { enc=$1; L=$2; g=$3
  s=$(date +%s.%N)
  taskset -c 9-14 python scripts/m5_skqd.py --enc $enc --lattice $L --g2 $g --out scratch/tester/034/out > scratch/tester/034/logs/${enc}_2x${L}_g${g}.log 2>&1
  rc=$?
  e=$(date +%s.%N)
  echo "$enc 2x$L g2=$g rc=$rc wall=$(echo "$e - $s" | bc)" >> scratch/tester/034/logs/walltimes.txt
}
export -f job
: > scratch/tester/034/logs/walltimes.txt
# longest first
for e in twelve lsh spinnet; do for g in 2 4; do echo "$e 4 $g"; done; done > scratch/tester/034/jobs.txt
for e in twelve lsh spinnet; do for g in 2 4; do echo "$e 3 $g"; done; done >> scratch/tester/034/jobs.txt
for e in twelve lsh spinnet; do for g in 2 4; do echo "$e 2 $g"; done; done >> scratch/tester/034/jobs.txt
T0=$(date +%s)
xargs -P 6 -L 1 bash -c 'job $0 $1 $2' < scratch/tester/034/jobs.txt
echo "TOTAL wall $(( $(date +%s) - T0 )) s" >> scratch/tester/034/logs/walltimes.txt
cd scratch/tester/034 && cd - >/dev/null
taskset -c 9-14 python scripts/m5_skqd.py --what summary --out scratch/tester/034/out > scratch/tester/034/logs/summary.log 2>&1
echo "summary rc=$?" >> scratch/tester/034/logs/walltimes.txt
echo ALLDONE >> scratch/tester/034/logs/walltimes.txt
