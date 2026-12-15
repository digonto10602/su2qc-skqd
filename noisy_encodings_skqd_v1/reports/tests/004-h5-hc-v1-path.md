# Tester report 004: H-side change for the noisy VQE on the frozen compressed circuits hc_v1

- Date: 2026-12-15
- Commit: `869a7dbf` (HEAD). The change under test is uncommitted: modified `src/h_noisy.py`, `scripts/h_noisy_eval.py`, `scripts/h_queue.py`; new `src/h_hcv1.py`, `scripts/h_hcv1_probe.py`, `tests_h/` (the whole `tests_h/` folder is untracked, so there is no `git diff` for `run_tests.sh` or `test_h_hc_v1.py`).
- Plans in force: `notes/PLAN-H-vqe.md` (H5), `notes/PLAN-HC-vqe-compression.md` section 6 (how H consumes hc_v1). There is no numbered `prompts/` folder in this study.
- Mode: step. Related reports: `reports/tests/003-hc-freeze.md`.
- Numbering note: `~/.claude/bin/next-num reports/tests h5 hc v1 path` returned `001-...` (taken by `001-hc-a2-build-limits.md`). I used the next free number, 004.
- Raw numbers, scripts and logs: `results/h/tester/004-h5-hc-v1-path/` (commit, parameters and seeds in `README.json`).
- Machine settings: `taskset -c 5-6`, `OMP_NUM_THREADS=1`, `systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=8G -p OOMPolicy=continue`. `HC_FROZEN_CACHE` pointed at a scratch copy of `results/h/cache/hc_v1_frozen_ir`. No source or existing test was edited. Nothing was committed.

## Commands

1. `H_TEST_CORE=5 bash tests_h/run_tests.sh` (inside the scope above).
2. `own_check.py <enc> 3 <twoB> <var> <L>` for the four cells below. It contains my own dense statevector simulator, my own fault applier and my own noise-location count.
3. `h3_bitid.py old|new <N1 units>`, with the HEAD versions of `h_noisy.py` and `h_noisy_eval.py` loaded under the real file paths, against the working-tree versions.
4. `chunk_bit.py`: stored h3 chunk files against a fresh `h_chunk.run_chunk`.
5. An in-process `h_queue.make_plan()` compared with the stored `results/h/noisy/queue/plan.json`.

## Results

