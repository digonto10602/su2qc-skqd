#!/usr/bin/env bash
# usage: run_pt.sh TAG NWORKERS MARKEXPR ABSPATH
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
SP=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad; WT=$SP/wt_m2bench/five_encodings_skqd_v1
B=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw
cd $WT
taskset -c 9-17 python $B/../../bench/measure.py $B/ptA_$1.json $B/ptA_$1.log -- $WT/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n $2 -m "$3" -q --durations=8 $4 > /dev/null
echo DONE > $B/ptA_$1.done
