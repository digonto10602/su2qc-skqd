source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/021/env.sh
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
L=scratch/tester/023
$PT -q -p no:cacheprovider $R/tests/acceptance/m1 > $L/m1.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m2 > $L/m2.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m3 > $L/m3.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m3 -m slow -k twelve > $L/m3_slow_twelve.log 2>&1
$PT -q -p no:cacheprovider $R/tests/unit > $L/unit.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m4 > $L/m4.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m5 > $L/m5.log 2>&1
$PT -q -p no:cacheprovider $R/tests/acceptance/m7 > $L/m7.log 2>&1
echo done > $L/regress.done
