# Tester report 066 — M8 step 8.4 production results and step 8.5 report code (mode `step`)

- Date: 2026-11-19
- Git commit (HEAD): `a4cd0878` (step 8.5 files are uncommitted: `scripts/m6_report.py`, `scripts/m8_angles.py`, `tests/unit/test_m6_report_script.py`, `tests/unit/test_m8_angles_script.py`)
- Prompt in force: `prompts/005-m8-multi-angle-t-fallback-table-final-report.md` (locked `fenc-acceptance-v4`, 526419c7), on top of 003 as amended by 004
- Related reports: `reports/tests/065` (steps 8.0-8.4 code), `reports/audits/006` (notes N1-N10), `reports/tests/064` (T8 prose, the previous wording check)
- Environment: conda env `coding`, `taskset -c 9-11,13-17` (parts of it), `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` and `FENC_RESULTS` unset in every run. Load average 4-8.
- Helpers and raw outputs: `scratch/tester/066/` (`env.sh`, `res.sh`, `unit.sh`, `acc.sh`, `chk_hand.py`, `chk_report.py`, `adv.py`, `chk_hand.json`, `chk_report.json`, logs, `render_default/`, `render_default_m7tag/`, `render_with_m7/`, `md.diff`). Nothing was written to `results/`, `src/`, `tests/acceptance/`, STATUS or the prompts. No seed is involved (all counts are deterministic). A detached worktree of HEAD plus the four uncommitted files was used for the report tests and renders and removed at the end.

## Verdict: FAIL (one wrong sentence in the rendered report, defect D1; everything else PASS)

Part A (step 8.4 results): PASS. Part B (step 8.5): all mechanical checks PASS; the prose has 1 wrong claim (D1, appears twice) and 5 minor notes (listed at the end). D1 is a one-line fix in `scripts/m6_report.py`; the render and its `--check` must be redone after it.

Counts: 112 + 7 + 644 + 467 = 1230 tests passed, 0 failed, 0 pending. New failures against report 065: none. Own recomputations: 77 of 77 checks pass; the three numbers re-derived by hand all agree.

## Commands

```
source scratch/tester/066/env.sh
# A
pytest-safe -c $P/pytest.ini --rootdir $P -n 4 -q --durations=15 $P/tests/acceptance/m8/test_m8_results.py        # taskset -c 9-11,13-14, slow rows included, one call
python scratch/tester/066/chk_hand.py            # raw rows -> Tbar, rank/dominance, CX share, baseline totals (own code)
# B
pytest-safe ... -n 3 -q $P/tests/unit                                                                            # taskset -c 15-17
pytest-safe ... -n 3 -q -m "not slow" $P/tests/acceptance/{m1,m2,m3,m4,m5,m7}                                    # one call per folder (acc.sh)
git diff --name-only fenc-acceptance-v4 -- tests/acceptance pytest.ini ; git ls-files --others --exclude-standard -- tests/acceptance
git worktree add --detach scratch/tester/066/wt HEAD ; copy the 4 uncommitted files in
python scripts/m6_report.py --out render_default                          # in the worktree
python scripts/m6_report_m7tag.py --out render_default_m7tag              # the script of fenc-milestone-7 (git show), same results
python scripts/m6_report.py --with-m7 --out wt/.../results/report ; pytest-safe ... wt/.../tests/acceptance/m8/test_m8_report.py   # 7 tests
python scratch/tester/066/chk_report.py ; python scratch/tester/066/adv.py
```

## Part A — step 8.4 production results

### A1. Files and provenance

| check | expected | got | result |
|---|---|---|---|
| `results/angles/` | 27 files | 27 (3 variants x 3 encodings x 3 lattices) | PASS |
| `results/rerank/` | 4 files | 4 (`twelve-hop`, `spinnet-hop`, `lsh-transcoder`, `lsh-diag`) | PASS |
| `summary.status` and `git_dirty_study` of the 27 angles files | PASS / false | 27 x (PASS, all checks true, `git_dirty_study` false, commit `087e3155`, 0 fallbacks) | PASS |
| the same of the 4 rerank files | PASS | 4 x PASS, 5 of 5 checks true | PASS |
| the 27 files hold the `clean_tree` check | not required for them | absent (they were made before the builder added it); the locked G0/G1 do not ask for it | note 5 |

