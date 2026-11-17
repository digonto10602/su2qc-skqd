source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/026/env.sh
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
ulimit -v 8000000
( time timeout 1500 taskset -c 16 python scratch/tester/026/phys.py twelve 4 1 1 0 scratch/tester/026/phys_twelve_4.json ) > scratch/tester/026/phys_twelve_4.log 2>&1
echo done > scratch/tester/026/t4.done
