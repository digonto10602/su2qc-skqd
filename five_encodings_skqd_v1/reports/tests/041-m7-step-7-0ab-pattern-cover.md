# Tester report 041 — M7 steps 7.0a and 7.0b (pattern-complete cover, stubs of the evaluator)

- Date: 2026-11-17  Mode: `step`  Tester: Sonnet 5.5
- Git: HEAD `32c29dff` (tag `fenc-acceptance-v3`) **plus uncommitted builder changes** (`src/fenc/verify.py`, `src/fenc/compress/tasks.py`, `src/fenc/compress/evaluate.py`, new `tests/unit/test_verify_pattern_cover.py` (45), `tests/unit/test_compress_stubs.py` (16))
- Prompt in force: `prompts/004-m7-pattern-complete-cover-evaluator-amendment.md` (amends 003), rows 7.0a and 7.0b of its §5
- Related: `reports/research/003-pattern-complete-covers.md` (R003), `reports/audits/003-m3-m4-gate.md` note N1 (the over-claim "exactness on a label cover is exactness on the sector"), `reports/tests/021-m4-step-4-0-stubs.md`
- Raw numbers: `scratch/tester/041/` (`enum.json`, `neg.json`, `incl.json`, `m7_summary.json`, `m7.xml`, logs, `own_check.py`, `env.sh`)

## Verdict: PASS

## Commands (all from `five_encodings_skqd_v1`, `source scratch/tester/041/env.sh`: conda env `coding`, `taskset -c 12-14`, 1 thread, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset; `$PS` = `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe`, `-c $P/pytest.ini --rootdir $P`, absolute paths, `-n 3`)

```
$PS ... --collect-only -q $P/tests/acceptance            # and with -m slow
$PS ... -n 3 -q $P/tests/acceptance/m7                   # all rows (twice, the second with --junitxml)
$PS ... -n 3 -q $P/tests/acceptance/m3                   # all rows, slow included (test_pattern_cover.py is new)
$PS ... -n 3 -q $P/tests/unit
$PS ... -n 3 -q -m 'not slow' $P/tests/acceptance/m1 | m2 | m4 | m5     # one call each
git diff 32c29dff -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini
git diff --name-only fenc-acceptance-v3 -- $P/tests/acceptance $P/pytest.ini ; git ls-files --others --exclude-standard -- $P/tests/acceptance   # plan 004 §10 lock check (replaces acceptance-check)
PYTHONPATH=src python scratch/tester/041/own_check.py {incl|enum|neg}
```

## 1. Done-checks of plan 004 §5, rows 7.0a / 7.0b

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| acceptance collection | 686 tests, 219 slow | 686 collected; `-m slow` 219/686 | exact | PASS |
| `m7` green ids | exactly E0b, V1 ×9 (3 slow), V2, V3 ×8 (3 slow) = 19 | 19 passed: `test_M7_E0b_unknown_task_id_is_a_value_error`; `V1[{2,3,4}-{twelve,spinnet,lsh}]` (9); `V2_arguments`; `V3[spinnet-3-2, lsh-3-3, lsh-2-0, twelve-3-5, twelve-2-2, lsh-4-5, spinnet-4-3, twelve-4-3]` (8); the 2x4 rows (3 V1 + 3 V3) are the slow ones | exact | PASS |
| every other `m7` failure | `NotImplementedError` only | 224 failed, all 224 `NotImplementedError` (junit parse of `m7.xml`, last `E` line of every traceback); 0 `AttributeError`, 0 other kind. Totals 243 = 19 + 224 | exact | PASS |
| `m3` all rows incl. slow (125 old + 119 new `test_pattern_cover.py`) | 244 passed | 244 passed in 164.65 s | exact | PASS |
| `m1` (not slow) | green | 26 passed (13.6 s) | — | PASS |
| `m2` (not slow) | green | 43 passed (11.5 s) | — | PASS |
| `m4` (not slow) | green | 53 passed (26.6 s) | — | PASS |
| `m5` (not slow) | green | 51 passed (6.3 s) | — | PASS |
| `tests/unit` | all pass | 458 passed in 52.2 s (includes the 61 new tests: 45 + 16) | — | PASS |
| acceptance and `pytest.ini` untouched | empty diff | `git diff 32c29dff -- tests/acceptance pytest.ini` 0 bytes; `git diff --name-only fenc-acceptance-v3 ...` empty; `git ls-files --others` in `tests/acceptance` empty (§10 check, replaces `acceptance-check`) | exact | PASS |
| `verify.local_cover` unchanged | no diff in the function | the only hunks of `git diff -U0 32c29dff -- src/fenc/verify.py` are `@@ -6,3 +6,7 @@` (module docstring) and `@@ -49,0 +54,61 @@` (pure insertion of 61 lines after `local_cover`: `data_patterns`, `_restrict`, `pattern_cover`). AST-extracted source of `local_cover`, `term_error`, `coalesce`, `encode_columns`, `encode_superpositions`, `column_errors`, `step_error` is byte-identical to `32c29dff` | exact | PASS |
| `tasks.get` / `evaluate_program` / `embedded_terms` | unknown id → `ValueError`; bad mode → `ValueError`; known id → `NotImplementedError` | diff read; E0b (locked) green; unit tests `test_compress_stubs.py` green (16) | — | PASS |

