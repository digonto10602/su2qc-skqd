#!/bin/bash
# HC1c light checks, part 1 (cores 13-14): (i-a) counts, (i-b) continuation, (v) p0check
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/digimonk/miniforge3/envs/coding/bin/python
taskset -c 13 timeout 1800 $PY scripts/hc_selftest.py counts --encoding dupflux; echo "EXIT counts-dupflux $?"
taskset -c 13 timeout 1800 $PY scripts/hc_selftest.py counts --encoding spinnet; echo "EXIT counts-spinnet $?"
taskset -c 13 timeout 1800 $PY scripts/hc_selftest.py p0check; echo "EXIT p0check $?"
taskset -c 13 timeout 1800 $PY scripts/hc_selftest.py continuation; echo "EXIT continuation $?"
echo ALLDONE
