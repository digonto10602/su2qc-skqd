#!/bin/bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
for e in r02-F4-002 r02-F2-002 r02-F1-002 r02-F3-002; do
  CORE=13 scratch/tester/050/run1.sh scratch/tester/050/check23b.py compress/archive/spinnet-hop/entries/$e.json > scratch/tester/050/check23_$e.log 2>&1
done
