# Benchmark report 007 -- M8 gate step 3: `scripts/m8_angles.py` (angles, rerank, merge), report renderer with the M8 sections, regression of the M7 items

- Date: 2026-11-19
- Git commit: `25a13a39` (measured in a clean detached `git worktree` of it, `git status --short` empty before; removed at the end, `git worktree list` no longer shows it)
- Prompt in force: `prompts/005-m8-multi-angle-t-fallback-table-final-report.md`, section 11 "Expected cost"
- Mode: benchmark (gate: tester full `reports/tests/068-m8-gate-full-m1-m8.md` PASS; audit `reports/audits/007` PASS WITH NOTES)
- Related: `reports/benchmarks/006-m7-loop-and-variant-m7.md` (previous benchmark, the baseline of the regression check), `reports/audits/007`, `reports/tests/068`
- Raw numbers and harness: `scratch/tester/bench007/` (`bench7.py`, job lists `jobs_reg.json`, `jobs_m8.json`, `jobs_merge.json`, results `res_reg.json`, `res_m8.json`, `res_merge.json`, consolidated `bench007.json`, load log `loadlog_m8.txt`, comparison `cmp8.py`, `cmp8_partial.json`, `cmp8_lsh4.json`, logs `logs/`, outputs `out/`). Nothing written to `results/`; no source, test, prompt or STATUS edited; no commit.
- Numbering note: `~/.claude/bin/next-num reports/benchmarks m8 multi angle t` run from the study root answered `001-m8-multi-angle-t.md` (it counted from the wrong folder); the study's next number is 007, as the caller said.

## Verdict: PASS

No unchanged item regressed by more than 6 % against benchmark 006 (largest: the `--with-m7` render, 2.34 s against 2.21 s, +5.9 %, on a workload that now reads 30 files instead of 22). Every M8 job stays far below the 30-minute rule: the longest production job was `m7` `lsh` 2x4 at 1024.5 s (56.9 % of 1800 s); the longest I re-ran was the same job at 593.3 s (33.0 %). The whole production run took about 1956 s (32.6 min) of wall time for 75 jobs and 4 merges, 8 at a time, and 14 760 s (4.1 h) of job time. Everything I regenerated equals the committed and the production file in every field except one added key, `summary.checks.clean_tree`, which the script gained after the production run (2 lines of `m8_angles.py` between 087e3155 and 25a13a39; section 5).

## 1. Machine, load, software

| item | value |
|---|---|
| host / CPU | omnicommander, i7-12700KF (20 logical CPUs: P-core pairs (0,1) ... (14,15), E-cores 16-19), 31 GiB RAM, no GPU used |
| cores | cores 9-11, 13-15 only (set by `sched_setaffinity`); the regression items ran one at a time on core 14 with its SMT sibling 15 idle (as in 006). The M8 jobs ran together, one job per core set: `m7` lsh 2x4 on 9, `m7` twelve 2x2 on 10, `general` twelve 2x2 on 11, spinnet rerank on 13, lsh-diag rerank (`--jobs 2`) on 14+15; merges afterwards on 13 |
| software | Python 3.12.16, numpy 2.5.4, scipy 1.18.1, qiskit 2.5.2 (conda env `coding`), `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src`, `FENC_SRC` and `FENC_RESULTS` unset |
| harness | `bench7.py`: each job is a fresh child process; wall by `time.perf_counter`; CPU time (user + sys) and peak RSS (`ru_maxrss`, the largest waited process of the tree) from `os.wait4`; also `VmHWM` of the process tree sampled every 0.5 s from `/proc` (it agreed with `ru_maxrss` in every row below; for sub-second jobs it misses the peak and is ignored); 1800 s kill timer (never fired); loadavg at start and end of each job |
| randomness | none: every job is deterministic (no seeds) |
| load | see section 6 |

## 2. Item 1: regression check of the M7 items the M8 diff could touch

What the M8 diff (`git diff --stat 498f8617 25a13a39` over `src/`, `scripts/`) touches: new `src/fenc/angles.py` and `src/fenc/compress/rerank.py`, new `scripts/m8_angles.py`, +41 lines in `src/fenc/compress/archive.py` (the `--lock` option), and 607 changed lines in `scripts/m6_report.py`. `m7_counts.py`, `fenc.terms` and `build_step` are unchanged; `graphify affected` found no unique node for `build_step` (the graph also indexes other packages), so the changed-file list from `git diff` was used.

