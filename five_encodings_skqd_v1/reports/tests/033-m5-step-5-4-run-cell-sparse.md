# Tester report 033 — M5 step 5.4: `run_cell` and the sparse route of `solve`

- Date: 2026-11-17
- Commit: `8f23bdfb` + **working tree with uncommitted step-5.4 changes** (`src/fenc/skqd_run.py`, `docs/METHODS.md`, `tests/unit/test_skqd_solve.py`, `tests/unit/test_skeleton.py`)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (locked at `fenc-acceptance-v2`), step 5.4 (§5 row 5.4, §3.2, §4.2, T16, T19)
- Mode: `step`
- Related: `reports/tests/032-m5-step-5-3-subspace-solve.md` (previous step; observations O1, O2), builder note `scratch/builder5/step-5.4-notes.md`
- Raw numbers and scripts: `scratch/tester/033/` (not `results/`, by instruction)

## Verdict: PASS

All 57 `m5` acceptance tests (slow rows included) and all regressions pass; the sparse route agrees with the dense one to rounding level on 24 constructed subsets, 12 real `run_cell` subspaces and the four whole 2x4 sectors; `run_cell` is reproduced exactly by an independent pipeline. No failures. Four observations (N1–N4) for the coordinator/builder, none blocking.

Plain-English glossary. *Ritz value* $E_R$: the lowest eigenvalue of the Hamiltonian restricted to the sampled subspace $B$. *Residual* $r_H=\|(H-E_R)\psi_R\|$ with the exact $H$. *Sparse route*: ARPACK (a Lanczos eigensolver, called through `scipy.sparse.linalg.eigsh`) used instead of a full dense diagonalisation when $|B|>4000$. *ncv*: size of the Krylov basis ARPACK builds. *Degenerate*: the two lowest Ritz values coincide.

## 1. Commands (all with `taskset` on cores 9–17, 1 BLAS thread, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, `PATH=~/miniforge3/envs/coding/bin:$PATH`)

```
P=five_encodings_skqd_v1
git diff --name-only fenc-acceptance-v2 -- $P/tests/acceptance $P/pytest.ini        # empty
git ls-files --others --exclude-standard -- $P/tests/acceptance                     # empty
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)               # rc 0, no output
taskset -c 9-11 vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 3 $PWD/tests/acceptance/m5 -q      # 57 passed in 26.5 s
taskset -c 9-11 .../pytest-safe -n 3 $PWD/tests/unit -q                                               # 369 passed in 52.0 s
taskset -c 9-11 .../pytest-safe -n 3 $PWD/tests/acceptance/{m1,m3,m4,m7} -q -m "not slow"
python scratch/tester/033/{r4_margins,indep_cell,coincide,sparse_vs_dense,whole_dense,whole_sector2,degen_stress,gap_scan,time_cell}.py
```
`~/.claude/bin/acceptance-check` was **not** run: it does not fit this subfolder (STATUS, plan 002 §9); the plan §9 pair of git commands replaces it (above).

