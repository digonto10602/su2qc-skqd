# Tester report 070 — M8 T9 prose defects D1 and D2 of report 069, re-check (mode `step`, short)

- Date: 2026-11-19
- Git commit (HEAD): `5a272823`. Uncommitted and under test: `scripts/m6_report.py` (sha256 `92d6062c…f71`, printed in line 3 of the render), `tests/unit/test_m6_report_script.py`, `docs/METHODS.md` (§14), together with `notes/STATUS.md` (not used by the checks).
- Prompt in force: `prompts/005-m8-multi-angle-t-fallback-table-final-report.md` (locked `fenc-acceptance-v4`), on top of 003 as amended by 004.
- Related reports: `reports/tests/069` (the FAIL this re-checks), `068`, `067`; `reports/audits/007-m8-milestone-audit.md`.
- Environment: conda env `coding`, `taskset -c 9-11,13-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC`, `FENC_RESULTS` unset. Deterministic, no seed.
- Helpers and raw numbers: `scratch/tester/070/` (`env.sh`, `unit.sh`, `unit.log`, `render_with_m7/`, `render.log`, `check.log`, `rep_tests.log`, `md069.diff`, `mutA.log`, `mutB.py`, `mutB.log`, `m6_report.orig.py`, `chk.json`). A detached worktree of HEAD plus the three uncommitted files was used for the render, the acceptance test and the two mutations; removed afterwards. Nothing was written to `src/`, `tests/acceptance/`, `results/`, `prompts/` or STATUS.
- Path note: `~/.claude/bin/next-num` resolves to the repository root (it proposed `001`); this study numbers its own `reports/tests/`, so 070 is used.

## Verdict: PASS

Counts: 648 unit passed, 0 failed (647 in 069; the difference is the new test `test_no_unformatted_placeholders_and_the_evaluator_angles_are_named_exactly`); 7 of 7 `test_m8_report.py`; `--check` PASS (30 files); pending 0; new failures against 069: 0; both defects D1 and D2 are gone.

## Commands

```
source scratch/tester/070/env.sh
taskset -c 9-11,13-17 vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -c $P/pytest.ini --rootdir $P -n 4 -q $P/tests/unit      # unit.sh
git worktree add --detach scratch/tester/070/wt HEAD ; cp the 3 uncommitted files in
python scripts/m6_report.py --with-m7 --out scratch/tester/070/render_with_m7           # worktree, real results
python scripts/m6_report.py --with-m7 --check --out scratch/tester/070/render_with_m7
python scripts/m6_report.py --with-m7 --out wt/.../results/report ; pytest-safe wt/.../tests/acceptance/m8/test_m8_report.py
diff of five_encodings_report.md and cmp of tables/, figures/ against 069/render_with_m7 and against $P/results/report (committed)
mutation A: sed removes the f prefix of line 2417 of the worktree's m6_report.py; pytest-safe wt/.../test_m6_report_script.py -k unformatted
mutation B: scratch/tester/070/mutB.py puts the old wording "the first three are ..." back into the worktree copy; same test
python -c "from fenc.compress import tasks; print(tasks.THETAS)"
git tag --list 'fenc-acceptance-v*'; git diff --name-only fenc-acceptance-v4 -- tests/acceptance
```

## Checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1 | unit suite `tests/unit` | all pass | 648 passed, 0 failed, 92.7 s (`-n 4`). 069 had 647 with the old code; the extra test is the `test_no_unformatted_placeholders_and_the_evaluator_angles_are_named_exactly` | exact | PASS |
| 2 | `--with-m7 --check` of the real results (rendered into scratch) | pass | `CHECK PASS: 30 files identical to a fresh render` | byte-exact | PASS |
| 3 | `tests/acceptance/m8/test_m8_report.py` against that render | 7 pass | 7 passed in 5.2 s | exact | PASS |
| 4a | D1: no `{n_pts[0]}` in the render | gone, sentence prints 21 | line 652 ends "…the question is whether one angle is representative, and 21 points answer it."; `grep -c '{n_pts'` finds none | exact | PASS |
| 4b | D2: evaluator angles named exactly | `fenc.compress.tasks.THETAS` | render: "the evaluator proved every archived program exact at 0.37, -0.91, 1.7, `fenc.compress.tasks.THETAS`"; code: `THETAS = (0.37, -0.91, 1.7)`; "the first three are" occurs 0 times | exact | PASS |
| 5a | mutation A (f prefix removed again, on a scratch copy) | the new test fails | FAILED: `assert ['{n_pts[0]}'] == []` at `_unformatted_braces(md)` (`mutA.log`) | n/a | PASS |
| 5b | mutation B (old wording "the first three are the angles at which the evaluator …" put back) | the new test fails | FAILED with `IndexError: list index out of range` (the `split("the evaluator proved every archived program exact at ")[1]` finds no such text). It fails, but through an exception and not through a pointed assertion; the old mislabel would still be caught | n/a | PASS |
| 5c | unmutated copy restored | the test passes | `1 passed, 44 deselected`; the worktree copy is byte-identical to `scripts/m6_report.py` (`cmp`) | exact | PASS |
| 6 | new render against the 069 render | only the fixed sentence changes | `diff` gives two changed lines out of 1017: line 652 (the T9 sentence: removes "first three are the angles at which the", inserts " at 0.37, -0.91, 1.7, `fenc.compress.tasks.THETAS`", replaces `{n_pts[0]}` with `21`) and line 3, which holds the sha256 of the renderer (necessarily changes with the fix, `9e22a923…` to `92d6062c…`). `tables/` and `figures/` identical to 069 (`diff -rq` empty) | exact | PASS |
| 7a | T1–T8 CSVs, T9, T10 (sources), T11, `provenance.csv` and the 3 figures against the committed `results/report` | byte-identical | 25 of the 26 CSVs and 3 of 3 PDFs identical (`cmp`) | byte-exact | PASS |
| 7b | the one CSV that differs | `T10_step_sources.csv` only (the 8.5b columns, as in 069) | it differs, has 12 columns against 9; the first 9 columns and the row count are the same as the committed file | exact | PASS |
| 8 | acceptance tests not tampered | match the tag | `~/.claude/bin/acceptance-check` says `FAIL: tests/acceptance/ does not exist` (tool scope: it looks at the repository root, this study is a subfolder with tags `fenc-acceptance-vN`; same as 038, 062, 067, 068). Study-level equivalent: `git diff --name-only fenc-acceptance-v4 -- tests/acceptance` is empty and no untracked file there | n/a | NOT APPLICABLE (tool scope), equivalent PASS |
| 9 | no forbidden files touched | `src`, `tests/acceptance`, `results`, `vendor` unchanged | `git status --short src tests/acceptance results vendor` is empty | n/a | PASS |

## What this means

The two wording defects of report 069 are fixed in the T9 paragraph and nothing else in the report moved: the only two lines that differ from the 069 render are the T9 sentence and the renderer hash on line 3. The tables and figures are byte-identical to 069 and, apart from the intended `T10_step_sources.csv` columns of step 8.5b, to the committed `results/report`. The new unit test fails on both defects when they are put back, so it would have caught them.

## Remarks (no action required)

- Mutation B fails by an `IndexError` and not by an assertion message. Harmless, but a clearer failure would be `assert "the evaluator proved every archived program exact at " in t9` before the split.
- The committed `results/report` still holds the old renderer's markdown (it still contains the old "first three are" sentence): the coordinator has to re-render `--with-m7 --out results/report` and commit after this step; `--check` against the committed report fails until then by construction (the renderer hash on line 3 changes).

## Raw numbers

`scratch/tester/070/chk.json` (commit `5a272823`, deterministic, no seed).