Commands (worktree study folder, core 14): `python scripts/m6_report.py --with-m7 --out ...`, `python scripts/m6_report.py --with-m7 --check`, `python scripts/m6_report.py --out ...` (default render), `python -m fenc.compress.archive --task <task> --check`, `python scripts/m7_counts.py --only <enc>,<L> --what counts|verify --out ...`.

| item | benchmark 006 | now (min / median / max, n) | ratio now / 006 | peak RSS 006 -> now (GiB) | exit | regression > 20 %? |
|---|---|---|---|---|---|---|
| `m6_report.py --with-m7` render | 2.21 s (min 2.19, max 2.22) | 2.29 / 2.34 / 2.39 s, n = 5 | 1.059 (workload changed: 30 files against 22) | 0.137 -> 0.157 | 0 x 5 | no |
| `m6_report.py --with-m7 --check` | 2.23 s | 2.31 / 2.32 / 2.34 s, n = 5; text `CHECK PASS: 30 files identical to a fresh render` | 1.040 | 0.137 -> 0.157 | 0 x 5 | no |
| `m6_report.py` default render (unchanged workload) | 2.13 s | 2.16 / 2.18 / 2.19 s, n = 5 | 1.023 | 0.126 -> 0.128 | 0 x 5 | no |
| `fenc.compress.archive --check`, four tasks | not timed in 006 | 0.17 / 0.17 / 0.18 s (twelve-hop), 0.18 s (spinnet-hop), 0.17 s (lsh-transcoder), 0.17 s (lsh-diag), n = 3 each; all four print `consistent`; 0.06 GiB | baseline | -> 0.061 | 0 x 12 | n/a |
| `m7_counts.py` twelve 2x2 counts | 5.0 s | 4.87 / 4.89 / 4.92 s, n = 3 | 0.978 | 0.20 -> 0.202 | 0 | no |
| `m7_counts.py` spinnet 2x2 counts | 12.7 s | 12.57 / 12.67 / 13.03 s, n = 3 | 0.998 | 0.31 -> 0.314 | 0 | no |
| `m7_counts.py` lsh 2x2 counts | 13.1 s | 13.29 / 13.35 / 13.40 s, n = 3 | 1.019 | 0.32 -> 0.319 | 0 | no |
| `m7_counts.py` twelve 2x3 counts | 5.4 s | 5.58 / 5.65 / 5.75 s, n = 3 | 1.046 | 0.21 -> 0.209 | 0 | no |
| `m7_counts.py` twelve 2x2 verify | 9.0 s | 9.23 / 9.51 / 9.73 s, n = 3 | 1.057 (best 1.026) | 0.21 -> 0.213 | 0 | no |

Reading:
- Nothing regressed: the largest ratio is 1.059, far under the 1.20 threshold; the 006 numbers were single runs (item 3) and a 5-repeat median (render), and the spread of the repeats here is 1 to 6 %, so +2 to +6 % is within the noise class. The render grew from 0.137 to 0.157 GiB with the 8 new report files (and `rerank/spinnet-hop.json`, 2.7 MB); that is input growth, not a regression of an unchanged item.
- The `--with-m7` render writes 30 files (006: 22): the new T9 to T11 sections (T9 angles, T10 sources, T11 re-ranking/baseline) and the loop tables.
- Informational, not a failure: `m6_report.py --check` without `--with-m7` exits 1 (`CHECK FAIL`, 11 lines: 9 files only in the committed folder, tables and `five_encodings_report.md` differ), because `results/report` is the `--with-m7` render. Not part of 006 and expected for the committed state; the three repeats (2.16 to 2.22 s) give the same text.
- Physics output of the unchanged `m7_counts.py` path: not re-compared here (the script and `fenc.terms` are byte-identical to 498f8617, where benchmark 006 compared all files).

## 3. Item 2: the new M8 jobs (`scripts/m8_angles.py`)

Commands (study folder of the worktree, outputs under `scratch/tester/bench007/out/m8/`):

```
python scripts/m8_angles.py --what angles --only twelve,2 --variant general --out OUT
python scripts/m8_angles.py --what angles --only twelve,2 --variant m7      --out OUT
python scripts/m8_angles.py --what angles --only lsh,4    --variant m7      --out OUT
python scripts/m8_angles.py --what rerank --task spinnet-hop --entry r05-F4-005 --out OUT
python scripts/m8_angles.py --what rerank --task lsh-diag --entry r02-F1-002 --jobs 2 --out OUT
python scripts/m8_angles.py --what rerank --task lsh-transcoder --out OUT     (merge; run twice)
```

