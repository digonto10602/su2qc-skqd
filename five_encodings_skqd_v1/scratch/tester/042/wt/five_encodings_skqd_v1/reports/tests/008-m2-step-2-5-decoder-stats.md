# Tester report 008 -- M2 step 2.5, `fenc.decoder_stats.single_flip` and `results/decoder/*.json` (mode step)

- Date: 2026-11-16
- Git commit (HEAD): 84bba771 at the end of the run (HEAD was 8645db6b when I started; the M1 gate close-out commit 84bba771 landed during the run and does not touch step 2.5). Step 2.5 is **uncommitted**: `src/fenc/decoder_stats.py` (stub replaced), new `scripts/m2_decoder.py`, new `results/decoder/*.json` (9 files), new `tests/unit/test_decoder_stats.py`, edited `tests/unit/test_skeleton.py`.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 4.2, 5 step 2.5, 7 T4 and T6; research `reports/research/001-ks-encodings-ladder.md` section a.4, c.2.
- Related: `reports/tests/004-m2-step-2-2-lsh-codec.md`, `reports/tests/006-m2-step-2-3-twelve-encode.md`. Report 007 (step 2.4 twelve decoder) belongs to another tester run and is not touched.
- Raw numbers: `scratch/tester/decoder_stats_008.py` -> `scratch/tester/decoder_stats_008.json`, log `scratch/tester/decoder_stats_008.txt`. Seed 20261116 (the study's `SEED`), used only to replay the recorded 2x4 sampling; everything else is deterministic.

## Commands
STUDY = `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1`
```
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
PT="taskset -c 9-17 $STUDY/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe"
graphify update .
$PT -n 4 $STUDY/tests/acceptance/m2/test_codecs.py -k "D1 or D2 or D3" -p no:cacheprovider -v   # 9 passed, 7.5 s (D2 includes the slow 2x3 rows)
for d in tests/unit tests/acceptance/m1 tests/acceptance/m2; do $PT -n 4 $STUDY/$d -m "not slow" -p no:cacheprovider -q; done
$PT -n 4 $STUDY/tests/acceptance/m2 -m slow -p no:cacheprovider -v                                 # 4 passed, 6.8 s
taskset -c 9-17 python $STUDY/scratch/tester/decoder_stats_008.py                                  # 36 checks, 19 s wall
cd /home/digimonk/Projects/su2qc-skqd
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                    # empty
(cd $STUDY/vendor/su2qc-encoding-0eb4b72 && sha256sum -c --quiet SHA256SUMS)                                          # silent, rc 0
```
Note: passing `tests/unit` and `tests/acceptance/*` to one pytest call gives an ImportError (two different `conftest` modules); the suites must be run as three calls, as in reports 003-006. Not a defect of step 2.5.

## 1. Test suite
| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| `m2::test_M2_D1_spinnet_statistics_equal_gate_ENC_compare[2,3]` | pass | 2 passed | exact ints, $10^{-15}$ | PASS |
| `m2::test_M2_D2_exhaustive_single_flip_detection[2-twelve, 2-lsh]` | pass | 2 passed | $10^{-18}$ | PASS |
| `m2::test_M2_D2_..._[3-twelve, 3-lsh]` (slow) | pass | 2 passed | $10^{-18}$ | PASS |
| `m2::test_M2_D3_sampled_statistics_at_2x4[twelve, spinnet, lsh]` | pass | 3 passed | $10^{-18}$ | PASS |
| unit, non-slow (`tests/unit`) | 83 passed | 83 passed (first run, with the `counts.py` stub intact; see below) | - | PASS |
| m1 non-slow | 18 passed | 18 passed | - | PASS |
| m2 non-slow | 43 passed | 43 passed | - | PASS |
| total non-slow m1+m2+unit | 144 passed, 0 failed | 83 + 18 + 43 = **144 passed, 0 failed** | - | PASS |
| slow m2: L2 (2x3 LSH labels), T1 2x4 (twelve vectors, 40), D2 2x3 (twelve, lsh) | pass | 4 passed | - | PASS |

Unit suite re-run at the end: 82 passed, 1 failed (`tests/unit/test_skeleton.py::test_other_stubs`, `AttributeError: 'NoneType' object has no attribute 'data'` from `su2plaq/evaluate/sparse_sim.py:153`). Cause (certain, from `git status`): the working tree now contains step-3.1 work in progress, `src/fenc/counts.py` and `src/fenc/sim.py` have been replaced by real implementations, and the stub test calls `fenc.counts.logical(None)` and expects `NotImplementedError`. It appeared between my first and second unit run and is not related to step 2.5; the step-3.1 builder/coordinator must update that stub test. Not counted as a step-2.5 failure.

### `tests/unit/test_skeleton.py` edit
`git diff` shows exactly 2 deleted lines: the `with pytest.raises(NotImplementedError): fenc.decoder_stats.single_flip("lsh", 2, 0)` block. Legitimate: `single_flip` is now implemented, so the stub assertion is false by construction; nothing else was changed in that file, no tolerance touched, no other stub dropped. LEGITIMATE.

## 2. Independent recomputation (`scratch/tester/decoder_stats_008.py`, 36 checks, all PASS)
Spinnet (own loop with `skqd.codec_dedup.DedupCodec` and `skqd.codec.Reject`, no `fenc` code in the path):

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| spinnet 2x2 B=0 flips / detected / by reason / silently-accepted-other | `detect.json`: 304 / 272 / flag 144, sector 128 / 32 | 304 / 272 / 144, 128 / 32 | exact | PASS |
| spinnet 2x2 B=1 | 160 / 160 / flag 96, sector 64 / 0 | same | exact | PASS |
| spinnet 2x3 B=0 (recompute vs `detect.json` vs study JSON) | `detect.json` | 8801 / 7309 / flag 3656, sector 3653 / 1492 | exact | PASS |
| spinnet 2x3 B=1 | `detect.json` | 5538 / 5026 / flag 2875, sector 2151 / 512 | exact | PASS |
| spinnet 2x2, 2x3 random acceptance, brute force over all $2^8$, $2^{13}$ strings with `decode` | accepted set = codeword set; $a = N/2^n$ | 38/256, 20/256; 677/8192, 426/8192 (0.14844, 0.07813; 0.08264, 0.05200) | $10^{-18}$ vs study, $10^{-15}$ vs `detect.json` | PASS |

Twelve and LSH (support strings from `encode`, every one of the $n$ flips decoded with the codec's scalar `decode`):

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| twelve 2x2 ($n=20$): brute-force `decode` over all $2^{20}$ strings, accepted set vs union of `encode` keys | equal | B=0: 358 = 358; B=1: 180 = 180 | exact | PASS |
| twelve 2x2 random acceptance $=N/2^{20}$ | study JSON | $3.414154\times10^{-4}$, $1.716614\times10^{-4}$ | $10^{-18}$ | PASS |
| twelve 2x2 single-flip detection | 1.0, equals study JSON by reason | 7160/7160 (code 1624, gauss 2672, sector 2864); 3600/3600 (780, 1380, 1440) | exact | PASS |
| lsh 2x2 ($n=12$): brute force over $2^{12}$, accepted set vs `encode` keys | equal | 38 = 38; 20 = 20 | exact | PASS |
| lsh 2x2 random acceptance | study JSON | $9.277344\times10^{-3}$, $4.882812\times10^{-3}$ | $10^{-18}$ | PASS |
| lsh 2x2 single-flip | 1.0 | 456/456 (agl_link 304, site 152); 240/240 (160, 80) | exact | PASS |
| twelve 2x3 single-flip, scalar decode | 1.0, equals study JSON | B=0: 30460 strings, 1005180/1005180; B=1: 18351 strings, 605583/605583 | exact | PASS |
| lsh 2x3 single-flip, scalar decode | 1.0 | B=0: 677 strings, 16248/16248; B=1: 426 strings, 10224/10224 | exact | PASS |
| lsh 2x3 ($2^{24}$): `accepts` over all strings (chunks of $2^{20}$) = `support_count` = dim = study `n_strings` | equal | 677, 426 ($4.035234\times10^{-5}$, $2.539158\times10^{-5}$); scalar `decode` and vectorised `accepts` agree on 300000 random strings (12 and 5 hits) | exact / $10^{-18}$ | PASS |
| 2x4 seeded replay (registers: twelve 46, spinnet 18, lsh 36 qubits; 2000 strings per sector), own implementation of the documented recipe with scalar `decode`; plus re-running `single_flip(sample=2000, seed=20261116)` | equals JSON (all fields except `wall_s`) | identical for all 6 (encoding, sector) cells; every sampled string accepted (2000/2000) | exact | PASS |
| 2x4 values | twelve, lsh: 1.0 | twelve 92000/92000 in both sectors; lsh 72000/72000; spinnet 28980/36000 = 0.8050 (B=0) and 31110/36000 = 0.8642 (B=1) | - | PASS |
| 2x4 random acceptance $=$ `support_count`$/2^n$ | study JSON | e.g. twelve $3.84\times10^{-8}$, lsh $1.87\times10^{-7}$, spinnet $4.90\times10^{-2}$ (B=0) | $10^{-18}$ | PASS |

Seed + 1 (not stored in results) gave a valid, different draw: logged in `scratch/tester/decoder_stats_008.json` under `seed+1`; fractions in $[0,1]$, 1.0 for twelve and lsh.

T6 claim (single-flip detection exactly 1 for `twelve` and `lsh`): confirmed exhaustively at 2x2 and 2x3 and on 2000 sampled strings per sector at 2x4; spinnet is not 1 (0.895 / 1.0 at 2x2; 0.8305 / 0.9075 at 2x3), as in the golden file.

## 3. JSON provenance (`results/decoder/*.json`, 9 files)
All nine contain `git_commit` 8645db6b, `git_dirty_study: true` (**written on a dirty tree, as announced; coordinator regenerates after commit**), `command` `python scripts/m2_decoder.py`, `parameters` (encoding, Lx, sectors, mode), `seeds` [20261116], sha256 of `data/references.json` and of the script, hostname, platform, python/numpy/scipy versions, UTC timestamp, `provenance_errors: []`, `status: DONE`. No missing keys. Each sector row stores `n_qubits, dim, n_strings, strings_tested, flips, detected, detected_by, detected_fraction, random_acceptance, sample, seed, wall_s`. PASS. (The inherited `eigensolver` provenance string refers to the unseeded ARPACK start of the M1 references; this step does not call an eigensolver.)

## 4. Code review
- `src/fenc/decoder_stats.py`: signature `single_flip(name, Lx, twoB, sample=None, seed=SEED)` with `SEED = 20261116` (params.py) matches plan 4.2; returned keys include all required ones (`n_qubits, dim, n_strings, flips, detected, detected_by, detected_fraction, random_acceptance, sample, seed`) plus extras. No numeric constants from references; no hard-coded expected values. The only `except` is `except Reject as e` (the decoder's own signalling exception, reason counted, any reason not in `codec.reasons` raises `KeyError`, an unknown-code result raises `AssertionError`). Count consistency assertions (`n_strings == support_count`, flip count) are real checks. No silent exception swallowing.
- `scripts/m2_decoder.py`: all numbers computed; `rc = 1` and `status FAIL` on provenance errors; the 2000-per-sector sample at 2x4 matches the plan; no typed-in results. The `noqa` lines are import-order markers only.
- Definition note (not a defect): "detected" = the decoder rejects the flipped string, the same convention as gate ENC_compare; a flip that decodes to another state (spinnet "silent other", 32 / 1492 / 512 cases above) counts as undetected; the field is not returned by `single_flip` (not required by the plan).
- Sampled mode draws a state uniformly with replacement then, for `twelve`, a string with its Born probability; `n_strings` there is `support_count`, not the number of distinct strings drawn (`strings_tested` carries the latter field). Documented in the module docstring.
- `tests/unit/test_decoder_stats.py`: 6 tests; they pass; they include an independent hand loop (spinnet 2x2) and a scalar/vectorised agreement check.

## 5. Lock checks
`git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` -> empty. `git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance` -> empty. Vendor `sha256sum -c --quiet SHA256SUMS` -> silent, rc 0. PASS. (`~/.claude/bin/acceptance-check` does not fit this subfolder, per STATUS.)

## Verdict
**PASS** for step 2.5: 144 passed / 0 failed non-slow (m1 18, m2 43, unit 83) + 4 slow passed + 9 D-tests (inside those counts) + 36 independent checks; 0 pending; no new failures vs. report 006. Open observation for the coordinator (not a step-2.5 failure): `tests/unit/test_skeleton.py::test_other_stubs` fails in the working tree at the moment because the step-3.1 build has replaced the `counts`/`sim` stubs; the results/decoder JSONs should be regenerated on a clean tree after commit.