## 2. Results

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1a | acceptance lock: `git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini` | empty | empty | — | PASS |
| 1b | untracked files in `tests/acceptance` | empty | empty | — | PASS |
| 1c | `sha256sum -c SHA256SUMS --quiet` (vendor) | no output, rc 0 | no output, rc 0 | — | PASS |
| 2 | `tests/acceptance/m5` full (slow included, no `-m`) | 57 pass | 57 passed, 26.5 s (R1–R5 all green) | — | PASS |
| 2b | `sample`, `circuit_rng`, `_classes`, `_class_table`, `TOL_NORM`, `_TABLE_BYTES`, `SEEDS`/`SEED` unchanged since 27a1a619 | identical | source of the four functions identical (AST segment equality); `params.py` unchanged | — | PASS |
| 3a | sparse vs dense, 24 subsets, 2x4, $4093\le\lvert B\rvert\le6900$, both sectors, both points (random+references and top-$\lvert\Omega\rvert^2$+references; 4 combos x 3 sizes x 2 kinds) | $\lvert\Delta E_R\rvert\le10^{-10}$, $\lvert\Delta r_H\rvert\le10^{-8}$ | max $\lvert\Delta E_R\rvert=2.3\cdot10^{-14}$, max $\lvert\Delta r_H\rvert=2.6\cdot10^{-14}$ | $10^{-10}$ / $10^{-8}$ | PASS |
| 3b | whole 2x4 sectors, dense vs sparse (4 sectors: dim 12843, 8934; both points) | same | $\lvert\Delta E_R\rvert\le1.2\cdot10^{-14}$, $\lvert\Delta r_H\rvert\le1.7\cdot10^{-14}$; dense 244–742 s vs sparse 0.07–1.2 s | $10^{-10}$ / $10^{-8}$ | PASS |
| 3c | whole sector by sparse route: $E_R=E_0$, small $r_H$ | $\lvert E_R-E_0\rvert\le10^{-10}$ | $\lvert E_R-E_0\rvert\le4.4\cdot10^{-15}$, $r_H\le2.7\cdot10^{-14}$, recall 1.0 | $10^{-10}$ | PASS |
| 3d | eigsh converged and lowest two correct, vs a different ARPACK call (k=4, ncv=120, tol $10^{-14}$, other $v_0$) and vs `ks.reference` $E_1$ | agree | $\lvert\Delta w_0\rvert\le2.6\cdot10^{-14}$, $\lvert\Delta w_1\rvert\le9.6\cdot10^{-14}$, $\lvert w_1-E_1^{\rm ref}\rvert\le1.5\cdot10^{-14}$, Ritz residual of the pair $\le2.7\cdot10^{-14}$, `degenerate` false in all 4 | $10^{-10}$ | PASS |
| 3e | real `run_cell` subspaces with $\lvert B\rvert>4000$ (11 found: spinnet/twelve, $g^2=2$, 3e4 and 1e5 shots, $4755\le\lvert B\rvert\le7240$), sparse pair vs dense `eigh` subset | agree | $\lvert\Delta w_0\rvert\le2.0\cdot10^{-14}$, $\lvert\Delta w_1\rvert\le1.8\cdot10^{-14}$ | $10^{-10}$ | PASS |
| 3f | ncv=40 / tol $10^{-12}$ on near-degenerate low spectra (synthetic: $H\oplus(H+\delta)$, dim 4600, $\delta=0,10^{-12},\dots,10^{-3}$) | pair correct; flag set iff relative gap $\le10^{-8}$ | $\delta\le2\cdot10^{-8}$: flagged degenerate, dense fallback taken (19.5 s each), $w_0,w_1$ to $\le10^{-14}$; $\delta\ge10^{-7}$: not flagged, $w_0,w_1$ to $\le7\cdot10^{-15}$, 0.016 s; no case mis-flagged | $10^{-10}$ | PASS |
| 4a | independent `run_cell` pipeline at 2x3, 3 cells x 3 encodings (9 records) | identical | `indices` array equal, `indices_sha256`, `strings`, `n_circuits` $=4\cdot n_{\rm refs}$, `shots_total` $=$ shots $\cdot$ circuits, `accepted`=`shots_total`, rejected $=0$ all equal; $\lvert\Delta E_R\rvert\le5.3\cdot10^{-15}$, $\lvert\Delta r_H\rvert\le9.2\cdot10^{-15}$, $\lvert\Delta{\rm error}\rvert\le5.3\cdot10^{-15}$; `variational_ok` true, route `dense` | exact / $10^{-10}$ | PASS |
| 4b | circuit index $c=4i+(k-1)$, refs from `skqd.krylov.references`, $\Delta t$ from `ks.reference` | as §3.2 | independent script used exactly this; equal records | — | PASS |
| 4c | spinnet = lsh `indices_sha256`; at 2x2 all three encodings equal (plan §10 stop condition) | equal | 84 (Lx, $g^2$, sector, shots, seed) groups / 252 records: 0 violations (2x2: shots 10–1e4, 2x3: shots 10–1000, seeds 1–3) | exact | PASS |
| 4d | every one of those 252 records | no `indices`, JSON-serialisable, `variational_ok`, rejected 0, $E_R\ge E_0-10^{-10}$ | 0 violations | — | PASS |
| 5 | twelve 2x4 $g^2=4$, $B=0$, $10^5$ shots, seed 20261116 | 16.6 s (builder) | 14.4 s, 0.50 GiB, $\lvert B\rvert=3232$ dense, 34679 strings | 10 % | PASS |
| 5b | slowest R1 row (spinnet 2x4 $g^2=2$, $2B=2$, 1000 shots, seed 20261117) | 4.7 s | 4.9 s, 0.21 GiB, $\lvert B\rvert=1481$ dense (acceptance test itself: 3.5 s) | 10 % | PASS |
| 6 | METHODS §11 clauses | factual, consistent with code | see N1, N2 | — | PASS with notes |
| 7a | `tests/unit` | all pass | 369 passed, 52.0 s | — | PASS |
| 7b | m1 / m3 / m4 not slow | pass | 26 / 80 / 53 passed | — | PASS |
| 7c | m7 not slow | `NotImplementedError` only | 79 failed, 79 of 79 error lines `NotImplementedError` (0 other) | — | PASS (pending, not failures) |

