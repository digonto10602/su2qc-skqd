# Tester report 030 -- M5 step 5.2 (`skqd_run.circuit_rng` and `skqd_run.sample`), mode `step`

- Date: 2026-11-17
- Git: `2ef0b50f` (HEAD when the report was written; it was `9466a492` when I started. The only commit in between is the audit-only commit `reports/audits/003`, which touches `notes/STATUS.md` and the audit report, not `src/` or `tests/`). Working tree with uncommitted step-5.2 changes: modified `src/fenc/skqd_run.py`, `tests/unit/test_skeleton.py`; new, untracked `tests/unit/test_skqd_sample.py` (it must be `git add`ed by the coordinator).
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), §5 M5 row 5.2, §4.2, §3.2, METHODS §11, `reports/research/002` §b.
- Related reports: `reports/tests/028-m5-step-5-1-decoder-nosector.md` (previous step). Builder note read: `scratch/builder5/step-5.2-notes.md`.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17`, 1 OMP/BLAS/MKL thread, `PYTHONDONTWRITEBYTECODE=1`, pytest via `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2`. Scripts, logs and raw numbers: `scratch/tester/030/` (`summary.json` collects all of them). Nothing was written into `results/`, `src/`, `tests/` or `vendor/`.
- Orientation: `graphify query "skqd_run sample circuit_rng twelve overlap table"` and `graphify query "get_codec codec.encode unit n_qubits"`. The sampler's callers in the study are the locked m5 tests, `tests/unit/test_skqd_sample.py` and (from step 5.3 on) `subspace`/`run_cell`, which are still stubs.

## Verdict: PASS

All requested acceptance ids are green (U1, U2, T1 including the slow 2x4 row, T2, D1-D3). The two independent checks that matter physically agree with theory: the `spinnet`/`lsh` streams are bit-identical to `skqd.krylov.sample_counts`, and the `twelve` two-stage sampler reproduces $|\langle s|\psi\rangle|^2$ of a dense encoded state vector (Pearson $\chi^2$ p-values 0.25 / 0.98 / 0.25 at 2x2, 0.65 / 0.26 at 2x3, 0.69 at 2x4). No regression: unit 345 passed; m2 47 passed; m4 non-slow 53 passed; m5/m7 non-slow failures are all `NotImplementedError` (pending steps 5.3/5.4 and M7). Observations O1-O5 at the end; none blocks.

## Commands run (all from `five_encodings_skqd_v1/`, env as above; `$S` = absolute study path)

```
# check 1: lock and vendor (repo root)
git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                    # empty
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)                                                  # rc 0 (before and after all runs)
git status --short -- results vendor tests/acceptance                                                                  # empty
# check 2
taskset -c 15-17 $PS -n 2 -v $S/tests/acceptance/m5/test_skqd.py -k "U1 or U2 or T1 or T2"   # 12 passed in 12.83 s
taskset -c 15-17 $PS -n 2 -q $S/tests/acceptance/m5/test_decoder_sector.py                    # 9 passed in 1.93 s
# check 3 (scripts in scratch/tester/030)
python check_a.py ; python check_b.py ; python check_b2.py ; python check_c.py ; python check_d.py
python check_24.py (via peakrun) ; python det.py {normal,tiny} ; python tables24.py (via peakrun)
# check 5
$PS -n 2 -q $S/tests/unit                          # 345 passed in 45.35 s   (incl. the 8 new tests of test_skqd_sample.py: 8 passed in 1.20 s)
$PS -n 2 -q $S/tests/acceptance/m2                  # 47 passed in 13.01 s
$PS -n 2 -q -m "not slow" $S/tests/acceptance/m4    # 53 passed in 26.71 s
$PS -n 2 -q -m "not slow" --tb=line $S/tests/acceptance/m5   # 19 passed, 32 failed
$PS -n 2 -q -m "not slow" --tb=line $S/tests/acceptance/m7   # 79 failed
```

## Results

### Check 1 -- lock and vendor

| check | expected | got | PASS/FAIL |
|---|---|---|---|
| plan §9 `git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini` | empty | empty | PASS |
| plan §9 `git ls-files --others --exclude-standard -- tests/acceptance` | empty | empty | PASS |
| `sha256sum -c SHA256SUMS --quiet` (vendor) | rc 0, no output | rc 0, no output (also after the runs) | PASS |
| `git status` under `results/`, `vendor/`, `tests/acceptance/` | empty | empty | PASS |

(The standard `acceptance-check` does not fit this subfolder, plan 002 §9; the commands above replace it.)

### Check 2 -- acceptance ids

| id | result |
|---|---|
| M5-U1 `[2-spinnet] [3-spinnet] [2-lsh] [3-lsh]` | 4 PASS |
| M5-U2 `[twelve] [spinnet] [lsh]` | 3 PASS |
| M5-T1 `[2-500] [3-5000] [4-3000]` (the 2x4 row is slow-marked and was included; builder: 9.85 s, 0.18 GiB) | 3 PASS |
| M5-T2 `[2-200000] [3-1000000]` | 2 PASS |
| M5-D1, D2, D3 (`test_decoder_sector.py`, 9 parametrised items, slow row included) | 9 PASS |

### Check 3 -- independent physics and statistics

Own reference code: `scratch/tester/030/common.py` (`exact_sparse`: $A(s)=\sum_b\psi_b\langle s|{\rm enc}(b)\rangle$ from `codec.encode` only; Pearson $\chi^2$ with bins of expected count $<20$ pooled; total variation $\mathrm{TV}=\tfrac12\sum_s|\hat p_s-p_s|$).

**(a) `spinnet` and `lsh` against `skqd.krylov.sample_counts`** (`check_a.py`, `check_a.json`). For each of 8 seeds $\{100..107\}$ and generator `default_rng([seed, shots, 3])` and 4 cases (sector $2B=0$ with 1 and 1000 shots; $2B=2$ with 50000; all labels with 7777), the counts from `sample` equal `{encode(k)[0][0]: n for k, n in sample_counts(psi, shots, rng2).items()}` as dicts, in the same insertion order, and the generator state after the call is identical (no extra draws).

| codec, lattice | cases identical | expected | PASS/FAIL |
|---|---|---|---|
| spinnet 2x2 / 2x3 | 32/32 / 32/32 | all | PASS |
| lsh 2x2 / 2x3 | 32/32 / 32/32 | all | PASS |

**(b) `twelve`, exact string distribution.** The 12-qubit "classes" $C=$ (fluxes, occupations) fix the $q_j$ and mode qubits of the key, so different classes cannot share a string. Verified directly:

| check | expected | got | tolerance | PASS/FAIL |
|---|---|---|---|---|
| 2x2 (20 qubits, 82 labels, 82 classes, 1 label per class): dense isometry $V$ ($2^{20}\times82$), $\max|V^\dagger V-\mathbb 1|$ | 0 | $4.4\times10^{-16}$ | $10^{-12}$ | PASS |
| 2x2 strings shared by two different classes | 0 | 0 | exact | PASS |
| 2x3 (33 qubits, 1727 labels, 1460 classes, up to 4 labels per class; 217 classes have strings shared by two labels, i.e. real interference): per-class Gram $\max|T^\dagger T-\mathbb 1|$ | 0 | $4.0\times10^{-15}$ | $10^{-12}$ | PASS |
| 2x3 strings shared by two different classes | 0 | 0 | exact | PASS |

So the encoded classes are orthogonal blocks and, within a class, the vectors ${\rm enc}(b)$ are orthonormal. Then $\sum_s|A_C(s)|^2=w_C=\sum_{b\in C}|\psi_b|^2$, and the two-stage marginal is
$$P(s)=P(C)\,q_s=w_C\,\frac{|A_C(s)|^2}{\sum_{s'}|A_C(s')|^2}=|A_C(s)|^2=|\langle s|\psi_{\rm enc}\rangle|^2 .$$
The formula written in the brief, $\sum_b|\psi_b|^2|A(s)|^2/w_C$ summed over the labels of the class, equals the same $|A_C(s)|^2$ (because $\sum_{b\in C}|\psi_b|^2=w_C$); the coefficient $|A|^2$ uses the coherent sum over labels, not an incoherent mixture.

Shots, seeds and statistics (`check_b.py`, `check_b2.py`; $\chi^2$ for 'dof' bins after pooling):

| case | state seed / rng seed | shots | support | max $|p_{\rm plan\,formula}-p_{\rm dense}|$ | $\chi^2$/dof | p-value | TV (typical scale $\sqrt{n/2\pi N}$) | outside support |
|---|---|---|---|---|---|---|---|---|
| 2x2, $2B=0$, dense $2^{20}$ vector | 11 / 201 | $2\times10^6$ | 358 | $6.9\times10^{-18}$ | 375.0/357 | 0.246 | 0.00433 (0.00534) | 0 |
| 2x2, $2B=2$, dense | 12 / 202 | $2\times10^6$ | 180 | $7.8\times10^{-18}$ | 143.2/179 | 0.977 | 0.00284 (0.00378) | 0 |
| 2x2, all 82 labels, dense | 13 / 203 | $2\times10^6$ | 752 | $5.2\times10^{-18}$ | 761.4/736 | 0.250 | 0.00635 (0.00774) | 0 |
| 2x2, $2B=0$, 40 replicates | 11 / 300..339 | $10^6$ each | 358 | -- | KS test of the 40 p-values against uniform: p = 0.376 (min 0.021, max 0.985) | -- | -- | 0 |
| 2x3, $2B=0$ (sparse exact, own code) | 21 / 211 | $2\times10^6$ | 30460 | $1.7\times10^{-18}$ | 18065.5/18140 | 0.651 | 0.0392 | 0 |
| 2x3, all 1727 labels | 23 / 213 | $2\times10^6$ | 74560 | $8.7\times10^{-19}$ | 25624.6/25480 | 0.260 | 0.0612 | 0 |
| 2x4, $2B=2$ (8934 labels; `check_24.py`) | 41 / 401 | $2\times10^6$ | 1 795 632 | -- | 5853.9/5907 | 0.686 | -- | 0 |

All $\chi^2$ are consistent with the null (nothing below p = 0.02 over the 47 independent tests; the 40 replicates are uniform). The incoherent distribution $\sum_b|\psi_b|^2|\langle s|{\rm enc}(b)\rangle|^2$ is rejected by the same samples at 2x3: $\chi^2=139448$ for 18764 dof ($2B=0$) and 64350 for 24792 dof (all labels), p = 0 -- so the sampler adds amplitudes within a class, as it must. The 2x2 case is blind to interference (one label per class), which is why the 2x3 and 2x4 rows matter.

Exact-cancellation test at 2x3 (`check_b2.py`): class 400, labels 400 and 402, state chosen so that $A(s^*)=0$ at the shared string $s^*=2323824960$ (exact probability $1.9\times10^{-34}$): $10^6$ shots, seed 5 give 0 counts at $s^*$ and 0 strings outside the support. PASS.

**(c) input checks at the $10^{-9}$ boundary** (`check_c.py`, `check_c.json`). The state $\psi\sqrt{1+\delta}$ for $\delta$ = $\pm0.5,\pm0.9,\pm0.99,\pm1.01,\pm1.1,\pm2\times10^{-9}$ and $+10^{-3}$, for all three codecs (the actual $\sum|\psi|^2-1$ was recomputed and compared with $10^{-9}$):

| check | expected | got | PASS/FAIL |
|---|---|---|---|
| $|\sum|\psi|^2-1|\le 0.99\times10^{-9}$ (6 values, both signs, 3 codecs) | no raise | no raise | PASS |
| $|\sum|\psi|^2-1|\ge 1.01\times10^{-9}$ (7 values, both signs, 3 codecs) | `ValueError` | `ValueError` | PASS |
| `inf`, `nan`, all-zero, wrong length, 2-D shape (3 codecs) | `ValueError` | `ValueError` | PASS |
| mismatches in total | 0 of 54 | 0 of 54 | PASS |

(The comparison is strict, `>`; the exact value $10^{-9}$ does not raise. Not observable in floating point and consistent with "above 1e-9 raises".)

**(d) no string outside the support for noiseless states** (`check_d.py`, `check_d.json`): $3\times10^5$ shots for each of 3 codecs $\times$ 2x2/2x3 $\times$ states in $2B=0$, $2B=2$ and all labels (18 runs; seeds 31/32/33). Every sampled key is in the exact support (unit codecs: codeword of a label with $\psi_b\ne0$; `twelve`: $|A(s)|^2>10^{-14}$), is in $[0,2^{n_q})$, is accepted by `codec.accepts(keys, target)`, and `codec.decode` returns at least one label of the state's support. Outside support 0, `accepts` false 0, decode rejects 0, decode without a support label 0, key out of range 0, in all 18 runs. At 2x4 (b-table) outside support 0 as well. PASS.

### Check 4 -- code review

| item | finding | verdict |
|---|---|---|
| Table cache (1 GiB budget) | Keys are `(Lx, c)` with `c` the class number, which is a pure function of `Lx` (classes numbered by ascending smallest label, `_classes_cache[Lx]`). The cache only exists on the `twelve` path (unit codecs return before it) and the table depends only on `get_codec("twelve", Lx).encode`, not on $\psi$, $g^2$, $m$ or the sector, so it cannot be stale for another $L_x$ or encoding. `_tables.clear()` happens before the new table is stored, and the table already in hand stays valid (it is a local reference), so clearing is correct; its only effect is time. Measured: (i) the hash of the output of 8 calls with mixed $L_x=2,3$ is `244a3d08...3720` in two processes with `PYTHONHASHSEED` 1 and 999 and also `244a3d08...3720` when the budget is forced to 1 byte (an eviction on every insertion; module attribute set from outside, source untouched); (ii) the sum of ALL class tables at 2x4 (26248 classes) is 281 MiB (largest single table 2.7 MiB), so the 1 GiB budget is never reached at $L_x\le4$ even if every class is visited; a 2x4 sample with $2\times10^6$ shots keeps 6253 tables, 68 MiB. | correct; no stale-table path |
| `AssertionError` check ($|\sum_s|A|^2-w_C|\le10^{-9}w_C+10^{-14}$) | An explicit `raise`, so it is also active under `python -O` (unlike `assert`); nothing in `skqd_run.py` catches exceptions (`grep except` is empty); it is the expression of the orthonormality that §3.2 relies on (verified above, Gram deviation $\le4\times10^{-15}$), and it never fired in any run here (about $10^4$ classes visited at 2x4). Stylistic remark: a `RuntimeError`/`ValueError` would be more conventional than `AssertionError` for a failed invariant; not a defect. | appropriate; not a silent catch |
| Deterministic iteration order | Classes by ascending smallest label (dict insertion order of the label loop), members ascending, classes visited by `np.nonzero(n_c)` ascending, strings by `np.unique` ascending key order, output dict filled in that order. Identical output hash across two processes with different `PYTHONHASHSEED` and with warm, cold and forcibly emptied cache. `circuit_rng` is `default_rng([seed, shots, c])` (the unit test checks it against the explicit triple and that changing any component changes the stream). | deterministic |
| First use of the generator | `rng.multinomial(shots, p/tot)` on $p=|\psi|^2$ over the labels in index order; this is `sample_counts`, verified bit for bit above together with the generator state. | PASS |
| `test_skeleton.py` edit | `git diff`: one hunk, `-    with pytest.raises(NotImplementedError):` / `-        fenc.skqd_run.sample("lsh", 2, None, 10, None)` replaced by a comment line; `subspace`, `solve`, `run_cell` stub assertions unchanged. Only the obsolete stub assertion is removed. | confirmed |

### Check 5 -- regressions

| suite | expected | got | PASS/FAIL |
|---|---|---|---|
| `tests/unit` | all pass | 345 passed (337 in report 028 + 8 new) | PASS |
| `tests/acceptance/m2` (incl. slow) | all pass | 47 passed | PASS |
| `tests/acceptance/m4` non-slow | all pass | 53 passed | PASS |
| `tests/acceptance/m5` non-slow | only `NotImplementedError` | 19 passed, 32 failed: 18 `run_cell` (step 5.4), 5 `solve`, 9 `subspace` (step 5.3); no other exception type in the log | PASS (32 pending) |
| `tests/acceptance/m7` non-slow | only `NotImplementedError` | 79 failed, all `NotImplementedError` (M7), 0 other exceptions | PASS (79 pending) |

The m5 pending count dropped from 43 (report 028) to 32: the 11 ids that went green are U1 (4), U2 (3) and the non-slow T1/T2 (4 of these were non-slow items: T1 2x2, 2x3 and T2 2x2, 2x3).

## Pending (not failures, per step mode)
m5: S1, S2, V1-V3 (steps 5.3), R1-R5 (5.4) -- 32 non-slow items. m7: all 79 non-slow items.

## Failures
None.

## Observations (non-blocking)
- O1. The new test file `tests/unit/test_skqd_sample.py` is untracked; the commit has to add it explicitly.
- O2. At 2x2 every class of the 12-qubit basis has exactly one label, so the 2x2 distribution test cannot see interference; the real test of the coherent-sum rule is 2x3 and 2x4 (done above, incoherent alternative rejected with p = 0).
- O3. `|sum|psi|^2 - 1|` is tested with `>`: the value exactly at $10^{-9}$ is accepted. Consistent with the plan wording "above".
- O4. The `AssertionError` could be a `RuntimeError`; purely stylistic.
- O5. Not exercised here: a state whose norm is in $(1-10^{-9},1+10^{-9})$ but not 1 feeds the unnormalised $w_C$ into the consistency check; I checked $\delta=\pm0.9\times10^{-9}$ for all codecs at $n=20$ shots only (no error). The relative tolerance $10^{-9}w_C$ makes a false alarm impossible there, because both sides scale with the same factor.

Raw numbers: `scratch/tester/030/summary.json` (commit, seeds, all checks), `check_a.json`, `check_b_2x2.json`, `check_b_2x3.json`, `check_c.json`, `check_d.json`, `check_24.json`, `tables24.json`; logs `unit.log`, `m2.log`, `m4.log`, `m5_line.log`, `m7_line.log`.
