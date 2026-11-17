# Tester report 026 -- M4 step 4.5 (compressed `diag`/`hop` terms and `build_step(variant="compressed")`), mode `step`

- Date: 2026-11-17
- Git: `f7bc1585` (HEAD), working tree with uncommitted step-4.5 changes (`git status` under `src/`, `tests/`, `vendor/`: `src/fenc/terms/{lsh,spinnet,twelve}.py` and `tests/unit/{test_skeleton,test_terms_archive,test_terms_lsh,test_terms_spinnet}.py` modified; nothing else)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), step 4.5 (§5 M4 row 4.5, §4.1, §3.1, §2)
- Related reports: `reports/tests/025-m4-step-4-4-lsh-compressed.md` (previous step, same method), `024`, `023`, `022`. Builder note read: `scratch/builder4/step-4.5-notes.md`; every number below was measured by me.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17` (single-process physics scripts on core 16), 1 BLAS/OMP thread, `PYTHONDONTWRITEBYTECODE=1`, pytest via `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2`, one pytest call per folder. Scripts, logs, raw JSON (commit `f7bc1585` plus "uncommitted step-4.5 changes", seed 20261117): `scratch/tester/026/` (`env.sh`, `run_pytests.sh`, `vsim.py`, `validate_vsim.py`, `phys.py`, `counts.py`, `structure.py`, `twelve4_helper.py`, `*.log`, `*.json`).
- Orientation: `graphify update .`; the changed functions are `build_term` / `build_step` of the three encoding modules; they are reached through `fenc.terms.build_term` / `build_step`, hence every m1-m4 and unit test that builds a term or a step. All of these are in the runs of section 5.

## Verdict: PASS

All 68 `tests/acceptance/m4` tests (slow rows included) pass. My own simulator (vectorised sparse state-vector, validated against Qiskit `Statevector` to $5.0\times10^{-16}$) applies the compressed step, assembled as the product of its terms, to encoded sector states of all three encodings at 2x2 (all references), 2x3 (all references) and 2x4 (one reference per sector, spinnet and lsh; twelve through the locked helper), for both sectors and both $(g^2,m)$ points. The compressed step agrees with the general step to $\le 1.4\times10^{-14}$ and with the package coarse Trotter step to $\le 4.3\times10^{-14}$ (twelve 2x4: $5.8\times10^{-13}$, helper with its certified pruning bound), ancillas return to $|0\rangle$ (dirty norm $\le 2.2\times10^{-17}$). The CX-per-step table of plan §2 and the builder's $T(10^{-6})$ numbers are reproduced exactly; the CX saving equals the per-plaquette saving times the number of plaquettes in all 9 cases. The three edited stub assertions are a correct update of tests made obsolete by design (section 4); the general-variant assertions are untouched. No regression; m5/m7 failures are `NotImplementedError` only. No failures; observations O1-O4 below.

## 1. Check table

| # | check | expected | got | tol | result |
|---|---|---|---|---|---|
| 1a | `git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` | empty | empty | exact | PASS |
| 1b | `git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance` | empty | empty | exact | PASS |
| 1c | `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet` (start and end of session) | silent, rc 0 | silent, rc 0 both times; `find vendor -name '*.pyc'` = 39 before and after (same as reports 022-025); `git status` under `vendor/` and `tests/acceptance` empty | exact | PASS |
| 1d | `~/.claude/bin/acceptance-check` | n/a for this subfolder (STATUS.md: the tool looks for `tests/acceptance` at the repository root and prints "FAIL: tests/acceptance/ does not exist"); the plan 002 §9 git commands 1a/1b are the equivalent and pass | as stated | -- | see O4 |
| 2 | `m4`, one call `-m "slow or not slow"` (`scratch/tester/026/m4.log`): 68 tests = N1 x3, N2 x9 (`[2,3,4]` x 3 encodings), S1 x9 (2x2 `ks=(1,4)`, 2x3 `ks=(1,)`, 3 slow 2x4 `[4-ks2-1-*]`), C1/C2/C3/A1-A3/F1/F2 and the helper self-check | 68 pass | **68 passed in 54.5 s**; `--collect-only -m slow` lists 15 slow ids (3 S1, 6 C1 2x4, 3 F1 2x4, ...), all included | locked | PASS |
| 3a | structure (`structure.py`, `structure.json`): for each of 3 encodings x $L_x\in\{2,3,4\}$ x $\theta\in\{0.0123,0.245,1.7\}$ (27 cases): every `build_term(kind in diag/hop, "compressed")` equals the general one gate for gate (names, wires, parameters, global phase, qubits, `n_anc`), a distinct circuit object, `meta["variant"]` = `"compressed"` | all equal | 27/27 cases, 0 mismatches (5 / 8 / 11 diag+hop terms for $L_x$ = 2/3/4) | exact | PASS |
| 3b | same script: `build_step(compressed)` vs `build_step(general)` | same number of terms; differ only at the plaquette terms; plaquette circuit = `build_term(plaq, compressed)` (lsh: the spin-network one, `derived` True, `archive_id` None); lsh step = `[T, 5/8/11 diag+hop + 1/2/3 plaq, T^dagger]` with first and last term `meta["kind"]` = `transcoder` / `transcoder_dagger`, equal op for op to the general T and T^dagger | all true in 27/27 cases (n_terms twelve/spinnet 6/10/14, lsh 8/12/16) | exact | PASS |
| 3c | `build_term(..., variant="m7")` for 3 encodings x 3 kinds, `build_step(variant="m7")` x 3, `variant="bogus"` | `NotImplementedError` | all raise `NotImplementedError` | exact | PASS |
| 3d | simulator validation (`validate_vsim.py`): own vectorised simulator vs Qiskit `Statevector`, 9 term circuits (lsh/spinnet plaq compressed + general, twelve/spinnet hop, lsh diag), random 6-term inputs; plaquette circuits $\le$ 19 wires + general lsh/twelve skipped (>24 wires) | $\le10^{-12}$ | **max $5.0\times10^{-16}$**, dirty norm 0 in both | $10^{-12}$ | PASS |
| 3e | physics, 2x2, all 5 + 2 references per sector, $k\in\{1,4\}$, both points, 3 encodings: compressed step (the term product) vs the package coarse step `skqd.krylov.apply_groups` encoded through `codec.encode` | $\le10^{-10}$ | twelve $1.4\times10^{-14}$; spinnet, lsh $8.7\times10^{-15}$ (28 columns each) | $10^{-10}$ | PASS |
| 3f | same, vs the **general** step (same simulator) | $\le10^{-10}$ | twelve $7.1\times10^{-15}$; spinnet, lsh $1.4\times10^{-15}$ | $10^{-10}$ | PASS |
| 3g | 2x3, all 8 + 3 references per sector, $k=1$, both points | $\le10^{-10}$ | vs package: twelve $2.6\times10^{-14}$; spinnet, lsh $1.9\times10^{-14}$; vs general: twelve $1.4\times10^{-14}$; spinnet, lsh $7.9\times10^{-16}$ (22 columns each; up to 33038 output keys for twelve) | $10^{-10}$ | PASS |
| 3h | 2x4 row, $k=1$, one seeded reference per sector (ref chosen by seed 20261117), both points, spinnet and lsh | $\le10^{-10}$ | spinnet vs package $4.1\times10^{-14}$, vs general $1.2\times10^{-15}$; lsh vs package $4.3\times10^{-14}$, vs general $1.4\times10^{-15}$; up to 11027 output keys; peak RSS 0.49 GiB; 14-23 s per row | $10^{-10}$ | PASS |
| 3i | 2x4 twelve: my simulator needed $6.8\times10^{7}$ keys (`MemoryError` at the 8 GB `ulimit`), so the row was done with the locked helper (`conftest.step_error`, `twelve4_helper.py`): refs 102 (B=0) and 230 (B=1), both points, both variants | $\le10^{-10}$ | compressed $4.1\times10^{-13}$ - $5.7\times10^{-13}$; general $4.1\times10^{-13}$ - $5.8\times10^{-13}$ (they differ from one another by $\le1.5\times10^{-14}$ in each case); peak RSS 1.18 GiB | $10^{-10}$ | PASS |
| 3j | lsh step as the product of the per-term circuits $T^\dagger C_{\rm term} T$ (`build_term("lsh", ..., "compressed")` for every term in order), vs the `[T, ..., T^\dagger]` step and vs the package coarse step, 2x2 / 2x3 / 2x4 | $\le10^{-10}$ | $\le 4.3\times10^{-14}$ (2x2 $8.7\times10^{-15}$, 2x3 $1.9\times10^{-14}$, 2x4 $4.3\times10^{-14}$); for twelve and spinnet, the step and the term product are identical gate for gate (`same_ops_step_vs_product` true in every row) and give identical states (difference 0) | $10^{-10}$ | PASS |
| 3k | dirty-ancilla norm after every term (amplitude outside the ancilla $|0\rangle$ subspace) | 0 | $\le2.2\times10^{-17}$ in every row of every encoding and lattice (0 for 2x2) | $10^{-12}$ | PASS |
| 3l | negative control, 2x2: compressed step at $1.5\,\theta$ against the package step at $\theta$ (4 rows per encoding) | $\ge10^{-3}$ | 0.299 - 0.420 for all three encodings (0.402, 0.299, 0.420, 0.358) | $10^{-3}$ | PASS |
| 3m | CX per step, $\theta=\Delta t(B=0)$, $g^2=4$, $m=0.75$ (`counts.py`, `fenc.counts.logical`), general $\to$ compressed, [2x2, 2x3, 2x4] | twelve 2486$\to$2303, 4428$\to$4062, 6370$\to$5821; spinnet 298$\to$275, 1756$\to$1710, 4370$\to$4301; lsh 370$\to$347, 1918$\to$1872, 4622$\to$4553 | **identical in all 9 cells** | exact | PASS |
| 3n | $T(10^{-6})$ per step (`fenc.counts.t_count`), general / compressed | builder: twelve 9340/9332, 16096/16056, 23464/23410; spinnet 7074/7598, 55408/56496, 158182/159838; lsh 7138/7662, 55548/56636, 158398/160054 | **identical in all 9 cells** (see O1) | exact | PASS |
| 3o | saving = per-plaquette saving x $N_{\rm plaq}$: measured as (CX step general $-$ compressed) = (sum of the plaquette terms' CX general $-$ compressed) = expected | 183 x 1/2/3 = 183/366/549; 23 x 1/2/3 = 23/46/69 (spinnet), 23/46/69 (lsh) | 183 / 366 / 549 (plaquette sums 294$\to$111, 588$\to$222, 882$\to$333); spinnet 23 / 46 / 69 (58$\to$35, 256$\to$210, 454$\to$385); lsh 23 / 46 / 69 (130$\to$107, 504$\to$458, 878$\to$809) | exact | PASS |

Raw numbers: `scratch/tester/026/phys_{twelve,spinnet,lsh}_{2,3,4}.json`, `phys_twelve_4_helper.json`, `counts.json`, `structure.json` (each carries commit, argv, seed).

## 2. Method of check 3

For each encoding (`twelve`, `spinnet`, `lsh`), $L_x\in\{2,3\}$ with all references of the sector (`skqd.krylov.references`), $L_x=4$ with one reference, $B\in\{0,1\}$ (`twoB`$\in\{0,2\}$), $(g^2,m)\in\{(4,0.75),(2,0.375)\}$, $\theta=k\,\Delta t$ with $\Delta t=$ `M.reference(g2, twoB, m=m).dt`:

1. Initial state $=$ `codec.encode(reference label)` (sparse keys and amplitudes).
2. The compressed step was built as the list of `build_term(name, Lx, kind, index, theta, g2, m, "compressed")` over `terms.term_sequence(Lx)` (for lsh the per-term $T^\dagger C T$ circuits) and, separately, by `build_step(..., variant="compressed")` (for lsh $[T, \text{spin-network terms}, T^\dagger]$). The general step is `build_step(..., "general")`.
3. Each term is applied by `vsim.apply_term` (own code, not the locked helper): wires $<k$ are the term's data qubits, the remaining wires are ancillas starting in $|0\rangle$; every gate is applied through its `qiskit.quantum_info.Operator` matrix; after the circuit the ancilla-dirty amplitude is recorded and dropped, the global phase of the circuit is applied.
4. Error $=\|\psi_{\rm compressed}-\psi_{\rm other}\|_2$ (no global-phase fit, raw), against (i) the general step, (ii) the encoding of `skqd.krylov.apply_groups(term_groups(M.terms, g2, m), e_ref, theta)` (the reference of the S1 tests), (iii) the product of the individual terms.

$$\varepsilon_{\rm ref}=\Big\|\prod_{\gamma}U^{\rm compr}_\gamma\,|c\rangle-\mathrm{enc}\big(e^{-i\theta H_{\gamma_N}}\cdots e^{-i\theta H_{\gamma_1}}|r\rangle\big)\Big\|_2 .$$

Because only the plaquette circuits differ between compressed and general and each is exact (reports 022-025, acceptance C1), $\varepsilon_{\rm gen}$ is a sum of rounding errors only; the measured values are $10^{-15}$-$10^{-14}$.

## 3. Summary of physics errors (max over the rows of each file)

| encoding | $L_x$ | columns simulated | vs general | vs package coarse step | dirty norm | max output keys |
|---|---|---|---|---|---|---|
| twelve | 2 | 28 (2 points x 2 sectors x $k\in\{1,4\}$ x 5/2 refs) | $7.1\times10^{-15}$ | $1.4\times10^{-14}$ | 0 | 11850 |
| twelve | 3 | 22 (all 8 + 3 refs, 2 points) | $1.4\times10^{-14}$ | $2.6\times10^{-14}$ | 0 | 33038 |
| twelve | 4 | 4 (locked helper, $k=1$) | helper: both variants $\le5.8\times10^{-13}$ vs package | $5.7\times10^{-13}$ | -- | -- |
| spinnet | 2 / 3 / 4 | 28 / 22 / 4 | $1.4\times10^{-15}$ / $7.9\times10^{-16}$ / $1.2\times10^{-15}$ | $8.7\times10^{-15}$ / $1.9\times10^{-14}$ / $4.1\times10^{-14}$ | $\le1.9\times10^{-17}$ | 181 / 775 / 11027 |
| lsh | 2 / 3 / 4 | 28 / 22 / 4 | $1.4\times10^{-15}$ / $7.9\times10^{-16}$ / $1.4\times10^{-15}$ | $8.7\times10^{-15}$ / $1.9\times10^{-14}$ / $4.3\times10^{-14}$ | $\le1.9\times10^{-17}$ | 181 / 775 / 11019 |

## 4. Unit-test modifications (check 4) -- `git diff -- tests/unit/...`

Every removed line (`git diff -U0 -- tests | grep '^-[^-]'`, 16 lines) is one of: (a) an assertion `pytest.raises(NotImplementedError)` on `variant="compressed"` for a path that step 4.5 deliberately implements (diag/hop term of the three encodings; `lsh.build_step`); (b) the comment that says "its compressed variant does not exist"; (c) one import line widened (`build_step`) and function renames.

| test | change | assessment |
|---|---|---|
| `test_skeleton.py::test_other_stubs` | loop over `("twelve","spinnet","lsh")`: `variant="compressed"` $\to$ `variant="m7"` (still `pytest.raises(NotImplementedError)`); comment updated | stub assertion moved to the variant that is still a stub; the loop and the `ValueError` assertions are intact. Correct. |
| `test_terms_lsh.py::test_only_the_general_variant_exists` $\to$ `..._general_and_compressed_variants_exist` | `build_term(..."hop"..., variant="compressed")` and `lsh.build_step(..., variant="compressed")` $\to$ `"m7"` | same two assertions, now for `m7`. Correct. The name now states the truth (and the compressed behaviour is covered by the new tests below). |
| `test_terms_spinnet.py::test_plaq_term_is_the_wrapped_vendored_circuit_and_kinds_are_validated` | `build_term("spinnet",2,"hop",...,variant="compressed")` $\to$ `variant="m7"`; the `ValueError` for `"nope"` and the whole vendored-circuit comparison above it untouched | Correct. |
| `test_terms_archive.py` | three stub tests: `test_compressed_diag_and_hop_are_not_in_step_4_1` $\to$ `test_m7_is_not_in_this_step_twelve` (`diag` with `m7`); the spinnet one lost its `hop compressed` assertion and keeps `plaq m7`; the lsh one lost the `diag/hop compressed` loop and keeps `plaq m7` | obsolete `raises` removed, the `m7` stub kept for every encoding. Correct. |
| `test_terms_archive.py` (new, 70 tests total) | `test_compressed_diag_and_hop_are_the_general_circuits` (3 x 3 cases at $L_x=3$, $\theta=0.37$: gate list, qubits, `n_anc`, global phase, meta variant), `test_compressed_step_structure_and_cx_saving` (3 x 2: CX difference $=(L_x-1)\cdot\{183,23,23\}$, other terms equal gate for gate), `test_lsh_compressed_step_is_T_then_the_spinnet_terms_then_T_dagger` | add tests, no existing test touched; they overlap my checks 3a/3b/3m/3o and pass (unit 321 passed). |

Not a weakening of a physics test: no numerical assertion, tolerance, reference value or general-variant assertion was changed or removed (`git diff` of the four files shows no `-` line containing `variant="general"`, a tolerance, `approx`, `allclose` or a number). The behaviour previously asserted ("compressed raises") is replaced by the intended new behaviour (compressed works) and by the preserved stub (`m7` raises); the physics of the compressed circuits is covered by the locked `m4` tests (C1-C3, A1-A3, N1, N2, S1, F1, F2: 68 pass) and by my section 3.

## 5. Regression runs (check 5; logs in `scratch/tester/026/`)

| folder | command (pytest-safe -n 2, taskset 15-17, one call per folder) | expected | got | result |
|---|---|---|---|---|
| unit | `.../pytest-safe -n 2 -q $R/tests/unit` (`unit.log`) | all pass | **321 passed** in 45.7 s (305 at report 025; +16 new) | PASS |
| m1 | `$R/tests/acceptance/m1` (`m1.log`) | all pass | 27 passed in 161 s (27 at report 025) | PASS |
| m2 | `$R/tests/acceptance/m2` | all pass | 47 passed in 19 s (47 at report 025) | PASS |
| m3 | `$R/tests/acceptance/m3` (no marker deselect, so the slow rows are included) | all pass | 125 passed in 113 s (125 at report 025; `test_M3_S1[4-...]` x3 slow rows among them) | PASS |
| m3 slow step rows | `m3 -m slow -k "build_step or S1 or step"` (`m3_slow_step.log`) | pass | 3 passed in 46 s | PASS |
| m5 | `$R/tests/acceptance/m5` (`m5.log`) | only `NotImplementedError` | 54 failed, 3 passed; all 54 error lines are `NotImplementedError` (`skqd_run.run_cell` step 5.4: 22; `skqd_run.sample` 5.2: 21; `decoder_stats.single_flip` 5.1: 6; `skqd_run.solve` 5.3: 5) -- identical counts to report 025 | PENDING (no new failure) |
| m7 | `$R/tests/acceptance/m7` (`m7.log`) | only `NotImplementedError` | 126 failed; all 126 are `NotImplementedError` (twelve/spinnet/lsh `variant 'm7'` stubs 38 + 38 + 32 + 6, `compress.evaluate_program` 11, `compress.tasks.get` 1) -- identical to report 025 | PENDING (no new failure) |

New failures versus report 025: none.

## 6. Observations (not failures)

- **O1 (guess of cause: more rotations in the compressed plaquette).** The compressed step lowers the CX count in every cell but *raises* $T(10^{-6})$ for spinnet and lsh: spinnet 7074 $\to$ 7598 ($+7.4\%$), 55408 $\to$ 56496 ($+2.0\%$), 158182 $\to$ 159838 ($+1.0\%$); lsh 7138 $\to$ 7662, 55548 $\to$ 56636, 158398 $\to$ 160054. For twelve it falls ($9340\to9332$, $16096\to16056$, $23464\to23410$, $-0.1\%$). Report 025 (3h) already measured the same on the plaquette (compressed spinnet/lsh circuits carry 13-25 rotations against 4-16). Plan 003 Q4 chose CX as the M7 cost key with $T$ reported alongside, so this is per plan; it matters for the M6 report (do not describe the compressed variants as cheaper in $T$).
- **O2.** My own sparse simulator cannot do twelve at 2x4 in 8 GB (the encoded state grows to $6.8\times10^{7}$ keys with no pruning; `MemoryError`, log `phys_twelve_4.log`). I did that row with the locked helper's `step_error` (certified pruning, 1.2 GiB peak): all eight (variant, point, sector) values are $\le5.8\times10^{-13}$. This leaves the 2x4 twelve compressed-vs-general comparison indirect (each against the package within $6\times10^{-13}$) instead of direct.
- **O3.** The builder note quotes m1 26, m2 43 (non-slow selections); the full folders give 27 and 47 as in report 025. Not a discrepancy of the code.
- **O4.** `~/.claude/bin/acceptance-check` cannot be used in this subfolder (it needs `tests/acceptance` at the repository root; see `notes/STATUS.md`, "Lock tools"). I used the plan 002 §9 commands (checks 1a, 1b) and the sha256 vendor check (1c), all clean. This is the situation of every previous report in this study, not a new finding.
- The second $(g^2,m)=(2,0.375)$ point is not exercised by the locked S1 tests (they use `POINTS[0]` only); my section 3 covers both points.

## 7. Commands run (all from `five_encodings_skqd_v1/` unless stated)

```
source scratch/tester/026/env.sh      # PATH, FENC_SRC unset, 1 thread, PYTHONDONTWRITEBYTECODE, R, PT
git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # repo root
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                   # repo root
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)
bash scratch/tester/026/run_pytests.sh          # m4 -m "slow or not slow"; unit; m1; m2; m3; m3 slow step; m5; m7
taskset -c 15-17 python scratch/tester/026/validate_vsim.py
taskset -c 15-17 python scratch/tester/026/phys.py <enc> 2 all 1,4 0,1 scratch/tester/026/phys_<enc>_2.json   # enc = twelve spinnet lsh
bash scratch/tester/026/run23.sh                # phys.py <enc> 3 all 1 0,1 ... for spinnet, lsh, twelve (twelve 994 s)
taskset -c 16 python scratch/tester/026/phys.py spinnet 4 1 1 0,1 scratch/tester/026/phys_spinnet_4.json
taskset -c 16 python scratch/tester/026/phys.py lsh 4 1 1 0,1 scratch/tester/026/phys_lsh_4.json
ulimit -v 8000000; taskset -c 16 python scratch/tester/026/twelve4_helper.py
taskset -c 15-17 python scratch/tester/026/counts.py
taskset -c 15-17 python scratch/tester/026/structure.py
```
