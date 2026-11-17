# Tester report 042 — M7 steps 7.0c and 7.0d (21 verify files on pattern-complete covers; M6 report re-rendered)

- Date: 2026-11-17  Mode: `step`  Tester: Sonnet 5.5
- Git: HEAD `16f364b4` (children of `5eadada3` = m3/m4 counts scripts on `pattern_cover`; `16f364b4` = 21 `results/verify` regenerated on a clean worktree of `5eadada3`, `scripts/m6_report.py` wording/checks, `results/report` re-rendered). Working tree clean outside `scratch/`.
- Prompt in force: `prompts/004-m7-pattern-complete-cover-evaluator-amendment.md` §3.4, §3.5, §5 rows 7.0c / 7.0d (amends 003)
- Related: `reports/tests/041-m7-step-7-0ab-pattern-cover.md`, `reports/research/003-pattern-complete-covers.md`
- Raw numbers and scripts: `scratch/tester/042/` (`c70.py`, `c70.json`, `neg_*.err`, `unit.log`; `wt/` = `git archive` of 16f364b4 without `scratch/` and `vendor/`, i.e. a clean export of the commit)

## Verdict: PASS

## Commands
`source scratch/tester/041/env.sh` (conda `coding`, 1 BLAS thread, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, `taskset -c 12-14`):
```
python scratch/tester/042/c70.py     # 7.0c: new vs git show fenc-milestone-6:<file>, prototype JSONs p004/proto_patterns_2x2_2x3.json and proto_patterns_2x4.json
git archive 16f364b4 -- src five_encodings_skqd_v1 ':(exclude)...scratch' ':(exclude)...vendor' | tar -x -C scratch/tester/042/wt
(cd wt/five_encodings_skqd_v1 && python scripts/m6_report.py --check) ; (cd five_encodings_skqd_v1 && python scripts/m6_report.py --check)
python scripts/m6_report.py --results scratch/tester/042/res_{old,mixed,plaq} --out scratch/tester/042/out_{old,mixed,plaq}
$PS -c $P/pytest.ini --rootdir $P -n 3 -q -m 'not slow' $P/tests/unit
git diff --stat fenc-milestone-6 -- five_encodings_skqd_v1/results/report ; plan 004 §10 lock check (two commands)
```

## 7.0c — `results/verify` against `fenc-milestone-6` and the prototype

| check (§3.4) | expected | got | tol | result |
|---|---|---|---|---|
| 1. every file `status` PASS, `git_dirty_study` false, `provenance_errors` empty, one commit | 21 files, 1 commit | 21 PASS; dirty `{False}`; commits `{5eadada3}`; package `1c95aafe`; threads 1/1/1 | exact | PASS |
| 2. same rows | same `g2, m, theta, term, hop_construction`, same row counts; all other old fields identical (including every `cx`, `data_qubits`, `ancillas`, `wires`, `refused`, `message` field of the 3 `r05` files and every step field) | 0 differences over 21 files | exact | PASS |
| 3a. `provenance.parameters.cover` starts with `pattern-complete` | 21/21 | 21/21 ("pattern-complete cover (METHODS section 8), sectors 2B = 0 and 2") | — | PASS |
| 3b. `n_label_cover` = old `n_columns`; `n_columns` $\ge$ `n_label_cover` | all rows | 0 violations (all term and `r05` rows) | exact | PASS |
| 3c. `n_columns` > `n_label_cover` exactly in the hop rows of the plan | 36 unit rows + 48 `twelve` rows | spinnet 12, lsh 24 (= 36), twelve 48 (the plan's 48 = 12 hop terms × 2 constructions × 2 points); none in the 9 compressed files and none in `r05` files | exact | PASS |
| 3d. (`n_label_cover`, `n_columns`) = prototype (`label_cover`, `pattern_cover`) | every hop row | 168 hop rows matched (twelve both constructions, both points); 72 plaquette rows matched too; 0 mismatches; 0 hop rows without prototype entry. Prototype at 2x4 = `proto_patterns_2x4.json` | exact | PASS |
| 3e. added columns | unit 4256 + `twelve` 3712 = 7968 | spinnet 1272 + lsh 2984 = 4256; twelve 3712; total 7968 | exact | PASS |
| plan's 2x2/2x3 sizes also equal my own cover script of report 041 | e.g. twelve 2x3 `hop5` 152 → 217; spinnet 2x3 `hop2` 152 → 223; lsh 2x2 `hop0` 50 → 52 | the files hold twelve 217/152 on hops 0, 2, 3, 5,; report 041 `enum.json` (my own cover code) matched the prototype 42 of 42 terms | exact | PASS |
| 4. every error $\le10^{-10}$ | $\le10^{-10}$ | max over all term rows: unit-codec hops $1.68\cdot10^{-14}$ (plan: $\le1.7\cdot10^{-14}$); `twelve` hops structured $2.37\cdot10^{-13}$ (plan: $\le2.4\cdot10^{-13}$), block $8.13\cdot10^{-14}$ (plan: $\le8.1\cdot10^{-14}$); `r05` gauss $\le8.1\cdot10^{-14}$; compressed-file term rows (plaquettes) max $2.4\cdot10^{-14}$ (lsh 2x4); largest term row of any file $6.06\cdot10^{-13}$ (general twelve 2x4, a non-hop row), all $\le10^{-10}$ | $10^{-10}$ | PASS |
| `summary.max_error` of the 18 general/compressed files unchanged | identical (steps untouched) | identical to the last bit in 18/18 (step `error` fields identical; only `wall_s` differs); largest remains $1.67\cdot10^{-12}$ general twelve 2x3 | exact | PASS |
| 5. plaquette and compressed-file rows: `n_columns` = `n_label_cover`, errors unchanged | equal | equal in all plaquette and diag rows; 90 diag/plaquette rows: max $|{\rm err_{new}}-{\rm err_{old}}|=1.35\cdot10^{-16}$, 8 of 90 differ at all (all $\le1.35\cdot10^{-16}$) | $10^{-15}$ | PASS |
| term rows whose error grew by more than 10× | list | **none**; the largest hop-row ratio new/old is 1.13 | — | PASS (empty list) |

Builder's remark confirmed: diag/plaquette errors move at $\le1.4\cdot10^{-16}$ (column order of the larger cover and BLAS reproducibility; these rows' covers are unchanged), and the provenance of the new files has a `threads` block (`OMP/OPENBLAS/MKL_NUM_THREADS = 1`, threadpoolctl openblas 1) that the old files did not have (old key set lacks `threads`; the old `eigensolver` text said "unseeded start vector", the new one a fixed `v0` seed 20261116 — fixed ARPACK start also for 2x4). Nothing else in the provenance key sets differs. Untouched: `git diff --stat fenc-milestone-6 16f364b4 -- results` outside `verify/` and `report/` is empty (counts, decoder, models, skqd not changed).

