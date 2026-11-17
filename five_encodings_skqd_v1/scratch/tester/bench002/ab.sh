#!/usr/bin/env bash
while [ ! -f /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw2/dec.done ]; do sleep 3; done
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
R=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw3
for r in 1 2 3 4; do
 for side in tag m2; do
  if [ $side = tag ]; then W=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m1tag/five_encodings_skqd_v1; sfx=tag; else W=/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1; sfx=wt; fi
  RC=$W/vendor/su2qc-encoding-0eb4b72/tools/run-capped
  echo "$(date +%T) $side r$r start" >> $R/ab.log
  taskset -c 9-17 python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/../bench/measure.py $R/${side}_ref_$r.m.json $R/${side}_ref_$r.log -- $RC python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/bench_one_$sfx.py ref 4 $R/${side}_ref_$r.json
  taskset -c 9-17 python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/../bench/measure.py $R/${side}_step_$r.m.json $R/${side}_step_$r.log -- $RC python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/bench_one_$sfx.py step 4 $R/${side}_step_$r.json
  taskset -c 9-17 python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/../bench/measure.py $R/${side}_refs_$r.m.json $R/${side}_refs_$r.log -- $RC python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/run_m1_refs_$sfx.py $R/${side}_m1refs_out_$r.json
 done
done
for r in 1 2 3; do
 /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/run_pt_tag.sh m1_$r 4 "not slow" /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m1tag/five_encodings_skqd_v1/tests/acceptance/m1
 /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/run_pt.sh m1_wt_$r 4 "not slow" /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/tests/acceptance/m1
done
echo DONE > $R/ab.done
