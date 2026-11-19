# Tester report 069 — M8 audit 007 notes N-A to N-G, re-check (mode `step`)

- Date: 2026-11-19
- Git commit (HEAD): `25a13a39`. Uncommitted and under test: `scripts/m6_report.py` (sha256 `9e22a923…1a88c`, printed in the render's first paragraph), `tests/unit/test_m6_report_script.py`, `docs/METHODS.md` (§14 only).
- Prompt in force: `prompts/005-m8-multi-angle-t-fallback-table-final-report.md` (locked `fenc-acceptance-v4`), on top of 003 as amended by 004.
- Related reports: `reports/audits/007-m8-milestone-audit.md` (notes N-A to N-G), `reports/tests/067` (previous step recheck), `reports/tests/068` (gate), `reports/tests/060`, `057`.
- Environment: conda env `coding`, `taskset -c 16-17` only (unit suite `-n 2`, renders on core 16), `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC`, `FENC_RESULTS` unset. No seed (deterministic).
- Helpers and raw numbers: `scratch/tester/069/` (`env.sh`, `unit.sh`, `unit.log`, `render_with_m7/`, `render.log`, `check.log`, `rep_tests.log`, `md.diff`, `tshare.py`/`tshare.out`, `rr.py`/`rr.out`, `chk.json`). A detached worktree of HEAD plus the three uncommitted files was used for the render and the acceptance test; removed afterwards. Nothing was written to `src/`, `tests/acceptance/`, `results/`, STATUS or the prompts.
- Path note: `~/.claude/bin/next-num` resolves to the repository root; this study numbers its own `reports/tests/`, so 069 is used.

## Verdict: FAIL (two small defects, both introduced by the new T9 prose; everything else passes)

Counts: 647 unit passed, 0 failed (646 in 067, +1 new test); 7 of 7 `test_m8_report.py`; `--check` PASS (30 files); pending 0; new failures against 067: 0 tests, but 2 defects in the render (below). Notes: N-A, N-B, N-C, N-D, N-F, N-G resolved and correct; N-E resolved except for the two defects, which sit in items N-E (ii) and (iii).

## Commands

```
source scratch/tester/069/env.sh
taskset -c 16-17 vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -c $P/pytest.ini --rootdir $P -n 2 -q $P/tests/unit      # unit.sh, background
git worktree add --detach scratch/tester/069/wt HEAD ; cp the 3 uncommitted files in
python scripts/m6_report.py --with-m7 --out scratch/tester/069/render_with_m7                  # worktree, real results (git diff HEAD -- results is empty)
python scripts/m6_report.py --with-m7 --check --out scratch/tester/069/render_with_m7
python scripts/m6_report.py --with-m7 --out wt/.../results/report ; pytest-safe wt/.../tests/acceptance/m8/test_m8_report.py
cmp of tables/ and figures/ against $P/results/report (committed);  diff of five_encodings_report.md  (md.diff)
python scratch/tester/069/tshare.py ; python scratch/tester/069/rr.py                         # my own recomputations
git diff --stat HEAD ; git status --short src tests/acceptance results vendor
```

## Checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1 | unit suite `tests/unit` | all pass | 647 passed, 0 failed, 298.9 s | exact | PASS |
| 2 | `--with-m7 --check` of the real results, rendered into scratch | pass | `CHECK PASS: 30 files identical to a fresh render` | byte-exact | PASS |
| 3 | `tests/acceptance/m8/test_m8_report.py` against that render | 7 pass | 7 passed in 12.6 s | exact | PASS |
| 4a | T1–T8 CSVs, T9 CSVs, `T10_sources.csv`, T11 CSVs, `provenance.csv`, 3 figures vs committed `results/report` | identical | all 26 files byte-identical (`cmp`) | byte-exact | PASS |
| 4b | only `T10_step_sources.csv` changes among the T9–T11 CSVs | yes | yes; it gains 3 columns (T in uncompressed circuits at the counting angle, its share, the mean share); first 9 columns unchanged | exact | PASS |
| 4c | in the worktree's `results/report` after the render, files that differ from HEAD | md + `T10_step_sources.csv` | exactly these two (`git status`) | n/a | PASS |
| 5-A | T shares for two steps recomputed from the angles JSON (my script uses the complement: step $T$ minus $T$ of the circuits whose `source` is not `uncompressed`; also checks $\sum_c T_c=T_{\rm step}$ at all 21 points) | equal to the CSV | `m7 spinnet 2x3`: $T_{\rm unc}=1600$, counting-angle share 0.144613, mean over 21 points 0.142287; `m7 twelve 2x2`: 768, 0.136267, 0.132810; (also `compressed spinnet 2x4`: 155468, 0.972660, 0.972718; `m7 lsh 2x2`: 0; `m7 spinnet 2x2`: 768, 0.198861, 0.194092). All equal the CSV to 6 digits; $\sum_c T_c=T_{\rm step}$ at 105 of 105 rows | $10^{-6}$ | PASS |
| 5-A2 | counting angle is `prod:g2=4:2B=0:k=1` | yes | report line 650 defines it so; the code (`t_share`) selects that point | n/a | PASS |
| 5-A3 | new T10 paragraph numbers | 0.0–5.8 % CX; 11.5–19.4 % $T$ (mean); per encoding; counting 11.6–19.9 % | match T10 rows (twelve 13.3/12.0/11.5 %, spinnet 19.4/14.2/12.9 %; counting 11.6 % twelve 2x4, 19.9 % spinnet 2x2) and audit 007 N-A | n/a | PASS |
| 5-B | N2 row quotes: "3 of 63 builds, all at 2x4, up to 26 $T$" | plan 005 §2 P4 | P4: "3 that differ are `lsh` 2x4 (by +26, +15, −17 T)", "3 of 63 builds"; `scratch/planner/p005/history_summary.txt` same | n/a | PASS |
| 5-B2 | "up to 72 $T$ in tester 060" | tester 060 | 060 item 1: "(2,0.375,0.37): 2318 in the sweep, 2246 cold … spread up to 72 T (3%)" | n/a | PASS |
| 5-B3 | N2 row says "a convention", names the effect, no "Resolved by Q10" | yes | present; METHODS §9 line 94 states the protocol (the word "convention" is the report's, the rule is METHODS') | n/a | PASS |
| 5-C1 | "48" computed | `len(entries)` over rerank | `n_archived(D)` = 18+20+7+3 = 48 (my count of the four rerank files); the 6 remaining places read `n_archived(D)`; the test uses a 16-entry fixture and checks "16" | exact | PASS |
| 5-C2 | "+14 % to +16 %" | testers 057, 060 | 060 check 2e: generic couplings 2608 to 2666 $T$ against 2294, i.e. +13.7 % to +16.2 %; at $\theta=0.37$: 2616, 2658, 2666 → +14.0 % to +16.2 %; 057: "about 15 %". Rounded range is right; it is still a quoted constant (`LSH_DIAG_GENERIC_EXCESS`, marked QUOTED), as the audit allowed | n/a | PASS |
| 5-C3 | Q6 residual computed | per-task residual | "runs recorded minus archived non-seed programs minus one ideation run, per task: `twelve-hop` 0, `spinnet-hop` 1, `lsh-transcoder` 0, `lsh-diag` 0". Checked: 18−17−1, 21−19−1, 7−6−1, 3−2−1 (entries 18/20/7/3 incl. 4 seeds) | exact | PASS |
| 5-D | N-D sentence numbers | 21344/21384/21360; depth 92/104/118 against archive | archive `key`: r05-F4 (843, 21344, 92, 11), r05-F3 (843, 21360, 104, 11), r05-F1 (843, 21384, 118, 11). Report: "$T$ 21344, against 21384, 21360 for the other round-5 entries, at equal CX; … lowest depth (92 against 118 and 104); … ranks 2, behind `r05-F1-005` by 4 $T$ of 445024, without dominance". All true; $T$ sums 445024 and 445020, F1 lower/equal/higher than F4 at 11/1/9 of 21 points (my recount) | exact | PASS |
| 5-D2 | old wrong "fixed by depth" removed | gone | gone (test asserts it too) | n/a | PASS |
| 5-E1 | Direct answer vs T10 rows | consistent | "Fallbacks … 0 (in all 18 rows)" = column 9 sums to 0 over 18 rows; `compressed`: `twelve` diagonal + every hop (3+21 of 3+21+6 circuits), `spinnet` same, `lsh` diagonal + every hop + every transcoder; `m7`: `twelve` diagonal, `spinnet` diagonal, `lsh` none. Matches the T10 rows (uncompressed circuits 5/1/5/1/7/0 … ; CX in uncompressed 0 for twelve, 8/20/32 for spinnet, 0 for lsh) | n/a | PASS |
| 5-E2 | "7 further entries change rank" | 7 | my recount from `results/rerank/spinnet-hop.json`: 9 entries move between `ranking_single` and `ranking_multi`; minus the adopted `r05-F4-005` and `r05-F1-005` (named in the sentence before) = 7; the list in the line has 7 entries (`r02-F1`, `r02-F2`, `r04-F1..F4`, `r05-F3`) | exact | PASS |
| 5-E3 | generic angles mapped to couplings | $\theta=-0.91$ at ($g^2=2$, $m=0.375$), others at ($4$, $0.75$) | `tasks.DIAG_POINTS` = {0.37: (4, .75), −0.91: (2, .375), 1.7: (4, .75)}, other θ: the first point; report states exactly this | n/a | PASS |
| 5-E4 | PYTHONHASHSEED, fresh interpreter, seed program defined at or before first use | yes | "fresh interpreter (a new Python process that has built nothing before)" at T8 (first use, line 644); PYTHONHASHSEED defined in T9; "seed program" defined in the T8 loop paragraph (line 558). Definition of PYTHONHASHSEED is accurate (fixes the hash seed of str/bytes, hence set order of strings) | n/a | PASS |
| 5-F | N-F METHODS sentence | evaluator decides fallback in the parent by comparing delivered circuit with baseline; counter as aid | present (METHODS §14 "Baseline record"); matches audit 007 N-F | n/a | PASS |
| 5-G | N-G METHODS sentence | max-aggregation: $\Sigma_T/n=\max_\eta\bar T_\eta\le\frac1n\sum_p\max_\eta T_{\eta,p}$, equal in this archive | present; the inequality is right ($\max$ of sums $\le$ sum of $\max$); "equal for all 18 `twelve-hop` entries" is the audit's number (not recomputed here) | n/a | PASS |
| 6a | no literal template placeholder in the render | none | **FAIL**: report line 652 ends "…and {n_pts[0]} points answer it." (the committed render says "21 points answer it") | n/a | **FAIL** (D1) |
| 6b | changed prose says only true things | none wrong | **FAIL**: line 652 "(the first three are the angles at which the evaluator proved every archived program exact; …)" now follows the regrouped list "$\theta\in\{0.37, 1.7, 0.123, -2.9\}$ at (4, 0.75); $\theta\in\{-0.91\}$ at (2, 0.375)", so the first three printed are 0.37, 1.7, 0.123; the evaluator's three are 0.37, −0.91, 1.7 (`tasks.THETAS`) | n/a | **FAIL** (D2) |
| 6c | plain-text math in changed prose | none | none: new math is `$\theta\in\{-0.91\}$ at ($g^2=2$, $m=0.375$)`, `$T(10^{-6})$`, `$T$ 21344`; the remaining braces found by regex (`{N_q}`, `{key}`, `{CX}`…) are LaTeX in the unchanged text (same lines in the committed render) | n/a | PASS |
| 6d | undefined jargon in the changed prose | none | none new ("diagonal", "hop" are the term names defined in T3; "counting angle" defined line 650; "fresh interpreter", "PYTHONHASHSEED", "seed program" now defined) | n/a | PASS |
| 7 | files changed outside the three, scratch and STATUS | none in the study | `git diff --stat HEAD` inside the study: `docs/METHODS.md`, `scripts/m6_report.py`, `tests/unit/test_m6_report_script.py` only; `src`, `tests/acceptance`, `results`, `vendor`: empty. (Five repository-level files are also modified, `.claude/agents/planner-fable.md`, `CLAUDE.md`, `prompts/README.md`, `prompts/ROUTING.md`, `scripts/run_gate.py`: they were already modified in the session's initial `git status`, outside the study, not part of this step.) m1–m7 acceptance tests therefore not re-run | n/a | PASS |

## Failing items

**D1. A template placeholder is printed in the T9 paragraph (report line 652).**
- Output: `…the question is whether one angle is representative, and {n_pts[0]} points answer it.`
- Where (source): `scripts/m6_report.py`, `t9_lines`, the new second string of the "Protocol (read from the files …)" `A(...)`: it is `"so that the iteration order of sets, … and {n_pts[0]} points answer it."` without the `f` prefix (the preceding piece is an f-string, the continuation is not).
- Why the checks missed it: the `--check`, the locked `test_m8_report.py` and the new unit test do not look for this text; the unit test only checks the new sentences.
- Cause (guess, high confidence, it is visible in the source): a missing `f` on the continuation line when the sentence was split in two.
- Suggested fix for the builder: add the `f` prefix (and a unit assertion `"{n_pts" not in md`; better a general assertion that no `{identifier}` outside `$…$` appears in the render).

**D2. "the first three" no longer names the evaluator angles (report line 652).**
- The regrouping by coupling (N-E ii) reorders the listed angles; the sentence that follows still says "the first three are the angles at which the evaluator proved every archived program exact". It is a mislabel of which angles (0.123 is not an evaluator angle; −0.91 is).
- Cause (guess): the grouped listing was added without updating the sentence. Suggested fix: name the angles, e.g. "(the angles 0.37, −0.91 and 1.7 are those at which the evaluator proved every archived program exact; all five are the angles of the tester reports …)", with the three read from `fenc.compress.tasks.THETAS`.

## Minor remarks (no action required)

- The new unit test pins the Q6 fallback wording and the N-A–N-E sentences, but it has no negative test for unformatted braces; D1 shows the value of one (see D1).
- The fixture change `key = e["key"] or [10**6]*4` (invalid entries never best) is a test-fixture change only; it does not weaken a production check.
- "+14 % to +16 %" is a rounded quoted range (13.7–16.2 % from tester 060); it is labelled as quoted in the report and in the code.
- T10's markdown table prints the two share columns but not the absolute $T$ column (the CSV has it); fine.

## What this means

All seven notes of audit 007 are implemented and, apart from two wording defects in the T9 paragraph, factually right. The renderer is byte-reproducible (`--check` PASS), the T1–T8 tables, figures and the T9/T11 tables are byte-identical to the committed ones, only `T10_step_sources.csv` changed, and the T shares reproduce from the JSON. The `{n_pts[0]}` literal is a real rendering error in a committed-quality report; the second defect is a one-clause mislabel. Both are quick fixes for the builder, after which the check should be re-run (items 1–3 and the T9 line).

## Raw numbers

`scratch/tester/069/chk.json` (commit `25a13a39`, deterministic, no seed).
