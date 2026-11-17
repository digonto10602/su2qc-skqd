# Tester report 032 -- M5 step 5.3: `subspace` and `solve` (dense route), mode `step`

- Date: 2026-11-17
- Git: `7a00a030`, working tree with uncommitted step-5.3 changes (`docs/METHODS.md`, `src/fenc/ks.py`, `src/fenc/provenance.py`, `src/fenc/skqd_run.py`, `tests/unit/test_provenance_and_full_space.py`, `tests/unit/test_skeleton.py`, new `tests/unit/test_skqd_solve.py`).
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), §5 M5 row 5.3, §4.2, METHODS §11.
- Related: `reports/tests/031-audit003-fixes-n3-n4-n6.md` (previous step; 12-cell `ks.reference` probe, observation O2), `scratch/builder5/step-5.3-notes.md`.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `PYTHONDONTWRITEBYTECODE=1`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `taskset` on cores 9-12 and 15-17, pytest via `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2` with absolute paths, one call per folder. Scripts, logs and raw numbers: `scratch/tester/032/`. Nothing was written to `results/`, `src/`, `tests/` or `vendor/`. I did not run `graphify update .` (it writes `graphify-out/`, outside the folders I may write); the changed code is two functions and the `ks._reference` return value, and `grep` shows `ks._reference` has exactly two callers (`ks.reference`, `skqd_run.solve`).

## Verdict: PASS

All required ids are green, the independent physics checks agree with `solve` to rounding level, and the `ks.py` change leaves $E_0$, $E_{\max}$, $\Delta t$ bit-identical. No failures. Four observations (O1-O4) for the coordinator, none blocking.

## Checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1a | `git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini`; `git ls-files --others --exclude-standard -- tests/acceptance` | empty / empty | empty / empty | exact | PASS |
| 1b | `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet` (start and end of run) | rc 0, no output | rc 0 both times; `git status --short vendor tests/acceptance` empty | exact | PASS |
| 2a | `m5/test_skqd.py -k "S1 or S2 or V1 or V2 or V3 or U1 or U2 or T1 or T2"` (all, slow rows included, 26 ids: S1 6, S2 3, V1 2, V2 2, V3 1, U1 4, U2 3, T1 3 incl. `[4-3000]`, T2 2) | all pass | 26 passed in 12.4 s (`T1[4-3000]` 9.5 s) | - | PASS |
| 2b | `m5/test_decoder_sector.py` (D1 4, D2 2, D3 3) | all pass | 9 passed, 2.0 s | - | PASS |
| 3a | `solve` vs my $E_R$ (`numpy.linalg.eigh` of $P_BHP_B$, $H$ assembled from `Model.terms` mass/electric/hop/plaq, not `Model.H`) on 64 random subsets $B$ (2x2: 12, $|B|=2..14$; 2x3: 16, $|B|=3..503$; 2x4: 36, $|B|=4..3009$; both points, both sectors, with and without the references) | $\lvert\Delta E_R\rvert\le10^{-10}$ | max $1.4\times10^{-15}$ / $3.1\times10^{-15}$ / $1.5\times10^{-14}$ (2x2 / 2x3 / 2x4) | $10^{-10}$ (T-exact) | PASS |
| 3b | $r_H=\lVert(H-E_R)\psi_R\rVert$ recomputed with the full sparse $H$ | $\lvert\Delta r_H\rvert\le10^{-8}$ | max $4.4\times10^{-16}$ / $1.8\times10^{-15}$ / $5.3\times10^{-15}$ | $10^{-8}$ | PASS |
| 3c | $E_0$, $E_1$ of `solve` (fenc.ks) vs my dense `eigh` (2x2, 2x3) and my seeded-differently ARPACK (v0 seed 777, tol $10^{-13}$, 2x4) | $\le10^{-10}$ | 2x2, 2x3: exactly 0; 2x4: $\lvert\Delta E_0\rvert\le3.6\times10^{-15}$, $\lvert\Delta E_1\rvert\le2.0\times10^{-14}$ | $10^{-10}$ | PASS |
| 3d | flags `variational_ok`, `weinstein_contains_E0`, `gap_assumption_holds` recomputed from my numbers; Weinstein interval $[E_R-r_H,E_R]$ | equal | 64/64 rows equal on all three flags and the interval; `variational_ok` True in 64/64; every row with `gap_assumption_holds` True (14 rows) has $E_0\in[E_R-r_H,E_R]$ (Weinstein with the gap assumption); `weinstein_contains_E0` True in 47 of 64 | exact flags, $10^{-8}$ interval | PASS |
| 3e | Kato-Temple `kato_temple_exact_E1` $=[E_R-r_H^2/(E_1-E_R),E_R]$ and `kato_temple` (second Ritz value $\alpha$, package rule `skqd.skqd.certify`, `None` if $\alpha-E_R\le10^{-6}$) recomputed | equal; the $E_1$ version contains $E_0$ | all 64 rows equal (relative $10^{-8}$); `kato_temple_exact_E1` applicable ($E_1>E_R$) in 24 rows, contains $E_0$ in 24/24; `kato_temple` (Ritz $\alpha$) contains $E_0$ in 53 of 56 applicable rows, see O1 | $10^{-8}$ relative | PASS (O1) |
| 3f | recall, captured weight, false positives, `exact_support_size` against my exact ground state ($\lvert\Omega\rvert^2$ from my dense / ARPACK solve; recall range over exact ties as in locked V2) | equal | 64/64: `exact_support_size` equal, recall inside the tie range, false positives equal; max $\lvert\Delta\,{\rm captured\ weight}\rvert$ $0$ / $0$ / $1.6\times10^{-13}$ | $10^{-9}$ | PASS |
| 3g | `indices_sha256` = sha256 of ascending `<i8` bytes, recomputed | equal | 64/64 | exact | PASS |
| 3h | whole sector 2x2, 2x3, all 8 cells (two points, $B=0,1$): $E_R=E_0$, $r_H$, recall, captured weight | $\le10^{-10}$ | $\lvert E_R-E_0\rvert\le4.0\times10^{-15}$, $r_H\le8.3\times10^{-15}$, recall $=1$, $\lvert w-1\rvert\le2.0\times10^{-15}$ | $10^{-10}$ | PASS |
| 3i | whole sector 2x4 on the dense route (extra, outside the dense limit 4000): $(g^2,B)=(4,1)$, $|B|=8934$; $(2,0)$, $|B|=12843$ | $E_R=E_0$ | $E_R-E_0=-8.9\times10^{-16}$, $r_H=1.0\times10^{-14}$, 278 s, 3.7 GiB; $-1.1\times10^{-14}$, $r_H=7.2\times10^{-15}$, 700 s, **7.5 GiB** (peak RSS) | $10^{-10}$ | PASS (O4 on memory) |
| 3j | degenerate fallback (V2 situation: 2x3, $B=1$, three symmetry-related references, $g^2=4$ and $2$) | `solve` = `skqd.skqd.ritz` | $\lvert\Delta r_H\rvert\le10^{-12}$; see section "Degenerate Ritz level" below | $10^{-12}$ | PASS (O2) |
| 3k | near-degenerate scan: 1902 random small subsets (1..9 states, 2x2 and 2x3, both points, both sectors) binned by relative gap $(w_1-w_0)/\max(1,\lvert w_0\rvert)$ | $\lvert\Delta r_H\rvert\le10^{-8}$ against `ritz` | 488 with gap $<10^{-14}$ (degenerate, fallback used): $\Delta r_H=0$; no subset with a gap in $[10^{-14},10^{-6})$; 4 in $[10^{-6},10^{-4})$: $1.1\times10^{-16}$; 52 in $[10^{-4},10^{-2})$: $4.4\times10^{-16}$; 1358 above: $4.4\times10^{-15}$; max $\lvert\Delta E_R\rvert=3.8\times10^{-15}$ | $10^{-8}$ | PASS |
| 3l | `solve` bit-reproducible across two fresh processes (1 thread; 2x3 $|B|=300$, 2x4 $|B|=1500$, both sectors; sha256 of the whole result dict) | identical | 4/4 identical | exact | PASS |
| 4a | `ks.reference` $E_0$, $E_{\max}$, $\Delta t$ bits (hex) of the 12 cells vs report 031 run 1 (HEAD code, before the change) | identical | 12/12 identical in all three | exact | PASS |
| 4b | same against committed `results/models/ks_references.json` | 2x2, 2x3 exactly; 2x4 within the report-031 numbers | 2x2, 2x3: 0 difference (8 cells); 2x4: $\max\lvert\Delta E_0\rvert=9.8\times10^{-15}$, $\max\lvert\Delta E_{\max}\rvert=3.9\times10^{-14}$, $\max\lvert\Delta\Delta t\rvert=2.2\times10^{-16}$ (the same numbers as report 031 check 2e) | $10^{-12}$ on $\Delta t$ | PASS |
| 4c | the 2x4 ground state (`ks._reference(...).ground`) bit-identical across 2 fresh processes (sha256 of the complex128 bytes, 12 cells) | identical | 12/12 identical (including the 4 ARPACK cells) | exact | PASS |
| 4d | ground state is an eigenvector of my $H$ block: $\lVert(h-E_0)g\rVert$, norm, phase (largest component real and positive) | $\le10^{-10}$ | residual max $1.6\times10^{-14}$ (2x3), $1.2\times10^{-14}$ (2x4: 1.15, 0.81, 1.16, 0.75 $\times10^{-14}$); $\lvert\lVert g\rVert-1\rvert\le1.7\times10^{-15}$; phase convention holds in 12/12; `indices` equal the sector in 12/12 | $10^{-10}$ | PASS |
| 5a | `subspace`: noisy synthetic counts (600 noiseless shots from each of 3 Krylov states per cell, then each shot flips 0/1/2 random bits with probability 0.5/0.3/0.2); 3 encodings x 2x2, 2x3 x $B=0,1$ = 12 cases, 1800 shots each | per-reason tallies, $B$, `accepted`, `strings`, dtype equal my re-tally | 12/12 equal: $accepted+\sum rejected=1800$, $B$ = labels of accepted strings $\cup$ references, $B\subset$ sector, int64 ascending. Reasons seen: `twelve` code/sector/gauss (e.g. 376/327/199), `spinnet` flag/sector (478/275), `lsh` site/agl_link/agl_virtual/sector (178/679/0/19 at 2x2, 105/426/373/2 at 2x3) | exact | PASS |
| 5b | rejected shots are not used: $B$ equals the union over accepted strings only (same 12 cases); empty counts give the sorted, de-duplicated references with zero tallies (3 encodings) | equal | equal; `{}` with refs `[3,1,3]` gives `[1,3]` | exact | PASS |
| 5c | decode time, 2x4, merged counts of all circuits at $10^5$ shots per circuit, seed 20261116, 1 core: ($g^2=4$, $B=0$, 44 circuits, $4.4\times10^6$ shots) | - | `twelve`: 34679 distinct strings, `subspace` 1.06 s (31 $\mu$s per string), $|B|=3232$; `spinnet`/`lsh`: 2834 strings, 0.038 / 0.047 s, $|B|=2834$ | - | measured |
| 5d | same, $(g^2=2,B=1)$, 16 circuits, $1.6\times10^6$ shots | - | `twelve`: 90415 distinct strings, `subspace` 3.2 s (36 $\mu$s per string), $|B|=6804$; `spinnet`/`lsh`: 5989 strings, 0.084 / 0.099 s, $|B|=5989$ | - | measured |
| 6a | `git diff tests/unit/test_skeleton.py` | only the obsolete stub | one `pytest.raises(NotImplementedError)` block for `subspace("lsh", 2, {}, 0, [])` replaced by a comment; the `run_cell` stub assertion and all other asserts untouched | - | PASS |
| 6b | `git diff tests/unit/test_provenance_and_full_space.py`; new `tests/unit/test_skqd_solve.py` | adds tests only | 9 added lines (thread test; the existing assertions untouched); new file 92 lines, 7 test functions = 9 cases (counts and union, no shots, single index, order and duplicate independence and refusals, subset route vs `ritz`/`certify`, degenerate fallback, whole sector) | - | PASS |
| 6c | METHODS §11 sentence | factual | see O3 | - | PASS (O3) |
| 6d | `provenance()["threads"]` | records the thread state | `{"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1","threadpoolctl":[{"library":"openblas","user_api":"blas","num_threads":1}]}`; with `OMP/OPENBLAS_NUM_THREADS=3` it reports 3 for both the variable and the pool | - | PASS |
| 7a | `tests/unit` | all pass | 363 passed, 48 s (353 in report 031 + 10 new) | - | PASS |
| 7b | `acceptance/m1 -m "not slow"` | pass | 26 passed, 15 s | - | PASS |
| 7c | `acceptance/m3 -m "not slow"` | pass | 80 passed, 16 s | - | PASS |
| 7d | `acceptance/m4 -m "not slow"` | pass | 53 passed, 26 s | - | PASS |
| 7e | `acceptance/m5 -m "not slow"` and `acceptance/m7 -m "not slow"` (one call over both folders, 130 collected) | failures only `NotImplementedError` | 33 passed, 97 failed; 97 `E` lines, all `NotImplementedError` (69 + 28), none of another type | - | PASS (97 pending) |

