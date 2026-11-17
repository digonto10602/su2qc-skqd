# Tester report 025 -- M4 step 4.4 (`lsh` compressed plaquette, derived row: $T^\dagger\,C^{\rm compressed}_{\rm spinnet}\,T$), mode `step`

- Date: 2026-11-17
- Git: `66046ab6` (HEAD), working tree with uncommitted step-4.4 changes (`git status` under `src/`, `tests/`, `vendor/`: only `src/fenc/terms/lsh.py` and `tests/unit/test_terms_archive.py` modified)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), step 4.4 (§5 M4 row 4.4; §4.1; §3.1; §2; METHODS §4-§7)
- Related reports: `reports/tests/024-m4-step-4-3-spinnet-compressed.md` (previous step; same environment and method), `reports/tests/023`, `reports/tests/022`. Builder note read: `scratch/builder4/step-4.4-notes.md`; every number below was measured by me.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17`, 1 BLAS/OMP thread, `PYTHONDONTWRITEBYTECODE=1`, pytest through `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2`, one pytest call per folder (`scratch/tester/025/env.sh`, `ids.sh`). Scripts, logs and raw JSON: `scratch/tester/025/`.
- Orientation: `graphify update .`; `graphify affected "terms/lsh.py"` -> `terms/__init__.py` (the dispatcher, hence every m1-m3 and unit test that builds a term). All of it is covered by the runs in section 5.

## Verdict: PASS

All 43 requested ids (slow rows included) are green. My own simulation (a sparse dict-statevector simulator written for this report, validated against Qiskit `Statevector` to $1.1\times10^{-16}$) gives $\|U_{\rm lsh,compressed}\,|c\rangle - e^{-i\theta H_{\rm plaq}}|c\rangle\|\le9.3\times10^{-16}$ on the **complete** local covers of all six plaquettes (2x2 p0: 58 columns, 2x3 p0/p1: 577, 2x4 p0/p2: 744, 2x4 p1: 3442), for both $(g^2,m)$ points, two angles, both sectors; it agrees with the general LSH circuit to $\le9.2\times10^{-16}$; the ancillas return to $|0\rangle$ (dirty norm $\le2.6\times10^{-17}$); the wrong sign $e^{+i\theta H}$ is rejected ($\ge2.1\times10^{-2}$). CX $=107/229/229/229/351/229$ as plan §2; $T(10^{-6})$ equals the builder's table; the transcoder share is $72/124/124/124/176/124$. The transcoder part of the circuit is identical, op for op, to the general variant's, and the general variant is bit-identical to HEAD (18 of 18). No regression; m4/m5/m7 failures are `NotImplementedError` only. No failure; two observations (O1, O2).

## Check table

| # | check | expected | got | tol | result |
|---|---|---|---|---|---|
| 1a | `git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` | empty | empty | exact | PASS |
| 1b | `git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance` | empty | empty | exact | PASS |
| 1c | `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet` (start and end of session) | silent, rc 0 | silent, rc 0 both times; `find vendor -name '*.pyc'` = 39 before and after (same as reports 022-024) | exact | PASS |
| 2a | `m4/test_compressed.py`, one call, `-m "slow or not slow" -k "(lsh and (C1 or C2 or C3)) or A3 or (spinnet and (C1 or C2 or C3 or A2)) or (twelve and (C1 or C2 or C3 or A1)) or F2 or F1"` | 43 pass: lsh C1 x6 `[2x2-plaq0-lsh, 2x3-plaq0/1-lsh, 2x4-plaq0/1/2-lsh]`, C2 x2 `[2-lsh, 3-lsh]`, C3 `[lsh]`, A3 x3 `[2,3,4]`; spinnet C1 x6, C2 x2, C3, A2 x3; twelve C1/C2/C3 (9), A1 x3, F1 (6), F2 (1) | **43 passed in 39.9 s** (`m4_ids.log`) | locked | PASS |
| 3a | LSH compressed plaquette vs exact $e^{-i\theta H_{\rm plaq}}$ (own sparse simulator, input $=$ `codec.encode` of each cover label, reference = `expm_multiply` of the package operator mapped through `codec.encode`; global phase fitted once per configuration), **full** covers: 2x2 p0 (58 cols), 2x3 p0, p1 (577 each), 2x4 p0, p2 (744 each), 2x4 p1 (3442); $(g^2,m)\in\{(4,0.75),(2,0.375)\}$, $\theta\in\{\Delta t,0.37\Delta t\}$; columns in sector $2B=0$ and $2B=2$ (e.g. 2x4 p1: 1815 + 1627; 2x2: 38 + 20) | $\le10^{-10}$ | max over the 24 configurations **$9.2\times10^{-16}$** (2x2 $\le6.7\times10^{-16}$; 2x3 $\le7.9\times10^{-16}$; 2x4 p0/p2 $\le8.4\times10^{-16}$; 2x4 p1 $9.2\times10^{-16}$); 200-column seeded runs of the same lattices gave the same maxima ($8.4\times10^{-16}$) | $10^{-10}$ | PASS |
| 3b | dirty-ancilla norm (amplitude outside the $|0\rangle$ ancilla subspace) | 0 | $\le2.6\times10^{-17}$ in all configurations (0 for 2x2) | $10^{-12}$ | PASS |
| 3c | compressed vs the **general** LSH circuit, same columns, same simulator (all lattices incl. 2x4 p1, 37 wires; a sparse simulator has no $2^{25}$ limit) | $\le10^{-10}$ | max $9.2\times10^{-16}$; general vs exact $\le6.8\times10^{-16}$ | $10^{-10}$ | PASS |
| 3d | negative control: the same compressed circuits against $e^{+i\theta H_{\rm plaq}}$ | $\ge10^{-3}$ | min $2.1\times10^{-2}$ (2x4, $0.37\Delta t$, $g^2=4$), max $4.1\times10^{-1}$ (2x2, $g^2=2$, $\Delta t$) | $10^{-3}$ | PASS |
| 3e | norm of each output column (unitarity on the cover) and hermiticity of $H_{\rm plaq}$ | $|\,\|c'\|^2-1|\le10^{-12}$; $\|H-H^\dagger\|_\infty\le10^{-12}$ | norm deviation $\le1.8\times10^{-15}$; $\|H-H^\dagger\|_\infty=0$ | $10^{-12}$ | PASS |
| 3f | simulator validation: `sparse_sim.evolve` vs Qiskit `Statevector` on the 19-wire 2x2 compressed circuit, 4 random 6-term inputs (`validate_sim.py`) | $\le10^{-12}$ | $1.1\times10^{-16}$ | $10^{-12}$ | PASS |
| 3g | CX of `lsh` compressed, $\theta=\Delta t$, $g^2=4$, $m=0.75$ (`fenc.counts.logical`; $n_3$ = three-valent corners 0/2/2/2/4/2) | 107 / 229 / 229 / 229 / 351 / 229 (plan §2: 107 / 229 / 351) | 107 / 229 / 229 / 229 / 351 / 229 (2x2 p0; 2x3 p0, p1; 2x4 p0, p1, p2); general 130 / 252 / 252 / 252 / 374 / 252 | exact | PASS |
| 3h | $T(10^{-6})$ (`fenc.counts.t_count`) | builder: 894 / 1280 / 1528 / 1290 / 1910 / 1538 (general 370 / 736 / 984 / 738 / 1358 / 986) | **identical**: compressed 894 / 1280 / 1528 / 1290 / 1910 / 1538, general 370 / 736 / 984 / 738 / 1358 / 986; compressed > general on every plaquette (ratio 1.40 to 2.41); also $n_{\rm rot}$ 13 / 17 / 21 / 17 / 25 / 21 (general 4 / 8 / 12 / 8 / 16 / 12), `t_fixed` 80 / 204 / 204 / 204 / 328 / 204 (general 120 / 244 / 244 / 244 / 368 / 244), $n_{\rm anc}$ 7 (general 13), wires 19 / 25 / 25 / 25 / 31 / 25 (general 25 / 31 / 31 / 31 / 37 / 31) | exact | PASS |
| 3i | transcoder share $=$ CX(lsh compressed) $-$ CX(spinnet compressed) | 72 / 124 / 124 / 124 / 176 / 124 (= 130-58, 252-128, 374-198) | 72 / 124 / 124 / 124 / 176 / 124; independently CX($T$)+CX($T^\dagger$) from `fenc.terms.lsh.transcoder(Lx, sites, clear=changed links)` and its `dagger=True` twin: 72 / 124 / 124 / 124 / 176 / 124; the same 72/124/176 for the general variant | exact | PASS |
| 4a | transcoder part identical between general and compressed LSH: first $n_T$ and last $n_T$ operations ($n_T=32/38/38/38/44/38$) compared as (name, wire indices, parameters) tuples, and with an independently built $T$ / $T^\dagger$ (`transcoder(...)`) | identical | prefix $=T$ and suffix $=T^\dagger$ in 12 of 12 circuits (6 general + 6 compressed); prefix(general) $=$ prefix(compressed) and suffix likewise for all 6; `qubits` equal; global phase of the LSH circuit $-$ global phase of the inner spin-network circuit $=0.0$ (the $\pm$ transcoder phases cancel exactly) | exact | PASS |
| 4b | middle part $=$ the spin-network circuit gate for gate, mapped through `T.meta["spin_wire"]` (ancillas appended after the data wires) | equal | equal for all 12 circuits (e.g. 2x2: 52 ops general / 59 ops compressed; 2x4 p1: 104 / 111) | exact | PASS |
| 4c | meta of the compressed term | `variant == "compressed"`, `derived is True`, `archive_id is None`, `derived_from` names the inner archive id, `meta["inner"]` = the spin-network compressed term's meta | all as stated for 6 of 6: `derived_from = "spinnet compressed plaquette r02-F1-002"`; `inner == spinnet.meta` (dict equality), `inner["archive_id"] = "r02-F1-002"`, `inner["program_sha256"]` prefix `750151e9ad41`, `inner["inner_span"]` = [2,57] (2x2), [15,70] (2x3, 2x4 p0, p2), [28,83] (2x4 p1), `inner_wires` of length 9; the general variant has no `derived` key and `inner["variant"] == "general"` | exact | PASS |
| 4d | general variant unchanged: HEAD's `lsh.py` (`git show HEAD:...`, executed as module `fenc.terms.lsh_head`) vs the working tree vs `terms.build_term("lsh", ..., "general")`, 9 terms (6 plaquettes, one diag, two hops) x 2 $(g^2,m,\theta)$ | identical ops, qubits, `n_anc`, global phase, `num_qubits`, meta | **18 of 18 identical** | exact | PASS |
| 4e | unfinished kinds still refuse | `NotImplementedError` | `lsh` compressed `diag` and `hop`: "lsh compressed diag/hop: plan 003 step 4.5"; `variant="m7"`: "lsh variant 'm7': ..."; `variant="compressed"` of `build_step` still "no compressed LSH circuit ..." (step 4.5) | -- | PASS |
| 4f | diff review of `src/fenc/terms/lsh.py` (`git diff HEAD`) | only `build_term` changed; `_wrap` and the transcoder untouched | the diff touches only `build_term` (15 lines: variant dispatch, `variant` passed to the inner `_build("spinnet", ...)`, three extra meta keys for `compressed`); `_wrap`, `_plan`, `transcoder`, `_emit` and the site maps are not in the diff | -- | PASS |
| 4g | unit-test count: builder says "8 more tests" and 305 | 298 + new items = 305 | the diff adds **7 collected items**: `test_lsh_compressed_is_the_general_transcoder_around_the_compressed_spinnet_circuit` is parametrized over `sorted(LSH_CX)` (6 plaquettes) + `test_lsh_compressed_other_kinds_and_m7_are_not_in_this_step` (1). $298+7=305$, and 305 is what ran. The "8" in the builder note is a miscount of the added items (the diff has 2 test functions, 7 items). | exact | PASS (note) |
| 5a | `m1` (whole folder, default selection, slow rows included) | green | 27 passed in 171 s | -- | PASS |
| 5b | `m2` | green | 47 passed | -- | PASS |
| 5c | `m3` (whole folder, default selection) | green | 125 passed in 71 s | -- | PASS |
| 5d | `m3` slow lsh rows (`-m slow -k lsh`) | green | 15 passed in 36 s | -- | PASS |
| 5e | `tests/unit` | green | **305 passed** in 45 s | -- | PASS |
| 5f | `m4` whole folder | only `NotImplementedError` | 21 failed, 47 passed (report 024: 33 failed, 35 passed; the 12 lsh ids C1 x6, C2 x2, C3, A3 x3 moved to green); 21 `FAILED`, 21 `E` lines, all `NotImplementedError`: 7 twelve and 7 spinnet "variants other than 'general'" (diag/hop compressed, step 4.5), 6 "no compressed LSH circuit" (`lsh.build_step`, step 4.5: S1 x3, N2 x3) and 1 "lsh compressed diag/hop" (N1) | exact | PASS |
| 5g | `m5` | only `NotImplementedError` | 54 failed, 3 passed; 54 `E` lines, all `NotImplementedError` | exact | PASS |
| 5h | `m7` | only `NotImplementedError` | 126 failed; 126 `E` lines, all `NotImplementedError` | exact | PASS |

## Pending (not failures, listed separately)

The 21 m4 failures that remain are the ids of step 4.5 / M7: `test_M4_S1_..._[2-ks0-None-lsh, 3-ks1-None-lsh, 4-ks2-1-lsh]`, `test_M4_N1_other_terms_..._[lsh]`, `test_M4_N2_step_counts_[2,3,4-lsh]` and the twelve / spinnet diag-hop-step ids. m5 (54) and m7 (126) are later milestones. Not in the ids of step 4.4.

## Observations (not failures)

- **O1 (index convention of the inner meta).** For `lsh` the `meta["inner"]["inner_span"]` / `["inner_wires"]` are those of the spin-network circuit: they index `sp.circuit`, not the LSH circuit. In the LSH circuit the spin-network part sits at `[n_T + start, n_T + stop)` with $n_T=32/38/44$ (my 4b check) and the wires are re-mapped through `T.meta["spin_wire"]`. The builder's docstring states this and the plan §4.1 asks only for `derived`/`archive_id`, so it is correct as specified; a future consumer (M7 for `lsh`, step 4.5) must not use these two keys as if they addressed the LSH circuit.
- **O2 (scope of my physics check).** The exact reference uses the package operator `conftest.term_operator` (same as report 024), i.e. it tests the circuits against the package's $H_{\rm plaq}$, not against an independently derived plaquette Hamiltonian. The operator is Hermitian to 0.0 and is the one that the locked C1 ids use; the encoding-independence of the label-space operator is what makes the LSH check meaningful (the spin-network and 12-qubit circuits pass against the same operator in reports 022-024). A copy of the simulator and the covers are in `scratch/tester/025/`.

## Commands

```
source scratch/tester/025/env.sh        # PATH, unset FENC_SRC, 1 thread, no bytecode, $PT = taskset -c 15-17 pytest-safe -n 2
bash scratch/tester/025/ids.sh          # 2a, 5a-5h  (logs: m4_ids.log m1.log m2.log m3.log m3_slow_lsh.log unit.log m4.log m5.log m7.log)
taskset -c 15 python scratch/tester/025/validate_sim.py                 # 3f
taskset -c 15 python scratch/tester/025/phys_lsh.py 58 2:0              # 3a-3e -> phys_2x0.json  (200-column runs: 3:0 3:1 / 4:0 4:2 / 4:1)
TAG=_full taskset -c 17 python scratch/tester/025/phys_lsh.py 744 3:0 3:1 4:0 4:2     # -> phys_full_3x0_3x1_4x0_4x2.json  (full covers)
TAG=_full taskset -c 17 python scratch/tester/025/phys_lsh.py 3442 4:1                # -> phys_full_4x1.json
python scratch/tester/025/summ.py 'phys_full_*.json'                    # prints the table of 3a-3e
taskset -c 16 python scratch/tester/025/counts_lsh.py                   # 3g-3i, 4a, 4b -> counts.json
taskset -c 16 python scratch/tester/025/review.py                       # 4c-4e (HEAD lsh.py executed from git show)
git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini     # 1a (from the repository root)
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                       # 1b
(cd five_encodings_skqd_v1/vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)                              # 1c
```

Raw numbers: `scratch/tester/025/phys_*.json`, `counts.json` (commit `66046ab6`, working tree with uncommitted step-4.4 changes; seed 20261117 for the 200-column subsets, the "full" runs use every column of `conftest.local_cover(..., cap=None)` with its default seed 20261116; $\theta\in\{\Delta t, 0.37\Delta t\}$, $\Delta t$ from `M.reference(g2, 0, m=m).dt`).
