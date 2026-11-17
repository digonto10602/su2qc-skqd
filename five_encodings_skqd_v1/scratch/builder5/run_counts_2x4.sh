#!/usr/bin/env bash
cd /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
export PATH=/home/digimonk/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
O=scratch/builder5/counts_2x4_out
taskset -c 15-17 python scratch/builder4/peakrun.py python scripts/m3_counts.py --enc spinnet --lattice 4 --what both --out $O > scratch/builder5/m3_spinnet4.log 2>&1
tail -2 scratch/builder5/m3_spinnet4.log
taskset -c 15-17 python scratch/builder4/peakrun.py python scripts/m4_counts.py --only spinnet,4 --what all --out $O --general-dir $O/counts > scratch/builder5/m4_spinnet4.log 2>&1
tail -2 scratch/builder5/m4_spinnet4.log
echo COUNTSDONE
