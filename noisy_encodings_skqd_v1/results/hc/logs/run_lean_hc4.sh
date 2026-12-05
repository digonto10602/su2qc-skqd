#!/bin/bash
# HC4: Lean build with the seed theorems, rule registry regenerated from the clean log (round 0)
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export PATH=$HOME/.elan/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 15-17 /home/digimonk/miniforge3/envs/coding/bin/python scripts/hc_lean_registry.py --round 0; echo "EXIT lean $?"
