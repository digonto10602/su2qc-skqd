#!/bin/bash
cd /home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 13-14 timeout 1800 /home/digimonk/miniforge3/envs/coding/bin/python -c "
import sys,resource; sys.argv=['hc_selftest.py','c0probe','--jobs','2','--cores','13','14']
sys.path.insert(0,'scripts'); import hc_selftest as T; rc=T.main(sys.argv[1:])
print('peak rss self MiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, 'children', resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024)"
echo "EXIT $?"
