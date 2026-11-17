# Tester report 014 — M2 step 2.7: audit 002 notes N2 and N4

- Date: 2026-11-17
- Git HEAD: `478bcaeb` (step 2.7 files uncommitted on top of it)
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` §4.2, §5 step 2.5, §7 T4/T6
- Mode: `step`
- Related: `reports/audits/002-m2-gate.md` (N2, N4), `reports/tests/008-m2-step-2-5-decoder-stats.md`, `reports/tests/010-m2-gate-full.md`, `reports/tests/004-m2-step-2-2-lsh-codec.md`
- Files under test (uncommitted): `src/fenc/decoder_stats.py`, `scripts/m2_decoder.py`, `src/fenc/codecs/twelve.py` and `src/fenc/codecs/lsh.py` (static-charge `ValueError`), `tests/unit/test_decoder_stats.py`, `scratch/builder/exh_2x4.py`
- Raw numbers: `scratch/tester/t014/` (`indep_2x4_014.py|json|txt`, `twelve_stderr_014.py|json|txt`, `static_guard_014.py|txt`, `run_m2_redirect_014.py`, `compare_014.py|txt`, `decoder_out/*.json`). Seed 20261116 throughout.

VERDICT: **PASS** (no failures, nothing pending for this step).

## Commands (environment: `coding`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, `taskset -c 9-17`)

```
P="taskset -c 9-17 $STUDY/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 4"
$P -q $STUDY/tests/unit
$P -q -m "not slow" $STUDY/tests/acceptance/m2
$P -q -m slow       $STUDY/tests/acceptance/m2
$P -q -m "not slow" $STUDY/tests/acceptance/m1
python scratch/tester/t014/indep_2x4_014.py        # spinnet via skqd DedupCodec; LSH own rules + membership
python scratch/tester/t014/twelve_stderr_014.py    # twelve 2x4 sampled, hand stderr
python scratch/tester/t014/static_guard_014.py
python scratch/tester/t014/run_m2_redirect_014.py  # scripts/m2_decoder.py with OUT -> scratch/tester/t014/decoder_out
python scratch/tester/t014/compare_014.py
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # repo root
cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS
```

## Results

| # | check | expected | got | tolerance | verdict |
|---|---|---|---|---|---|
| 1a | `tests/unit` (all files, including concurrent agents' files as they stood) | all pass | 197 passed, 17.9 s | exact | PASS |
| 1b | `tests/acceptance/m2` non-slow | all pass | 43 passed, 11.1 s (includes locked `D3` `test_M2_D3_sampled_statistics_at_2x4`, 3 encodings) | exact | PASS |
| 1c | `tests/acceptance/m2` slow | all pass | 4 passed, 7.4 s | exact | PASS |
| 1d | `tests/acceptance/m1` non-slow | all pass | 18 passed, 14.7 s | exact | PASS |
| 2a | spinnet 2×4 $B=0$, `DedupCodec.decode(bits, twoB)` on every flip of every codeword | builder 185886 / 231174 | 185886 / 231174 = 0.8040956 (12843 strings × 18 qubits; reasons `sector` 96748, `flag` 89138) | exact integers | PASS |
| 2b | spinnet 2×4 $B=1$ | 138580 / 160812 | 138580 / 160812 = 0.8617516 (8934 × 18; `sector` 63534, `flag` 75046) | exact | PASS |
| 2c | spinnet vs audit 002 §F exact fractions | 0.804096, 0.861752 | 0.804096, 0.861752 | 6 digits | PASS |
| 2d | LSH 2×4 $B=0$: own encoder + own rule decoder (site, agl_virtual, agl_link, sector, label lookup), and independent codeword-set membership | 1.0 with 462348 flips | 462348 / 462348 by both methods; reasons site 134048, agl_virtual 174921, agl_link 153379 (equals the builder's JSON split) | exact | PASS |
| 2e | LSH 2×4 $B=1$ | 1.0 with 321624 flips | 321624 / 321624 by both methods; site 93244, agl_virtual 121892, agl_link 106488 (equals builder's split) | exact | PASS |
| 2f | my own LSH codewords equal the codec's rules: first 500 codewords of each sector accepted by my decoder | all accepted | assertion held | exact | PASS |
| 2g | sampled twelve 2×4, `single_flip("twelve",4,twoB,sample=2000,seed=20261116)` | detected fraction 1, stderr 0 | $B=0$ and $B=1$: 92000/92000 = 1.0; `detected_fraction_stderr` = 0.0; binomial also 0.0; 200 strings re-decoded with the scalar `decode` also give 9200/9200 rejected | exact | PASS |
| 2h | hand string-level stderr, $\sigma_i=d_i$ per string, $\mathrm{se}=\mathrm{std}(d,\mathrm{ddof}=1)/\sqrt N$, $N=2000$ | equals reported | by reason (B=0): code 0.2825 ± 0.00124296167, gauss 0.36967 ± 0.00124296167; B=1: code 0.28576 ± 0.00126240042, gauss 0.36641 ± 0.00126240042; hand value equals the reported `detected_by_stderr` to all printed digits. `sector` stderr is 2.5e-18 (exactly 16 of 46 flips per string, 0.347826; roundoff, not a nonzero spread) | 1e-15 | PASS |
| 2i | sampled spinnet 2×4 (2000 strings) vs my exact value, using the new stderr | consistent | $B=0$: 0.805 ± 0.00211 (binomial 0.00209), $z=0.43$; $B=1$: 0.86417 ± 0.00183 (binomial 0.00181), $z=1.32$. Identical to audit 002's bootstrap SE (0.0021, 0.0018) and $z$ (0.4, 1.3) | $|z|<3$ | PASS |
| 2j | twelve 2×4 support counts quoted in the script docstring ("2.7e6 and 1.8e6") | 2.7e6, 1.8e6 | `support_count` = 2704486 and 1795632 | 2 digits | PASS |
| 3a | static-charge lattice `Model(2, static_sites=(0,))` (`lat.is_static(0)` true), `TwelveCodec(2)` and `LshCodec(2)` | `ValueError` | both raise `ValueError` with the new messages (the lattice is injected by replacing `fenc.ks.model` in the test process only) | exact | PASS |
| 3b | normal lattices unaffected | construct | twelve 20/33/46, lsh 12/24/36, spinnet 8/13/18 qubits at 2×2/2×3/2×4 | exact | PASS |
| 4a | `scripts/m2_decoder.py` with `OUT` redirected (module imported, `OUT` reassigned; `results/` untouched, `git status results` empty) | 8 exhaustive + 1 sampled file | 9 files; `mode` = `exhaustive` for 8, `sampled` for `twelve_2x4.json`; `status` DONE, `provenance_errors` empty, rc 0, 7.2 s | exact | PASS |
| 4b | counts at 2×2, 2×3 vs committed `results/decoder/*.json` (`n_qubits, dim, n_strings, strings_tested, flips, detected, detected_by, detected_fraction, random_acceptance`) | identical | identical for all 12 (encoding, lattice, sector) rows at 2×2 and 2×3, and for `twelve` 2×4 (sampled, same seed) | exact | PASS |
| 4c | 2×4 spinnet and LSH now exhaustive (expected change) | changed from sampled | spinnet flips 231174/160812 (were 36000), LSH flips 462348/321624 (were 72000); detected fraction 0.8040956/0.8617516 (committed sample 0.805/0.86417); LSH 1.0 unchanged; `detected_fraction_stderr` None in exhaustive mode | n/a | PASS |
| 5a | lock check: `git diff --name-only fenc-acceptance-v1 -- tests/acceptance pytest.ini` | prints nothing | prints nothing | n/a | PASS |
| 5b | vendor `sha256sum -c SHA256SUMS` | all OK | 287 OK, 0 not OK | n/a | PASS |
| 5c | code review of the diff (decoder_stats, m2_decoder, codec guards, unit tests) | no hard-coded expected numbers, no silent excepts | the only `except` in numerical code is `except Reject as e` in `_reason_codes`, which counts the reason and indexes `c.reasons` (an unknown reason would raise `KeyError`, not be swallowed); the docstring numbers "2.7e6, 1.8e6" checked in 2j; the `5 * stderr` bound in the unit test is a statistical criterion, not an expected value; no tolerance changed; locked tests untouched | n/a | PASS |

## Observations (non-blocking)

1. The `sector` entry of `detected_by_stderr` for twelve 2×4 is 2.5e-18 rather than exactly 0 (floating-point `std` of 2000 equal values 16/46). Cosmetic; a table that prints it at 3 digits will show 0.
2. The twelve sampled string-level stderr on the total detected fraction is 0 because every flip of every sampled string is rejected; this is an exact statement about the sample, not an upper bound on the true value. Complete detection for twelve rests on the audit's analytic argument (audit 002 §2) and the exhaustive 2×2/2×3 runs.
3. Sampling draws 2000 strings with replacement: 1999 (B=0) and 1994 (B=1) distinct strings.
4. The "decoder assumes the target sector" point of N2 and N3 (register-specific LSH numbers) remain with the planner/M6 as stated in STATUS; not part of this step.
5. Unit test run included the concurrent agents' test files as they stood at the time (test_spinnet_wrap, test_terms_spinnet, test_terms_twelve_plaq): all passed in that snapshot; those files are verified by their own reports.

## Failures

None.
