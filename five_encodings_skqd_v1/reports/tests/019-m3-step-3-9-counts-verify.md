# Tester report 019 -- M3 step 3.9, `scripts/m3_counts.py`, `fenc.verify`, `fenc.timed_cz` (mode step)

- Date: 2026-11-17
- Git commit: HEAD = 1d6c2cbe; step-3.9 files are **uncommitted** on top (`scripts/m3_counts.py`, `src/fenc/verify.py`, `src/fenc/timed_cz.py`, `tests/unit/test_m3_counts_script.py`). The 18 JSON files under review are `scratch/builder3/m3_counts_out/{counts,verify}`; their provenance says `git_commit` 8d5b54c6 (counts) and 1d6c2cbe (verify), `git_dirty_study: true` (see Notes).
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 5 step 3.9, section 7 T7-T9, section 3.4; METHODS sections 8-9
- Related reports: 009 (sim/counts), 013, 015-017 (terms), 018 (build_step; flagged the flake re-checked here)

## Verdict: PASS (step 3.9), with two flags for the coordinator (lock check not empty because of the planner's in-progress change C1; cover-vs-full-basis note)

0 failed, 0 pending, 0 new failures. The flake of report 018 did not recur (see item 1).

## Commands (from `five_encodings_skqd_v1/`, env `coding`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset; `S=$PWD`, `PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe`)
```
for i in 1 2 3; do taskset -c 9-14 $PS -q --durations=5 $S/tests/unit/test_m3_counts_script.py; done
taskset -c 9-14 $PS -n 2 -q --durations=5 $S/tests/unit                                  # full unit suite
# stress (18 busy loops pinned to cores 9-14 = 3 per core), then the file 3x serial and once -n 2
taskset -c 9-14 $PS -q $S/tests/unit/test_m3_counts_script.py ; taskset -c 9-14 $PS -n 2 -q $S/tests/unit/test_m3_counts_script.py
taskset -c 9-12 $PS -n 2 -q -m 'not slow' $S/tests/acceptance/m1 $S/tests/acceptance/m2 $S/tests/acceptance/m3
python scratch/tester/019/review_json.py                      # structure review of the 18 JSON files
python scratch/tester/019/spot_counts.py                      # item 3a  (cores 11-12)
python scratch/tester/019/spot_verify.py <enc> 3 hop <i> <g2> [hc]   # item 3b, all 56 hop cases (cores 13, 14)
python scratch/tester/019/cover_check.py 3
python scratch/tester/019/spot_baseline.py                    # item 3c
python scratch/tester/019/spot_phase.py                       # item 3d
python scripts/m3_counts.py --enc spinnet twelve --lattice 2 --what counts --step-cz-timeout 0.001 --out scratch/tester/019/timeout_out   # item 4
python scratch/tester/019/timed_cz_modes.py
(repo root) git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini
(repo root) git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance
(vendor) sha256sum -c SHA256SUMS
```
Raw numbers and scripts: `scratch/tester/019/` (`summary_019.json`, `full_hops_2x3.json`, `unit_full.txt`, `acc_nonslow.txt`, `timeout_out/`). No seeds (deterministic; CZ transpiler seeds 7/8/9 as in the files). Machine: i7-8750H, cores 9-14.

