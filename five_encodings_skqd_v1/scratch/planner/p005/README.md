# scratch/planner/p005 -- raw files of the prototype measurements of prompts/005 (planner, 2026-11-19).  NOT production code.

Environment of every command: `PATH=~/miniforge3/envs/coding/bin:$PATH`, `OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1`,
`PYTHONDONTWRITEBYTECODE=1`, `taskset -c 9-11,13-17`, run from this folder, 8 jobs at a time (`xargs -P 8`, job lists `jobs*.txt`).
Git commit `f949efa9`, tree with the planner's uncommitted files only (no change under `src/`, `compress/`, `results/`).

| plan 005 section 2 | command | output |
|---|---|---|
| P1, P2 | `python proto_step_t.py <enc> <Lx> <variant> out/step_<enc>_<Lx>_<variant>.json` (27 jobs, `jobs.txt`); `python analyse_steps.py` | `out/`, `step_summary.json`, `logs/step_*.log` |
| P3 | `python analyse_pairs.py` | `pairs_summary.txt` |
| P4 | `python proto_step_t.py lsh <Lx> m7 out_fresh/... <point index>` (one process per point, `jobs_fresh.txt`); `python proto_rerank.py lsh-diag <entry> rr_single/... <case> <point index>` with `PYTHONHASHSEED=0` (one process per build, `jobs_single.txt`); `python analyse_history.py` | `out_fresh/`, `rr_single/`, `history_summary.txt` |
| P5 | `python proto_rerank.py <task> <entry> rr/<task>_<entry>.json` (48 jobs, `jobs_rr.txt`; the program runs under the vendored audit guard, counts made in the worker); `python analyse_rerank.py`; `python proto_rerank_iso.py <entry>` (lsh-diag through the overlay, one worker per build) | `rr/`, `rr_iso/`, `rerank_summary.json`, `logs/rr_*.log` |
| P6 | `python proto_m8.py angles <enc> <Lx> <variant> results` (27 jobs, `jobs_angles.txt`; overlay `../fenc_proto5`); `python proto_m8.py rerank <task> results rr` (lsh-diag: `rr_iso`); `python proto_report.py results` (a stand-in of the new report tables, only to exercise the report tests); `run_results_tests.sh` | `results/angles/`, `results/rerank/`, `results/report/`, `logs/angles_*.log`, `logs/final_*.log`, `logs/overlay_*.log` |
| P7 | `python analyse_sources.py` | `sources_summary.txt` |

`results/` here is a PROTOTYPE (provenance blocks say `git_dirty_study: true`); the study's result files are produced by step 8.4 of the plan.
The machine carried a foreign load of 30-60 (other processes on the machine) during P1, P5 and part of P6: every time in the logs is an upper bound.
