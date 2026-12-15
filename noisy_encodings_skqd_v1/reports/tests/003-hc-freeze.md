# Tester report: HC7 freeze of `hc_v1`

- Date: 2026-12-14
- Git commit: d25470d9 (HC code and the frozen family are untracked / uncommitted)
- Prompt in force: `notes/PLAN-HC-vqe-compression.md`, step HC7 (table row ~line 439; Freeze paragraph of section 3; amendments A1, A2)
- Mode: step
- Related: `reports/tests/001-hc-a2-build-limits.md`, `reports/tests/002-hc-worker-orphan-fix.md`; raw numbers `results/tester/hc7_freeze_check.json`

## Commands (all under `systemd-run --user --scope -q -p MemoryMax=10G -p MemorySwapMax=20G -p OOMPolicy=continue -- taskset -c <cores in 0-6>`, OMP_NUM_THREADS=1, env `coding`)

1. `pytest -q tests_hc/test_hc_freeze.py` (cores 0-3, HC_FROZEN_CACHE under the scratchpad)
2. `pytest -q tests_hc --ignore=tests_hc/test_hc_worker_death.py` (cores 0-3)
3. own script `chk2.py`: load all 112 frozen circuits, recompute counts from the gate list (own loop: a gate with 2 qubits is a 2q gate, 2q depth by a per-wire level, n_1q = gates with 1 qubit, `gphase` excluded), compare with `compress_h/levels/round-05.json` `level.<enc>.<unit>.after.cost_key`
4. own tampering of copies of the level/assembly records in the scratchpad (`mk_tamper.py`), then `scripts/hc_freeze.py --level .. --assembly .. --frozen-dir <scratch> --out <scratch>`
5. own `ansatz_chk.py` (9 U4 cases, record angles and a seeded angle set, uncached builds with `HC_FROZEN_CACHE` in the scratchpad)
6. own `hdr_tamper.py`: header copy with altered `n_1q` / `ir_sha256`, then `hc_circuits.frozen_ir` and `reference_ir`

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| `pytest tests_hc/test_hc_freeze.py` | all pass | 8 passed, 118 s | - | PASS |
| `pytest tests_hc` (without worker_death) | all pass | 68 passed, 422 s | - | PASS |
| own recount of $(n_{2q}, d_{2q}, n_{1q})$ of every frozen circuit vs `round-05.json` `after.cost_key` | 112/112 | 112/112 (64 units, both encodings, 2x3 and 2x4, every sign pattern) | exact | PASS |
| frozen units per header vs units of the level record | 64 = 64 | 64 = 64 | exact | PASS |
| `freeze.json` status | PASS 112/112 | PASS, 112/112 circuits matched, 1825 preflight checks | - | PASS |
| freeze refuses: program chain sha256 altered (signature recomputed) | exit 2, nothing written | exit 2, "program ... sha256", frozen dir absent | exact | PASS |
| freeze refuses: recorded `ir_sha256` altered | exit 2 | exit 2, "MISMATCH ir_sha256", nothing written | exact | PASS |
| freeze refuses: recorded `n_gates` altered | exit 2 | exit 2, "MISMATCH n_gates", nothing written | exact | PASS |
| freeze refuses: recorded `gate_hist` altered | exit 2 | exit 2, "MISMATCH gate_hist", nothing written | exact | PASS |
| freeze refuses: unit missing from assembly record (count) | exit 2 | exit 2, "assembly record lists the 32 unit cases", nothing written | exact | PASS |
| freeze reproduces: `U1 2x3 HD` dupflux rebuilt into a scratch folder | byte-identical circuit file | `cmp` identical; header `complete: false, n_units: 1` for the subset | exact | PASS |
| `hc_circuits.frozen_ir` on a tampered header (`n_1q`+1; `ir_sha256` zeroed) | FrozenMismatch | FrozenMismatch in `['n_1q']` and in `['ir_sha256']` | exact | PASS |
| `reference_ir` with altered `ir_sha256` | FrozenMismatch | FrozenMismatch | exact | PASS |
| `ansatz_ir`, 9 U4 2x3 cases, record angles: IR sha256 = header | equal | 9/9 equal, skeleton and gate histogram equal, $n_{2q}$ equal to header | exact | PASS |
| `ansatz_ir`, same 9 cases, seeded angles (numpy `default_rng(20261214)`, uniform on $[-1.5,1.5]$): skeleton, $n_{2q}$, histogram equal to header | equal | 9/9 equal | exact | PASS |
| state of the frozen circuit from $|0\rangle$ vs state of `h_circuits.ansatz_ir` (unfrozen, same angles), full 20-wire register, after a global phase | max amplitude difference $\le 10^{-10}$ | max over 18 comparisons $= 1.78\times10^{-14}$; overlaps $|\langle a|b\rangle| \ge 1-1.2\times10^{-13}$; weight on valid sector states $\ge 1-7.3\times10^{-14}$ | $10^{-10}$ | PASS |
| no existing file under `compress_h/archive`, `levels`, `programs`, `results/h` modified | none | `git status` shows no tracked modification there (only `__pycache__` ignored dirs); no file in those dirs newer than `scripts/hc_freeze.py` | - | PASS |
| `acceptance-check` | PASS | not run: this study has no `tests/acceptance/` folder (project instructions list only the pytest suites) | - | n/a |

