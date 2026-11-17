# Tester report 038 -- M6 gate, mode `full`

- Date: 2026-11-17
- Git commit: `a91615f1` (HEAD; all suites ran on a clean worktree of it, `git status` empty)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (M6 rows 6.1/6.2; lock tag `fenc-acceptance-v2`)
- Mode: full (milestone gate: PENDING would count as FAIL; there is none)
- Related: `reports/tests/035-m5-gate-full.md` (M5 gate), `036-m6-step-6-1-report-script.md`, `037-m6-step-6-1-wording-recheck.md`; audit `reports/audits/004-m5-gate.md`; coordinator logs `scratch/coordinator/gate6/` (`unit.log`, `acceptance_m1..m5.log`, `status.txt`, `run_gate6.sh`)
- My raw numbers: `scratch/tester/038/spot.json`
- Worktree (read-only use): `/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_gate6`
- Environment of all my commands: `PATH=~/miniforge3/envs/coding/bin:$PATH`, `PYTHONDONTWRITEBYTECODE=1`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `unset FENC_SRC`, `taskset -c 15-17`, pytest via `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -c $WT/pytest.ini --rootdir $WT` with absolute test paths. No source, test or result file was edited; nothing committed.

## Verdict: PASS

## 1. Checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1a | coordinator logs, passed per folder (`status.txt`, rc of each) | all pass, rc 0 | unit 394 (31.9 s), m1 27 (143 s), m2 47, m3 125, m4 68, m5 57; every rc 0; `DONE` | exact | PASS |
| 1b | `grep -ciE "skipped\|xfail\|deselected\|xpassed\|warnings? summary"` in the 6 logs | 0 | 0 in each | exact | PASS |
| 1c | my own `--collect-only -m "slow or not slow"` in the worktree (same markers as the run) | = passed counts | unit 394, m1 27, m2 47, m3 125, m4 68, m5 57 = 718 collected = 718 passed | exact | PASS |
| 1d | `--collect-only -m slow` (acceptance) | as in 035 | m1 1, m2 4, m3 45, m4 15, m5 6 = 71 (identical to 035); unit has 0 slow | exact | PASS |
| 1e | acceptance counts vs 035 | unchanged | m1..m5 27/47/125/68/57 = 324, identical to 035 (1d there) | exact | PASS |
| 1f | unit count vs 035 | 379 + new tests | 379 -> 394: `git diff --name-status 49663548 a91615f1 -- tests` lists exactly one file, `A tests/unit/test_m6_report_script.py`; I ran it alone: 15 tests (`15 passed in 11.0 s`); 379 + 15 = 394 | exact | PASS |
| 1g | skip/xfail markers in `tests/acceptance` and `tests/unit` (`grep -rnE "pytest\.mark\.(skip\|xfail\|skipif)\|pytest\.(skip\|xfail)\|importorskip"`) | none | acceptance: none. unit: one *conditional* `pytest.skip` in `tests/unit/test_provenance_and_full_space.py:20` (fires only if `results/models/ks_references.json` is missing); it did not fire (0 skipped in `unit.log`, 394 passed) | -- | PASS (note) |
| 1h | lock: `git diff --name-only fenc-acceptance-v2 -- $P/tests/acceptance $P/pytest.ini` | empty | empty | exact | PASS |
| 1i | lock: `git ls-files --others --exclude-standard -- $P/tests/acceptance` | empty | empty | exact | PASS |
| 1j | vendor `sha256sum -c SHA256SUMS --quiet` in `vendor/su2qc-encoding-0eb4b72` | OK | OK | exact | PASS |
| 2a | worktree HEAD / cleanliness | `a91615f1`, clean | `a91615f1`, `git status --short` empty before and after `--check` | exact | PASS |
| 2b | `python scripts/m6_report.py --check --out results/report` in the worktree | PASS | `CHECK PASS: 18 files identical to a fresh render` (1 markdown, 3 figures, 14 CSV), rc 0, 2.2 s | byte-identical | PASS |
| 2c | `git_dirty_study` in every tracked `results/**/*.json` (recursive search of the key) | false everywhere | 78 of 78 JSON files carry the key and every instance is `false`; no exceptions | exact | PASS |
| 3a | spot number 1: T2 spinnet 2x3 $B=0$ flips tested 8801, undetected 1492, detected fraction 0.830474 | in `results/decoder/spinnet_2x3.json` | `flips` 8801, `detected` 7309 (8801 - 7309 = 1492), `detected_fraction` 0.8304738097943416 | rounding | PASS |
| 3b | spot 2: T7b spinnet = lsh 2x3, $g^2=4$, $B=0$, $10^4$ shots: error mean $5.16\cdot10^{-5}$ [$3.18\cdot10^{-5}$, $6.72\cdot10^{-5}$], size 463.8 [457, 473], captured weight 0.999993, total shots 320000 | recomputed from the 5 records in `results/skqd/spinnet_2x3_g4.json` | mean error $5.1630\cdot10^{-5}$, min $3.1778\cdot10^{-5}$, max $6.7163\cdot10^{-5}$, mean size 463.8, mean captured weight 0.9999929, 32 circuits $\times$ $10^4$ = 320000 | 3 sig. figs | PASS |
| 3c | spot 3: T3 twelve compressed plaq 2x2: 111 CX, 9 rotations, T(1e-6) 676, CZ 111, 4 ancillas, wires 16 | `results/counts/compressed_twelve_2x2.json` | `logical` cx 111, n_rot 9, `T_1e-6` 676, `cz_all_to_all` median 111 (seeds 7/8/9 all 111), ancillas 4, qubits 16 | exact | PASS |
| 3d | spot 4: $\theta=0.245, 0.156, 0.115$ at 2x2, 2x3, 2x4 | `parameters.theta` of `counts/general_twelve_2x{2,3,4}.json` | 0.24501194722475933, 0.15644331744992485, 0.11469820342078275 | rounding | PASS |
| 3e | spot 5: certificate counts: `gap_assumption_holds` false in 497 of 1620 records; `kato_temple_exact_E1` empty in 237 of 1620; 2x4 $B=1$ gap true in 0 of 270 | my own count over the 18 `results/skqd/*_g?.json` files | 1620 records; 497; 237; 0 of 270 | exact | PASS |
| 3f | no number of the plan/prototype typed into the report | the only numerals of the plan (>= 4 digits or >= 3 decimals) that reappear in the report | 28 of the plan's 36 such tokens appear in the report; every one of the 28 is also present in the result JSON text (e.g. 1158, 1480, 1492, 1620, 20261116, 0.375). They coincide because the plan quoted earlier measurements of the same quantities; none is absent from `results/`. The script has no numeric literal other than presentation constants (`SHOW_SHOTS = (100, 10000, 100000)`, `LEVELS`) and the pygridsynth reference; `scripts/m6_report.py` grep shows no table values | spot check | PASS |
| 3g | `kato_temple` key value must not appear | only `kato_temple_exact_E1` (labelled simulator-only) | `grep -o kato[_ -]temple[A-Za-z_0-9]*`: `kato_temple_exact_E1` 5 times, and nothing else; the bare key `kato_temple` (1620 times in the JSON) does not appear in the report or in the CSV tables; line 476 says the second-Ritz-value Kato-Temple interval is omitted because it is not rigorous (audit 004 N2) | exact | PASS |
| 3h | Weinstein only where `gap_assumption_holds` (audit 004 N2) | stated and applied | line 411: "`weinstein` is quoted only where `gap_assumption_holds` is true"; line 471 (certificate widths) restricts to records with `gap_assumption_holds`; T7d column "weinstein contains E0 (among gap holds)" | -- | PASS |
| 3i | 2x4 $B=1$ has no certified lower bound (audit 004 N2) | explicit statement | lines 452-454 and 476: "2x4, $B=1$ has no certified lower bound on $E_0$ anywhere in this grid (... `gap_assumption_holds` is true in 0 of 270 records)"; matches 3e | exact | PASS |
| 3j | audit 004 N1 (recall tie-dependence) | captured weight primary, recall labelled tie-dependent with min/max | T7b header "captured weight ... **primary**", "recall ... (tie-dependent)" with [min, max]; line 475 | -- | PASS |
| 3k | audit 004 N4 (shots per circuit; totals; 5-seed maximum, not a confidence level) | stated | lines 274-278, 280 (totals in parentheses), 477 | -- | PASS |
| 3l | audit 004 N5 (sector-known is the operational decoder statistic; caveats a-c) | stated | T2 intro (sector-known columns operational), line 478 (denominator depends on sectors, `twelve` 2x4 is a 2000-string estimate) | -- | PASS |
| 4 | `tests/unit/test_m6_report_script.py` (run once, worktree) | pass | 15 passed in 11.0 s | -- | PASS |

## 2. Observations (not failures)

- The unit suite contains one conditional skip (`test_provenance_and_full_space.py:20`) that guards a missing results file; with the results committed it never fires. It is not a skip in the sense of the hard rule (no unconditional skip, no xfail, nothing deselected), and the log shows 0 skipped.
- The `twelve` bit-reproducibility caveat (audit 004 N3: reproducible bit for bit only on the recorded machine and BLAS build) is outside the four constraints you named; I did not check that it is stated in section 4 of the report.
- The report's 237 `kato_temple_exact_E1` empties and 497 gap failures are reproduced exactly by my independent count, so the T7d text agrees with the data.

## 3. Failures

None.

## 4. Counts

Passed 718 (unit 394 + acceptance 324), failed 0, pending 0, skipped 0, new failures versus 035: 0. Added since 035: 15 unit tests (`test_m6_report_script.py`). I did not re-run the full suites (coordinator's logs audited as instructed); `acceptance-check` is replaced by the plan 002 section 9 lock commands (1h, 1i, 1j), as STATUS notes that `acceptance-check` does not fit this subfolder.
