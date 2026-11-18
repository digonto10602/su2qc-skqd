# Tester report 064: M7 gate, re-check of the T8 prose after the fixes of report 063

- Date: 2026-11-18. Git: `e070c465` (HEAD) plus uncommitted changes (`scripts/m6_report.py`, `results/report/five_encodings_report.md`, `results/report/tables/T8_loop_rounds.csv`, `tests/unit/test_m6_report_script.py`; `notes/STATUS.md` is also modified, by the coordinator, and is not an input of the renderer). Mode: `step`. Plan in force: `prompts/004` (amends `prompts/003`).
- Related reports: 063 (the first check, verdict FAIL for two citations), audit 006 (recommendation 1, notes N1, N2, N10), 062 (full gate).
- Machine: omnicommander, cores 13 and 14 only, `ulimit -v 6000000`, `OMP_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src`. No random numbers. Everything I wrote is in `scratch/tester/064/` (`summary.json`); nothing in `results/`, `src/`, `tests/`, `notes/`. No process left running.

## (1) What was asked
Re-check the T8 text after the builder fixed my two failures (cite 055 and 056; point to `notes/STATUS.md`) and applied my three optional tightenings (notes 4 to 6 of report 063), including whether the new scope statement about the build-order dependence of the LSH diagonal agrees with report 060.

## (2) What was done
Commands (from `five_encodings_skqd_v1`):
1. `python scripts/m6_report.py --with-m7 --check` (`check_m7.txt`).
2. Renders from scratch: `cd scratch/tester/064 && python <study>/scripts/m6_report.py --with-m7 --out r` and `--out rdef` (default mode). Diffs against `results/report`, against the HEAD render kept from report 063 (`scratch/tester/063/h` with `--with-m7`, `hdef` without), and against my render of 063 (`scratch/tester/063/r`).
3. `python -m pytest -q tests/unit/test_m6_report_script.py`; `python -m pytest -q tests/unit` (default temp folder in `/tmp`, log `unit_all.txt`).
4. Recomputation of the 060 claim from the raw files `scratch/tester/060/check5_fwd.json` (in-process sweep) and `check5c.log` (fresh process per point), 24 points.

