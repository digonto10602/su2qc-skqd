# Tester report 029 -- M3 + M4 gate (mode `full`)

- Date: 2026-11-17
- Commit tested: `e97810c0` (clean detached worktree, now removed). Master HEAD at report time: `d3ff0eff` (adds only `results/decoder/*_nosector.json`, M5).
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (acceptance lock tag `fenc-acceptance-v2`; plan 002 §5 for the M3 gate, plan 003 §5 for the M3 remainder and the M4 gate).
- Related: `reports/tests/019-m3-step-3-9-counts-verify.md`, `021` ... `028` (M4 steps 4.0-4.6, M5 step 5.1), coordinator logs `scratch/coordinator/gate34/` (`status.txt`, `unit.log`, `acceptance_m{1,2,3,4}.log`, `run_gate34.sh`).
- My raw files: `scratch/tester/029/` (`m3/`, `m4/`, `jit1/`, `jit2/` outputs; `diff_json.py`, `summary.py`, `summary.json`, `summary.md`, `*.log`, `*.done`, `run_*.sh`). Nothing written to `results/`.

## Verdict: PASS (one provenance exception listed in section 2c; read it before committing)

## 1. Log audit and lock

Commands: reading `scratch/coordinator/gate34/*.log` and `status.txt`; `python -m pytest --collect-only -q [-m slow] tests/acceptance/<m>` in the clean worktree (`taskset -c 9-14`); `git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini`; `git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance`; `sha256sum -c SHA256SUMS` in the vendor folder.

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| unit suite | all pass | 330 passed, rc 0 (25.1 s); collect-only 330 both with and without `-m "slow or not slow"` | exact | PASS |
| acceptance m1 / m2 / m3 | 27 / 47 / 125 passed (= 199) | 27 / 47 / 125 passed, rc 0 each; collected 27 / 47 / 125 | exact | PASS |
| acceptance m4 | 68 | 68 passed, rc 0; collected 68 | exact | PASS |
| slow tests m1..m4 | 118 slow overall minus m5 (6) minus m7 (47) = 65 | slow per folder: m1 1, m2 4, m3 45, m4 15 = 65 (m5 6 and m7 47 make 118); all 65 were selected because `-m "slow or not slow"` selects every collected test and passed counts equal collected counts | exact | PASS |
| skipped / xfailed / deselected / failed / errors | 0 | `grep -ciE "skip|xfail|deselect"` = 0 in all five logs; no FAILED/ERROR lines; last line of each log is "N passed" only | 0 | PASS |
| total acceptance tests | 450 (plan 003) | 27+47+125+68+57+126 = 450 | exact | PASS |
| worktree = HEAD | clean | `git status --short` empty, `rev-parse` = e97810c0 | - | PASS |
| lock (plan 003 §9 commands, run by me, at e97810c0 and again at d3ff0eff) | both empty | both empty | empty | PASS |
| vendor `sha256sum -c SHA256SUMS` | all OK | 0 non-OK lines (worktree and main tree), rc 0 | - | PASS |

Note: the main working tree has uncommitted M5 edits (`src/fenc/decoder_stats.py`, `scripts/m2_decoder.py`, two unit tests). They are not in e97810c0, so they are not part of this gate's 330 unit tests.

## 2. Committed results

### 2a. Reproduction in the clean worktree at e97810c0 (outputs in `scratch/tester/029/`)

Commands (all `taskset -c 9-14`, 1 thread):
- `python scripts/m3_counts.py --enc twelve spinnet lsh --lattice 2 --what both --out scratch/tester/029/m3` (22 s)
- `python scripts/m4_counts.py --only <enc>,2 --what all --out scratch/tester/029/m4` for `<enc>` = twelve (12 s), spinnet (5 s), lsh (5 s); this also produced `table_variants.json` and `twelve_r05_F2_005_2x2.json`.
- Diff with `scratch/tester/029/diff_json.py`: whole-file recursive comparison, exact float equality, ignoring only the key `provenance` at top level and keys `wall_s`, `seconds`, `timeout_s` (checked: these are the only timing-like keys present; a deliberately mutated copy is detected).

| file (committed vs. fresh) | differing entries (excluding provenance/timings) | result |
|---|---|---|
| `counts/general_{twelve,spinnet,lsh}_2x2.json` (committed at 519ba460) | 0 / 0 / 0 | PASS |
| `verify/general_{twelve,spinnet,lsh}_2x2.json` | 0 / 0 / 0 | PASS |
| `counts/compressed_{twelve,spinnet,lsh}_2x2.json` (committed at 84e1850d) | 0 / 0 / 0 | PASS |
| `verify/compressed_{twelve,spinnet,lsh}_2x2.json` | 0 / 0 / 0 | PASS |
| `verify/twelve_r05_F2_005_2x2.json` | 0 | PASS |

The general files were committed at 519ba460 and `src/fenc/terms/twelve.py` / `spinnet_wrap.py` changed afterwards (M4); the general 2x2 numbers are bit-identical anyway, so the M4 source changes did not move any general count or verify error. 2x3 and 2x4 were not re-run (2x3 not requested; 2x4 only the jitter case, section 4).

