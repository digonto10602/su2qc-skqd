# Tester report 062 -- M7 gate, mode `full`, milestones m1-m7

- Date: 2026-11-18
- Git commit: `28520643` (HEAD). All suites ran in a clean detached `git worktree` of this commit (so untracked `scratch/` could not influence provenance checks); the worktree was removed afterwards.
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` as amended by `prompts/004-m7-pattern-complete-cover-evaluator-amendment.md` (lock tag `fenc-acceptance-v3`, tag commit `8505aba7`). Gate row: "tester full on m1-m7 at fenc-acceptance-v3".
- Mode: full (milestone gate: PENDING would count as FAIL; there is none).
- Related: M6 gate report `reports/tests/038-m6-gate-full.md` (template and comparison), step reports `061-m7-step-7-6-variant-m7-check.md`, `060-m7-r02-lsh-diag-final-check.md` (and 041-059 for the rest of M7).
- Raw numbers and logs: `scratch/tester/062/` (`summary.json`, `unit.log`, `unit_rerun_ro_seeds.log`, `acceptance_m{1,2,3,4,5,7}.log`, `status_lane{1,2}.txt`, `archive_checks.txt`, `m6_report_check.txt`, `collect.txt`, `seedperm_main_tree.txt`, `lane.sh`, `env.sh`). Nothing was written to `results/` or the study root.
- Environment of every command: `PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src`, `FENC_SRC` unset, `ulimit -v 12000000`, `taskset` on cores 10,11,13-17 only, pytest through `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe` (a memory-capped systemd scope; I set `PYTEST_MEM_MAX=8G` per lane) with `-n 3` or `-n 4` workers (pytest-xdist 3.8.0) and `-m "slow or not slow"` (so every slow row ran), absolute test paths. No source, test, result, archive or STATUS file was edited; nothing was committed.

## Verdict: PASS (with one note on the acceptance-check tool and one test-environment note)

## 1. What was asked

Run the full gate for milestone M7 of the five-encodings study: every unit test and every acceptance test of milestones m1-m7 including all slow rows (the 2x4 lattices and the exhaustive pattern scans), the acceptance-lock check, the M6 report `--check` with the new `--with-m7` flag, the consistency check of the four compression-loop archives (`twelve-hop`, `spinnet-hop`, `lsh-transcoder`, `lsh-diag`), and the lock commands of plan 002 section 9. Compare with the M6 gate (report 038) and say what is new and whether anything regressed.

Terms used below. *Acceptance test*: a test written by the planner and locked (byte-identical to the tag `fenc-acceptance-v3`), the definition of "correct". *Unit test*: a test written by the builder. *Slow row*: a test marked `slow` (minutes; 2x4 lattices, exhaustive scans over input patterns). *Pattern cover*: for a hopping term, the list of all distinct local occupation patterns of the qubits it touches; "pattern-complete" means every pattern that can occur on the lattice is tested, not just one representative per label. *Archive*: the record of every candidate circuit program tried by the compression loop, with its measured cost key. *Stop reason b*: the loop stopped because its round maximum was reached.

## 2. What was done

Commands (all from the clean worktree `$D` unless stated; `$PS` = `pytest-safe`):

```
# lane 1: taskset -c 10,11,13 $PS -n 3 -q -rfEsxX --durations=10 -m "slow or not slow" $D/tests/<suite>   for unit, acceptance/m1, m2, m4, m5
# lane 2: taskset -c 14,15,16 same, for acceptance/m3, acceptance/m7          (scratch/tester/062/lane.sh)
# unit re-run (see 4a): chmod a-w on 4 seed programs in the worktree, taskset -c 10,11,13-17 $PS -n 4 ... $D/tests/unit
python scripts/m6_report.py --with-m7 --check
python -m fenc.compress.archive --task <task> --check        # four tasks
git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # repo root
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini
sha256sum -c SHA256SUMS --quiet     # in vendor/su2qc-encoding-0eb4b72
~/.claude/bin/acceptance-check      # repo root
```

### Results

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1 | unit, all (`tests/unit`) | all pass | **591 passed, 0 failed, 0 skipped, 0 xfail** in 75.9 s (`-n 4`). Its first run (`-n 3`, 115.0 s) gave 590 passed + 1 failed, explained in 4a | exact | PASS |
| 2 | acceptance m1 | all pass | 27 passed in 224.9 s (1 slow row: `test_M1_F1_full_space_route_at_2x2`, 204.8 s) | exact | PASS |
| 3 | acceptance m2 | all pass | 47 passed in 14.0 s | exact | PASS |
| 4 | acceptance m3 (includes `test_pattern_cover.py`) | all pass | 244 passed in 224.6 s (95 slow). `test_pattern_cover.py` = 119 tests = 244 - 125 | exact | PASS |
| 5 | acceptance m4 | all pass | 68 passed in 60.4 s | exact | PASS |
| 6 | acceptance m5 | all pass | 57 passed in 26.7 s | exact | PASS |
| 7 | acceptance m6 | (no folder, as stated) | no `tests/acceptance/m6` exists | -- | N/A |
| 8 | acceptance m7 | all pass | 243 passed in 327.0 s (98 slow; slowest `test_M7_E9_full_mode_on_the_seed[spinnet-hop]` 99 s) | exact | PASS |
| 9 | skipped / xfailed / xpassed / deselected / warnings in the 7 logs (`grep -ciE`) | 0 | 0 in every log | exact | PASS |
| 10 | skip/xfail markers in `tests/` (`grep -rnE "pytest\.mark\.(skip\|xfail\|skipif)\|pytest\.(skip\|xfail)\|importorskip"`) | none unconditional | one conditional `pytest.skip` (`tests/unit/test_provenance_and_full_space.py:20`, fires only if `results/models/ks_references.json` is missing); it did not fire. Same as in 038 | -- | PASS (note) |
| 11 | collected = passed (my own `--collect-only -m "slow or not slow"`, `collect.txt`) | equal | unit 591, m1 27, m2 47, m3 244, m4 68, m5 57, m7 243; total 1277, equal to passed 1277 | exact | PASS |
| 12 | `python scripts/m6_report.py --with-m7 --check` | PASS | `CHECK PASS: 22 files identical to a fresh render` (the 18 files of 038 plus `tables/T8_loop_{entries,rounds,tasks}.csv` and one more table; the folder has 1 markdown, 3 figures, 18 tables; `stacked_cx_per_step.pdf` is rewritten), rc 0, 5 s; worktree still clean afterwards | byte-identical | PASS |
| 13a | archive `twelve-hop --check` | consistent | `consistent (18 entries)`, rc 0 | exact | PASS |
| 13b | archive `spinnet-hop --check` | consistent | `consistent (20 entries)`, rc 0 | exact | PASS |
| 13c | archive `lsh-transcoder --check` | consistent | `consistent (7 entries)`, rc 0 | exact | PASS |
| 13d | archive `lsh-diag --check` | consistent | `consistent (3 entries)`, rc 0 | exact | PASS |
| 14 | `compress/archive/<task>/loop.json` exists with `stop_reason` b (all four) | b | all four exist; `stop_reason: "b"`, `stop_reason_text: "round maximum reached"` | exact | PASS |
| 15 | lock: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` | empty | empty | exact | PASS |
| 16 | lock: `git ls-files --others --exclude-standard` on the same two paths | empty | empty | exact | PASS |
| 17 | vendor `sha256sum -c SHA256SUMS --quiet` in `vendor/su2qc-encoding-0eb4b72` | OK | OK, rc 0 | exact | PASS |
| 18 | `~/.claude/bin/acceptance-check` (repo root) | PASS | `FAIL: tests/acceptance/ does not exist`, rc 1 | -- | NOT APPLICABLE (see 4b) |
| 19 | no processes left; study `git status` outside `scratch/` | nothing new | no pytest or lane process left; the only change outside `scratch/` is `notes/STATUS.md` (2 insertions, 1 deletion), edited by the coordinator, not by me | -- | PASS (note) |

