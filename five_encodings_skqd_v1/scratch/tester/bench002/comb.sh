#!/usr/bin/env bash
sed 's#bench002/raw/pt_#bench002/raw/ptC_#' /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/run_pt.sh > /dev/null
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
cd /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1; R=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw
for r in 1 2 3; do
taskset -c 9-17 python /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/../bench/measure.py $R/ptC_$r.json $R/ptC_$r.log -- /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 4 -m "not slow" -q /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/tests/acceptance/m1 /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/tests/acceptance/m2 > /dev/null
done
echo DONE > $R/ptC.done