### 2b. Every committed `results/{counts,verify}/*.json` (40 files) and `models`, `decoder`

Command: python scan of `provenance` and `summary` (script inline; per-entry error scan covers every key `error`, `err*`, `max_error`, `error_per_reference`).

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| `summary.status` of counts, verify, table_variants, models/ks_references | PASS | PASS in all 40 + ks_references | - | PASS |
| `decoder/*.json` (18 files, M2 and M5 step 5.1) | status DONE | DONE, `git_dirty_study` false in all 18 | - | PASS (out of M3/M4 scope, listed for completeness) |
| every verify error (18 general+compressed files, 1536 error entries in total: 675 compressed, 861 general) | <= 1e-10 | max over all = 1.67e-12 (`general_twelve_2x3`); per-file maxima in the table of section 3 | 1e-10 | PASS |
| `twelve_r05_F2_005_*` | gauss rows <= 1e-10, none refused, zero-outer rows wrong by >= 1e-3 | gauss max 3.135e-13, zero-outer min error 2.87e-2, none refused in every row | 1e-10 / 1e-3 | PASS |
| `provenance.git_dirty_study` false | false | **false in 25 files; true in 15** (list in 2c) | false | EXCEPTION |
| `git_dirty_package_src`, `git_dirty_data`, `provenance_errors` | false / empty | false everywhere, empty everywhere | - | PASS |

### 2c. Exception: `git_dirty_study` = true in 15 files (all committed at 84e1850d, M4)

Files: `counts/compressed_{twelve,spinnet,lsh}_2x2.json`, `counts/compressed_{...}_2x3.json`, `counts/table_variants.json`, `verify/compressed_{...}_2x2.json`, `verify/compressed_{...}_2x3.json`, `verify/twelve_r05_F2_005_2x2.json`, `verify/twelve_r05_F2_005_2x3.json` (6+6+2+1 = 15). The three 2x4 compressed counts, three 2x4 verify and `twelve_r05_F2_005_2x4.json` are false.

Cause (a guess supported by timestamps; flagged as a guess): the 2x4 runs started first (11:45:51Z), wrote their outputs into the untracked `results/` of the same worktree `wt_m4res`, and the later 2x2 / 2x3 / table runs (11:48-11:50Z) saw `git status --porcelain -- five_encodings_skqd_v1` non-empty. The `_dirty` function (`src/fenc/provenance.py:48`) counts untracked files, including the study's own outputs. Evidence that the code content was the clean 84e1850d state: my 2x2 reproduction on a truly clean tree (section 2a) is bit-identical for all five compressed/r05 2x2 files. For 2x3 the claim rests on that guess only (not re-run). Consequence for the commit message "generated on clean 84e1850d": true for the code, but the machine-readable flag disagrees in 15 files. The coordinator/auditor decides whether to accept this or to regenerate the 15 files (e.g. one sequential run, or outputs to a directory outside the study folder). It does not change any number.

## 3. Summary table for the milestone report

All numbers are produced by `scratch/tester/029/summary.py` from the committed JSONs at e97810c0 (nothing retyped; `summary.json` has the same numbers).
Sources: `results/counts/{general,compressed}_<enc>_2x<L>.json`: `n_qubits` (identical in general and compressed, checked), per step `steps[label=="step"]`: `wires` (= `n_qubits` + shared ancillas, e.g. twelve 2x3: 33 + 22 = 55), `logical_whole_step.cx` (CX per Trotter step), `T_1e-6` (T count per step at synthesis error 1e-6). Verify errors: `results/verify/{general,compressed}_<enc>_2x<L>.json`, key `summary.max_error`. dCX, dT = compressed minus general.
Parameters: Trotter angle theta = dt of the B=0 sector at g2=4, m=0.75 (counts do not depend on theta, T does); `eps_T`=1e-6; CZ seeds 7, 8, 9 (the CZ column is in `summary.json`).

| enc | lattice | n_qubits (data) | general: wires | general CX | general T(1e-6) | compressed: wires | compressed CX | compressed T(1e-6) | dCX | dT | max err general | max err compressed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | 20 | 42 | 2486 | 9340 | 25 | 2303 | 9332 | -183 | -8 | 3.22e-13 | 3.13e-13 |
| twelve | 2x3 | 33 | 55 | 4428 | 16096 | 38 | 4062 | 16056 | -366 | -40 | 1.67e-12 | 1.58e-12 |
| twelve | 2x4 | 46 | 68 | 6370 | 23464 | 51 | 5821 | 23410 | -549 | -54 | 7.74e-13 | 7.62e-13 |
| spinnet | 2x2 | 8 | 21 | 298 | 7074 | 15 | 275 | 7598 | -23 | 524 | 1.77e-14 | 1.26e-14 |
| spinnet | 2x3 | 13 | 26 | 1756 | 55408 | 20 | 1710 | 56496 | -46 | 1088 | 1.01e-13 | 7.49e-14 |
| spinnet | 2x4 | 18 | 31 | 4370 | 158182 | 25 | 4301 | 159838 | -69 | 1656 | 1.01e-13 | 8.77e-14 |
| lsh | 2x2 | 12 | 25 | 370 | 7138 | 19 | 347 | 7662 | -23 | 524 | 2.20e-14 | 1.68e-14 |
| lsh | 2x3 | 24 | 37 | 1918 | 55548 | 31 | 1872 | 56636 | -46 | 1088 | 1.16e-13 | 8.90e-14 |
| lsh | 2x4 | 36 | 49 | 4622 | 158398 | 43 | 4553 | 160054 | -69 | 1656 | 1.09e-13 | 9.63e-14 |

