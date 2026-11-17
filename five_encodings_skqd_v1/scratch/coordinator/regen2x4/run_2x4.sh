#!/bin/bash
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset FENC_SRC
D=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_2x4/five_encodings_skqd_v1; cd $D
: > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4_status.txt
job(){ c=$1; e=$2; s=$(date +%s)
  taskset -c $c python scripts/m3_counts.py --enc $e --lattice 4 --what both --out /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4/m3_$e > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4_m3_$e.log 2>&1; r1=$?
  taskset -c $c python scripts/m4_counts.py --only $e,4 --what all --out /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4/m4_$e --general-dir /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4/m3_$e/counts > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4_m4_$e.log 2>&1; r2=$?
  echo "$e m3 rc=$r1 m4 rc=$r2 $(($(date +%s)-s))s" >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4_status.txt; }
job 9 twelve & job 10 spinnet & job 11 lsh & wait
# assemble full set for the table: committed 2x2/2x3 + new 2x4
A=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4/all; mkdir -p $A/counts $A/verify
cp $D/results/counts/general_*_2x[23].json $D/results/counts/compressed_*_2x[23].json $A/counts/
for e in twelve spinnet lsh; do cp /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4/m3_$e/counts/general_${e}_2x4.json /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4/m4_$e/counts/compressed_${e}_2x4.json $A/counts/; done
taskset -c 9 python scripts/m4_counts.py --what table --out $A --general-dir $A/counts > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4_table.log 2>&1; echo "table rc=$?" >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4_status.txt
git status --porcelain . >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4_status.txt; echo DONE >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out2x4_status.txt
