#!/bin/bash
. /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/031/env.sh
T=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe
L=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/031
run() { n=$1; shift; echo "== $n" ; taskset -c 15-17 $T -n 2 "$@" -q -p no:cacheprovider > $L/$n.log 2>&1; echo "$n rc=$?"; tail -3 $L/$n.log; }
run m1 /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance/m1
run unit /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/unit
run m3 /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance/m3
run m4 /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance/m4