7.0b "slow rows included" is satisfied for the locked ids (V1 and V3 2x4 rows pass) and for the new `m3` file. Pending (not failures, later steps): 224 `m7` tests raising `NotImplementedError` (7.1, 7.2, 7.6).

## 2. Independent physics check (own code, `scratch/tester/041/own_check.py`)

The expectation is computed by my own code: own label key, own first-state scan, own occupation key, own pattern extraction from `codec.encode` (bit $i$ of a pattern = qubit `tc.qubits[i]`), own sign-flip circuit (x, ccx ladder, cz). `fenc.verify.pattern_cover` is only the object under test. Terms built with `terms.build_term(enc, Lx, kind, index, 0.3, 4.0)`, sectors $2B\in(0,2)$.

**2a. Completeness, size rule and exact set equality — all terms** (hops and plaquettes, 3 encodings, 2x2 and 2x3: 42 terms, plus 9 `twoBs` variants):

| check | expected | got | result |
|---|---|---|---|
| set of data patterns on `tc.qubits` over the cover states = over all sector codewords | equal | equal for 51/51 rows | PASS |
| cover is ascending, duplicate-free, inside the sectors, ⊇ label cover (own label key) | true | true 51/51 | PASS |
| cover equals my own expected cover as a set (unit: label cover + first state of every missed pattern; `twelve` hop: first state of every occupation key; plaquettes: label cover) | equal | equal 51/51 | PASS |
| size = rule (unit: label + #missed patterns; `twelve`: #occupation keys) | equal | 51/51 | PASS |
| sizes vs. prototype `proto_patterns_2x2_2x3.json` (label, pattern), all 42 terms | equal | 42/42 equal | PASS |

Named rows (hops over a site; sizes label → pattern, data qubits, #patterns shown by the sector): `lsh` 2x2 `hop0`: 50 → 52 (9 q, 46 patterns, 2 missed); `spinnet` 2x3 `hop2`: 152 → 223 (8 q, 156 patterns, 71 missed); `twelve` 2x3 `hop5`: 152 → 217 (9 q, 256 bit-string patterns, 217 occupation keys). `twoBs` variants for these three terms, $(0,)$, $(2,)$, $(2,0)$: sizes equal to my expected cover (e.g. `lsh` 2x2 `hop0`, $(2,)$: 20; $(2,0)$: 52; `twelve` 2x3 `hop5`: 117, 100, 217). Plaquette and $y$-link hop covers: no growth over the label cover (plaquettes 0 of 8 terms grow; per plan §3.1 expected); hops that grow: `lsh` 2x2 2/4, 2x3 4/7; `spinnet` 2x2 0/4, 2x3 2/7; `twelve` 2x2 2/4, 2x3 4/7.

**2b. Negative controls** (own flip circuit on one data pattern $p$; `term_error` on the production covers; $\theta=0.3$, $g^2=4$, $m=0.75$). Correct circuit: error $\le1.05\cdot10^{-13}$ on both covers in every row.

| term | #missed patterns | flipped $p$ | error on pattern cover (expected $\ge10^{-3}$) | error on label cover (expected $\le10^{-10}$) | result |
|---|---|---|---|---|---|
| `spinnet` 2x3 `hop2` | 71 | 1, 103, 255 | 2.000, 2.000, 2.000 | $4.2\cdot10^{-15}$ each | PASS |
| `lsh` 2x2 `hop0` | 2 | 438, 511 | 2.000, 2.000 | $3.9\cdot10^{-15}$ | PASS |
| `twelve` 2x3 `hop5` | 59 (bit strings) | 0, 83, 126 | 2.000, 1.000, 1.000 | $1.0\cdot10^{-13}$ | PASS |
| `lsh` 2x3 `hop2` | 147 | 0, 17780, 31119 | 2.000 each | $8.3\cdot10^{-15}$ | PASS |
| control: a pattern shown by the label cover (`spinnet` 3 `hop2` $p=80$; `lsh` 2 `hop0` $p=276$; `twelve` 3 `hop5` $p=337$; `lsh` 3 `hop2` $p=17542$) | — | — | 2.000; 2.000; 0.707; 2.000 | 2.000; 2.000; 0.707; 2.000 (both covers catch it) | PASS |

So the label cover (`local_cover`) misses a sign error on an unreached pattern by $\ge10^{10}$ in error, the pattern cover catches it at 0.7–2.0 (matches R003 §5: 0.707–2.0, and 2.0 for unit codecs). `spinnet` 2x3 `hop4` and `twelve` 2x3 `hop4` (y-links) have no missed pattern (cover = label cover = 166), as the plan says.

## 3. Does the `twelve` pattern cover contain the label cover? (builder returns the first state per occupation key, no explicit union)

Yes. `own_check.py incl`: for every hop of `twelve` at 2x2, 2x3, 2x4 (21 hops) and for each of four `twoBs` $(0,2),(2,0),(0,),(2,)$: `set(local_cover) ⊆ set(pattern_cover)` true in all 84 cases; production cover = my own first-state-per-occupation-key cover (equal as lists) in all 84; production label cover = my own label key cover in all 84; no PROBLEM line printed. Reason (consistent with the code): the first state of a parity group (scan order) belongs to some occupation key and is the first state of that key, since an earlier state of the same occupation key would be in the same parity group. Totals over the ten (2x4), seven (2x3), four (2x2) hops, $2B\in\{0,2\}$ (label → pattern): 2x2 160 → 176; 2x3 846 → 1106; **2x4 1716 → 2368, equal to the plan's "1716 → 2368"**.

## 4. `scratch/planner/p004/proto_patterns_2x2_2x3.json` tracked

`git ls-files five_encodings_skqd_v1/scratch/planner/p004/proto_patterns_2x2_2x3.json` lists it (committed in the lock commit `32c29dff`; the unit test file reads it via `STUDY/scratch/planner/p004/...`). `git status` shows no modification of the `scratch/planner/p004` tree. PASS.

## Failures
None.

## Observations (not failures)
- Only the non-slow rows of `m1`, `m2`, `m4`, `m5` were run (26/43/53/51 of 27/47/68/57; slow rows are 1/4/15/6). The planner reported all of them green at HEAD `5cc3b73b`; this change does not touch their code paths except `tasks.get`, `evaluate_program`, `embedded_terms`, `verify.py` additions, none used by `m1`–`m5` slow rows, and the `m3` slow rows were run in full.
- `acceptance-check` of the global tool is not used (does not fit this subfolder, STATUS); the plan 004 §10 check (both commands empty) is used instead.
- `git status` also shows modified `five_encodings_skqd_v1/notes/STATUS.md` (coordinator) and untracked scratch folders; none under `src/` other than the three builder files listed above.
- graphify updated (`graphify update .`) before the run; `pattern_cover` / `data_patterns` appear as new nodes in `verify.py` and the acceptance `conftest.py`; callers of `local_cover` unchanged.
