# Running twelve_m7_2x4 on quantinuum_helios_1 on a Perlmutter CPU node (by hand)

Engine: workstream D's block engine (`src/d_chunk.py`), selected by `"engine": "block"` in
`cells/twelve_m7_2x4/quantinuum_helios_1/manifest.json`.  Only numpy and scipy are needed; qiskit is never imported.
Bit-for-bit against D's own `d_chunk.run_chunk_to` on the desktop: 2 of 2 chunks identical (`bitcheck/twelve_*`).

## What the calibration job showed (job 62320235, p00, debug QOS, 30:00)

Slurm killed it at the time limit, before any telemetry was written.  From the chunk files on Perlmutter
(coordinator, 2026-11-30): the canary is bit for bit identical (all 7 arrays); 111 of the 133 p00 chunks finished, 22
were in flight; the slowdown per chunk, (init + simulate) / predicted desktop seconds, has median 2.74, p10 2.06, p90
2.91, max 3.28; sacct: about 114 cores busy on average, step MaxRSS 143 GB of 488 GB.  Nothing hung and memory was
not the limit: the 1.5x prior was too low and chunks in flight overran the walltime.

## Parts (re-made with `c_parts.py make-d --refill`, slowdown prior 2.9 = the measured p90)

Each job holds at most 80 % of 128 x (6 h - 15 min) at 2.9x, i.e. 5710 predicted desktop seconds per worker.  `p00`
is kept as it ran; all 133 of its chunks are at the front of `p01` (the 111 finished ones are skipped because their
files exist, the 22 unfinished ones run).  Longest chunk: about 1750 s at 2.9x.

| part | chunks | shots | QOS, walltime | predicted CPU node-hours at 2.9x, 128 workers |
|---|---|---|---|---|
| `p01` (incl. the 133 p00 chunks) | 1188 | 188 193 | regular, 06:00:00 | 4.38 |
| `p02` | 1165 | 187 913 | regular, 06:00:00 | 4.37 |
| `p03` | 1161 | 188 042 | regular, 06:00:00 | 4.37 |
| `p04` | 263 | 42 552 | regular, 06:00:00 (ends after about 1 h) | 0.99 |
| `optional_p01` (the `N_sim` padding) | 1159 | 186 919 | regular, 06:00:00 | 4.34 |
| `optional_p02` | 383 | 62 281 | regular, 06:00:00 | 1.45 |

Required: 4 jobs, 14.1 node-hours predicted (an upper bound: it counts the 111 finished p00 chunks, about 0.4
node-hours).  Optional: 2 jobs, 5.8 node-hours.  Numbers from `parts/twelve_m7_2x4__quantinuum_helios_1__summary.json`.

All commands from the repo root of the clone, on a login node:

```bash
cd $SCRATCH/su2qc-skqd && git pull
module load python && conda activate skqd && python -c "import numpy, scipy; print(numpy.__version__, scipy.__version__)"
P=noisy_encodings_skqd_v1/perlmutter/parts/twelve_m7_2x4__quantinuum_helios_1
S=noisy_encodings_skqd_v1/perlmutter/sbatch/noisy_cpu.sbatch
```

1. Required chunks, one job at a time, each listing the earlier parts too (chunks already in
   `$SCRATCH/noisy_cpu_out` are skipped, so anything a previous job left unfinished is picked up):

```bash
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__p01.json" $S
# after it has finished:
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__p01.json ${P}__p02.json" $S
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__p01.json ${P}__p02.json ${P}__p03.json" $S
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__p01.json ${P}__p02.json ${P}__p03.json ${P}__p04.json" $S
```

   Defaults: DEADLINE=slurm-600 (no chunk starts unless predicted to end 10 min before the walltime, at the measured
   rate x 1.25), HARD_STOP = deadline + 5 min (the runner stops the pool itself, before Slurm does).  Chunks start
   longest first, so the last ones to start are the shortest.

   The job log (`slurm-<jobid>.out`) prints, unbuffered: a start line (job, node, QOS, time left, DEADLINE and
   HARD_STOP resolved to seconds), a line after the code-hash verify, after the pool start, and one line per finished
   chunk (wall s, predicted desktop s, rate = wall / predicted, running rate, worker peak RSS).
   `$SCRATCH/noisy_cpu_runs/<jobid>/telemetry.json` is rewritten every 60 s, so it exists even if the job is killed;
   `"final": true` marks the last write, `stop_reason` says why it ended (`complete`, `hard_stop`, `signal SIGTERM`,
   ...), `killed` lists chunks stopped mid-run (no file is written for them; the next job reruns them).
   Exit code 0 = complete, 2 = some chunks not started or killed (resubmit the same command), 1 = a chunk failed
   (send the log).  Check `chunks.failed` = 0 and `rate_perlmutter_over_desktop_prediction` (2.9 assumed).

2. Optional padding (only if the coordinator asks for it):

```bash
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__optional_p01.json" $S
sbatch -t 06:00:00 --export=ALL,PARTS="${P}__optional_p01.json ${P}__optional_p02.json" $S
```

3. Experiment, not required: hyper-threading.  `WORKERS=256` runs two workers per physical core (the parts allow up
   to 256; memory by job 62320235's measurement is about 2 x 143 = 290 GB of 488 GB).  Worth one job only if it
   raises throughput: compare chunks per hour (or predicted desktop s finished per wall hour) with a 128-worker job;
   the per-chunk rate will roughly double, so it pays only if it less than doubles.  Same command with
   `--export=ALL,WORKERS=256,PARTS=...`.

4. Bring the results back.  A job's bundle (`$SCRATCH/noisy_cpu_runs/<jobid>/bundles/*.tar.gz`) holds only the
   chunks that job made, and job 62320235 wrote none, so its 111 finished p00 chunks are in no bundle.  Transfer the
   whole production tree once instead (the canary sub-folder is left out; c_merge would reject it as a tag chunk):

```bash
tar czf $SCRATCH/twelve_helios_out.tar.gz -C $SCRATCH/noisy_cpu_out --exclude=canary twelve_m7_2x4/quantinuum_helios_1
```

   then on the desktop (a bundle, a tarball and a directory are all accepted; a chunk already merged is checked for
   byte identity and skipped):

```bash
python noisy_encodings_skqd_v1/scripts/c_merge.py twelve_helios_out.tar.gz            # dry run: checks only
python noisy_encodings_skqd_v1/scripts/c_merge.py twelve_helios_out.tar.gz --apply    # copies into results/d/samples/
```

Do not run two jobs at the same time against the same `OUT`.  Do not edit D's files (`src/d_*.py`) between the export
and the run: the runner refuses to start on a source-hash mismatch.  To re-pack after a further measurement:
`python noisy_encodings_skqd_v1/scripts/c_parts.py make-d twelve_m7_2x4 quantinuum_helios_1 --refill --slowdown <x>
[--done <file of 'cid chunk' lines already finished>]` on the desktop, then commit the parts.
