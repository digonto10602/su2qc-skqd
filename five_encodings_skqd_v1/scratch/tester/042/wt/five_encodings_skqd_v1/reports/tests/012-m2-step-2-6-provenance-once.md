# Tester report 012 -- M2 step 2.6, provenance captured once per run (mode step)

- Date: 2026-11-17
- Git commit: step 2.6 is uncommitted on 7ca13a1f (main-tree master is now cf6bb936, the M2-gate commit of report 010; the four step-2.6 files are still working-tree changes). Files judged: `src/fenc/provenance.py` (new `derive`), `scripts/m2_decoder.py`, `scripts/m1_references.py`, new `tests/unit/test_provenance_once.py`.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md`; STATUS "Known issues" (dirty flag computed per output file).
- Related reports: 007/008 (decoder, where the bug was first seen), 010 (M2 gate, concurrent), 005 (audit-note step 1.5, source of the provenance rules).

## Verdict: PASS

## Commands (all `taskset -c 9-17`, conda env `coding`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset)

```
S=$PWD; PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe          # from five_encodings_skqd_v1/
$PS -n 4 $S/tests/unit                              # 165 passed in 13.2 s
$PS -n 4 -m "not slow" $S/tests/acceptance/m1       # 18 passed in 17.5 s
$PS -n 4 -m "not slow" $S/tests/acceptance/m2       # 43 passed in 12.6 s
# end-to-end in a throwaway worktree (detached HEAD, throwaway commit b48c48cc, never on master):
git worktree add --detach $SP/wt_26 7ca13a1f; cp the 4 files; git -C $SP/wt_26 add <4 files>; git -C $SP/wt_26 commit -m tmp
cd $SP/wt_26/five_encodings_skqd_v1; python scripts/m2_decoder.py & python scripts/m1_references.py    # started together
python scratch/tester/prov_once_012_compare.py $SP                  # compares with 7ca13a1f:results/ (git show)
# negative control: second worktree of the unmodified 7ca13a1f, python scripts/m2_decoder.py
# provenance-error control: PATH with a fake `git` (exit 128), both scripts, in the new-code worktree
git worktree remove --force (both); git worktree prune
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS)
```

## Results

| check | expected | got | tolerance | PASS/FAIL |
|---|---|---|---|---|
| unit tests (`tests/unit`, includes the 3 new `test_provenance_once.py` tests; also holds step-3.2/wrapper tests of other builders) | all green | 165 passed, 0 failed | -- | PASS |
| acceptance m1 non-slow | all green | 18 passed | -- | PASS |
| acceptance m2 non-slow | all green | 43 passed | -- | PASS |
| m2_decoder outputs `git_dirty_study` (clean worktree, new code) | false in 9/9 | false in 9/9 (also `git_dirty_package_src`, `git_dirty_data` false) | exact | PASS |
| m1_references output `git_dirty_study` | false | false (1/1) | exact | PASS |
| one timestamp per run | 1 distinct value over the 9 decoder files | 1 (`2026-11-17T05:11:07Z`); the m1 file has the same second (started together) | exact | PASS |
| `provenance_errors` | empty everywhere | empty in 10/10; decoder status DONE x9, m1 status PASS (7/7 checks) | exact | PASS |
| decoder counts vs committed `7ca13a1f:results/decoder` (all `sectors` fields except `wall_s*`: n_qubits, strings, flips, detected, fractions, random_acceptance, detected_by) | identical | identical in 9/9 | exact | PASS |
| m1 energies / emax / W / dt vs committed `results/models/ks_references.json`, 12 cells | <= 1e-12 | max abs diff 1.03e-13 (ARPACK start vector is unseeded, audit 001 N1); dims equal | 1e-12 | PASS |
| m1 vs stored package references (script's own PASS block) | T1/T2 | 4.17e-14 energies, 2.84e-14 W, 1.1e-16 dt | 1e-10 / 1e-6 / 1e-8 | PASS |
| negative control, UNMODIFIED code in a clean worktree | reproduces the known bug | `git_dirty_study` true in 8/9 files (only the first written, twelve_2x2, false), 4 different timestamps | -- | confirms the test discriminates |
| start-of-run provenance error (fake `git` exit 128) | script FAILS | m2: rc 1, 9/9 files `status: FAIL`, 5 errors listed, dirty flags None; m1: rc 1, summary FAIL, `checks.provenance` false, 5 errors | exact | PASS |
| lock check `git diff --name-only fenc-acceptance-v1 -- tests/acceptance pytest.ini` | prints nothing | nothing | -- | PASS |
| vendor `sha256sum -c SHA256SUMS` | all OK | 287/287 OK, 0 failures | exact | PASS |
| master untouched by me | `git worktree list` has no wt_26*, throwaway commit not on any branch | both worktrees gone; `git branch --contains b48c48cc` empty; master = cf6bb936 (the coordinator's M2-gate commit, not mine) | -- | PASS |

## Review (code, from the diff)

1. Capture before output: m2_decoder.py calls `provenance(...)` as the first statement of `main()`, before `OUT.mkdir` and before any file write; m1_references.py calls it before reading references and before the single write at the end. PASS.
2. `derive`: `copy.deepcopy(prov)`, then replaces only `parameters` and (optionally) `seeds`; everything else (git flags, timestamp, sha256, errors) is kept. The unit test checks the deep copy (mutating the derived `sha256` leaves the original untouched). PASS.
3. No exclusions: `_dirty` still runs plain `git status --porcelain -- <study | src | data>`; no pathspec exclusion for `results/` or any other folder was added. A genuinely dirty start state is carried into every output (unit test `test_a_really_dirty_start_state_is_kept_for_every_output`). PASS.
4. No silent excepts: `grep except` over the three files finds only the pre-existing `OSError` handler in `_git` (it appends to `provenance_errors`) and the `ValueError` path-relativisation fallback. Nothing swallows an error. PASS.
5. FAIL on a start-of-run provenance error: m2 sets `rc = 1 if prov0["provenance_errors"]` and writes `status: FAIL`; m1 passes the errors into `summarise`. Verified by execution (table). PASS.

## Observations (not failures)

- The dirty flag is now the state at the START of a run. Running `m2_decoder.py` then `m1_references.py` back to back in the same tree makes the second script see the first one's rewritten (tracked) results as modifications and report `git_dirty_study: true`. That is truthful, but the results should be regenerated one script per clean committed tree (as for audit 001 N2), or committed between the two runs. In my end-to-end check the two scripts were started in the same second on a clean tree, so both captured clean state before either wrote.
- Existing committed `results/decoder/*.json` still carry `git_dirty_study: true` in 8/9 files (the old bug) and are to be regenerated on a clean tree after the step-2.6 commit (already queued per STATUS).
- The other `test_provenance_once.py` tests monkeypatch `fenc.paths`; they pass in the xdist run and in the whole unit suite (no cross-test leakage seen: 165 green).

Raw numbers: `scratch/tester/prov_once_012.json` (produced by `scratch/tester/prov_once_012_compare.py`, no seed involved: decoder uses SEED 20261116 inside the scripts, m1 is deterministic apart from ARPACK).