PENDING (still `NotImplementedError`, later steps, not failures in mode `step`): `m5` R1 (5 non-slow), R2 (3), R3 (4), R4 (3), R5 (3) = 18 non-slow rows waiting for `run_cell` (step 5.4); `m7` E0-E8 (9 ids, `compress.tasks/evaluate`), W1-W4 (69 rows, `m7` variant). Last report (031): 32 `m5` + 79 `m7` pending; now 18 `m5` + 79 `m7`: 14 `m5` rows (S1, S2, V1, V2, V3 and friends) moved from pending to passed; no new failures. (The m5 count in 031 included the `m5` rows now green: S1 6, S2 3, V1 2, V2 2, V3 1 = 14.)

## Commands

```
cd five_encodings_skqd_v1; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PATH=~/miniforge3/envs/coding/bin:$PATH; unset FENC_SRC
git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini ; git ls-files --others --exclude-standard -- tests/acceptance
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)
PT=vendor/su2qc-encoding-0eb4b72/tools/pytest-safe ; A=$PWD/tests/acceptance
taskset -c 15-17 $PT -n 2 $A/m5/test_skqd.py -k "M5_S1 or M5_S2 or M5_V1 or M5_V2 or M5_V3 or M5_U1 or M5_U2 or M5_T1 or M5_T2" -q     # 26 passed
taskset -c 15-17 $PT -n 2 $A/m5/test_decoder_sector.py -q                                                                               # 9 passed
taskset -c 15 python scratch/tester/032/indep.py {2,3,4} scratch/tester/032/indep_2x{2,3,4}.json    # 3a-3h (cores 15 and 16)
taskset -c 15 python scratch/tester/032/degenerate.py ; taskset -c 15 python scratch/tester/032/neardeg.py        # 3j, 3k
taskset -c 15 python scratch/tester/032/repro.py (twice)                                                         # 3l
taskset -c 17 python scratch/tester/032/whole2x4.py 4.0 2 ; ... 2.0 0                                            # 3i
taskset -c 17 python scratch/tester/032/ks_cells.py (twice) ; python (compare to scratch/tester/031/run1.json and results/models/ks_references.json)   # 4a-4d
taskset -c 17 python scratch/tester/032/subspace_check.py noisy ; ... timing 4.0 0 100000 ; ... timing 2.0 2 100000   # 5a-5d
taskset -c 9-12 $PT -n 2 $PWD/tests/unit -q ; same on $A/m1, $A/m3, $A/m4 with -m "not slow"                    # 7a-7d
taskset -c 15-17 $PT -n 2 $A/m5 $A/m7 -m "not slow" -q -rf                                                      # 7e (scratch/tester/032/m5m7_nonslow.log)
```
Raw numbers (JSON, per row, seeds recorded: random subsets `default_rng(20261201+Lx)`, 2x4 reference start vector `default_rng(777)`, noisy-count rng `[20261202, Lx, twoB]`, near-degenerate scan `default_rng(20261203)`): `scratch/tester/032/indep_2x{2,3,4}.json`, `degenerate.json`, `neardeg.json`, `ks_run{1,2}.json`, `subspace_noisy.json`, `subspace_timing_g*.json`, `whole2x4_g*.json`. Each was produced at git `7a00a030` plus the uncommitted step-5.3 tree.

