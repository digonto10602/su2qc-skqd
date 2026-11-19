# fenc_proto5 -- planner's throw-away implementation for prompts/005 (NOT production code)

An overlay on the production package (same mechanism as `../fenc_proto4`): `fenc/__init__.py` and `fenc/compress/__init__.py`
append the production folders to their `__path__`, so every module not overridden here is the committed production module.
Added, prototype quality, used once to check that the locked tests of `tests/acceptance/m8` can pass:

- `fenc/angles.py`: the angle points of plan 005 section 3.1, T(1e-6) of terms and steps at a point, the source label of a circuit
- `fenc/compress/rerank.py`: every archive entry rebuilt in a guarded worker with `ctx.baseline` counted; multi-angle key
- `fenc/_p5.py`: `archive.writable`, `archive.lock` installed onto the production `fenc.compress.archive`

Run the locked tests against it with `FENC_SRC=$PWD/scratch/planner/fenc_proto5` (the pytest header then says
"NOT a valid gate run").  Testers and gates must run with `FENC_SRC` unset.
