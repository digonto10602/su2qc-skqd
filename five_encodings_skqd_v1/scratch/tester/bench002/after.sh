#!/usr/bin/env bash
while [ ! -f /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw/quiet.done ]; do sleep 5; done
/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/drive2.sh
echo "second sample set drive2 done" > /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw2/drive2.done
/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/run_dec2.sh