| # | check | expected | got | tolerance | verdict |
|---|---|---|---|---|---|
| 1a | default h3 path unchanged in the diff: output dirs and calls | same | `_configure()` gives `NOISY=results/h/noisy`, `EXPORT=results/h/export`, `TIMING=results/h/noisy/timing.json`, `BLOCKED=results/h/BLOCKED.json`, `N6_MODE=run`. `Circuit(...)` default `circuits="h3"` takes the old branch (`HC.ansatz_ir(finish=True)`, spinnet `_blocks()`), `describe()` keys unchanged. The one rewritten h3 path (`p0` in `make_plan`) now reads `dirname(TIMING)/parts`, and for h3 `TIMING` is forced equal to the old path. | exact | PASS |
| 1b | no tolerance or existing test changed | none | `N1_TOL=1e-9`, `SIGMA=3.0`, `N2_SHOTS` etc. untouched in the diff. The 6 pre-existing test files have mtimes 2026-12-02 to 12-08. Only `run_tests.sh` (adds `test_h_hc_v1.py`) and `test_h_hc_v1.py` are from 12-15. | none | PASS (cannot be diffed: `tests_h/` is untracked) |
| 1c | `src/h_chunk.py`, `src/hc_circuits.py` untouched | no diff | `git diff -- src/h_chunk.py src/hc_circuits.py` is empty and neither file is in `git status` | none | PASS |
| 2 | `tests_h` | all pass | 63 passed in 109.85 s | none | PASS |
| 3a | dupflux 2x3 B=0 HD L=1: block (6 blocks, wmax 10) and fast engine vs my dense gate-by-gate, 19 fault lists (8 with $w>10^{-3}$, max $w=0.99$) | agree | max $\lvert\Delta w\rvert$ block 7.8e-16, fast 2.0e-15; max $\lvert\Delta e\rvert$ block 4.4e-15, fast 9.8e-15 | 1e-10 | PASS |
| 3b | spinnet 2x3 B=0 HD L=1 (4 blocks), 19 lists (15 with $w>10^{-3}$, max $w=1.0$) | agree | $\Delta w$ block 2.7e-15, fast 2.2e-15; $\Delta e$ block 1.2e-14, fast 8.9e-15 | 1e-10 | PASS |
| 3c | dupflux 2x3 B=1 HPD L=2 (2039 gates, 45 blocks), 19 lists (13 with $w>10^{-3}$, max $w=0.976$) | agree | $\Delta w$ block 4.0e-15, fast 2.7e-15; $\Delta e$ block 7.1e-15, fast 2.8e-15 | 1e-10 | PASS |
| 3d | spinnet 2x3 B=1 HPD L=2 (1751 gates, 26 blocks), 19 lists (max $w=1.0$) | agree | $\Delta w$ block 1.2e-15, fast 1.3e-15; $\Delta e$ block 5.6e-15, fast 4.4e-15 | 1e-10 | PASS |
| 3e | my dense noiseless energy of the hc_v1 circuit vs the stored H2 energy (`results/h/noiseless`), 4 cells | equal | differences 6.0e-14, 8.5e-14, 1.3e-13, 1.8e-13 | 1e-9 | PASS |
| 3f | N1 (all fault probabilities zero), fast and block, 4 cells: $E_{PS}$ vs stored H2 energy | equal | $\lvert\Delta E\rvert \le 3.6\times10^{-15}$ (range 1.3e-15 to 3.6e-15); $\lvert Y-1\rvert \le 4.6\times10^{-14}$; certified prune bound at most 2.3e-13 | 1e-9 | PASS |
| 3g | IR built by my own `hc_circuits.ansatz_ir` call vs `h_noisy.Circuit(circuits="hc_v1")` | same hash | `ir_sha256` identical in all 4 cells | exact | PASS |
| 4 | fault model: my own count of noise locations from the IR vs the engines (`quantinuum_h2_2`) | same locations, same $P_0$ | See the table below. Relative $P_0$ difference 5.9e-15 to 3.8e-14 against both engines. Events counted: 463, 658, 4285, 2925 (own) = 463, 658, 4285, 2925 (fast engine) = same (block engine). | 1e-12 | PASS |
| 5a | h3 bit-identity: N1 units `n1__dupflux__3__0__HD__1`, `n1__spinnet__3__0__HD__1`, `n1__spinnet__3__2__HPD__1`, HEAD code vs working tree, same session | identical | the full JSON (every number, every key, `circuit` keys incl.) is identical, excluding wall time, RSS and provenance | bit-identical | PASS |
| 5b | stored h3 chunk files vs a fresh `h_chunk.run_chunk` on the h3 exports (first 20 trajectories of dupflux B1_HPD_L3 c000 and spinnet B0_HD_L1 c000) | identical | `w, e, a, b, nf, support, bound` all `array_equal` | bit-identical | PASS |
| 5c | `h_queue.make_plan()` of the working tree vs stored `results/h/noisy/queue/plan.json` | identical | 0 differences | exact | PASS |
| 5d | hc_v1 never writes into the h3 tree | no new files | no non-`tmp/` file under `results/h/noisy`, `results/h/export` or `results/h/BLOCKED.json` is newer than 2026-12-14 12:00. The only newer files are `tests_h` temp dirs under `results/h/noisy/tmp/`, which existing tests create. | none | PASS |
| 6 | `results/h/noisy_hc_v1/probe/p0_reconcile.json` | 88 rows, identities hold | `identities_hold=true`, 88 rows, `hc_ref_vs_header_rel=0`, `hc_ref_worst_vs_round05_rel=0`. The one non-zero entry (`cell_file_vs_round00_rel` = 3.6e-3) compares the h3 cell file with the round-0 value for the same pattern; it is an h3 property and not an hc_v1 one. | none | PASS |