The 9 U4 cases tested (2x3): dupflux B0 HD L2, B0 HPD L3, B1 HPD L2 (sign $-1$), B1 HD L3 ($+1$), B1 HPD L3 ($+1$); spinnet B0 HD L2, B0 HPD L3, B1 HPD L2 ($-1$), B1 HD L3 ($+1$). Uncached build times 39-106 s each. Largest state-difference line per case is in `results/tester/hc7_freeze_check.json`. The compressed circuits have $n_{2q}$ between 421 and 1734 against 602 to 2581 for the unfrozen circuit at the same angles (for example dupflux B0 HD L2: 721 against 1374).

## Reading the result

- The frozen circuits are the ones the round-5 level record certified: all 112 recount to the record's cost keys with my own counting code, not the executor's.
- The family is angle-independent in skeleton and operator action: at a second, random angle set the frozen build keeps the same counts and skeleton and gives the same state as the plain ansatz to $2\times10^{-14}$.
- Operator-exactness (U1, U2) is not re-tested here beyond the record's own X1 verification, which the freeze rebuilds and hashes. The U4 check is the start-exact contract (state from $|0\rangle$), which is what the header claims for U3/U4.

## Concerns (none blocking)

1. `hc_freeze.py --units` silently ignores an id that is not a unit (my first happy-path run with `"U3 2x3 B1 HD L1"` wrote only `U1 2x3 HD`; the real id uses `L=1`). The result is a header with `complete: false`, so a partial freeze cannot be mistaken for a full one, but a typo in `--units` gives no error. Guess: selection loop filters on `u["id"]` without checking that every requested id matched.
2. The certify report (`results/hc/certify/hc_v1.json`) lists 203 distinct multiplexor tables, 185 with the lower bound equal to the support used, 18 with a gap (for example support 8 against lower bound 7 with "MILP optimal"; 4 tables ended at the MILP time limit with larger gaps, one 85 against 74). These are certificates of a bound, not failures, but the plan's wording on "certified" should say lower bound where support is not equal. I did not re-solve any MILP.
3. `notes/HC-ROUND-LOG.md` is modified in the work tree (7 inserted lines, coordinator's file); not part of this step.
4. I tested 9 of the 24 U4 2x3 circuits and none at 2x4 with a state comparison (2x4 registers are larger; not attempted in this loop). The 2x4 frozen circuits are covered by the record-count recheck (112/112) and by the freeze's own rebuild.

VERDICT: PASS