### A2. Locked results tests (`tests/acceptance/m8/test_m8_results.py`, G0-G5, H1-H4, slow rows included)

One call, `-n 4`, cores 9-11,13-14, `FENC_SRC` and `FENC_RESULTS` unset, main tree.

| group | expected | got | result |
|---|---|---|---|
| G0, G1 (9), G2 (27), G3 (27), G4 (27), G5 (5), H1 (4), H2 (4), H3 (4), H4 (4) | 112 pass | **112 passed in 266.8 s** | PASS |

Time per job (the 30-minute rule): the longest single test is H4 `spinnet-hop`, 220.9 s; then H4 `lsh-diag` 43.9 s, H4 `twelve-hop` 36.5 s, G5 `m7-lsh` 25.1 s, G5 `m7-spinnet` 13.9 s. Every other test is below 8 s. Nothing near 30 min.

### A3. Three numbers re-derived by hand from the raw rows (`chk_hand.py`, my own code, no `fenc` import)

| number | from the raw rows | stored in the file / report | result |
|---|---|---|---|
| one $\bar T$: `m7`, `twelve`, 2x3, mean of `rows[i].step.T` over 21 points | $208\,162/21 = 9912.47619$ | `stats.step.T_mean = 9912.47619047619`, T9 table 9912.5 | PASS |
| the same for all 27 files: $T_{\min}$, $T_{\max}$, $\Sigma T$, mean over the 16 production points, counting-angle value, (max − min)/mean, CX | own values | equal to `stats.step` and to `T9_angles_steps.csv` in 27 of 27 | PASS |
| one rank: `spinnet-hop`, key′ $=(\mathrm{CX},\Sigma_T,\text{depth},\text{wires})$ sorted by me over 20 entries | best `r05-F1-005` (843, 445020, 118, 11); adopted `r05-F4-005` (843, 445024, 92, 11) at rank 2; the rank under the one-angle key: adopted rank 1 | `ranking_multi`, `adopted_rank_multi = 2`, `best_multi = r05-F1-005` | PASS |
| the same for the other three tasks | `twelve-hop` adopted rank 1 (76, 56024, 116, 8); `lsh-transcoder` rank 1 (22, 80, 22, 6); `lsh-diag` rank 1 (2, 48791, 3, 36) | equal | PASS |
| dominance of the adopted entry (CX, depth, wires $\le$; $T_p\le$ at every point; one strict), all 4 tasks | none | `adopted_dominated_by = []` in 4 of 4 | PASS |
| entries that change rank under key′ (`spinnet-hop`) | 9 (8 others plus the adopted one); `r05-F1-005` lower at 11, equal at 1, higher at 9 of 21 points against `r05-F4-005`; $\Sigma_T$ difference 4 = 0.0009 % | same as the T11 prose | PASS |
| one CX share: `lsh` 2x4 `compressed`, circuits with `source == "uncompressed"` | $4168/4553 = 91.54\,\%$ (13 of 16 circuits) | T10 table 91.5 %, `sources.cx_uncompressed = 4168` | PASS |
| the same for all 27 files (18 compressed/m7 rows): share, circuits, uncompressed circuits, fallbacks | own | equal to `T10_step_sources.csv` in 18 of 18 | PASS |

### A4. Stop conditions of plan section 10 against the production numbers

