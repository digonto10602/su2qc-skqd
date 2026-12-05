#!/bin/bash
# HC2: remaining sections of scripts/hc_structure.py on core 14 (each under the 30-minute rule), then check
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
for s in "zeros --lattices 3 4" "reach --lattices 3" "finish --lattices 3" "reach --lattices 4" "blocks --lattices 4" "finish --lattices 4"; do
  echo "=== $s $(date -u +%H:%M:%S)"
  taskset -c 14 nice -n 19 timeout 1800 $PY scripts/hc_structure.py $s; echo "EXIT $s $?"
done
taskset -c 14 $PY scripts/hc_structure.py check; echo "EXIT check $?"
echo ALLDONE
