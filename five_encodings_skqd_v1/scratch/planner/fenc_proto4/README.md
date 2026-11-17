# fenc_proto4 -- planner's throw-away implementation for prompts/004 (NOT production code)

An overlay on the production package (same mechanism as `../fenc_proto3`): `fenc/__init__.py` appends `src/fenc` to its
`__path__`, so every module not overridden here is the committed production module.  Added, prototype quality, used once
to check that the locked tests added by plan 004 can pass:

- `fenc/_p4.py`: `verify.pattern_cover`, `verify.data_patterns` (installed onto the production `fenc.verify`), and
  variant "m7" = variant "compressed" with `meta["m7"] = None` (the loop has not run: nothing adopted)
- `fenc/compress/`: evaluator of plan 003 (copied from `fenc_proto3`) with the plan-004 changes: full mode runs the
  embedded lattice terms on `verify.pattern_cover` and records them under the key `lattice`

Run the locked tests against it with `FENC_SRC=$PWD/scratch/planner/fenc_proto4` (the pytest header then says
"NOT a valid gate run").  Testers and gates must run with `FENC_SRC` unset.