| stop condition | result |
|---|---|
| a CX count (step, circuit, term, archive case) differs between two angle points | no: step, circuit and term CX and rotation counts constant in 27 of 27 files (own recount of every row); `cx_is_the_same_at_every_point` true in 4 of 4 rerank files (my `statistic` recomputation raised no assertion over 48 entries x all cases) |
| an archive entry does not reproduce its archived cases at $\theta=0.37$ (H1), or the counting point does not reproduce a committed count (G2) | no: H1 4/4 and G2 27/27 pass; `reproduces_archive` true for 48 of 48 |
| a label differs between points, or a fallback appears in an `m7` circuit | no: labels constant in 27 of 27 (own comparison of (source, parts, fallback) at all 21 points); fallbacks 0 in all 27 files |
| an entry dominates an adopted entry | no (own computation above) |
| a fresh rebuild differs from a committed row (G5, H4), or rerank and angles disagree on a build of an adopted entry (H3) | no: G5 5/5, H4 4/4, H3 4/4 pass |
| a table T1-T8 of the re-rendered report differs from `fenc-milestone-7` | no (part B, B3) |
| a locked test or tolerance believed wrong | none |

No stop condition fires. Q11 (the `spinnet-hop` pin) stays an owner item at its default.

Independent baseline totals (from the raw rows): builds that called `ctx.baseline()`: seeds only, 441 (`spinnet-hop`) + 159 (`twelve-hop`) + 63 (`lsh-diag`) + 10 (`lsh-transcoder`) = 673 of 673 seed builds; the other 44 entries: 0 of 11 268 builds (8379 + 2703 + 126 + 60). The seed delivered the baseline circuit in all 673; no other entry did (`same_as_baseline` true only for the seeds).

## Part B — step 8.5 code and render

### B1. Test suites

| check | expected | got | result |
|---|---|---|---|
| `tests/unit`, main tree incl. the 4 uncommitted test/script files | all pass | **644 passed**, 168.8 s (629 at 065 + 15 new) | PASS |
| m1 / m2 / m3 / m4 / m5 / m7 acceptance, not slow | all pass | 26 / 43 / 149 / 53 / 51 / 145 passed (467), same counts as 065, 0 failed | PASS |
| lock: `git diff --name-only fenc-acceptance-v4 -- tests/acceptance pytest.ini` | empty | empty | PASS |
| lock: untracked files under `tests/acceptance` | none | none | PASS |
| `tests/acceptance/m8/test_m8_report.py` (P1-P5, 7 tests) against a `--with-m7` render | 7 pass | **7 passed** in 3.0 s | PASS |

How the report tests find the report: `RESULTS = $FENC_RESULTS or <study>/results`, `REPORT = RESULTS/report` (test_m8_report.py:24-25), and P1 runs `m6_report.py --with-m7 --check --results RESULTS --out REPORT`. The main tree's `results/report` still holds the M7 render, so I ran them in the scratch detached worktree of HEAD + the 4 uncommitted files, with the render in its `results/report` (render 5.1 s, 30 files). With `FENC_RESULTS` unset the worktree's own `results/` is used.

### B2. Default render is unchanged by step 8.5

`results/report` in the repository is a `--with-m7` render, so the default render cannot be compared with it. The plan's comparison is against the default render at `fenc-milestone-7`; I rendered the same committed results with the script of `fenc-milestone-7` (`git show`) and with the new script, without the flag:

| check | expected | got | result |
|---|---|---|---|
| `diff -r` of the two default renders (19 files: report, 15 CSV, 3 PDF) | only the script-sha256 line | one differing line, line 3 (sha `82b198b0…` vs `b7848909…`); every CSV and PDF byte-identical | PASS |
| default render with `results/angles` and `results/rerank` absent | identical to the default render | identical (19 files) | PASS |
| `--with-m7` render with the M7 script on the HEAD results vs the committed `results/report` | identical | identical | PASS (sanity) |

### B3. `--with-m7` render against the committed render

