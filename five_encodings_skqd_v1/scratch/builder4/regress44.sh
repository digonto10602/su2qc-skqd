#!/usr/bin/env bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
PS=$PWD/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe; T=$PWD/tests/acceptance
for m in m1 m2 m3; do echo == $m; taskset -c 15-17 $PS -n 2 -q -m "not slow" $T/$m 2>&1 | tail -1; done
echo == m3 lsh slow; taskset -c 15-17 $PS -n 2 -q -m slow -k lsh $T/m3 2>&1 | tail -1
echo == unit; taskset -c 15-17 $PS -n 2 -q $PWD/tests/unit 2>&1 | tail -1
echo == 4.1-4.4 ids; taskset -c 15-17 $PS -n 2 -q "$T/m4/test_compressed.py" -k "((twelve or spinnet or lsh) and (C1 or C2 or C3 or A1 or A2 or A3)) or F2_plaquette or F1_archive" 2>&1 | tail -2
echo == H; taskset -c 15-17 $PS -q $T/m4/test_helper_selfcheck.py 2>&1 | tail -1
for m in m4 m5 m7; do echo == $m non-slow; taskset -c 15-17 $PS -n 2 -q -m "not slow" $T/$m > scratch/builder4/44-$m.log 2>&1; tail -1 scratch/builder4/44-$m.log; echo "non-NIE E lines:"; grep -hE "^E  " scratch/builder4/44-$m.log | grep -v NotImplementedError | sort | uniq -c | head -3; echo -n "NIE: "; grep -c "^E .*NotImplementedError" scratch/builder4/44-$m.log; done
echo ALLDONE
