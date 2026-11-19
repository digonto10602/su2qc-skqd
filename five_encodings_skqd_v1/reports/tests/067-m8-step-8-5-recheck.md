# Tester report 067 — M8 step 8.5 re-check (mode `step`)

- Date: 2026-11-19
- Git commit (HEAD): `a4cd0878`. Uncommitted and under test: `scripts/m6_report.py` (sha256 `0ce03c9a…d4ae0`, the value printed in the render's first paragraph), `tests/unit/test_m6_report_script.py`, `scripts/m8_angles.py`, `tests/unit/test_m8_angles_script.py`.
- Prompt in force: `prompts/005-m8-multi-angle-t-fallback-table-final-report.md` (locked `fenc-acceptance-v4`), on top of 003 as amended by 004.
- Related reports: `reports/tests/066` (FAIL on D1 + 5 minor notes; this is its re-check), `reports/tests/065`.
- Environment: conda env `coding`, `taskset -c 9-11,13-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` and `FENC_RESULTS` unset except as stated. No seed involved (deterministic counts).
- Helpers and raw numbers: `scratch/tester/067/` (`env.sh`, `unit.sh`, `unit.log`, `render_with_m7/`, `rep_tests.log`, `md.diff`, `adv/`, `chk.json`). A detached worktree of HEAD plus the four uncommitted files was used for the renders and removed afterwards. Nothing was written to `results/`, `src/`, `tests/acceptance/`, STATUS or the prompts. (Path note: `~/.claude/bin/next-num` resolves to the repository root and printed `reports/tests/001-...`; this study numbers its own `reports/tests/`, so the next number there, 067, is used.)

## Verdict: PASS

All seven asked checks pass. D1 is fixed in both places and the sentence is true per variant. All six minor notes are resolved. No new wrong claim found in the changed prose.

Counts: 646 unit passed, 0 failed; 7 of 7 `test_m8_report.py` passed; `--check` PASS (30 files); 0 pending; new failures against 066: none (unit 644 -> 646, +2 new tests, both pass).

## Commands

```
source scratch/tester/067/env.sh
taskset -c 15-17 pytest-safe -c $P/pytest.ini --rootdir $P -n 3 -q $P/tests/unit                     # unit.sh, background
git worktree add --detach scratch/tester/067/wt HEAD ; cp the 4 uncommitted files in
python scripts/m6_report.py --with-m7 --out scratch/tester/067/render_with_m7          # in the worktree, real results
python scripts/m6_report.py --with-m7 --check --out scratch/tester/067/render_with_m7
python scripts/m6_report.py --with-m7 --out wt/.../results/report ; pytest-safe wt/.../tests/acceptance/m8/test_m8_report.py
cmp / diff of tables/ and figures/ against results/report (committed) and against the 066 render
python scripts/m6_report.py --with-m7 --results adv/results_{a,b} ...                  # two adversarial protocol edits on a scratch copy of results
git diff --name-only fenc-acceptance-v4 -- tests/acceptance pytest.ini ; git diff --stat HEAD -- src tests/acceptance results vendor
```

## Checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1 | unit suite `tests/unit` | all pass | 646 passed, 0 failed, 155.7 s | exact | PASS |
| 2 | `--with-m7 --check` on the real results into scratch | pass | `CHECK PASS: 30 files identical to a fresh render` | byte-exact | PASS |
| 3 | `tests/acceptance/m8/test_m8_report.py` against that render | 7 pass | 7 passed in 2.67 s | exact | PASS |
| 4a | T1-T8 CSVs (17 files) and 3 figures vs committed `results/report` | identical | all 20 byte-identical | byte-exact | PASS |
| 4b | `tables/provenance.csv` | committed rows unchanged, new rows only for the new inputs | 100 committed rows all present and unchanged; 31 new rows = 27 `angles/*` + 4 `rerank/*` (the file is a superset by design: the renderer now reads 131 files) | exact | PASS |
| 4c | T9, T10, T11 CSVs and `provenance.csv` vs the 066 render | identical | byte-identical; only `five_encodings_report.md` changed | byte-exact | PASS |
| 5a | D1: sentence per variant against the `protocol` field of the 27 angles files | one text per variant, equal to the report | `general` and `compressed` (9 files each): "all points in one process"; `m7` (9 files): "one fresh interpreter per point (PYTHONHASHSEED=0) that builds the step first and then the terms". Report line 652 and note N2 (line 866) print exactly these three | exact | PASS |
| 5b | D1: text is read from the files, not hard-coded | changes with the files | `m7_*.json` protocol set to a test string in a scratch copy -> the string appears in both places (2 lines); one `general` file changed -> `REPORT ERROR: ... the files carry 2 different protocol texts` | n/a | PASS |
| 5c | no other place still says "all points in one process" for all variants | none | `grep`: only lines 644 (a different, correct statement: counts of an `m7` step by a fresh interpreter, `lsh-diag` one worker per build), 652, 866 | n/a | PASS |
| 6a | T5 label | says the counting angle | line 826: "(T5; every $T(10^{-6})$ in this bullet is at the counting angle)"; T9 header "T at the counting angle" | n/a | PASS |
| 6b | Q8 row | 21 files of plan 004 and 27 read here | `results/verify/` has 30 files: 9 `general`, 9 `compressed`, 9 `m7`, 3 `twelve_r05_F2_005`. Row: "21 files of that plan (18 general and compressed and 3 `twelve_r05_F2_005`)", "reads 27 verification files (18 and 9 of variant `m7`)" (the 3 r05 files are read separately, not in the 27). Plan 004 D21 / step 7.0c: "All 21 files". Counts are derived from the data by the renderer | n/a | PASS |
| 6c | Q9 row | matches plan 004 Q9 and STATUS | plan 004 Q9 default: the coordinator's check after every proposer run (§8.1). STATUS logs "confinement clean" after each run. The old, unbacked "no hook was changed" is gone | n/a | PASS |
| 6d | Q6 row | 49 recorded, 48 left a file, one counted but not run | `loop.json` `proposer_runs`: 18/21/7/3 = 49. Archive entries 48 of which 4 seeds -> 44 programs; plus 4 ideation files = 48. 49 - 48 = 1. STATUS (2026-11-18, round 5 decision): "F2 not run ... run F3, F4, F1", the last spinnet round had 3 runs for 4 families -> spinnet 21 recorded vs 1 + 19 actual. The count is derived by the renderer; the F2 clause is a fixed text printed only when the remainder is exactly 1 | n/a | PASS |
| 6e | "worker process" / "audit guard" definitions | match `fenc.compress.rerank` | defined in T11 source paragraph: a fresh Python interpreter started to build one program (for `lsh-diag`, one build); the guard forbids file writes, other processes, network connections. `rerank.py` header: "fresh worker process under the vendored audit guard (no file writes, spawns or sockets)"; `ISOLATE_BUILDS = ("lsh-diag",)` | n/a | PASS |
| 6f | key' and T9/T11 headers in LaTeX | no plain-text math | `$\text{key}'$`, `$\Sigma_T$`, `$\bar T$`, `$T_{\min}$`, `$(T_{\max}-T_{\min})/\bar T$` in text and table headers; no remaining unicode `key′` | n/a | PASS |
| 7 | diff of the new render against the 066 render for new wrong claims | none | 19 changed lines in `five_encodings_report.md` (list in `chk.json`, full diff `md.diff`): the renderer hash, the angle-points paragraph, the "what the counts show" formula, 3 table headers, the T11 source paragraph and bullets (LaTeX + definitions), the T5 bullet, Q4, Q6, Q8, Q9, Q10, Q11, N2. Every changed number or claim checked above (5, 6); the rest are pure LaTeX conversions | n/a | PASS |
| 8 | files outside the renderer changed? | none | `git diff --stat HEAD -- src tests/acceptance results vendor`: empty; `git diff fenc-acceptance-v4 -- tests/acceptance pytest.ini`: empty; untracked under those: none. m1-m7 acceptance tests therefore not re-run | n/a | PASS |

`~/.claude/bin/acceptance-check` printed `FAIL: tests/acceptance/ does not exist` because it works at the repository root (`su2qc-skqd`), which has no `tests/acceptance`, and looks for tags `acceptance-vN`; this study's lock is `fenc-acceptance-v4`. The study-level equivalent (row 8) is empty. This is a tool-scope issue, not a tamper finding; I did not treat it as a failure and say so for the coordinator.

## Minor remarks (no action required)

- Q8 wording counts the 3 `twelve_r05_F2_005` files as part of the plan-004 21 but not of the 27 verification files read by the report. That is factually right (they are a separate input, so the report reads 30 files in `results/verify/`), but a reader may ask where the other 3 went. A half-sentence would remove it.
- The Q6 clause naming `spinnet-hop` round 5 F2 is a fixed text selected when the remainder is exactly 1. It is true now (verified above); if the counts ever change it falls back to a generic sentence, so it cannot go stale silently.
- The 27 angles files still lack the `clean_tree` check (note 5 of 066); unchanged and not required by the locked tests.

## Raw numbers

`scratch/tester/067/chk.json` (commit `a4cd0878`, deterministic, no seed).
