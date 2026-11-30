# Running twelve_m7_2x4 on quantinuum_helios_1 on a Perlmutter CPU node (by hand)

Engine: workstream D's block engine (`src/d_chunk.py`), selected by `"engine": "block"` in
`cells/twelve_m7_2x4/quantinuum_helios_1/manifest.json`.  Only numpy and scipy are needed; qiskit is never imported.
Bit-for-bit against D's own `d_chunk.run_chunk_to` on the desktop: 2 of 2 chunks identical (`bitcheck/twelve_*`).

| part | chunks | shots | QOS, walltime | predicted CPU node-hours at the assumed 1.5x slowdown |
|---|---|---|---|---|
| `p00` calibration | 133 | 21 004 | debug, 00:30:00 | 0.25 |
| `p01` | 2449 | 392 387 | regular, 06:00:00 | 4.7 |
| `p02` | 1195 | 193 309 | regular, 06:00:00 (ends early) | 2.3 |
| `optional_p01` (the `N_sim` padding) | 1542 | 249 200 | regular, 06:00:00 | 3.0 |

Required = p00 + p01 + p02 (3777 chunks, about 7.3 node-hours); with the optional part about 10.3 node-hours.  These
assume a Perlmutter core is 1.5 times slower than a desktop core; p00 measures the real ratio.
Workers: 128 (one per physical core); D's measured worst-case peak is 3.6 GB per worker, 128 x 3.6 = 461 GB, about
0.9 x 512 GB.

All commands from the repo root of the clone, on a login node:

```bash
cd $SCRATCH/su2qc-skqd && git pull
module load python && conda activate skqd && python -c "import numpy, scipy; print(numpy.__version__, scipy.__version__)"
P=noisy_encodings_skqd_v1/perlmutter/parts/twelve_m7_2x4__quantinuum_helios_1
S=noisy_encodings_skqd_v1/perlmutter/sbatch/noisy_cpu.sbatch
```

1. Calibration (debug QOS; chunks start only if predicted to end 5 min before the walltime):

```bash
sbatch -q debug -t 00:30:00 --export=ALL,PARTS="${P}__p00.json",DEADLINE=slurm-300 $S
```

   When it ends, send `$SCRATCH/noisy_cpu_runs/<jobid>/telemetry.json` to the coordinator.  Check in it:
   `canaries[0].all_identical` (true = bit for bit identical to the desktop), `rate_perlmutter_over_desktop_prediction`
   (the measured slowdown; 1.5 was assumed), `memory.peak_single_process_hwm_bytes`, `chunks.failed` (must be 0).
   If the canary is not identical, stop and report it (statistically equivalent, but not identical).

2. Required chunks (each job also lists the earlier parts: chunks already in `$SCRATCH/noisy_cpu_out` are skipped, so
   anything a previous job left unfinished is picked up):

```bash
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__p00.json ${P}__p01.json" $S
# after it has finished:
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__p00.json ${P}__p01.json ${P}__p02.json" $S
```

   The log line `run_chunks: ... not started; ... complete=True` says whether everything listed is done; exit code
   0 = complete, 2 = some chunks not started (resubmit the same command), 1 = a chunk failed (send the log).

3. Optional padding (only if the coordinator asks for it):

```bash
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__optional_p01.json" $S
```

4. Bring the results back: copy `$SCRATCH/noisy_cpu_runs/*/bundles/*.tar.gz` (one per part per job) to the desktop,
   then on the desktop:

```bash
python noisy_encodings_skqd_v1/scripts/c_merge.py <bundles...>            # dry run: checks only
python noisy_encodings_skqd_v1/scripts/c_merge.py <bundles...> --apply    # copies into results/d/samples/
```

Do not run `p01` and `p02` at the same time against the same `OUT`; one job at a time.  Do not edit D's files
(`src/d_*.py`) between the export and the run: the runner refuses to start on a source-hash mismatch.
