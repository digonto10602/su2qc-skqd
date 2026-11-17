#!/usr/bin/env bash
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
B=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002; R=$B/raw; RC=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/vendor/su2qc-encoding-0eb4b72/tools/run-capped
# wait until cores 9-17 have been quiet (<0.6 busy cores) in the last 3 samples, max 25 min
for i in $(seq 1 30); do
  if [ $(tail -3 $R/busy.log | awk '{if ($5<0.6) n++} END{print n+0}') -eq 3 ]; then break; fi; sleep 5; done
echo "start $(date +%T) after waiting $((i*5)) s" > $R/quiet.log
for r in 1 2 3; do
  taskset -c 9-17 python $B/../bench/measure.py $R/q_ref_4_m$r.json $R/q_ref_4_$r.log -- $RC python $B/bench_one_wt.py ref 4 $R/q_ref_4_$r.json.out
  taskset -c 9-17 python $B/../bench/measure.py $R/q_step_4_m$r.json $R/q_step_4_$r.log -- $RC python $B/bench_one_wt.py step 4 $R/q_step_4_$r.json.out
  taskset -c 9-17 python $B/../bench/measure.py $R/q_refs_m$r.json $R/q_refs_$r.log -- $RC python $B/run_m1_refs_wt.py $R/q_m1refs_out_$r.json
done
for r in 1 2 3; do $B/run_pt.sh q_m1_nonslow_$r 4 "not slow" /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/tests/acceptance/m1; done
echo "end $(date +%T)" >> $R/quiet.log
echo DONE > $R/quiet.done
