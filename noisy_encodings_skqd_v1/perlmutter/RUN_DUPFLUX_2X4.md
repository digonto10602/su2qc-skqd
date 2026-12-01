# Running the 2x4 duplicated-flux cells on a Perlmutter CPU node (by hand)

Workstream E, owner decision 2026-12-01 ("option C").  Three (cell, device) pairs, A's sparse trajectory engine
(`src/a_chunk.py`, engine `fast`), the shots of `results/plan/shot_plan_e.json` (A's rule):

| pair | circuits | chunks | shots | predicted CPU node-hours (128 workers, 2.9x) |
|---|---|---|---|---|
| `dupflux_classA_v2_2x4` on `quantinuum_h2_2` | 75 | 1636 x 329 shots | 521 200 | 1.34 |
| `dupflux_classB_v2_2x4` on `quantinuum_h2_2` | 75 | 279 x 764 shots | 177 200 | 0.17 |
| `dupflux_classB_v2_2x4` on `quantinuum_helios_1` | 75 | 465 x 668 shots | 295 800 | 0.32 |
| total (one 6-h job) | | 2380 | 994 200 | 1.82 (upper estimate 9.2, see the note) |

Numbers from `parts/dupflux_2x4_jobs.json` (written by `scripts/e_parts.py make`).  Note on the estimate: the desktop
timing was measured on cores shared with another workstream and re-based to A's production desktop speed with a
measured factor of 5.0 (per shot) and 5.2 (start-up); without that re-basing it would be 9.2 node-hours.  The 2.9x
Perlmutter/desktop factor was measured for D's block engine (job 62320235), not yet for A's engine.  The runner
measures its own rate after 3 chunks and never starts a chunk it predicts to end after the walltime; anything left
over runs in the follow-up job (step 3).

Why a separate runner: the duplicated-flux circuits contain one-qubit `unitary` gates with complex 2x2 matrices,
which the exported-circuit format v1 of `cpu_chunk.py` cannot hold.  These cells are exported in format v2
(`e_format.py`) and must be run with `e_run_chunks.py` (= `run_chunks.py` with the v2 decoder installed), via
`sbatch/dupflux_cpu.sbatch`.  The plain `run_chunks.py` stops on a v2 file with `KeyError: 'ir'`; nothing is
mis-read.  Bit for bit against A's own sampler on the desktop: 4 of 4 identical (`bitcheck/dupflux_*`: three canaries,
one each pair, and one production-seed chunk; qiskit, fenc and c2x4 imports blocked on the runner side).

## 0. Before the run (desktop, owner)

Commit and push the files listed in `perlmutter/commit_dupflux_2x4.txt` (175 lines, about 55 MB, almost all of it the
150 exported circuits).  A's engine files `src/a_chunk.py`, `src/a_common.py`, `src/a_engine.py` are untracked today
and must be committed exactly as they are now: their sha256 is in every manifest and the runner refuses to start on
a mismatch.  If A has changed any of them before you commit, re-run on the desktop
`python scripts/e_export.py dupflux_classA_v2_2x4 quantinuum_h2_2`,
`python scripts/e_export.py dupflux_classB_v2_2x4 quantinuum_h2_2 quantinuum_helios_1` and `python scripts/e_parts.py make`.

## 1. Pull and check (Perlmutter login node)

```bash
cd $SCRATCH/su2qc-skqd && git pull
module load python && conda activate skqd && python -c "import numpy, scipy; print(numpy.__version__, scipy.__version__)"
P=noisy_encodings_skqd_v1/perlmutter/parts
S=noisy_encodings_skqd_v1/perlmutter/sbatch/dupflux_cpu.sbatch
PARTS_E="$P/dupflux_classA_v2_2x4__quantinuum_h2_2__p01.json $P/dupflux_classB_v2_2x4__quantinuum_h2_2__p01.json $P/dupflux_classB_v2_2x4__quantinuum_helios_1__p01.json"
OUT_E=$SCRATCH/noisy_cpu_out_dupflux        # its own output tree: never shared with the twelve jobs
```

## 2. Submit behind the twelve jobs

`afterany` = start only after the named job has ended, whatever its outcome.  `TW` is the newest twelve job
(`noisy-cpu`) that is queued or running; if none is, the job is submitted without a dependency.