| # | check | expected | got | tolerance | verdict |
|---|---|---|---|---|---|
| 1 | failure 1 of 063 fixed: the 056 sentence | cites 055 and 056 | rendered: "has lower $T$ than the round-4 entries at every angle tested (`reports/tests/055` and `reports/tests/056`)". The statement itself was verified true in 063 (r05-F4-005 minus each round-4 entry is between $-328$ and $-280$ $T$ at all five angles) | text | PASS |
| 2 | failure 2 of 063 fixed: the source of the skip reasons | `notes/STATUS.md` | rendered: "a budget decision recorded in `notes/STATUS.md`"; the phrase "close records" no longer occurs in the new text. (STATUS has the coordinator decisions of 2026-11-18 for twelve round 5 and spinnet round 5.) | text | PASS |
| 3 | note 4: round-4 ranking "reversed at most of the other angles tested" | true against 055 | 055 item 6: of the four other angles, ranking reversed or partly reversed at $-0.91$, $0.123$, $-2.9$ (3 of 4), holds at $1.7$. "most" is accurate; "tuned to the scoring angle" is 055 note 4 | text of 055 | PASS |
| 4 | note 5: "every family that has entries has an entry in every round" for lsh-transcoder and lsh-diag | true | the archive has F1, F2 in rounds 1-3 of lsh-transcoder and F1 in rounds 1-2 of lsh-diag (my recomputation of 063, unchanged) | exact | PASS |
| 5 | note 6: scoring point is read from `DIAG_POINTS`/`THETAS` | read, not typed | `angle_lines` prints `thetas[0]` and `point_label(*dpts[thetas[0]])`, with `thetas, eps, dpts, ... = evaluator_constants()` reading `T.THETAS` and `T.DIAG_POINTS`; rendered "$\theta=0.37$, $g^2=4$, $m=0.75$", equal to `DIAG_POINTS[0.37] = (4.0, 0.75)` | exact | PASS |
| 6 | note 6: "the dependence also occurs at the scoring angle with the other coupling point of the study" | true against 060 | my recomputation from the raw 060 files: at $(g^2,m,\theta)=(2,0.375,0.37)$ the $T$ summed over the three lattices is 2318 in the in-process sweep and 2246 in a fresh process (per lattice 2x4: 1128 against 1088, 2x3: 748 against 716, 2x2: 442 both), so the dependence occurs at $\theta=0.37$ with $(2,0.375)$. At the scoring point $(4,0.75,0.37)$ the two runs are identical (1108, 750, 436 in both). 6 of 24 points differ in all: $(4,0.75,0.5)$, $(4,0.75,0.123)$, $(2,0.375,0.5)$, $(2,0.375,1.0)$, $(2,0.375,0.37)$, $(2,0.375,3.0)$. "(2, 0.375) is the other coupling point of the study": the two SKQD study points are $(4,0.75)$ and $(2,0.375)$ | exact | PASS |
| 7 | `m6_report.py --with-m7 --check` | identical | `CHECK PASS: 22 files identical to a fresh render` | byte for byte | PASS |
| 8 | my render equals the committed `results/report` | identical | `diff -rq r results/report`: no output | byte for byte | PASS |
| 9 | `tests/unit/test_m6_report_script.py` | all pass | 27 passed in 14.9 s | exact | PASS |
| 10 | whole unit suite, default temp folder | all pass | 593 passed in 199.0 s, 0 failed (the artefact failure of 063 was my `--basetemp` inside the repo and does not occur) | exact | PASS |
| 11 | files that differ from HEAD's render (`--with-m7`) | only `five_encodings_report.md` and `tables/T8_loop_rounds.csv` | exactly those two; other tables and all figures identical | exact | PASS |
| 12 | differences inside the markdown vs HEAD's render | sha/header line, T8 rounds table, T8 prose | hunks: line 3 (sha256 `a2a926f7...` to `82b198b0...`, new input item (4)); lines 571-591 (T8 rounds table with 2 more columns); four inserted paragraphs at 637-644. Nothing else | exact | PASS |
| 13 | `T8_loop_rounds.csv` same as in 063 | identical | `diff -rq 063/r 064/r` lists only the markdown file | exact | PASS |
| 14 | diff of the render 063 vs 064 | only the intended wording | line 3 (sha), the "close records" sentence and the lsh "every family that has entries" wording (line 638), and the angle paragraph (line 644: 055 and 056, "reversed at most of the other angles tested", "at points other than the scoring point ... also occurs at the scoring angle with the other coupling point") | exact | PASS |
| 15 | default render unchanged except sha | only line 3 | `diff hdef rdef`: one hunk, line 3 (sha); no T8 tables in `rdef` | exact | PASS |
| 16 | no changes to `src/`, `compress/`, `vendor/`, `tests/acceptance` | none | `git diff HEAD -- src compress vendor tests/acceptance`: 0 lines | exact | PASS |

## (3) What it means
Both citation defects of report 063 are fixed in the rendered text, and the three tightenings are true: the "most of the other angles" wording matches 055, and the new scope sentence about the LSH diagonal matches the raw numbers of 060, including the surprising case that the build-order dependence also occurs at the scoring angle $\theta=0.37$ when the coupling is $(2,0.375)$ and not at the scoring point $(4,0.75)$ itself. The scoring point in the text is read from `DIAG_POINTS[THETAS[0]]`, not typed. The report is a faithful render (`--check` passes), the unit suite passes in full, and the difference from HEAD's render is limited to the intended T8 text, the two CSV columns and the sha/header line.

## (4) Problems, notes
1. None open. Carried over from 063 (unchanged, not failures): the default `m6_report.py --check` without the flag reports a difference on the committed folder because the committed report is the `--with-m7` render; this is the existing documented behaviour.
2. The text still gives no number for the size of the build-order spread (060: up to 72 $T$ in an evaluator-style sweep; 061: up to 9 $T$ in `m7` builds); the renderer cannot compute it and the text does not type it. Intended.
3. The unit failure of report 063 was caused by my `--basetemp` inside the repository; the leftover `scratch/tester/063/pytmp` folder could not be deleted by me (permission) and is untracked scratch.

## Verdict
**PASS.** 16 checks passed, 0 failed, 0 pending; new failures versus 063: 0 (both failures of 063 are fixed). Unit suite 593 of 593.