| check | expected | got | result |
|---|---|---|---|
| T1-T8 CSV (15 files) and the three PDF figures | byte-identical | 15 of 15 and 3 of 3 byte-identical | PASS |
| `provenance.csv` | changes (31 new files) | differs, as it must | PASS |
| new tables | T9 steps/pairs/points/terms, T10 sources/step_sources, T11 rerank/baseline | 8 new CSV: 27, 18, 567, 270, 372, 18, 48, 497 data rows; 30 files rendered in total | PASS |
| md differences vs committed | only line 3, the T8 "Angle..." paragraph, T9/T10/T11, the 5 section-3 bullets, a new limits bullet in section 4, the new section 5, provenance | exactly those hunks (`md.diff`, 262 lines); sections 1, 2 (T1-T7), the rest of 3 and 4 untouched | PASS |
| coordinator's render `scratch/coordinator/m85_render/report` vs my render | identical | identical (`diff -r`) | PASS |

### B4. New tables recomputed independently from the JSON files (`chk_report.py`, 77 checks, 77 pass)

| what | how | result |
|---|---|---|
| T9 steps, 27 rows: $T_{\min}$, $\bar T$, $T_{\max}$, $\bar T$ (16 production points), counting-angle $T$, spread, CX | recomputed from `rows[].step` | 27 of 27 PASS |
| T9 pairs, 18 rows: both means, change, points with fewer / more / equal $T$ | recomputed point by point | 18 of 18 PASS. Two quoted: `twelve` 2x2 general→compressed: 20 fewer, 1 more, 0 equal; mean $9266.857\to9244.476$, $-0.2415\,\%$. `twelve` 2x3 compressed→`m7`: 21 / 0 / 0, $16185.8\to9912.5$, $-38.8\,\%$ |
| T9 points (567 rows) and terms (270 rows) | every row against the JSON | all equal |
| T10 step sources, 18 rows, and the share, e.g. `twelve` 2x2 compressed 2192/2303 = 95.18 % | recomputed from `circuits[]` | 18 of 18 PASS |
| T10 sources, 372 rows (terms + step circuits of compressed and m7) | row count and scope counts per file | PASS |
| T11 rerank, 48 rows: $\Sigma_T$, CX, builds, builds that called / returned the baseline, $T$ at 0.37, min, max, points, adopted flag | against `entries[]` | 48 of 48 PASS |
| T11 baseline-call totals | sum over `rows[].baseline_calls` and `same_as_baseline` | 8820 + 2862 + 189 + 70 = 11 941 builds; called: 441 + 159 + 63 + 10 = 673, all by `r00-seed-000`; table rows 497 agree |
| section 3 cheapest-step bullets: fewest-$T$ encoding, mean over 21 points, and "at k of 21 points" | recomputed for 3 variants x 3 lattices | 9 of 9 agree (`m7` 2x3 `twelve` at 20 of 21; every other row 21 of 21) |
| T9 prose: spread 2.6 % (`spinnet` 2x4 `m7`) to 17.0 % (`twelve` 2x3 `m7`); production angle ranges 0.2450-2.2360, 0.1564-1.2209, 0.1147-0.8326 | recomputed | 0.02603 and 0.17029; ranges equal |
| N1: all points on $m=3g^2/16$ | $\lvert m-3g^2/16\rvert<10^{-12}$ | 567 of 567 |
| N4: smallest distance of an angle point from a multiple of $\pi/2$ | $\lvert q-\mathrm{round}(q)\rvert$, $q=\lvert\theta\rvert/(\pi/2)$ | 0.05064 $\cdot\,\pi/2$ at `spinnet` 2x2, `prod:g2=2:2B=0:k=4`, $\theta=1.65034$ (report: 0.051; rule $>0.01$) |
| N5 / N6 / N8 / N9 counts: 0 of 44 non-seed entries with a baseline build, 48 of 48 reproduce, 4 of 4 adopted, 48 programs | recomputed / directory counts | all agree |

### B5. Refusals of the renderer (`adv.py`, `--results` on a copy with symlinks to the other result folders; eight single-file edits, each undone before the next)