PENDING (later steps, `NotImplementedError`): 79 m7 non-slow tests. New failures against report 032: none.

### R4 margins (T16, 2x3, $B=0$, $g^2=4$, 5 seeds 20261116–20261120; `scratch/tester/033/r4_margins.json`)

| encoding | max error at 100 shots (bound $2\cdot10^{-2}$) | max error at $10^4$ (bound $2\cdot10^{-4}$) | min ratio (bound 10) | min recall at $10^4$ (bound 0.99) |
|---|---|---|---|---|
| twelve | $4.80\cdot10^{-3}$ (4.2x margin) | $6.62\cdot10^{-5}$ (3.02x) | 60.9 | 1.000 |
| spinnet | $4.69\cdot10^{-3}$ (4.3x) | $6.72\cdot10^{-5}$ (2.98x) | 61.7 | 1.000 |
| lsh | $4.69\cdot10^{-3}$ (4.3x) | $6.72\cdot10^{-5}$ (2.98x) | 61.7 | 1.000 |

All three encodings reproduce the planner prototype `scratch/planner/proto_m5_grid_2x3_g4.json` per seed to $\le9\cdot10^{-15}$ (twelve too: its draw inside a class gave the same numbers as the prototype, i.e. no new sample). No seed or sampler parameter was changed: the source of `circuit_rng`, `sample`, `_classes`, `_class_table` is byte-identical to commit 27a1a619, and `SEEDS`, `SEED`, `SHOTS`, `KMAX` in `params.py` are unchanged. R4 passed on its first run (builder note) and does so here.

### Where the sparse route is used in the real grid

Only at 2x4 with $g^2=2$ and $\ge3\cdot10^4$ shots per circuit (both sectors); at $g^2=4$ the subspaces stay $\le3232$ (dense). None of the 57 acceptance rows has $\lvert B\rvert>4000$ (R1 slow rows: 1481 etc.), so the sparse route is exercised only by the builder's unit test (one 2x4 block, $\lvert B\rvert=4100$) and by the checks above. The closest Ritz gap on the sparse route found in real subspaces: $w_1-w_0=5.04\cdot10^{-2}$ (relative $1.1\cdot10^{-2}$, $g^2=2$, $2B=2$); over all 43 scanned 2x4 cells the closest is $8.2\cdot10^{-4}$ relative ($g^2=4$, $2B=2$, dense route, exact gap $E_1-E_0=6.03\cdot10^{-3}$); the whole sector at the same point (gap $6.03\cdot10^{-3}$, relative $1.0\cdot10^{-3}$) was solved by the sparse route correctly (row 3d). Interlacing $w_1\ge E_1$ holds in all 43 cells (min $w_1-E_1=6.1\cdot10^{-4}$).

