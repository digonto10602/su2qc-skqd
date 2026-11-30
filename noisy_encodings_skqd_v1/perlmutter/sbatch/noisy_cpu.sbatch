#!/bin/bash
# Workstream C (noisy_encodings_skqd_v1): run work-unit files on ONE Perlmutter CPU node, by hand (no CI).
# Submit from the repo root of a clone on $SCRATCH that holds the commit with the exported cells:
#
#   cd $SCRATCH/su2qc-skqd && git pull
#   # calibration first (RUNBOOK: reduced-size first run), 30 min in the debug QOS:
#   sbatch -q debug -t 00:30:00 --export=ALL,PARTS="noisy_encodings_skqd_v1/perlmutter/parts/lsh_m7_2x4__quantinuum_h2_2__p00.json" \
#          noisy_encodings_skqd_v1/perlmutter/sbatch/noisy_cpu.sbatch
#   # then the rest of a cell, e.g. lsh 2x4 on H2-2 (about 3-6 node-hours, see the summary JSON):
#   sbatch -t 06:00:00 --export=ALL,PARTS="noisy_encodings_skqd_v1/perlmutter/parts/lsh_m7_2x4__quantinuum_h2_2__p*.json" \
#          noisy_encodings_skqd_v1/perlmutter/sbatch/noisy_cpu.sbatch
#
# The run is resumable chunk by chunk: re-submitting the same PARTS skips every chunk already written to OUT, so a
# job that hits its walltime (or a preempt-QOS job that is preempted: -q preempt, charge factor lower) loses at most
# the chunks in flight.  Chunks are started only while they are predicted to end DEADLINE before the walltime
# (default slurm-600 = 10 min).  A part's max_workers caps WORKERS (memory).
#SBATCH -A m4135
#SBATCH -C cpu
#SBATCH -q regular
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 256
#SBATCH --exclusive
#SBATCH -t 06:00:00
#SBATCH -J noisy-cpu
#SBATCH -o noisy-cpu-%j.out
set -uo pipefail
module load python
conda activate "${CONDA_ENV:-skqd}"          # numpy + scipy are enough; qiskit is never imported by the runner
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONUNBUFFERED=1
export SLURM_CPU_BIND=cores OMP_PROC_BIND=spread OMP_PLACES=threads

: "${PARTS:?set PARTS to one or more part files (globs allowed)}"
OUT="${OUT:-$SCRATCH/noisy_cpu_out}"
RUNDIR="${RUNDIR:-$SCRATCH/noisy_cpu_runs/$SLURM_JOB_ID}"
WORKERS="${WORKERS:-128}"                    # physical cores; WORKERS=256 is the hyper-threading test
DEADLINE="${DEADLINE:-slurm-600}"            # start no chunk predicted to end later than walltime - 600 s
HARD_STOP="${HARD_STOP:-}"                    # abandon in-flight chunks then (default: half the DEADLINE margin)
mkdir -p "$OUT" "$RUNDIR"
echo "[noisy_cpu.sbatch $(date -u +%FT%TZ)] job $SLURM_JOB_ID on $(hostname), qos ${SLURM_JOB_QOS:-?}, cpus ${SLURM_CPUS_PER_TASK:-?}," \
     "time left $(squeue -h -j "$SLURM_JOB_ID" -o %L 2>/dev/null || echo '?'), workers $WORKERS, DEADLINE $DEADLINE," \
     "HARD_STOP ${HARD_STOP:-default}, OUT $OUT, RUNDIR $RUNDIR, PARTS $PARTS, commit $(git rev-parse --short HEAD 2>/dev/null || echo '?')"
python -c "import numpy, scipy; print('numpy', numpy.__version__, 'scipy', scipy.__version__)"
# shellcheck disable=SC2086
srun --cpus-per-task="${SLURM_CPUS_PER_TASK:-256}" python -u noisy_encodings_skqd_v1/perlmutter/run_chunks.py $PARTS \
  --out "$OUT" --workers "$WORKERS" --deadline-s "$DEADLINE" ${HARD_STOP:+--hard-stop-s "$HARD_STOP"} \
  --telemetry "$RUNDIR/telemetry.json" --bundle-dir "$RUNDIR/bundles" --run-label "$SLURM_JOB_ID"
RC=$?
echo "run_chunks exit code $RC (0 complete, 2 incomplete without failures, 1 failures); outputs:"
echo "  telemetry $RUNDIR/telemetry.json"
echo "  bundles   $RUNDIR/bundles/*.tar.gz  (copy these to the desktop; scripts/c_merge.py reads them)"
exit $RC