Note on my own script: the first 2x3 pass compared the Kato-Temple lower end with an absolute $10^{-8}$ tolerance; one row has $\alpha-E_R=1.5\times10^{-4}$, so the interval end is $-1.7154985760\times10^{4}$ and a relative difference of $1.8\times10^{-12}$ looked like $3\times10^{-8}$ absolute. That was my tolerance, not a defect: I changed the comparison to relative ($10^{-8}\max(1,\lvert{\rm KT}\rvert)$) and re-ran 2x3 (first pass kept as `indep_2x3_firstpass_abs_tol.json`). 2x2 and 2x4 were run with the absolute rule and had 0 bad rows (their KT ends are $O(1)$-$O(10)$).

## Degenerate Ritz level: is the $r_H$ tie-dependence a physics problem?

In a degenerate Ritz eigenspace $V$ (dimension $d$) of $P_BHP_B$ with value $E_R$, every unit $\psi\in V$ is a Ritz vector, $P_B(H-E_R)\psi=0$, so $r_H^2(\psi)=\psi^\dagger H(1-P_B)H\psi$ and $r_H$ ranges over $[\sqrt{q_{\min}},\sqrt{q_{\max}}]$ of the $d\times d$ matrix $Q=V^\dagger H(1-P_B)HV$. The $E_R$ value does not depend on the choice; $r_H$ and the flags derived from it can.

