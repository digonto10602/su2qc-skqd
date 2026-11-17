#!/usr/bin/env bash
while [ ! -f /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw/watch.stop ]; do
  echo "$(date +%H:%M:%S) $(python3 /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/busy9_17.py 4)" >> /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw/busy.log
done