Counts: passed 1277 (unit 591 + acceptance 686), failed 0, skipped 0, xfail 0, pending 0, errors 0.

Per-suite wall times above are for the parallel lanes: lane 1 (unit, m1, m2, m4, m5) 115 + 225 + 14 + 60 + 27 s; lane 2 (m3, m7) 225 + 327 s. No suite came near the 30-minute limit.

### Comparison with the M6 gate (report 038)

| suite | 038 (M6, `a91615f1`) | 062 (M7, `28520643`) | change |
|---|---|---|---|
| unit | 394 | 591 | +197 |
| m1 | 27 | 27 | 0 |
| m2 | 47 | 47 | 0 |
| m3 | 125 | 244 | +119 (`test_pattern_cover.py`, 50 of its tests slow; m3 slow rows 45 -> 95) |
| m4 | 68 | 68 | 0 |
| m5 | 57 | 57 | 0 |
| m7 | none | 243 (98 slow) | new |
| total | 718 | 1277 | +559 |

- **Regressions: none.** m1, m2, m4, m5 counts are identical to 038 and all pass; m3 contains the 125 old tests plus 119 new ones, all pass.
- **New in unit (+197):** the new files `test_compress_archive.py` 24, `test_compress_evaluator.py` 12, `test_compress_lsh_tasks.py` 15, `test_compress_soundness.py` 47, `test_compress_stubs.py` 9, `test_m7_counts_script.py` 5, `test_terms_m7.py` 21, `test_verify_pattern_cover.py` 52 (185 together, from `git diff --name-status a91615f1 HEAD -- tests`) plus 12 added to existing files (`test_m6_report_script.py` went from 15 to 25; the rest +2 in the other modified unit files).
- **New in acceptance:** `m3/test_pattern_cover.py` (119) and `m7/` five files (243), all inside the v3 lock (check 15). `tests/acceptance/conftest.py` also changed since 038; it is the same file locked by v3 (check 15 is empty).
- Nothing was collected but not run, so there is no hidden "pending".

