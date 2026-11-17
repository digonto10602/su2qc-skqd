# Brief: `lsh-transcoder` -- ideation

Encoding `lsh`; cost key (CX, T(eps), depth, wires), CX first.  Task specification: `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/specs/lsh-transcoder.md`.

## This study's contract (overrides the instructions of your agent definition)

This study is `five_encodings_skqd_v1` and has NO su2plaq oracle, NO Lean files and NO `spec`-based programs.  Where your agent definition names `su2plaq.compress.run_candidate`, `--encoding`, `build(spec)`, `compress/specs/<enc>.md`, `the oracle`, `Lean`, use the following instead.

- **Task**: `lsh-transcoder`.  Specification: `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/specs/lsh-transcoder.md` -- read it first (gate set with costs, `ctx` fields, validity, the cost key).  The problem is given to your program only through `ctx`.
- **Program path** (write exactly one file): `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/lsh-transcoder/<family>/NNN-<slug>.py`; NNN is the next free number of your family folder; never overwrite an existing program (evaluated programs are immutable).  `FAMILY` in the file equals the folder name `<family>`.
- **Program interface**: a module docstring `SUMMARY: <one line>` (+ at most three `DISCOVERY: <line>`), `FAMILY = "..."`, `PARENT = "<NNN of the program you build on>"` or `None`, and `def build(ctx)` returning the Builder `ctx.new_builder()` (`su2plaq.compress.builder.Builder`; gates and `alloc` / `free` as in the spec).  Allowed imports are listed in the spec.
- **Run it** (from `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1`; one thread; seconds per run): `env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m fenc.compress.run_candidate <program.py> --task lsh-transcoder --trial`.  Exit code 0 iff valid; read the reason (`contract`, `build_error`, `timeout`, `gate_set`, `wires`, `skeleton`, `inexact`) and the per-case errors; fix and repeat.  The coordinator runs the full mode and archives; do not run `--full` unless the brief says so.
- **Validity in one sentence**: exact (up to one global phase, error at most the tolerance of the spec) on every local basis state -- and they include every bit pattern a physical state can show on your wires --, at every angle, with the same entangling skeleton and clean ancillas.
- **You may write only**: `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/lsh-transcoder/<family>/`; `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/ideation/`; `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/`.
- **You never write to or edit**: `src/`, `tests/`, `prompts/`, `reports/`, `results/`, `docs/`, `notes/`, `vendor/`, `compress/archive/`, `compress/specs/`, `compress/briefs/`, `the other tasks' programs`, `git (no add, commit, checkout, stash)`, the run-time files of the evaluator, any hook or setting.  If something outside your folders seems to need a change, say so in your return message instead.
- **Orientation**: if `/home/digimonk/Projects/su2qc-skqd/graphify-out/graph.json` exists, orient with `graphify query "<question>"` / `graphify explain "<symbol>"` before reading source files; read raw files only where needed.  Do not read `src/` or `tests/` (the evaluator is ground truth and the spec is the interface); read only the files this brief links.
- **Return** (short): the program path, its `SUMMARY:` line, the last `run_candidate` output (valid or not, reason, error, key), which archive entry you built on and why, what you tried that failed (one line each), your `DISCOVERY:` lines.

## The seed

Program `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/lsh-transcoder/seed/000-general.py` (the production circuit, `ctx.baseline()` re-emitted); evaluation `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/archive/lsh-transcoder/entries/r00-seed-000.json`.
- `r00-seed-000` (family `seed`, parent `None`): valid True, reason `ok`, error 2.57e-14, key (29, 27, 33, 6)

## What to do (ideation mode)

From the specification alone, propose up to five distinct circuit architectures (families) that reduce the cost key; one implementable datapath per family; merge families with the same main datapath.  Write them to `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/ideation/lsh-transcoder.md`: for each family a name `F1`, `F2`, ..., the idea in a few sentences, why it should save CX (and what it costs in T gates).  No program in this mode.

Background (context only, not verified): `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/reports/research/002-skqd-protocol-and-hopping-compression.md` sections c.2 (the targets today) and c.4 (ideas to hand to the proposer).
