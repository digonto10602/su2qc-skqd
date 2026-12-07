#!/bin/bash
# Workstream H (noisy_encodings_skqd_v1), step H6: the noisy VQE cells h_vqe_* on ONE Perlmutter CPU node.
# PROPOSED by scripts/h_perlmutter.py; the coordinator copies it to noisy_encodings_skqd_v1/perlmutter/sbatch/h_vqe_cpu.sbatch
# and the owner adds its sha256 to ALLOWED_SBATCH_SHA256 in ~/skqd-auto/config.
# Same body as noisy_cpu.sbatch except this header and: the runner is scripts/h_run_chunks.py (run_chunks.py with the H
# chunk unit src/h_chunk.py patched in for cells h_vqe_*), job name h-vqe-cpu, log h-vqe-cpu-<jobid>.out.
#SBATCH -A m4135
#SBATCH -C cpu
#SBATCH -q regular
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 256
#SBATCH --exclusive
#SBATCH -t 03:00:00
#SBATCH -J h-vqe-cpu
#SBATCH -o h-vqe-cpu-%j.out
set -uo pipefail
module load python
conda activate "${CONDA_ENV:-skqd}"          # numpy + scipy are enough; qiskit is never imported by the runner
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONUNBUFFERED=1
export SLURM_CPU_BIND=cores OMP_PROC_BIND=spread OMP_PLACES=threads

: "${PARTS:?set PARTS to one or more part files (globs allowed)}"
OUT="${OUT:-$SCRATCH/h_vqe_out}"
RUNDIR="${RUNDIR:-$SCRATCH/noisy_cpu_runs/$SLURM_JOB_ID}"
WORKERS="${WORKERS:-128}"                    # physical cores
DEADLINE="${DEADLINE:-slurm-600}"            # start no chunk predicted to end later than walltime - 600 s
HARD_STOP="${HARD_STOP:-}"                    # abandon in-flight chunks then (default: half the DEADLINE margin)
mkdir -p "$OUT" "$RUNDIR"
echo "[h_vqe_cpu.sbatch $(date -u +%FT%TZ)] job $SLURM_JOB_ID on $(hostname), qos ${SLURM_JOB_QOS:-?}, cpus ${SLURM_CPUS_PER_TASK:-?}," \
     "time left $(squeue -h -j "$SLURM_JOB_ID" -o %L 2>/dev/null || echo '?'), workers $WORKERS, DEADLINE $DEADLINE," \
     "HARD_STOP ${HARD_STOP:-default}, OUT $OUT, RUNDIR $RUNDIR, PARTS $PARTS, commit $(git rev-parse --short HEAD 2>/dev/null || echo '?')"
python -c "import numpy, scipy; print('numpy', numpy.__version__, 'scipy', scipy.__version__)"
# shellcheck disable=SC2086
srun --cpus-per-task="${SLURM_CPUS_PER_TASK:-256}" python -u noisy_encodings_skqd_v1/scripts/h_run_chunks.py $PARTS \
  --out "$OUT" --workers "$WORKERS" --deadline-s "$DEADLINE" ${HARD_STOP:+--hard-stop-s "$HARD_STOP"} \
  --telemetry "$RUNDIR/telemetry.json" --bundle-dir "$RUNDIR/bundles" --run-label "$SLURM_JOB_ID"
RC=$?
echo "h_run_chunks exit code $RC (0 complete, 2 incomplete without failures, 1 failures); outputs:"
echo "  telemetry $RUNDIR/telemetry.json"
echo "  bundles   $RUNDIR/bundles/*.tar.gz"
exit $RC