Check 3 used 19 fault lists per cell, all at the cell's H2 angles on `quantinuum_h2_2`. Of the 19: 5 were sampled by the engine's `sample_faults_given_one` (seed 12345), 3 were random 8-fault lists, 6 were Z-only lists of 3-11 faults (these keep the sector weight, so they test the energy path), and 4 mixed (4 Z plus one random Pauli).

Noise-location count (check 4, all `quantinuum_h2_2`):

| cell | 2q gates | 1q runs | memory events | $P_0$ own | $P_0$ engines | relative difference |
|---|---|---|---|---|---|---|
| dupflux 2x3 B0 HD L1 | 103 | 160 | 200 | 0.883734086501138 | 0.883734086501133 | 5.9e-15 |
| spinnet 2x3 B0 HD L1 | 148 | 216 | 294 | 0.827161095548964 | 0.827161095548956 | 9.4e-15 |
| dupflux 2x3 B1 HPD L2 | 1001 | 1284 | 2000 | 0.269722959926877 | 0.269722959926870 | 2.8e-14 |
| spinnet 2x3 B1 HPD L2 | 675 | 900 | 1350 | 0.412504274471526 | 0.412504274471510 | 3.8e-14 |

My count follows the model of `traj_sparse.ir_events` (read in the source). It charges one 2q depolarising event of total probability $1.25\,r_2(\theta)$ per 2q gate. It charges one 1q event of probability $1.5\,p_1$ per maximal non-diagonal 1q run (diagonal merged unitary, or zero rotation angle, is free). `cx` target runs get an H before and after (native form $H\,R_{ZZ}(\pi/2)\,H$). A memory Z event ($p_{mem}$) on every active wire after every $\lfloor n_{active}/2\rfloor$ 2q gates. `gphase` carries no event. My first draft omitted the `cx`-target H runs and was off by 50 events (relative $P_0$ difference 2.1e-3). That was my omission, not an engine fault; after adding it the counts match exactly. The engine has no measurement-noise location (readout flips are applied classically by the caller), so there is nothing to count there.

The IR gate set of the checked circuits includes `unitary` (constant 2x2), `gphase`, `cp`, `cx`, `cz`, `rzz`. My dense simulator applies all of them with the standard definitions, which independently confirms the gate semantics used by the sparse simulator (noiseless $E$ matches to 1e-13).

## Concerns (none blocking)

1. `tests_h/` is untracked as a whole, so "no existing test changed" rests on file mtimes and on the 63 tests passing; it cannot be shown by `git diff`.
2. Certified prune bound of the block engine on the 2x3 B=1 HPD L=2 cells is up to 5.6e-11 in a trajectory (2.3e-13 in N1). The actual error against my dense reference is 4e-15, and the tests demand at most 1e-9. This is a conservative bound, not an observed error.
3. 2x4 was not exercised here (`WMAX[4]=10` is unmeasured, as stated in the module docstring). Block cost and memory at 28 wires, and the exactness of the block cut there, are not checked by me. HC9's timing pass should measure them. I only ran 2x3.
4. N2, N3, commuting-set checks and N6 stay on h3 by design (plan section 6). I checked the inherit logic only by reading it and by the path test. I did not run a full `--circuits hc_v1` queue, timing pass or merge.
5. The hc_v1 `_plan_guard` refuses to run a plan written for another source. I did not exercise the refusal, only read it.

## Verdict

PASS. 63 passed, 0 failed, 0 pending. No new failures (the last report, 003, was a different workstream step).
