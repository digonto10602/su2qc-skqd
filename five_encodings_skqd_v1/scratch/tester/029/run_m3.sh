#!/bin/bash
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset FENC_SRC
cd /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_gate34/five_encodings_skqd_v1
s=$(date +%s)
taskset -c 9-11 python scripts/m3_counts.py --enc twelve spinnet lsh --lattice 2 --what both --out /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/029/m3 > /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/029/m3.log 2>&1
echo "m3 rc=$? $(($(date +%s)-s))s" > /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/029/m3.done
