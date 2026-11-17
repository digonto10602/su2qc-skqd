#!/bin/bash
# usage: run1.sh prog task mode
source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/041/env.sh
export PYTHONPATH=$P/src
cd $P
timeout ${TMO:-300} taskset -c 12-14 python -m fenc.compress.run_candidate scratch/tester/043/progs/$1.py --task $2 --$3 --json scratch/tester/043/out/$1__$2__$3.json > scratch/tester/043/out/$1__$2__$3.txt 2>&1
echo "$1 $2 $3 rc=$?" 
head -3 scratch/tester/043/out/$1__$2__$3.txt | cut -c1-260