Measured (script `degenerate.py`, the references alone as $B$, 8 cells): $d>1$ only for $B=1$ at 2x2 ($d=2$) and 2x3 ($d=3$). 2x2: $Q$ is a multiple of the identity on $V$, $r_H$ is unique ($1.0308$, $1.1180$). 2x3, $B=1$: $d=3$ and $r_H$ is choice-dependent.

| cell | `solve` $r_H$ (= package `ritz`) | LAPACK evr alone | min over $V$ | max over $V$ | $E_1-E_R$ | `gap_assumption_holds` | `weinstein_contains_E0`: solve / min / max |
|---|---|---|---|---|---|---|---|
| 2x3, $g^2=4$, $B=1$ | 1.620185 | 1.457738 | 1.457738 | 1.620185 | $-0.80$ | False for all choices | True / True / True |
| 2x3, $g^2=2$, $B=1$ | 1.732051 | 1.581139 | 1.581139 | 1.732051 | $-1.47$ | False for all choices | True / **False** / True |

Findings.
- The package's choice (`numpy.linalg.eigh` column 0, `skqd.skqd.ritz`) happens to give the **maximum** residual of the eigenspace in both cells (the weakest, not the tightest, certificate), and in one cell the diagnostic `weinstein_contains_E0` would flip to False with the minimum-residual vector. So the number is a property of LAPACK's choice inside the eigenspace, not of $B$ alone.
- It is not a correctness problem: Weinstein ("some exact eigenvalue lies in $[E_R-r_H,E_R+r_H]$") holds for any Ritz vector, and the statement that this eigenvalue is $E_0$ needs `gap_assumption_holds`, which is False for every choice in both cells ($E_R>E_1$: the references alone sit above the first excited level). The flag `weinstein_contains_E0` is only a diagnostic when the gap assumption fails, and in both cells the certificate is vacuous either way.
- The convention is forced by the locked test: `test_M5_V2_...[3]` at `frac=0.0` builds $B$ = the references, takes `numpy.linalg.eigh` column 0 and requires $\lvert r_H^{\rm solve}-r_H\rvert\le10^{-8}$; evr alone gives $1.458$ against $1.620$ and fails that assertion. Matching `skqd.skqd.ritz` is therefore the only acceptable choice, and the builder documented it in the `_lowest_two` docstring, in the builder note and in a unit test (`test_degenerate_lowest_value_uses_the_packages_vector`, tolerance $10^{-12}$).
- Frequency: of 1902 random subsets of 1..9 states at 2x2/2x3, 488 (26 %) had a degenerate lowest level (symmetry-related states), so at the smallest shot values (10-100 shots per circuit) a visible fraction of M5 records can sit in this situation; there is no gap between $10^{-14}$ and $10^{-6}$ in that scan, so the cutoff `DEGENERATE_TOL = 1e-8` separates two well-separated populations and the fallback never chose between close values. The fallback uses the full `eigh` only for the degenerate (tiny) blocks; in 3k all 488 agree with `ritz` exactly.
- Acceptability: acceptable as implemented (it matches the package and the locked test). It is not mentioned in METHODS §11, which says only "Ritz vector $\psi_R$"; see O2.

