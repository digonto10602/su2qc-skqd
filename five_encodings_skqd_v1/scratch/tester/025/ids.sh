source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/021/env.sh
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
L=scratch/tester/025
time $PT -q -p no:cacheprovider $R/tests/acceptance/m4/test_compressed.py -m "slow or not slow" -k "(lsh and (C1 or C2 or C3)) or A3 or (spinnet and (C1 or C2 or C3 or A2)) or (twelve and (C1 or C2 or C3 or A1)) or F2 or F1" > $L/m4_ids.log 2>&1
echo ids done > $L/ids.done
$PT -q -p no:cacheprovider $R/tests/acceptance/m1 > $L/m1.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m2 > $L/m2.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m3 > $L/m3.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m3 -m slow -k lsh > $L/m3_slow_lsh.log 2>&1
$PT -q -p no:cacheprovider $R/tests/unit > $L/unit.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m4 > $L/m4.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m5 > $L/m5.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m7 > $L/m7.log 2>&1
echo done > $L/regress.done