## 3. Observations (none blocking)

- **N1 (METHODS §11, Kato–Temple clause is worded in the wrong direction).** The added clause says the second Ritz value $\alpha$ "is an upper bound of $E_1$ only under the gap assumption (not rigorous)". By Cauchy interlacing $\alpha\ge E_1$ always (43 of 43 scanned cells, min $\alpha-E_1=6.1\cdot10^{-4}$); Kato–Temple needs $\alpha\le E_1$ (a lower bound of the next level), so the interval is not rigorous because $\alpha$ is too large, not because it needs the gap assumption. Report 032 O1 says this correctly. A one-phrase fix, documentation only; the code is right (`kato_temple_exact_E1` is the rigorous one).
- **N2 (METHODS §11, two small inconsistencies).** (a) The unchanged earlier sentence of the same bullet still says the large route uses "`tol=1e-10`, the package's rule", while the added sentence and the code use `tol=1e-12`; `ncv=min(\lvert B\rvert,40)` is not mentioned. (b) "relative gap $\le10^{-8}$" is coded as $w_1-w_0\le10^{-8}\max(1,\lvert w_0\rvert)$, i.e. absolute for $\lvert w_0\rvert<1$; all energies in the study have $\lvert w_0\rvert>2$ so the two readings coincide. The O2 clause (degenerate convention, `route="dense-degenerate"`) and the fixed $v_0$ match the code.
- **N3 (dense-degenerate fallback has no size guard).** On the sparse route a degenerate lowest pair triggers `np.linalg.eigh(hb.toarray())`: $O(n^3)$ time and $8n^2$ bytes (real) per copy. Measured: $n=4600$ takes 19.5 s; the whole 12843 sector by dense `eigh` took 742 s and about 5.3 GB per process (two such processes plus other jobs came close to the shared 24 GB slice during this test). The builder's note already says "not expected for $\lvert B\rvert>4000$"; no study cell is degenerate (min relative gap $8\cdot10^{-4}$), so no action now; a guard or a documented ceiling would be prudent before the full grid (step 5.5) if a degenerate large block can occur. Detection of exact degeneracy relies on ARPACK resolving multiplicity from rounding; it did in the doubled-matrix stress test and in the builder's diagonal test, but a Krylov method does not guarantee it in general.
- **N4 (extra key, extra argument).** `solve` gained `route=None|"dense"|"sparse"` and the output key `route`, beyond the plan §4.2 signature; both are backward compatible (defaults reproduce the interface, `run_cell` records and the m5 tests are unaffected) and documented in the docstring/METHODS.
- Warm sparse solve of a whole 2x4 sector was 0.07–0.1 s in the builder's runs; a cold call here took 0.3–1.2 s (includes assembling the sector block). Both are far below the 30-minute rule.

## 4. Raw data (`scratch/tester/033/`)

`m5_full.log`, `unit.log`, `reg_m{1,3,4,7}.log`, `r4_margins.json`, `indep_cell.json`, `coincide.json`, `svd_{4.0,2.0}_{0,2}.log/.json` (24 subsets), `wd_{4.0,2.0}_0.log` (whole 12843 sectors), `whole_sector2.json`, `degen_stress.json`, `gs_*.log` / `gap_scan_*.json` (real-subspace scan), `time_twelve_g4_B0.json`, `time_r1_slowest.json`. Parameters: seeds 20261116–20261120 for R4 and the grids, random-subset seeds 777+2B+int($g^2$), 3, 5, 99; 1 thread; cores 9–17.

## 5. Not done

The gap scan over the 2x4 $g^2=2$, $2B=0$ cells at $10^5$ shots (dense cross-check of $\lvert B\rvert\approx9000$ blocks, about 5 min each) was cut short; the 11 sparse-route cells that did finish (sizes 4755–7240) and the whole-sector checks cover the range. `acceptance-check` not run (does not fit this subfolder).