## Observations (non-blocking)

- **O1 (`kato_temple` is not a rigorous bound).** The key `kato_temple` uses $\alpha$ = the second *Ritz* value (the package's `certify` rule). Kato-Temple needs $\alpha\le E_1$, and a Ritz value is $\ge E_1$ (interlacing), so the interval can be too narrow. Measured: it does not contain $E_0$ in 3 of 56 applicable rows (2x2 $g^2=2$, $B=0$, $|B|=10$: lower end $-2.6649$ against $E_0=-2.6712$; 2x4 $g^2=4$, $B=0$, $|B|=1000$: $-4.44$ against $-7.57$, there $E_R>E_1$; 2x4 $g^2=2$, $B=0$, $|B|=11$: $-5.6917$ against $-5.7802$), in each of them `gap_assumption_holds` is False. `kato_temple_exact_E1` (an extra key, $\alpha=E_1$, `None` if $E_1-E_R\le10^{-6}$) contains $E_0$ in 24 of 24 applicable rows. Plan §4.2 and METHODS §11 list/cite Kato-Temple but never define which $\alpha$; the docstring of `solve` does. Suggest: say in METHODS §11 that `kato_temple` is the package's (non-rigorous, Ritz-$\alpha$) interval and `kato_temple_exact_E1` the rigorous one, and that M6 quotes the latter. Not locked by any test.
- **O2 (METHODS does not state the degenerate-level convention).** §11 says "Ritz vector $\psi_R$"; the tie rule above (and that $r_H$ then is not the minimum over the eigenspace) lives only in the docstring and the builder note. One clause would do.
- **O3 (METHODS sentence).** "Bit-identical results of the dense and ARPACK solves (hence of $\Delta t$, the sampled states and the subspaces) require a fixed BLAS thread count; reproducible runs set `OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1` (recorded in the provenance block)." Supported by report 031 (2 threads: 8 of 12 cells change in the last bits, $\Delta t$ rel. $\le3\times10^{-15}$), by check 6d (the provenance block records the variables and the pool), and by my 3l/4c (1 thread: bit-identical across processes). The part "hence of ... the sampled states and the subspaces" is an inference I did not test (a $10^{-15}$ change of $\Delta t$ changes the multinomial draws only if a cumulative-probability threshold is crossed, so the subspaces will usually still agree); as a statement of what is *guaranteed* it is correct. PASS.
- **O4 (dense route has no size guard).** `solve` runs the dense route for any $|B|$. Extra runs: $|B|=8934$ took 278 s and 3.7 GiB; $|B|=12843$ took 700 s and **7.5 GiB** peak RSS on one core (near the 8 GB per-process budget, and above what a job slice shared with others should assume). Merged `twelve` subspaces at $10^5$ shots reach 3232 ($g^2=4$, $B=0$) and 6804 ($g^2=2$, $B=1$) states (5c, 5d), so step 5.4's sparse route for $|B|>4000$ is needed as planned; no action for 5.3. Dense `solve` timing here: $|B|=3000$ 9-10 s (builder: 4000 20.7 s, 6000 63.9 s).
- **Decode time (answer to the builder's concern).** Per-string Python decode is not a bottleneck: 31-36 $\mu$s per distinct string for `twelve` (1.1 s for 34679 strings, 3.2 s for 90415) and under 0.1 s for the unit codecs. For comparison the dense `solve` at the resulting $|B|$ costs tens of seconds, and the 44 (or 16) `sample` calls at $10^5$ shots took 1.1 s (`twelve`, 2.2 s) in total.

## Failures

None.