## 3. What the result means

Every locked acceptance test of milestones 1-5 and 7, including the new exhaustive pattern-cover scans, passes at the locked tolerances. The 2x4 slow rows all ran (95 in m3, 98 in m7, 15 in m4, 6 in m5, 4 in m2, 1 in m1). The unit suite of the new M7 machinery (evaluator, soundness controls, archive, LSH tasks, variant m7 terms) passes. The compression-loop archives of the four tasks are internally consistent and each loop is closed with stop reason b, matching STATUS. The M6 report, re-rendered with the m7 variant and the loop section T8, is byte-identical to a fresh render. The locked tests, `pytest.ini` and the vendored package are unchanged from their locks.

## 4. Problems, assumptions, notes

a. **One unit test failed in the first run, and it is an artefact of my clean worktree, not of the code.** `tests/unit/test_compress_archive.py::test_committed_seed_programs_are_read_only_and_identical` asserts that the four seed programs `compress/programs/<task>/seed/000-general.py` carry no owner-write bit. In the study folder they are mode 0444 (`ls -l`). Git records only the executable bit (the index mode is `100644` for the file), so a fresh `git worktree` checkout creates them as 0644 and the assertion `not st_mode & S_IWUSR` fails (`st_mode = 33188 = 0o100644`). Evidence that the code is fine: (i) the same single test PASSES in the study folder itself (`seedperm_main_tree.txt`: `1 passed in 0.34 s`); (ii) after `chmod a-w` of the four files in my (scratch) worktree, the whole unit suite gave 591 passed in 75.9 s (`unit_rerun_ro_seeds.log`). I did not edit any file of the study. Guess at a latent consequence (not a failure of the code): this test, and the gate's reliance on a clean checkout, depends on a file mode that a clone does not preserve; the coordinator may want to know that a fresh clone will fail this one unit test unless the seed files are made read-only by the checkout step. I did not weaken or skip the test.

b. **`~/.claude/bin/acceptance-check` does not apply to this folder.** The script does `cd $(git rev-parse --show-toplevel)`, looks for `tests/acceptance/` at the repository root (the package's folder, which does not exist) and for the newest tag named `acceptance-vN` (the repository has none; this study's tags are `fenc-acceptance-v1..v3`). It therefore prints `FAIL: tests/acceptance/ does not exist` regardless of the study state. STATUS already records "`acceptance-lock`/`acceptance-check` do not fit this subfolder; use plan 002 section 9 commands", and report 038 substituted the same lock commands. I ran the tool as intended, report its output honestly, and treat checks 15-17 (empty diff against `fenc-acceptance-v3` for the acceptance folder and `pytest.ini`, no untracked acceptance files, vendor checksums OK) as the operative lock test. If the coordinator reads the tool's FAIL line literally as "verdict FAIL", it would be a false alarm of the tool, not tampering; I flag this for the coordinator to decide, and the verdict above rests on the operative lock commands.

c. **The `m6_report.py --check` without `--with-m7` now reports a difference** (`CHECK FAIL`, 8 files differ plus 3 `T8_loop_*.csv` only in the committed folder). This is by design: the committed `results/report` was rendered with `--with-m7` at commit `28520643` (the commit message says so), and the flag changes tables T3, T4, T6, adds T8 and the stacked-CX figure. The requested check (`--with-m7`) passes. Anyone running the plain `--check` on the committed folder will see this; it is not a regression.

d. **Memory:** I did not measure peak resident memory per worker (the systemd scope capped each lane at 8 GB; the free memory of the machine stayed at 12-16 GB available during the runs; no worker was killed). The limit `ulimit -v 12000000` caused no failure.

e. I did not re-run `scripts/m7_counts.py` or the benchmark (not in scope for this gate step; the benchmark mode comes after the auditor). The M7 result files were checked only through the tests and the report `--check`, not re-generated.

f. `notes/STATUS.md` in the study tree has an uncommitted 2-line change made by the coordinator during my run; the commit `28520643` that I tested does not include it.

## 5. Counts for the caller

Passed 1277, failed 0, pending 0, skipped 0, xfail 0; new failures versus 038: 0 (one environment artefact explained and cleared in 4a); `acceptance-check` tool not applicable (4b).