Twelve-qubit hopping alternative (`steps[label=="step_hop_block"]` of `general_twelve_2x<L>.json`, not the default row):

| lattice | CX | T(1e-6) |
|---|---|---|
| 2x2 | 4942 | 235308 |
| 2x3 | 8726 | 417896 |
| 2x4 | 12510 | 597664 |

r05-F2-005 (12-qubit encoding, archive entry with outer wires read; `results/verify/twelve_r05_F2_005_2x<L>.json`, keys `summary.max_error_gauss`, `summary.min_error_zero`, `rows[*].none/zero/gauss`):

| lattice | r05-F2-005 max err (gauss) | min err (zero) | gauss cx (per plaq) | zero cx | status |
|---|---|---|---|---|---|
| 2x2 | 2.454e-14 | 6.124e-02 | [111] | [111] | PASS (none refused: True, rows 2) |
| 2x3 | 8.099e-14 | 3.911e-02 | [113] | [111] | PASS (none refused: True, rows 4) |
| 2x4 | 3.135e-13 | 2.867e-02 | [113, 115] | [111] | PASS (none refused: True, rows 6) |

`table_variants.json` status: PASS. Compressed CX is lower than general in all 9 cases (twelve -183/-366/-549, spinnet and lsh -23/-46/-69 per 2x2/2x3/2x4). T(1e-6) is lower for twelve (-8/-40/-54) and HIGHER for spinnet and lsh (+524/+1088/+1656): the compressed plaquette trades CX for rotations. The cost key of plan 003 is CX first, so this is by design; it should be stated next to the CX table in the report.

## 4. Open item for the auditor: unseeded ARPACK $\Delta t$ at 2x4

Cost was low (19 s per run, not 90 s), so I measured it. Case: spinnet 2x4 compressed, `python scripts/m4_counts.py --only spinnet,4 --what counts --out scratch/tester/029/jit{1,2}` (two independent runs, cores 9-11 and 12-14, clean worktree e97810c0), compared with the committed `results/counts/compressed_spinnet_2x4.json`.

| quantity | committed | run 1 | run 2 | tolerance | result |
|---|---|---|---|---|---|
| theta (from ARPACK dt) | 0.11469820342078273 | 0.11469820342078257 | 0.11469820342078271 | spread 1.6e-16 (relative 1.4e-16) | info |
| step CX (`logical_whole_step.cx`) | 4301 | 4301 | 4301 | exact | PASS |
| step T(1e-6) | 159838 | 159838 | 159838 | exact | PASS |
| step CZ (`cz.median`), depth_2q | 3411, 3051 | 3411, 3051 | 3411, 3051 | exact | PASS |
| whole-step transpiled depth | 11804 | 11804 | 11804 | exact | PASS |
| whole-step `rz` | 4158 | 4161 | 4158 | jitter | +0 or +3 (0.07 %) |
| whole-step `n_1q` | 6881 | 6882 | 6881 | jitter | +0 or +1 |
| per-term (terms[0], the diag circuit) transpiled depth / rz / n_1q | 61 / 62 / 65 | 66 / 64 / 65 | 59 / 58 / 66 | jitter | depth spread 7, rz spread 6 (single small term) |

So the claim in the brief holds for this case: CX, CZ, T and depth_2q are identical; only single-qubit counts jitter, by at most 3 rz and 1 n_1q in the whole step (two of three runs differ from each other by 3 / 1), and by up to 7 layers in one small per-term circuit. Cause of the jitter (a guess): $\theta$ changes in the 16th digit, which flips a few rotation merges in the Qiskit transpiler. The 2x2 results (dense `eigh`, deterministic) have exactly zero jitter, as measured in 2a. Other 2x4 cases were not run; report 027 is the reference for the rest. Raw: `scratch/tester/029/jit{1,2}/counts/compressed_spinnet_2x4.json`.

## 5. Pending / failures

Pending acceptance tests of milestones 1..4: none (all 267 pass). New failures versus the previous report: none. Milestones M5 and M7 acceptance (183 tests) were not part of this gate.

## 6. Cleanup

`git worktree remove --force .../scratchpad/wt_gate34` done (`git worktree list` shows no `gate34` entry). No change to `src/`, `scripts/`, `tests/`, `vendor/`, `results/`, `~/Projects/su2qc-encoding`.
