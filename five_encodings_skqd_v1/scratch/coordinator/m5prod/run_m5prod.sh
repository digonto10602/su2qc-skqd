#!/bin/bash
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset FENC_SRC
cd /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m5/five_encodings_skqd_v1
: > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod_status.txt
run(){ c=$1; shift; for j in "$@"; do set -- ${j//,/ }; s=$(date +%s)
  taskset -c $c python scripts/m5_skqd.py --enc $1 --lattice $2 --g2 $3 --out /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod_$1_$2_$3.log 2>&1
  echo "$j rc=$? $(($(date +%s)-s))s" >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod_status.txt; done; }
run 9  twelve,4,2 twelve,2,4 twelve,2,2 &
run 10 twelve,4,4 twelve,3,4 twelve,3,2 &
run 11 spinnet,4,2 spinnet,2,4 spinnet,2,2 &
run 12 spinnet,4,4 spinnet,3,4 spinnet,3,2 &
run 13 lsh,4,2 lsh,2,4 lsh,2,2 &
run 14 lsh,4,4 lsh,3,4 lsh,3,2 &
wait
taskset -c 9 python scripts/m5_skqd.py --what summary --out /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod > /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod_summary.log 2>&1; echo "summary rc=$?" >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod_status.txt
git status --porcelain . >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod_status.txt; echo DONE >> /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/m5prod_status.txt
