# Tester report 010 -- M2 gate, mode `full` (milestones 1..2, committed state 26c8aef0)

- Date: 2026-11-17
- Git commit tested: `26c8aef0` (clean detached worktree; the main tree's HEAD had moved to `7ca13a1f` and carries uncommitted M3 work, neither is part of this gate). Worktree removed at the end (`git worktree remove --force`); no other git operation performed.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 5 M2, section 7 (T1-T9), section 9 (lock check).
- Related: `reports/tests/002-m1-gate-full.md` (M1 gate), `003, 004, 006, 007, 008` (M2 steps 2.1-2.5).
- Raw numbers: `scratch/tester/m2_gate_010.py` -> `scratch/tester/m2_gate_010.json` (cross-encoding table); pytest logs and script logs were in the session scratchpad. Seed: study `SEED` 20261116 (2x4 decoder sample, replayed by the script); everything else deterministic (ARPACK start vector for 2x4 sectors is unseeded, see STATUS / audit 001 N1).

## Commands (worktree W = scratchpad/wt_m2gate, STUDY_W = W/five_encodings_skqd_v1)
```
git worktree add --detach W 26c8aef0
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
P="taskset -c 9-17 STUDY_W/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe"
$P -n 4 -rA STUDY_W/tests/unit                         # unit, all (no M3 stub tests exist at 26c8aef0)
$P -n 4 -rA -m "not slow" STUDY_W/tests/acceptance/m1
$P -n 4 -rA -m "not slow" STUDY_W/tests/acceptance/m2
$P -n 4 -rA -m slow STUDY_W/tests/acceptance/m2
$P -n 4 -rA -m slow STUDY_W/tests/acceptance/m1        # F1
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance
taskset -c 9-17 STUDY_W/vendor/su2qc-encoding-0eb4b72/tools/run-capped python scripts/m2_decoder.py   # 5.4 s
taskset -c 9-17 STUDY_W/vendor/su2qc-encoding-0eb4b72/tools/run-capped python scripts/m1_references.py # 8.0 s
python scratch/tester/m2_gate_010.py STUDY_W scratch/tester/m2_gate_010.json
(cd STUDY_W/vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS)
```
The pytest header printed the sources used: fenc, skqd and vendored su2plaq all from the worktree (`FENC_SRC` unset).

## Results

| # | check | expected | got | tolerance | verdict |
|---|---|---|---|---|---|
| 1 | unit tests (`tests/unit`, 83 collected) | all pass | 83 passed, 0 failed, 0 skipped (5.5 s) | - | PASS |
| 2 | m1 acceptance, not slow | all pass | 18 passed (13.0 s) | - | PASS |
| 3 | m1 acceptance, slow (F1 full-space route 2x2) | pass | 1 passed (175 s) | - | PASS |
| 4 | m2 acceptance, not slow | all pass | 43 passed (12.2 s) | - | PASS |
| 5 | m2 acceptance, slow (D2 3-twelve, D2 3-lsh, L2 2x3, T1 [4-40]) | all pass | 4 passed (7.5 s) | - | PASS |
| 6 | total acceptance m1+m2 | 66 | 18+1+43+4 = 66 passed, 0 failed, 0 pending, no skip / xfail / NotImplementedError in any log | - | PASS |
| 7 | lock: tests/acceptance and pytest.ini vs tag `fenc-acceptance-v1` | no output | no output | - | PASS |
| 8 | lock: untracked files in tests/acceptance | no output | no output | - | PASS |
| 9 | `m1_references.py` energies vs committed `results/models/ks_references.json` (6 levels x 12 cells) | max abs diff <= 1e-12 | 3.29e-14 (E0 2.49e-14); script's own diff to `data/references.json` 2.22e-14, status PASS | 1e-12 | PASS |
| 10 | same file: other leaves | informational | W 1.10e-13, E_max 1.35e-13 (unseeded ARPACK, expected), dt 6.1e-16, dims, m exact | T2 (W 1e-6, dt 1e-8) | PASS |
| 11 | `m2_decoder.py` vs committed `results/decoder/*.json` (9 files) | integers exactly equal; fractions equal | all 9 files: every non-provenance, non-`wall_s` leaf identical (counts exact, fractions and random_acceptance max abs diff 0.0; 33-37 non-float leaves per file, 0 mismatches) | exact | PASS |
| 12 | cross-encoding consistency (table below) | spinnet and lsh support = basis dim; `a = support / 2^n`; twelve support >= dim | all 36 cell checks hold (`m2_gate_010.json`, `ok: true`) | exact | PASS |
| 13 | vendor `sha256sum -c SHA256SUMS` | 287 OK | 287 OK, 0 failed (main-tree vendor folder also OK); the 3 unlisted files are `SHA256SUMS`, `SOURCE.md`, `refs/paulo/SOURCE.md` (provenance notes, as before) | exact | PASS |

### Provenance dirty flags (reported, not a failure)
In the worktree run (clean checkout) the `git_dirty_study` flag in the regenerated files is `false` only for the first file written by `m2_decoder.py` (`twelve_2x2.json`) and `true` for the other 8 and for `ks_references.json` (the script's own earlier outputs count as modifications). This is the known issue in STATUS (fix queued for the builder). The committed files carry `git_dirty_study: true` for all 9 decoder files and `false` for `ks_references.json` (commit 317de47f / 8645db6b); not compared numerically.

### Cross-encoding consistency (live `Codec.support_count` vs `fenc.ks.reference(...)["dim"]`, decoder statistics from `results/decoder`)
Support = number of accepted bit strings of the sector; "det" = fraction of single-bit flips of valid strings that the decoder rejects (exhaustive at 2x2, 2x3; 2000-string sample per sector at 2x4); $a$ = random acceptance $=\text{support}/2^{n_q}$ (checked equal in every cell). For `twelve` the support is not the basis dimension because several strings decode to the same label (overlap rule); for `spinnet` and `lsh` it must equal it.

| lattice | B | basis dim | twelve q | twelve support | twelve det | twelve $a$ | spinnet q | spinnet support | spinnet det | spinnet $a$ | lsh q | lsh support | lsh det | lsh $a$ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2x2 | 0 | 38 | 20 | 358 | 1.000000 | 3.414e-04 | 8 | 38 | 0.894737 | 1.484e-01 | 12 | 38 | 1.000000 | 9.277e-03 |
| 2x2 | 1 | 20 | 20 | 180 | 1.000000 | 1.717e-04 | 8 | 20 | 1.000000 | 7.812e-02 | 12 | 20 | 1.000000 | 4.883e-03 |
| 2x3 | 0 | 677 | 33 | 30460 | 1.000000 | 3.546e-06 | 13 | 677 | 0.830474 | 8.264e-02 | 24 | 677 | 1.000000 | 4.035e-05 |
| 2x3 | 1 | 426 | 33 | 18351 | 1.000000 | 2.136e-06 | 13 | 426 | 0.907548 | 5.200e-02 | 24 | 426 | 1.000000 | 2.539e-05 |
| 2x4 | 0 | 12843 | 46 | 2704486 | 1.000000 | 3.843e-08 | 18 | 12843 | 0.805000 | 4.899e-02 | 36 | 12843 | 1.000000 | 1.869e-07 |
| 2x4 | 1 | 8934 | 46 | 1795632 | 1.000000 | 2.552e-08 | 18 | 8934 | 0.864167 | 3.408e-02 | 36 | 8934 | 1.000000 | 1.300e-07 |

Reading: `twelve` and `lsh` detect every single flip (T6, exactly 1) at all sizes; the spinnet (package dedup) code detects 80-100 %; its weak spot is flips that land on another valid string. Spinnet and LSH supports equal the sector dimension (LSH codewords are in bijection with labels), and random acceptance falls from $10^{-1}$ (spinnet) through $10^{-5}$ to $10^{-8}$ (twelve at 2x4).

## Failures
None.

## Notes
- Tested the committed state only; the uncommitted M3 work in the main tree (`sim.py`, `counts.py`, `terms/*`, `tests/unit/test_sim_counts.py`, `test_terms_diag_prepare.py`) was not run. At 26c8aef0 the unit folder contains no M3 stub tests (83 tests, all pass).
- The slow m2 set is only 4 tests (D2 at 2x3 twelve and lsh, L2 at 2x3, T1 at 2x4), matching the plan's slow markers; the slow-marked M3 tests are out of scope.
- No source, test, vendor, prompt, note or result file in the main tree was edited; the only new files are `scratch/tester/m2_gate_010.py`, `scratch/tester/m2_gate_010.json` and this report.

VERDICT: PASS (66/66 acceptance m1+m2, 83/83 unit, lock clean, reproduction exact, vendor 287/287).
