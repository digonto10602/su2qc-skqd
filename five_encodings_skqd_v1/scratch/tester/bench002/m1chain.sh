#!/usr/bin/env bash
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002; R=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw; RC=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/vendor/su2qc-encoding-0eb4b72/tools/run-capped
for r in 1 2 3; do
 for mode in model ref step; do for L in 2 3 4; do
  taskset -c 9-17 python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/../bench/measure.py $R/m1_${mode}_${L}_m$r.json $R/m1_${mode}_${L}_$r.log -- $RC python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/bench_one_wt.py $mode $L $R/m1_${mode}_${L}_$r.json.out
 done; done
 taskset -c 9-17 python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/../bench/measure.py $R/m1_refs_m$r.json $R/m1_refs_$r.log -- $RC python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/run_m1_refs_wt.py $R/m1refs_out_$r.json
done
echo DONE > $R/m1chain.done
