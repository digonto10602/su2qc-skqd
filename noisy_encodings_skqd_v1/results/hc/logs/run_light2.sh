#!/bin/bash
# HC1c light checks, part 2 (cores 10-12): (iii-b) timing, (iii-a) parallel, start seeds (full)
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 10-12 timeout 1800 $PY scripts/hc_selftest.py timing --cores 10 11 12 --one-core 10; echo "EXIT timing $?"
taskset -c 10-12 timeout 3600 $PY scripts/hc_selftest.py parallel --cores 10 11 12 --serial-core 10; echo "EXIT parallel $?"
for t in dupflux-start spinnet-start; do
  taskset -c 10-12 timeout 3000 $PY scripts/hc_selftest.py seed --task $t --mode full --jobs 3 --cores 10 11 12; echo "EXIT seed-$t $?"
done
echo ALLDONE
