# Benchmark report 005 -- M6 report renderer (`scripts/m6_report.py`) and its unit-test file

- Date: 2026-11-17
- Git commit: `8b2c495b` (master HEAD; `git status` shows no modified tracked file under `five_encodings_skqd_v1/`, only untracked scratch folders)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (M6, step 6.2; section 11 "Expected cost")
- Mode: benchmark (gate: tester full PASS `reports/tests/038-m6-gate-full.md`, audit PASS WITH NOTES `reports/audits/005-m6-report-gate.md`, notes closed in `reports/tests/039-m6-step-6-3-audit-notes.md` and `040-m6-step-6-3-d1-recheck.md`)
- Related: `reports/benchmarks/004-m5-skqd.md` (previous benchmark), `reports/tests/038`, `039`, `040`, `reports/audits/005`
- Raw numbers and harness: `scratch/tester/bench005/` (`bench.py`, `bench005_m6.json`, `render_0 … render_4/`). Nothing written to `results/`; no source edited; no commit.

## Verdict: PASS

M6 adds one script that renders the report from the committed JSON in about 2.5 to 3.8 s on one core with 0.12 GiB peak memory. This is far inside the 30-minute rule. The 5 renders are byte-identical to each other and to the committed `results/report`. The M1 to M5 code paths are unchanged, so no earlier benchmark needed repeating.

## 1. Scope: what changed since the last benchmarked code

`git diff 11f933ea 8b2c495b --stat -- five_encodings_skqd_v1/src five_encodings_skqd_v1/tests/acceptance` is **empty** (0 lines, run from the repository root with root-relative pathspecs, so the emptiness is not a path artifact). Outside `scratch/`, `reports/`, `prompts/`, `results/` the only files changed in that range are `scripts/m6_report.py`, `tests/unit/test_m6_report_script.py` and `notes/STATUS.md`. The M1 to M5 physics, circuit and SKQD code and the locked acceptance tests are therefore unchanged. Their costs and physics output stand as measured in `reports/benchmarks/001 … 004`; I did not re-benchmark them.

## 2. Machine and settings

| item | value |
|---|---|
| host / CPU | i7-12700KF, 20 logical CPUs; jobs pinned with `taskset -c 15-17` (15 is the sibling thread of 14; 16/17 are one P-core) |
| software | Python 3.12.16, numpy 2.5.4, matplotlib 3.10.9 (conda env `coding`, `PATH=~/miniforge3/envs/coding/bin:$PATH`), `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset |
| GPU | none (the renderer is numpy plus matplotlib PDF output) |
| wrappers | `scratch/tester/bench005/bench.py` (each repeat is a fresh child process; wall by `perf_counter`, CPU time and peak RSS from `os.wait4` rusage of that child); `scratch/builder4/peakrun.py` for the pytest file |
| load at start | `/proc/loadavg` 1.08 1.32 1.18 (other sessions on other cores) |
| inputs | `results/{models,decoder,counts,verify,skqd}/*.json` (3.0 MB in all, committed state `8b2c495b`); output: 19 files (`five_encodings_report.md`, 101528 bytes, 356 K with tables and PDF figures) |
| stochastic content | none: the renderer reads JSON only, no random numbers; no seed |

## 3. Results

Commands (cwd = the study folder, each wrapped by the harness):
`python scripts/m6_report.py --out scratch/tester/bench005/render_$i` and `python scripts/m6_report.py --check --out results/report` (the check renders into a `tempfile` folder and writes nothing into `results/`).

| check | expected | got | tolerance | PASS/FAIL |
|---|---|---|---|---|
| render, 5 repeats, exit code | 0 | 0, 0, 0, 0, 0 | exact | PASS |
| render wall time | well below 1800 s (30-minute rule) | median **3.71 s**, min 2.45 s, max 3.84 s (runs: 3.78, 2.53, 3.84, 2.45, 3.71) | 1800 s | PASS |
| render CPU time (user+sys) | single-threaded | 3.76, 2.52, 3.82, 2.44, 3.69 s (equals wall) | informational | PASS |
| render peak RSS | below 4 GB | **0.124 GiB** in all 5 runs | 4 GiB (plan section 11 class) | PASS |
| `--check`, 5 repeats, exit code | 0, "CHECK PASS" | 0 x 5, `CHECK PASS: 19 files identical to a fresh render` | exact | PASS |
| `--check` wall time | below 1800 s | median **3.49 s**, min 2.32 s, max 3.97 s (runs: 3.97, 2.53, 3.91, 3.49, 2.32) | 1800 s | PASS |
| `--check` peak RSS | below 4 GB | **0.125 GiB** in all 5 runs | 4 GiB | PASS |
| renders byte-identical across the 5 repeats (sha256 of all 19 files, PDFs included) | identical | identical (`render_identical_across_repeats: true`) | exact | PASS |
| fresh render equals committed `results/report` (sha256, 19 files) | identical | identical (`render_equals_committed: true`) | exact | PASS |
| unit file `tests/unit/test_m6_report_script.py`, 3 runs | 18 passed | 18 passed each; wall 12.0 s, 12.5 s, 10.9 s (pytest-reported 11.62 s, 12.17 s, 10.56 s); peak RSS 0.13 GiB | no failure | PASS |
| unit file slowest tests | informational | `test_check_is_deterministic_and_detects_a_change` 2.5 to 2.9 s (it renders twice), `test_render_outline_tables_and_figures` 1.3 to 1.6 s, four tests at about 1.0 s | informational | PASS |
| M1 to M5 code diff | empty | empty | exact | PASS |

Commands for the unit file (pytest-safe, absolute paths, as instructed):
`python scratch/builder4/peakrun.py taskset -c 15-17 vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -c $P/pytest.ini --rootdir $P -q $P/tests/unit/test_m6_report_script.py --durations=5` with `P=$PWD`.

Observation on the spread: render and check times fall in two groups, about 2.4 to 2.5 s and about 3.5 to 3.9 s, for both commands. CPU time equals wall time in every run, so the process was not waiting; the likely cause (a guess, not tested) is that cores 15 to 17 share physical cores with sessions of other agents or run at different clocks. The spread is 1.6x but both ends are about 1 % of a minute; it does not affect any verdict.

## 4. Comparison with the plan and the 30-minute rule

- Plan 003 section 11 gives no time or memory figure for `m6_report.py`; its closing line is "Nothing needs the cluster or the desktop". The nearest class in the table is "< 4 GB" for scripts. Measured: 0.125 GiB. The step 6.1 done-check ("`--check` re-renders into a temporary folder and finds the committed files identical") holds in every one of the 5 repeats.
- 30-minute rule: the longest observed command is 3.97 s (0.2 % of 1800 s); the unit file is about 12 s.
- Comparison with `benchmarks/004`: not applicable for physics output or speed, because no M1 to M5 code or JSON changed (section 1). The M5 grid (574 s on one thread) is the input producer; the renderer adds under 4 s on top of it.
- No physics output of M1 to M5 changed; the only output tested here, the report tree, is bit-identical to the committed one.

## 5. Problems and assumptions

- No failure. One caveat on method: the wall-time spread above comes from a shared machine; I report median, min and max rather than a single number. The load on cores 15 to 17 was not logged to a file in this run (only `loadavg` at start).
- Peak RSS is from `wait4` of the single child process (the renderer spawns no workers), so it is the process peak.