```bash
TW=$(squeue -h -u $USER -n noisy-cpu -o %i | sort -n | tail -1); echo "last twelve job: ${TW:-none}"
J1=$(sbatch --parsable ${TW:+-d afterany:$TW} -t 06:00:00 --export=ALL,PARTS="$PARTS_E",OUT="$OUT_E" $S); echo "dupflux job $J1"
```

If you submit more twelve jobs later, chain them behind `$J1` the same way (`-d afterany:$J1`) so the two cells never
share the node allocation at once (they write to different trees, so this is about queue order, not correctness).

## 3. Follow-up job, only if the first one did not finish everything

`afternotok` = start only if `$J1` ended with a non-zero exit code (2 = chunks left because of the walltime, 1 = a
chunk failed).  Same command; every chunk already in `$OUT_E` is skipped.

```bash
J2=$(sbatch --parsable -d afternotok:$J1 -t 06:00:00 --export=ALL,PARTS="$PARTS_E",OUT="$OUT_E" $S); echo "follow-up $J2"
```

If `$J1` exits 0, Slurm never starts `$J2` (it stays pending with reason `DependencyNeverSatisfied`; cancel it with
`scancel $J2`).  Repeat this step after `$J2` if its log still says incomplete.

## 4. Watch progress

```bash
squeue -u $USER -o "%.10i %.12j %.8T %.10M %.10L %R"
tail -f dupflux-cpu-$J1.out                     # one line per finished chunk: wall s, predicted s, rate, running rate
find $OUT_E -name 'c*.npz' -not -path '*/canary/*' | wc -l          # done chunks, of 2380
python -c "import json,sys; t=json.load(open(sys.argv[1])); print(t['final'], t['stop_reason'], t['chunks'], t['rate_perlmutter_over_desktop_prediction'], [c['all_identical'] for c in t['canaries']])" $SCRATCH/noisy_cpu_runs/$J1/telemetry.json
```

Things to check in the log or the telemetry (rewritten every 60 s, so it exists even if the job is killed):

- the three canary lines `arrays identical to the desktop: True`.  `False` does not stop the job; it means
  Perlmutter's numpy rounds differently in the last bit, so results are statistically equivalent but not identical.
  Report it, do not hide it.
- `chunks.failed` = 0;
- `rate_perlmutter_over_desktop_prediction` (2.9 assumed; this is the first measurement for A's engine);
- the exit line `run_chunks exit code` (0 complete, 2 incomplete, 1 failures; send the log for 1).

## 5. Bring the results back

```bash
# Perlmutter: the whole production tree (canary sub-folders left out; the merge would reject them anyway)
tar czf $SCRATCH/dupflux_2x4_out.tar.gz -C $OUT_E --exclude=canary dupflux_classA_v2_2x4 dupflux_classB_v2_2x4
ls -l $SCRATCH/dupflux_2x4_out.tar.gz $SCRATCH/noisy_cpu_runs/$J1/telemetry.json
```

```bash
# desktop, from the repo root
scp <nersc-user>@perlmutter.nersc.gov:<the $SCRATCH path>/dupflux_2x4_out.tar.gz .
scp <nersc-user>@perlmutter.nersc.gov:<the $SCRATCH path>/noisy_cpu_runs/<J1>/telemetry.json noisy_encodings_skqd_v1/results/e/perlmutter_telemetry_<J1>.json
python noisy_encodings_skqd_v1/scripts/c_merge.py dupflux_2x4_out.tar.gz            # dry run: checks only
python noisy_encodings_skqd_v1/scripts/c_merge.py dupflux_2x4_out.tar.gz --apply    # -> results/campaign/samples/
```

`c_merge.py` (unchanged) checks every chunk: arrays complete, seed = A's rule, noise-spec sha256 = the desktop's,
production tag, start and shots = the manifest's chunk plan; a chunk already present must be byte-identical.  It was
dry-run on the desktop's bit-check outputs: it rejected the 5-shot test chunk (rule M6) and the canary (rule M4), as
designed.

Do not edit `src/a_chunk.py`, `src/a_common.py`, `src/a_engine.py`, `perlmutter/e_format.py` or the exported cells
between the export and the run.