## Results

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| `test_m3_counts_script.py` alone, 3 runs in a row | 5 passed | 5 passed x3 (5.05, 5.05, 5.09 s) | -- | PASS |
| same file under 3x CPU oversubscription (18 busy loops on cores 9-14), 3 serial runs + 1 with `-n 2` | 5 passed | 5 passed x3 (7.75-7.86 s) and 6.66 s with `-n 2` (slowdown only 1.5x) | -- | PASS |
| full unit suite, `-n 2` | all green | 251 passed in 30.6 s (file's slowest test 3.7 s) | -- | PASS |
| m1+m2+m3 acceptance, non-slow, `-n 2` | green | 149 passed in 20.2 s (0 failed, 0 pending) | -- | PASS |
| 18 JSON files: `summary.status` | PASS | 18/18 PASS (counts 9, verify 9); `dry_run` false in all | -- | PASS |
| counts rows per file = $1+n_{\rm links}\,h+n_{\rm plaq}$ ($h=2$ twelve, else 1) | 10/17/24 twelve; 6/10/14 spinnet, lsh | identical | exact | PASS |
| per-term fields: cx, n_rot, t_fixed, depth, qubits, ancillas, wires, `T_1e-6`, `cz_all_to_all.per_seed` {7,8,9} + min/median/max, construction name | present | present in all 123 rows (and 3 x 14 step circuits per file) | -- | PASS |
| per-step: `logical_whole_step`, sum of circuits, `logical_additive`, `T_1e-6`, ancillas, wires, `cz_mode`, `cz_attempt`, `cz` seeds 7/8/9 | present, additive | all steps `logical_additive` true, `cz_mode` = `whole_step` (transpile 0.7-1.8 s per seed, far below the 600 s limit); LSH step = 6 terms + $T$ + $T^\dagger$ = 8 circuits for 2x2 (my first check wrongly expected 6; the LSH step shares one $T$/$T^\dagger$, 370 = 298 + 2*36) | exact | PASS |
| both twelve hopping constructions | 2 rows per hop + 2 steps | `structured-singlet-frame` (default) and `block-synthesis`; steps `step` and `step_hop_block` in all 3 lattices (CX 2486/4428/6370 vs 4942/8726/12510) | exact | PASS |
| twelve plaquette (T9) | 294 CX / 6 rot / 312 fixed T / 22 anc | 294 / 6 / 312 / 22 at 2x2, 2x3, 2x4 | exact | PASS |
| verify files: term rows = 2 points x counts rows; step rows = 2 points x 2 sectors x k_max | 20/34/48; 16/16/4 | identical (all encodings); references per step row: B=0: 5/8/11, B=1: 2/3/4 at 2x2/2x3/2x4; k = 1..4 at 2x2, 2x3 and k = 1 at 2x4 | exact | PASS |
| verify: every error | $\le10^{-10}$ | max term / step error: twelve 5.8e-14 / 3.2e-13 (2x2), 1.7e-13 / 1.7e-12 (2x3), 6.1e-13 / 7.7e-13 (2x4); spinnet 4.9e-15 / 1.8e-14, 1.2e-14 / 1.0e-13, 1.9e-14 / 1.0e-13; lsh 8.6e-15 / 2.2e-14, 1.7e-14 / 1.2e-13, 2.5e-14 / 1.1e-13. `max_error` of the files: 3.2e-13, 1.7e-12, 7.7e-13 (twelve) | 1e-10 | PASS |
| verify cover sizes (columns) 2x3 | full local cover | diag 1103 (= all states of sectors 0 and 2), hop 152, plaq 577; 2x4 diag 21777, hop 156, plaq 744 (same in the 3 encodings) | -- | PASS |
| (3a) recompute 4 random term rows (seed 19 `random.Random`; twelve hop0 structured 2x3, spinnet hop3 2x2, lsh hop0 2x4, twelve hop7 block 2x4) with `fenc.counts` at the same $\theta$ | equal to the JSON | cx 552/48/344/1158, $T(10^{-6})$ 1928/1496/9318/59392, CZ seeds 7,8,9 444/42/264/1082 each: all equal | exact | PASS |
| CZ seed spread | -- | min = median = max in all 123 rows (term and step): the all-to-all level-3 transpile is seed-independent here | -- | note |
| (3b) independent full-basis check, my own code: qiskit `Statevector` on the local circuit (not `fenc.sim`, `su2plaq` sparse sim or `fenc.verify`), ALL 1103 states of sectors $2B=0,2$ (not only the cover), dense `scipy.linalg.expm` of $H_\gamma$, one global phase, dirty-ancilla amplitude tracked. Every hop term of 2x3, both points, spinnet / lsh / twelve structured / twelve block = 56 cases | $\le10^{-10}$ | max error 1.4e-14 (spinnet 8.3e-15, lsh 8.3e-15, twelve 1.4e-14), max dirty-ancilla amplitude 0.0. Same terms in `fenc.verify`: spinnet hop3 4.9e-15, twelve hop2 structured 1.6e-13 (difference: `fenc.verify` adds the certified pruning bound as slack) | 1e-10 | PASS |
| (3c) spin-network baseline `CircuitFactory.coarse_step` IR cx vs `../data/enc_compare/dedup_ir_counts.json` | 254 (2x2), 2382 (2x3) | file read by me: all 28 keys `2x2\|dedup\|circuit\|*` = 254, all 36 keys `2x3\|...` = 2382; my own `coarse_step` count (other references, both points, $k=1,3$) = 254 and 2382 (8 cases); the script's rows 254 / 2382 with `match` true. 2x4: no key in the file, the script reports `has_reference: false`, `match: null`, cx 70230 (no comparison made) | exact | PASS |
| (3d) `step_error` keeps a per-reference phase: correct step vs references | ~1e-14 | 6.8e-15 | -- | PASS |
| same, plus a phase gate $P(\alpha=0.3)$ on one codec qubit set in 1 of 5 references | error of order $\lvert e^{i\alpha}-1\rvert=0.299$ | 0.231 (per reference 0.074, 0.231, 0.068, 0.074, 0.068): NOT hidden | > 1e-3 | PASS |
| same, plus a common global phase 0.7 on all references | ~1e-14 | 6.8e-15 (one global phase is allowed) | -- | PASS |
| `combine` directly with synthetic per-column phases (0, 0.5, 1.0) | per column $\lvert e^{i\phi_c}-e^{i0.5}\rvert$ = 0.4948, 0, 0.4948 | 0.4948 / 0 / 0.4948 | exact | PASS |
| (4) timeout path: `--step-cz-timeout 0.001`, 2x2 spinnet and twelve (not dry-run, `--out` in scratch) | `cz_mode: sum_of_terms`, attempt recorded, no row dropped | all steps `sum_of_terms`, `cz_attempt.seeds.7 = {status: timeout}`, `cz` = `cz_sum_of_terms` (270; 2040; 4634), no `cz_whole_step` key, all 6 / 10 term rows and all steps present, status PASS | -- | PASS |
| (4) `timed_cz` worker error | recorded | worker exception -> `(None, "error: AttributeError ...")`, which the script records as `status` in `cz_attempt` and falls back to `sum_of_terms` (error visible in the JSON, but `cz_mode` does not distinguish it from a timeout) | -- | note |
| (4) `timed_cz` child dies without a message (os._exit in the child) | no silent loss | parent raises `EOFError` (loud crash of the script) | -- | PASS |
| (5) hard-coded numbers / excepts | none | `grep` for 254, 2382: no hit in the three files (read from the file); only `try/except` is the worker in `timed_cz.py`, which sends the error to the parent; `--dry-run` without `--out` or with `--out results/` -> `SystemExit("--dry-run must not write into results/")`, `results/` has no `counts/` or `verify/` afterwards; `provenance(...)` called once in `main`, `derive` deep-copies it per output | -- | PASS |
| (6) lock: `git diff --name-only fenc-acceptance-v1 -- tests/acceptance pytest.ini` | empty | **prints `five_encodings_skqd_v1/tests/acceptance/conftest.py`** (+128/-3 lines, mtime 01:38, uncommitted) | empty | **FLAG** (see below) |
| (6) untracked in `tests/acceptance` | planner's new files only (m4, m5, m7) | `m4/` (2 files), `m5/` (2), `m7/` (2) and also `m1/test_ks_reference_v2.py` (new, m1) | -- | FLAG |
| vendor `sha256sum -c SHA256SUMS` | all OK | 287 OK, 0 not OK; vendor `git status` empty | -- | PASS |

## Item 1: the flake of report 018
`tests/unit/test_m3_counts_script.py::test_assemble_shares_ancillas_and_timed_cz_reports_timeout` did **not** recur: 3 serial runs, the full unit suite with `-n 2` (251 passed), and under 3x CPU oversubscription (it then takes 1.5 s instead of 1.0 s) 3 serial runs plus one `-n 2`: 8 of 8 passes, 0 failures. Which assertions can depend on timing, and in which direction:
- `res is None and status == "timeout"` with a 1 ms limit: the spawned child needs a fresh interpreter plus the qiskit import (about 1 s), so it is always a timeout. It cannot fail, and it cannot give a wrong PASS on its own: if the child crashed early the parent would also see "timeout", but then the second call below fails.
- `status == "ok" and res["cz"] > 0` with a 120 s limit: it fails only if the child needs more than 120 s or returns `error: ...` (for example because a source file was being rewritten while the child imported it). It can only produce a **false FAIL**, never a false PASS.
No assertion can turn a wrong script into a pass because of timing. The failure in report 018 (a 135 s full-unit run, concurrent builder editing `src/fenc` at the time) is, as a guess, a child import of a half-written source file or an extreme load spike; it did not reproduce with the files in their present state.

## Flags and notes
1. **Lock check is not empty (FLAG, coordinator decision).** `tests/acceptance/conftest.py`, a tracked locked file, differs from tag `fenc-acceptance-v1`: its own docstring says it adds the plan-003 helpers for m4/m5/m7 and "change C1" (the dirty-ancilla norm is now summed after merging equal outputs, the point raised in reports 009/010/STATUS). Judging by the mtime (01:38) and the content this is the concurrent planner's work, not the builder's, and `prompts/003` is not yet in `prompts/`. By the brief's rule (a modified tracked file is a failure) the lock check is not clean; it needs the planner's re-lock (tag) before the M3 gate. My acceptance results above were obtained **with** this modified conftest (149 non-slow passed), the new exact dirty norm included, so they stay valid; I have not run the m3 slow tests in this round. Also untracked: `m1/test_ks_reference_v2.py` (outside the announced m4/m5/m7 folders; new file, not a modification).
2. **Cover versus full basis (note).** The plan's "local cover" keys on the vertex labels of the touched sites and on the occupation parity of the sites strictly between the ends. For the hops that jump over a site (2x3: hop0, 2, 3, 5 of lsh/twelve, hop2, 3 of spinnet) the full sectors contain more distinct bit patterns on the circuit's data qubits than the cover does (for example spinnet hop2 156 versus 85, lsh hop2 251 versus 104, twelve hop0 256 versus 235). Plaquettes and the nearest-neighbour hops are fully covered. This does not affect any result here because (3b) ran every hop term on all 1103 basis states at 2x3 with 56 / 56 agreeing to 1.4e-14, and the 2x4 term errors are 1e-14 to 1e-13; but at 2x4 the full-basis check was not repeated (dense reference too large), so an error confined to the unseen patterns of a 2x4 long-range hop would be caught only by the step errors (2 + 2 references per point, 11 + 4 at 2x4). Suggest the planner decides whether the cover should key on the data-qubit bit patterns rather than the labels, or the gate should repeat my full-basis check at 2x3 (it is cheap: about 10 min on 2 cores for all 56 cases).
3. Provenance of the files under review: counts at 8d5b54c6, verify at 1d6c2cbe, both with a dirty study tree; the script hash (`m3_counts.py` sha256 db06f1b9...) is the same. These are builder scratch outputs. The files for `results/` have to be regenerated on a clean committed tree at the gate (the same rule as audit 001 N2).
4. `baseline_matches_enc_compare` is counted as true when the file has no key (2x4); only 2x2 and 2x3 are compared. This is by design (the plan names 254 at 2x2), the 2x4 baseline 70230 CX has no independent reference.
5. A worker error in the whole-step transpile is reported as `sum_of_terms` with the error text in `cz_attempt`; it is visible but `cz_mode` itself does not say "error". Cosmetic.
6. In the timeout path only seed 7 is attempted, then the sum of terms is used for all three seeds; recorded in `cz_attempt`.
7. `acceptance-check` was not run (it does not fit this subfolder, STATUS "Lock tools"); the git commands above are the lock check.
8. `graphify affected` was not used for the new files (the graph was last built before them); the code was read directly (642 lines).

## Cause guesses for flags (guesses)
- Lock flag: planner's in-progress C1 edit to the shared conftest, to be committed and re-tagged with prompts/003.
- Cover shortfall: the cover keys only on the label parity of the sites between the ends, while the circuits' data qubits also include the other bits of those intermediate sites (the encodings store flux and parity in the same qubits).
