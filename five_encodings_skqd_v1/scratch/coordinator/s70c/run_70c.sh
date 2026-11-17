#!/bin/bash
# step 7.0c: regenerate the 21 verify files on a clean worktree of 5eadada3; out dir outside the worktree.
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset FENC_SRC
D=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_70c/five_encodings_skqd_v1; OUT=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/out_70c; LOG=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/logs_70c; mkdir -p $OUT $LOG; cd $D
job() { local core=$1 name=$2; shift 2; s=$(date +%s); taskset -c $core python "$@" --out $OUT > $LOG/$name.log 2>&1; echo "$name rc=$? $(($(date +%s)-s))s" >> $LOG/status.txt; }
lane() { local core=$1; shift; for spec in "$@"; do IFS=: read kind E L <<< "$spec"
  case $kind in
    g) job $core general_${E}_2x${L} scripts/m3_counts.py --enc $E --lattice $L --what verify;;
    c) job $core compressed_${E}_2x${L} scripts/m4_counts.py --only $E,$L --what verify;;
    f) job $core f2005_2x${L} scripts/m4_counts.py --only twelve,$L --what f2005;;
  esac; done; }
: > $LOG/status.txt
lane 9  g:twelve:4 g:twelve:2 c:twelve:2 f:x:2 &
lane 10 g:spinnet:4 g:spinnet:2 c:spinnet:2 &
lane 11 g:lsh:4 g:lsh:2 c:lsh:2 &
lane 12 c:twelve:4 g:twelve:3 c:twelve:3 f:x:3 &
lane 13 c:spinnet:4 g:spinnet:3 c:spinnet:3 f:x:4 &
lane 14 c:lsh:4 g:lsh:3 c:lsh:3 &
wait; echo DONE >> $LOG/status.txt