## 7.0d — M6 report

| check | expected | got | result |
|---|---|---|---|
| `python scripts/m6_report.py --check`, clean export of `16f364b4` | PASS | `CHECK PASS: 19 files identical to a fresh render` | PASS |
| same, repository | PASS | `CHECK PASS: 19 files identical` | PASS |
| `git diff --stat fenc-milestone-6 -- results/report` | only `five_encodings_report.md`, `tables/provenance.csv` | exactly those two (52 and 42 lines changed; 47 insertions, 47 deletions); the other 17 files (all `T*.csv`, 3 PDFs of figures) byte-identical per git | PASS |
| markdown diff content | (a) sha line; (b) 21 verify rows; (c) three §3.5 sentences; the commit list is a consequence of (b) | 26 removed / 26 added lines: 1 sha line, 21 `verify/` provenance rows, T6 caption, "Exactness" bullet, "What the verification proves" bullet, 1 commit-list line; no other line | PASS |
| (a) sha256 | equals sha256 of `scripts/m6_report.py` | `a462a726...eed89c`, equal | PASS |
| (b) provenance rows (md and CSV) | 21 `verify/` rows with the new sha256, commit `5eadada3` | all 21 rows: sha256 equals sha256 of the committed file; commit `5eadada3`; `provenance.csv` diff touches `verify/` rows only (42 lines) | PASS |
| commit list | `5eadada3` added | old list 7 commits, new 8 = the same 7 + `5eadada3`. The 7 old ones still occur because the 57 non-verify source files (counts, decoder, models, skqd) carry exactly those 7 commits (checked from the JSON) — judged a direct consequence of (b), correct | PASS |
| "largest verification error ... $1.67\cdot10^{-12}$ (general twelve 2x3)" | unchanged | unchanged | PASS |
| (c) bullet numbers traced | twelve 48 / 3712, spinnet 12 / 1272, lsh 24 / 2984 | text: "twelve: 48 of 114 term rows, 3712 added columns; spinnet: 12 of 72 term rows, 1272 added columns; lsh: 24 of 72 term rows, 2984 added columns". Recomputed from the 18 general/compressed verify files by my own loop: totals of term rows 114/72/72, rows with $n_{\rm columns}>n_{\rm label\ cover}$ 48/12/24, added columns 3712/1272/2984 | PASS |
| renderer stops on the OLD verify set (all 21 files of `fenc-milestone-6` in a copy of the results) | `ReportError`, rc 2, nothing written | rc 2; message "verification files are not a pattern-complete set (the report is refused)" naming all 21 files (cover string 'FULL local cover…' and 'term row(s) without n_label_cover'); output folder not created | PASS |
| renderer stops on a MIXED set (9 compressed files + `general_lsh_2x2` old, 11 new) | rc 2, nothing written | rc 2; names exactly the 10 old files (not the 11 new); output folder not created | PASS |
| extra control: new set with one plaquette row `n_columns` raised by 1 | rc 2 | rc 2: "plaquette row plaq0 has n_columns 578 != n_label_cover 577"; nothing written | PASS |
| `tests/unit` (not slow) | pass | 463 passed in 52.4 s (cores 12-14, `-n 3`) | PASS |
| lock check (plan 004 §10: `git diff --name-only fenc-acceptance-v3 -- tests/acceptance pytest.ini`; untracked files in `tests/acceptance`) | both empty | both empty | PASS |

All inputs of the negative renders live in `scratch/tester/042/res_{old,mixed,plaq}`, never in `results/`; `git status --porcelain` outside `scratch/` is empty after the runs.

## Failures
None.

## Notes (not failures)
- The `package_path` field of the regenerated files points to the coordinator's worktree in the session scratchpad (a temporary path, as in the earlier verify files); `git_commit` is the clean `5eadada3`.
- The slow rows of `tests/unit` and of the acceptance folders were not run in this step (not requested); m3/m7 were run in full in report 041 on the code of `b5eb416a`.
