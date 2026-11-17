#!/usr/bin/env bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
PS=$PWD/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe; T=$PWD/tests/acceptance
for m in m1 m2 m3; do echo == $m non-slow; taskset -c 15-17 $PS -n 2 -q -m "not slow" $T/$m 2>&1 | tail -1; done
echo == m3 slow step rows; taskset -c 15-17 $PS -n 2 -q -m slow -k "S1 or step or N2" $T/m3 2>&1 | tail -1
echo == m3 all slow; taskset -c 15-17 $PS -n 2 -q -m slow $T/m3 2>&1 | tail -1
echo == unit; taskset -c 15-17 $PS -n 2 -q $PWD/tests/unit 2>&1 | tail -1
echo == m4 full incl slow; taskset -c 15-17 $PS -n 2 -q $T/m4 2>&1 | tail -2
for m in m5 m7; do echo == $m non-slow; taskset -c 15-17 $PS -n 2 -q -m "not slow" $T/$m > scratch/builder4/45-$m.log 2>&1; tail -1 scratch/builder4/45-$m.log; echo "non-NIE E lines:"; grep -hE "^E  " scratch/builder4/45-$m.log | grep -v NotImplementedError | sort | uniq -c | head -3; echo -n "NIE: "; grep -c "^E .*NotImplementedError" scratch/builder4/45-$m.log; done
echo ALLDONE