The first five ran at the same time, one core set each; all exit 0 and write `PASS`.

| job | wall (s) | CPU (s) | peak RSS (GiB) | production run (s, logs of 087e3155) | plan section 11 | wall / production | % of 1800 s |
|---|---|---|---|---|---|---|---|
| `angles` twelve 2x2 `general` (21 points, one process) | 22.2 | 22.0 | 0.192 | 15.4 | 16 to 78 s (2x2 and 2x3) | 1.44 | 1.2 |
| `angles` twelve 2x2 `m7` (21 fresh processes) | 92.1 | 80.3 | 0.194 | 88.2 | 89 s | 1.04 | 5.1 |
| `angles` lsh 2x4 `m7` (21 fresh processes; the longest per plan) | 593.3 | 565.4 | 0.445 | 1024.5 | 819 s | 0.58 | 33.0 |
| `rerank` spinnet-hop `r05-F4-005` (441 builds, one worker) | 267.2 | 247.2 | 0.331 | 399.1 | 260 to 390 s at load about 25; 765 to 850 s at load about 58; workers 0.38 to 0.52 GB | 0.67 | 14.8 |
| `rerank` lsh-diag `r02-F1-002` (63 builds, `--jobs 2`; cores 14+15 are one SMT pair) | 281.4 | 504.0 | 0.268 (largest worker) | 196.2 | 70 to 83 s with 8 workers; about 10 min with one | 1.43 | 15.6 |
| merge lsh-transcoder, computing the 7 missing parts (first call) | 11.9 | 11.6 | 0.188 | parts 1.2 to 9.7 s each (sum 20.0 s) | 1 to 12 s per entry | 0.6 (of the sum) | 0.7 |
| merge lsh-transcoder, 7 parts already on disk (second call; what production did) | 0.25 | 0.25 | 0.063 | 0.0 s printed by each of the 4 merges (the merge script's own timer) | n/a | n/a | 0.0 |

Reading:
- Memory: at most 0.445 GiB (`m7` lsh 2x4, the largest process of the tree). The spinnet-hop worker is 0.331 GiB = 0.355 GB, just under the 0.38 to 0.52 GB of plan section 11. Plan section 11 gave no memory for `angles` jobs ("not measured"); this report supplies it: 0.19 GiB (2x2) and 0.45 GiB (lsh 2x4).
- `lsh-diag` rerank was slower than production (1.43 times) although it ran with `--jobs 2` as in production: my two workers sat on SMT siblings 14 and 15 of one physical core, production used 8 separate cores, and the foreign load was high (section 6). CPU time 504 s over 281 s of wall confirms two busy workers. It is still far under the plan's "about 10 min with one worker".
- `m7` lsh 2x4 was 0.58 of the production time and 0.72 of plan section 11's 819 s, with a heavier foreign load than the plan's run; the production run shared 8 cores with seven other fresh-process jobs and test runs (guess: the cache and turbo effect of eight jobs at once and SMT sharing on the machine).
- The merge itself is cheap: 0.25 s to read and combine 7 parts, 11.9 s when it has to compute them. The big tasks (spinnet-hop with 20 entries, twelve-hop 18, lsh-diag 3) merge from parts in the same way; I did not time those because their parts are the 4.1 h of rerank jobs. `rerank/lsh-diag.json` in production was merged from three parts, each about 200 s.

## 4. Item 3: comparison with plan section 11 and the production run

Source: `scratch/coordinator/run84_087e3155.log`, the 75 per-job logs in `scratch/coordinator/m8_out_087e3155/logs/` (each ends with `wrote ... (X s)` from the script's own timer; file times give the end), and `jobs_angles.txt` mtime 14:06:36 for the start.

Whole production run (8 jobs at a time, foreign load not recorded): first job started 14:06:36 (from `jobs_angles.txt`), last job ended 14:39:10, merges finished 14:39:12. Wall time **about 1956 s = 32.6 min** (from file timestamps, so accurate to a few seconds). Sum of the 75 job times: 14 760 s = 4.10 core-hours; 14 760 / 8 = 1845 s, so about 94 % of the wall was spent with all eight slots busy.

| group (production, 087e3155) | jobs | min / median / max (s) | sum (s) | plan section 11 |
|---|---|---|---|---|
| `angles` `general` | 9 | 14.9 / 39.7 / 247.8 | 715 | 16 to 78 s (2x2, 2x3); 38 to 51 s twelve 2x4; 220 to 269 s spinnet and lsh 2x4: matches |
| `angles` `compressed` | 9 | 16.5 / 34.5 / 256.0 | 684 | same: matches |
| `angles` `m7` | 9 | 88.2 / 442.7 / 1024.5 | 4301 | twelve 89 / 106 / 213; spinnet 358 / 555 / 767; lsh 414 / 498 / 819: twelve and 2x2/2x3 match; the 2x4 spinnet (911.6) and lsh (1024.5) exceed the plan's by 19 % and 25 % |
| `rerank` spinnet-hop | 20 | 248.4 / 394.7 / 529.4 | 7560 | 260 to 390 s at a load of about 25 (up to 850 at about 58): the median is at the top of the first range, the maximum (the seed, 529.4 s) is inside the plan's range |
| `rerank` twelve-hop | 18 | 19.9 / 38.2 / 134.3 | 879 | 19 to 174 s: matches |
| `rerank` lsh-diag (`--jobs 2`) | 3 | 194.1 / 196.2 / 212.3 | 603 | 70 to 83 s with 8 workers; the production runs used 2 workers each, so the 196 s are not the plan's configuration |
| `rerank` lsh-transcoder | 7 | 1.2 / 1.7 / 9.7 | 20 | 1 to 12 s: matches |
| merges | 4 | 0.0 each | 0 | n/a |

30-minute rule: **every job is under it**. Longest production jobs: `m7` lsh 2x4 1024.5 s (17.1 min, 56.9 %), `m7` spinnet 2x4 911.6 s (15.2 min, 50.6 %), `m7` lsh 2x3 591.7 s, then the spinnet-hop seed rerank 529.4 s. I re-ran the longest one (lsh 2x4 `m7`) alone: 593.3 s. I did not re-run `m7` spinnet 2x4 (911.6 s in production, 50.6 % of the limit); by the lsh ratio (593 / 1024) a re-run would take roughly 530 s (a guess, not measured). Plan section 11's own statement "the longest jobs are 13.7 min and 14.2 min" is exceeded in production by the `m7` lsh 2x4 job (17.1 min), still 12.9 min under the limit; the plan's advice "if the machine is loaded, run fewer jobs at a time" remains the safeguard. The plan estimate for all 27 `angles` jobs (819 s) was low: in production the `angles` jobs alone are 5700 s of job time, bounded below by the 1024.5 s longest job.

## 5. Physics output (did anything change?)

`cmp8.py` compares every leaf of the file I regenerated with (a) the committed file in `results/` of 25a13a39 and (b) the production output of 087e3155, ignoring `provenance`, `wall_s`, `seconds`, `timeout_s`; floats to relative $10^{-9}$.

| file | differences (a), (b) | expected | PASS/FAIL |
|---|---|---|---|
| `angles/general_twelve_2x2.json` | 1, 1: `summary.checks.clean_tree` only in mine | 0 apart from the new key | PASS |
| `angles/m7_twelve_2x2.json` | 1, 1: the same key | same | PASS |
| `angles/m7_lsh_2x4.json` | 1, 1: the same key | same | PASS |
| `rerank/lsh-transcoder.json` (merge of 7 parts) | 0, 0 | 0 | PASS |
| `rerank_parts/spinnet-hop/r05-F4-005.json` | n/a, 0 | 0 | PASS |
| `rerank_parts/lsh-diag/r02-F1-002.json` | n/a, 0 | 0 | PASS |

The one difference is a new boolean check added to `summary.checks` by `scripts/m8_angles.py` (line 106: `clean_tree`), 2 lines added between 087e3155 (the production commit) and 25a13a39 (`git diff --stat`); my copies carry `clean_tree: true` and `git_commit` 25a13a39. Consequence to know: a rebuild of `results/angles` at HEAD adds that key to all 27 files, so the committed files (from 087e3155) are not byte-identical to a rebuild at HEAD; all counts, sources and ranks are identical. The four rerank merges of production are `PASS` with the adopted entries best or second under key', no dominance (from the logs).

## 6. Item 4: machine load

| phase | `/proc/loadavg` (1 min), `uptime` | what ran |
|---|---|---|
| regression items (15:32 to 15:36) | 4.2 to 4.9 at job start (`uptime` 4.20 at start) | my one job on core 14 (accounts for about 1); foreign: proposer runs on cores 2 and 3, `omni-rec` on cpu 4, builder pytest on 16 and 17 |
| M8 jobs, first 5 minutes | 9.3 to 12.5 | my 6 busy processes (about 6 of the load) plus the same foreign work and a short `graphify update` on core 9 |
| M8 jobs, the 593 s lsh 2x4 job after the others finished | 8.5 to 13.4 (median 10.95 over 31 samples, 15 s apart, `loadlog_m8.txt`); `uptime` at the end: 12.28, 10.77, 9.06 | my one job plus foreign load of about 8 to 10 |

Does foreign load affect the numbers? The jobs are pinned to cores 9-11, 13-15, so foreign work on other cores (2, 3, 4, 16, 17, 19) did not compete for a core; what it can touch is the shared L3 cache, the memory bandwidth, the turbo frequency, and the SMT siblings of my cores (8 of core 9, 12 of core 13; 8 and 12 may carry foreign work). Evidence: the regression items (load about 4) are within 2 to 6 % of 006 (load 0.2 to 3.5); the `m7` lsh 2x4 job at a foreign load of 8 to 10 was 42 % faster than production at 8 slots; so foreign load did not change any conclusion. The slower jobs here (`general` twelve 2x2 1.44 times, `lsh-diag` 1.43 times) are explained by my own SMT pairs (cores 10/11 and 14/15 share physical cores) and by the 15 to 22 s scale, where a 6 s difference is a start-up and cache effect. All times are therefore upper bounds for a quiet machine; none is a lower bound.

## 7. Summary table

| check | expected | got | tolerance | PASS/FAIL |
|---|---|---|---|---|
| regression: `--with-m7` render | within 20 % of 006 (2.21 s) | 2.34 s | +20 % | PASS |
| regression: `--with-m7 --check` | `CHECK PASS`, within 20 % of 2.23 s | `CHECK PASS: 30 files`, 2.32 s | +20 % | PASS |
| regression: default render | within 20 % of 2.13 s | 2.18 s | +20 % | PASS |
| regression: `m7_counts.py` x 4 counts, 1 verify | within 20 % of 006 | ratios 0.978, 0.998, 1.019, 1.046, 1.057 | +20 % | PASS |
| regression: archive `--check` x 4 tasks | exit 0, `consistent` | exit 0, 0.17 to 0.18 s | exact | PASS |
| new: `angles` twelve 2x2 `general`, `m7`; lsh 2x4 `m7` | PASS, below 1800 s, plan estimates | 22.2 s, 92.1 s, 593.3 s; all `PASS`, rc 0 | 1800 s | PASS |
| new: `rerank` spinnet-hop `r05-F4-005`, lsh-diag `r02-F1-002` | PASS, below 1800 s | 267.2 s, 281.4 s; rc 0 | 1800 s | PASS |
| new: merge (lsh-transcoder) | PASS | 11.9 s computing, 0.25 s from parts | 1800 s | PASS |
| production run: longest job | below 1800 s | 1024.5 s (`m7` lsh 2x4) | 1800 s | PASS |
| production run: total wall | information | 1956 s (32.6 min) for 75 jobs, 8 at a time | n/a | info |
| physics output of regenerated files | equal to committed and production | 0 differences apart from the new key `clean_tree` | $10^{-9}$ relative | PASS |

## 8. Problems and assumptions

- Single runs for the M8 jobs (as in benchmarks 003 to 006); 3 or 5 repeats for the regression items. The 006 reference values are the figures printed in that report, not re-measured.
- I did not re-run `m7` spinnet 2x4 angles (911.6 s in production) nor the other 22 `angles` jobs and 46 `rerank` entries; their times come from the production logs only, and the plan only asked for the longest `angles` job and one entry of each kind.
- The production run's load was not recorded; its times are shared-machine times of 8 simultaneous jobs.
- Cores 10 and 11 and cores 14 and 15 are SMT siblings, and I used both of each pair at the same time for the M8 stage (the caller allowed cores 9-11, 13-15 only); this makes the 22 s and 281 s rows slower than a one-job-per-physical-core placement.
- The committed `results/angles` files were made by the 087e3155 script and lack `summary.checks.clean_tree` (section 5); not a physics difference, but a rebuild at HEAD will not be byte-identical.