| tamper | expected | got |
|---|---|---|
| angles file `summary.status` FAIL | `ReportError`, exit 2 | exit 2, "summary.status FAIL" |
| rerank / angles file `git_dirty_study` true | refuse | exit 2, both |
| `provenance_errors` non-empty | refuse | exit 2 |
| an angles file missing | refuse | exit 2, "is missing" |
| the points of `compressed` differ from `general` | refuse | exit 2 |
| a rerank check false (`every_entry_reproduces_its_archived_cases`) | refuse | exit 2 |
| one step CX edited at one point (summary flags left true) | not required by plan 3.5 | **accepted**: the renderer trusts the file's own `cx_constant_over_points` flag (m6_report.py:2324, :2345 print "check `cx_constant_over_points` in 27 of 27 files", which is an honest statement of what it does); the locked G3 recomputes it |
| one circuit label edited at one point | not required by plan 3.5 | accepted for the same reason (note 4) |
| unedited input | renders | renders, 30 files |

### B6. Read of the new prose (section 5 and the changed bullets)

Row by row against `notes/STATUS.md`, `prompts/003`-`005` and `reports/audits/006`:

| row | verdict |
|---|---|
| Q4 (key CX first, T alongside), Q5 (grid 10 ... $10^5$; matches the nine grid values in `T7_skqd_by_shots.csv`), Q7, Q10, Q11 ($\Sigma_T$ 445020 / 445024, none dominating), Q12 | correct |
| Q6 "runs used `twelve-hop` 18, `spinnet-hop` 21, `lsh-transcoder` 7, `lsh-diag` 3 (49 in all, from `loop.json`)" | correct as a quotation of `loop.json`; see the 49 / 50 question below |
| Q8 "Regenerate the 21 verification files ... the 27 verification files of this report" | true but mixed: the 21 of plan 004 are the 18 general/compressed files plus the 3 `twelve_r05_F2_005_*` files; the report reads 27 (18 + 9 `m7`) and the 3 `r05_F2` files are in `results/verify` (30 files) but not in the report. Wording note 2 |
| Q9 "no hook was changed" | consistent with plan 004 section 8 and STATUS (no hook change is logged); not checkable from a result file. Note 3 |
| N1, N3, N4, N5, N6, N7, N8, N9, N10 | match audit 006 and the data; N9 "all 48 archived programs" correct (48 = 4 seeds + 44) |
| **N2 "protocol: all points in one process; archive entries of `lsh-diag` one fresh worker per build"** | **wrong for variant `m7` (D1)** |

**49 or 50 proposer runs.** Neither number is supported by the artifacts. `loop.json` gives 49 and the ledger in STATUS sums to 49, so the rendered Q6 row quotes the committed record correctly, and "50 of the 52" (the owner report) is the running tally in the STATUS log ("Runs used 50/52", 2026-11-18), not the ledger. By files, the study holds 4 ideation outputs (`compress/ideation/*.md`) and 44 archived non-seed programs (17 `twelve-hop`, 19 `spinnet-hop`, 6 `lsh-transcoder`, 2 `lsh-diag`; the same 44 run folders under `scratch/proposer/`), i.e. **48 runs that left an artifact**. The ledger counts `spinnet-hop` as 21 = 1 + 20, but only 1 ideation + 19 programs exist (the r05 F2 run was skipped, `notes/STATUS.md` 2026-11-18; the log counted its slot, "spinnet 21 of 21"). So `loop.json` over-counts `spinnet-hop` by one and the running tally by one more. This is a pre-existing M7 record (T8 prints the same 21), not a step 8.5 error; I cannot exclude a run that left no file, but nothing records one. Recommend the owner report say "49 recorded in `loop.json` (48 runs leave a program or ideation file)" or 48, not 50.

### B7. Section 3 and T8: does any T comparison rest on one angle?

