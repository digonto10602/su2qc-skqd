#!/usr/bin/env bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
PS=$PWD/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe; T=$PWD/tests/acceptance
echo == unit; taskset -c 15-17 $PS -n 2 -q $PWD/tests/unit 2>&1 | tail -1
echo == m2 non-slow; taskset -c 15-17 $PS -n 2 -q -m "not slow" $T/m2 2>&1 | tail -1
echo == m4 non-slow; taskset -c 15-17 $PS -n 2 -q -m "not slow" $T/m4 2>&1 | tail -1
echo == m5 ids full; taskset -c 15-17 $PS -n 2 -q $T/m5/test_skqd.py -k "U1 or U2 or T1 or T2" 2>&1 | tail -1
taskset -c 15-17 $PS -n 2 -q $T/m5/test_decoder_sector.py 2>&1 | tail -1
for m in m5 m7; do echo == $m non-slow; taskset -c 15-17 $PS -n 2 -q -m "not slow" $T/$m > scratch/builder5/reg52-$m.log 2>&1; tail -1 scratch/builder5/reg52-$m.log; echo "non-NIE E lines:"; grep -hE "^E  " scratch/builder5/reg52-$m.log | grep -v NotImplementedError | sort | uniq -c | head -3; echo -n "NIE: "; grep -c "^E .*NotImplementedError" scratch/builder5/reg52-$m.log; done
echo ALLDONE
