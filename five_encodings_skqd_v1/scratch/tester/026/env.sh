export PATH=$HOME/miniforge3/envs/coding/bin:$PATH
unset FENC_SRC
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
PT="taskset -c 15-17 $R/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2"
