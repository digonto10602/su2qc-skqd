#!/bin/bash
# usage: run46.sh dir prog task mode  (dir = 043/progs or 045/progs)
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/041/env.sh
export PYTHONPATH=$P/src
cd $P
d=$1; n=$2
tag=$(basename $(dirname $d))_$n
/usr/bin/env timeout ${TMO:-600} taskset -c 12-14 python -m fenc.compress.run_candidate scratch/tester/$d/$n.py --task $3 --$4 --json scratch/tester/046/out/${tag}__$3__$4.json > scratch/tester/046/out/${tag}__$3__$4.txt 2>&1
echo "$tag $3 $4 rc=$?"
grep -E "^valid|^key|Error" scratch/tester/046/out/${tag}__$3__$4.txt | head -3 | cut -c1-260
