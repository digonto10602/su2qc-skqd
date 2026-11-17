#!/bin/bash
# step 7.2: archive the four seed programs (round 0) on a clean worktree of 8e9e9dd3 (frozen evaluator).
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
unset FENC_SRC
cd /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_seed/five_encodings_skqd_v1; L=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/logs_seeds; mkdir -p $L; : > $L/status.txt
run() { c=$1; t=$2; s=$(date +%s); taskset -c $c python -m fenc.compress.archive --task $t --add compress/programs/$t/seed/000-general.py --round 0 > $L/$t.log 2>&1; echo "$t rc=$? $(($(date +%s)-s))s" >> $L/status.txt; }
run 9 twelve-hop & run 10 spinnet-hop & run 11 lsh-transcoder & run 12 lsh-diag &
wait; echo DONE >> $L/status.txt
