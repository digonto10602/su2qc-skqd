# fenc_proto3 -- planner's throw-away implementation for prompts/003 (NOT production code)

An overlay on the production package: `fenc/__init__.py` appends `src/fenc` to its `__path__`, so every module that is
not overridden here is the committed production module.  Overridden / added (prototype quality, used once to check that
the locked tests of `tests/acceptance/m4`, `m5`, `m7` can pass and to fix shot grids and tolerances):

- `fenc/_m4.py` + `fenc/terms_overlay/archive.py`: variant "compressed" of the three encodings (plan 003 M4)
- `fenc/skqd_run.py`: sample / subspace / solve / run_cell (plan 003 M5)
- `fenc/_m5_decoder.py`: `decoder_stats.single_flip(..., sector_known=False)`
- `fenc/compress/`: evaluator of the hopping-compression loop (plan 003 M7)

Run the locked tests against it with `FENC_SRC=$PWD/scratch/planner/fenc_proto3` (the pytest header then says
"NOT a valid gate run").  Testers and gates must run with `FENC_SRC` unset.
