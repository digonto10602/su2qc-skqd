source /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/026/env.sh
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
for e in spinnet lsh twelve; do
  ( time taskset -c 15-17 python scratch/tester/026/phys.py $e 3 all 1 0,1 scratch/tester/026/phys_${e}_3.json ) > scratch/tester/026/phys_${e}_3.log 2>&1
done
echo done > scratch/tester/026/phys23.done