The five rewritten section-3 bullets (cheapest step at 2x2, 2x3, 2x4; compressed plaquette; `m7`) use $\bar T$ over the 21 points and the number of points, and print the counting-angle value only with the words "at the counting angle". The T8 paragraph names T9 and T11 as the computed answer. Remaining unlabelled single-angle $T$ values: the section-3 bullet "Against the package's own spin-network synthesis" (T5) prints "general 298 CX ($T(10^{-6})=7074$), compressed 275 CX ($T(10^{-6})=7598$)" without "at the counting angle" (m6_report.py:1250, unchanged from M7). It compares CX only, so no T claim rests on it, but plan 3.5 says a single-angle value may stay only when labelled (note 1).

## Defects

**D1 (blocking, wording; wrong claim).** The rendered report says that the angle counts use the protocol "all points in one process", twice:
- T9, first paragraph: "... Protocol: all points in one process." (`scripts/m6_report.py:2343`, `any_d['protocol']`);
- section 5, row N2: "protocol: all points in one process; archive entries of `lsh-diag` one fresh worker per build" (`scripts/m6_report.py:2577`, `S["protocol"]`, set at :2535).

Both take the `protocol` string of one arbitrary file, `D.angles[a_keys(D)[0]]`, which is a `general` or `compressed` file ("all points in one process", `isolated: false`). The 9 `m7` files say "one fresh interpreter per point (`PYTHONHASHSEED=0`) that builds the step first and then the terms" (`isolated: true`), which is plan D26, and the T8 paragraph in the same report says so. So T9 and N2 contradict T8 and the data for a third of the files. Guess: the builder printed one file's protocol instead of one string per variant. Fix: state both protocols (`general`/`compressed`: one process; `m7`: one fresh interpreter per point; `lsh-diag` archive entries: one fresh worker per build), computed from `protocol` / `provenance.parameters.isolated` of the files per variant; then re-render and re-run `--check` and `test_m8_report.py`.

## Notes (none blocks)

1. Section 3, the T5 bullet (m6_report.py:1250): the $T(10^{-6})$ values 7074 / 7598 etc. are counting-angle values and should say so.
2. Q8 row: say "the 21 files of plan 004 (18 + the 3 `twelve_r05_F2_005` files) were regenerated; this report reads 27 (18 + 9 `m7`), all on the pattern-complete cover".
3. Q9 row: "no hook was changed" is typed, not computed; fine as a statement of the plan's default, but it has no file behind it.
4. The renderer's "(checked)" statements for constant CX and constant labels (T9, T10) rest on the files' own `summary.checks` flags; the locked tests G3/G4 recompute them. Not required by plan 3.5.
5. The 27 committed `angles` files have 5 `summary.checks` keys; the builder's new `clean_tree` check (m8_angles.py:105) is not in them (made at 087e3155, before it existed). The new check, unit-tested (`test_an_angles_file_made_on_a_dirty_tree_is_not_a_pass`), is correct for future runs. Their provenance records `m8_angles.py` at its sha before this edit; that is consistent with commit 087e3155, but a re-generation after this commit would change the file sha in provenance.
6. Wording in the new prose: "worker process" and "audit guard" (T11, first paragraph and T8) are not defined; "key′" uses the Unicode prime instead of LaTeX ($\mathrm{key}'$) in 8 places; the table headers "T(1e-6)", "T sum" are plain text (same convention as T3/T4). No number in the new sections lacks a source: every figure is computed from the JSON files except the quoted "about 15 %" (N1/Q12), which names testers 057 and 060 and says it is not recomputed.

## Summary

| item | passed | failed |
|---|---|---|
| A: m8 results tests (G0-G5, H1-H4), slow included | 112 | 0 |
| B: m8 report tests | 7 | 0 |
| B: unit suite | 644 | 0 |
| B: m1-m7 not-slow acceptance | 467 | 0 |
| own recomputations (hand numbers, T9/T10/T11, stop conditions, refusals) | 77 + the tables above | 0 (one wording defect, D1) |
| pending | 0 | |
