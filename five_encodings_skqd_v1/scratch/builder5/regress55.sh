#!/usr/bin/env bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
PS=$PWD/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe; T=$PWD/tests/acceptance
r() { echo "== $1"; shift; taskset -c 15-17 $PS -n 2 -q "$@" 2>&1 | tail -3; }
r "m5 full incl slow (folder)" $T/m5
r "unit" $PWD/tests/unit
r "m1 non-slow" -m "not slow" $T/m1
r "m3 non-slow" -m "not slow" $T/m3
r "m4 non-slow" -m "not slow" $T/m4
echo "== m7 non-slow"; taskset -c 15-17 $PS -n 2 -q -m "not slow" $T/m7 > scratch/builder5/reg55-m7.log 2>&1; tail -1 scratch/builder5/reg55-m7.log; echo "non-NIE E lines:"; grep -hE "^E  " scratch/builder5/reg55-m7.log | grep -v NotImplementedError | sort | uniq -c | head -3; echo -n "NIE: "; grep -c "^E .*NotImplementedError" scratch/builder5/reg55-m7.log
echo ALLDONE
