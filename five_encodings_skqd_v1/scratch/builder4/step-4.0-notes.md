# Builder note -- step 4.0 (plan 003), 2026-11-17

Files created: src/fenc/terms/archive.py (entry, program_circuit stubs); src/fenc/compress/{__init__,tasks,evaluate,archive,brief,spec,run_candidate}.py
(tasks.TASKS constant, tasks.get / evaluate_program / each module's main() raise NotImplementedError).
Files changed: src/fenc/params.py (SHOTS 9 values, VARIANTS + "m7", ARCHIVE); src/fenc/skqd_run.py (circuit_rng, sample, subspace, solve, run_cell(..., m=None, keep=False)
all stubs); src/fenc/decoder_stats.py (single_flip(..., sector_known=True); False raises NotImplementedError before any work; True path untouched);
src/fenc/terms/twelve.py (plaquette_archive stub). Variant "m7" already raises NotImplementedError through the existing `variant != "general"` guards
(twelve/spinnet/lsh build_term, lsh build_step); no edit needed.
Env: PATH=~/miniforge3/envs/coding/bin, FENC_SRC unset, taskset -c 15-17, 1 thread, tools/pytest-safe -n 2, absolute paths.
Logs: scratch/builder4/{m4,m5,m7}.log.
Results: collect 450 / 118 slow, no errors; non-slow failures m4 49, m5 48, m7 79, all NotImplementedError; H1-H3 4 passed; m1 26, m2 43, m3 80, unit 251 passed.
