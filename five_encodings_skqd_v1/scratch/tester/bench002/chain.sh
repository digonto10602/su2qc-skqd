#!/usr/bin/env bash
R=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/run_pt.sh
for i in 2 3; do $R m2_nonslow_$i 4 "not slow" /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/tests/acceptance/m2; done
for i in 1 2 3; do $R m1_nonslow_$i 4 "not slow" /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/tests/acceptance/m1; done
$R m2_slow 2 "slow" /tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1/tests/acceptance/m2
echo DONE > /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw/chain.done
