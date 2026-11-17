# Tester report 007 -- M2 step 2.4, 12-qubit decoder (`decode`, `classify`, `accepts`, `support_count`) (mode step)

- Date: 2026-11-16 (finished 2026-11-17)
- Git commit: started on 8645db6b; HEAD is now 84bba771 (another agent committed meanwhile). Step 2.4 under test = uncommitted
  `src/fenc/codecs/twelve.py` (sha256 `d743dfe5...c6f0d`, unchanged from start to end of the run) and `tests/unit/test_codec_twelve.py`.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 3.1 (rule D-overlap), 4.2, 5 step 2.4, 7 T5-T6, 8 item 5;
  conventions `docs/METHODS.md` section 4; research `reports/research/001-ks-encodings-ladder.md` section a.4-a.5.
- Related: `reports/tests/006-m2-step-2-3-twelve-encode.md` (previous step). A concurrent tester wrote `008` (step 2.5, decoder_stats);
  `reports/benchmarks/001` belongs to a benchmark tester and is not touched.
- Raw numbers (seeded, seed 20261116): `scratch/tester/twelve_decoder_007.py` -> `twelve_decoder_007_L{2,3,4}.json`; `twelve_decoder_007b.py`
  (2x4 support counts, 2^24 keys, edge inputs). Nothing under `results/` was written (tester may not edit it).

## Verdict: PASS

## Commands (all `taskset -c 9-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, env `coding`)
```
T=$S/vendor/su2qc-encoding-0eb4b72/tools; S=/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1
$T/pytest-safe -n 4 $S/tests/acceptance/m2/test_codecs.py -k "T3_twelve or T4_twelve or T5_twelve"
$T/pytest-safe -n 4 $S/tests/unit
$T/pytest-safe -n 4 $S/tests/acceptance/m1 $S/tests/acceptance/m2 -m "not slow"
$T/pytest-safe -n 4 $S/tests/acceptance/m2 -m slow ;  $T/pytest-safe -n 4 $S/tests/acceptance/m1 -m slow
$T/run-capped python $S/scratch/tester/twelve_decoder_007.py {2,3,4} ; $T/run-capped python $S/scratch/tester/twelve_decoder_007b.py
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance
(cd $S/vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS)
```

## 1. Test suites

| check | expected | got | tol | result |
|---|---|---|---|---|
| m2 `T3_twelve_decode_is_the_overlap_rule`, `T4_twelve_support_count`, `T5_twelve_single_flips_are_rejected` (7 parametrised ids) | green | 7 passed | - | PASS |
| unit tests (`tests/unit`) | green | 75 passed (6 s) | - | PASS |
| m1 + m2 acceptance, not slow | no failure from the decoder | **first run: 54 passed, 7 failed** -- all 7 are `NotImplementedError: fenc.decoder_stats.single_flip: plan 002 step 2.5` (M2_D1 [2], [3]; D2 [2-twelve], [2-lsh]; D3 [twelve], [spinnet], [lsh]). **Re-run later: 61 passed, 0 failed**, because the builder's step-2.5 `decoder_stats.py` (sha256 `692d2880...`) had appeared in the working tree in between | - | PASS (remaining failures were exactly the expected step-2.5 stubs) |
| m2 slow (T5 [4-40], D2 [3-*], ...) | green | 4 passed (9 s; run with the 2.5 file present) | - | PASS |
| m1 slow (F1 full space) | green | 1 passed (170 s) | - | PASS |
| lock: `git diff --name-only fenc-acceptance-v1 -- tests/acceptance pytest.ini` | empty | empty | - | PASS |
| lock: untracked files in `tests/acceptance` | empty | empty | - | PASS |
| vendor `sha256sum -c SHA256SUMS` | all OK | no non-OK line, rc 0 | - | PASS |

Removal of `test_decoder_still_a_stub` from `tests/unit/test_codec_twelve.py`: **legitimate**. It asserted `NotImplementedError` from
`decode`, `accepts`, `support_count`, which is now false by design of step 2.4; the diff of the file contains this one deletion and otherwise only
additions (8 new tests: classify == decode over 2x2/2x3 x target None/0/2, all three reasons occur, decode range errors, decode of encoded strings
contains the state with the right amplitude, exhaustive 2x2 support/accepts, support counts regression 358/180, 30460/18351, 2704486/1795632 (the
regression numbers live in the test, not in src), 46-qubit accepts + chunking). No acceptance test or tolerance touched.

## 2. Independent exhaustive/sampled check (`scratch/tester/twelve_decoder_007.py`)

Reference: sparse matrix $V$ with columns `encode(b)`; $\mathrm{supp}(s)=\{b:|\langle s|{\rm enc}(b)\rangle|>10^{-14}\}$ read from $V$ (rows sorted
by key), not from decoder internals. Independent expectations of the rejection reason were computed from the bits in the script: `code` if some
link $(q_jq_mq_{m'})\in\{001,010,011\}$; `sector` if $2B(s)=\sum_x(n_x-n_{{\rm vac},x})\neq$ target; `gauss` if the support is empty
(priority code > sector > gauss). For every string and every target in the list I compared (a) `classify`, (b) `accepts`, (c) `decode` (accept/reject,
reason, index set == supp(s), overlaps vs $V$).

| lattice | set of strings | targets | n strings | accepted | `bad_classify`, `bad_accepts`, `bad_decode`, overlap $>10^{-12}$ | max $|{\rm ov}-V|$ | result |
|---|---|---|---|---|---|---|---|
| 2x2 (20 q) | **all $2^{20}$** | None / 0 / 2 | 1048576 each | 752 / 358 / 180 | 0 / 0 / 0 / 0 | 0 | PASS |
| 2x3 (33 q) | all 74560 encoded strings | None / 0 / 2 / -2 | 74560 | 74560 / 30460 / 18351 / 18351 | 0 | 0 | PASS |
| 2x3 | 74560 encoded, each at its own sector (7 sectors -6..6) | own | 97 ... 30460 | all accepted | - | - | PASS |
| 2x3 | $10^6$ uniform random (seed 20261116) | None / 0 / 2 | 10^6 | 11 / 5 / 1 (reasons code/sector/gauss for None: 963115 / 0 / 36874) | 0 | 0 | PASS |
| 2x3 | $10^6$ random strings with valid link codes (0 or 1xx), random mode bits | None / 0 / 2 | 10^6 | 237 / 99 / 64 (None: gauss 999763) | 0 | 0 | PASS |
| 2x3 | **all 33 single flips of all encoded strings** | None / 0 / 2 | 2460480 | **0 / 0 / 0** | 0 | - | PASS |
| 2x3 | same flips, target = own sector of the parent string, all 7 sectors | own | 2460480 | accepted **0** (T6) | - | - | PASS |
| 2x4 (46 q) | all 1145652 encoded strings of 2500 seeded labels (of 37165) | None/0/2/4 | 1145652 | 1145652 / 425231 / 286208 / 71530 (decode run on a 300000-string shuffled prefix) | 0 | 0 | PASS |
| 2x4 | same strings, each at own sector (-8 ... 6) | own | 17 ... 425231 | all accepted | - | - | PASS |
| 2x4 | **all 46 single flips** of those strings (52,699,992 flips), own-sector target | own | 52699992 | **0** accepted; reasons code/sector/gauss = 11666770 / 18330432 / 22702790; `classify` == independent expectation (0 mismatches) | 0 | - | PASS |
| 2x4 | flips of those strings, target None | None | 52699992 | 0 accepted | - | - | PASS |
| 2x4 | `decode` on 3000 strings x 46 flips (own sector) | own | 138000 | 0 decoded | - | - | PASS |
| 2x4 | $10^6$ uniform random | None / 0 / 2 | 10^6 | 1 / 1 / 0 (decode on first 2e5) | 0 | 0 | PASS |

The 2x4 reference $V$ was the full matrix of all 37165 labels (nnz 19,083,776, 7,395,840 distinct strings), so the support lookup is exact there too.
In the 2x3 and 2x4 sets many strings decode to several labels (nnz 117824 vs 74560 strings at 2x3), so the multi-label overlap rule is exercised.

### support_count vs own count (distinct rows of $V$ restricted to the labels of the sector)

| lattice | $2B$ | `support_count` | own | result |
|---|---|---|---|---|
| 2x2 | -4, -2, 0, 2, 4 (every sector of the basis) | 17, 180, 358, 180, 17 | same | PASS |
| 2x2 | 10 (no states) | 0 | 0 | PASS |
| 2x2 | `accepts` over all $2^{20}$ strings, target 0 / 2 | 358 / 180 | 358 / 180 (= `support_count`) | PASS |
| 2x3 | -6 ... 6 (7 sectors; B=0 is 0, B=1 is 2) | 97, 3602, 18351, **30460**, 18351, 3602, 97 | same (union of supports of all labels) | PASS |
| 2x4 | -8 ... 8 (extra check) | 689, 46672, 502684, 1795632, **2704486**, 1795632, 502684, 46672, 689 | same | PASS |

Chunking / robustness (`twelve_decoder_007b.py`): `accepts` on $2^{24}$ random 46-bit keys: 2.96 s, peak RSS 569 MB, boolean array of the right
shape; empty input returns empty arrays; list and `uint64` input accepted; `decode(0, 0)` raises `Reject("sector")` and `decode(0)` returns a state
(the all-empty string is a valid vacuum-flux state at $2B=-8$).

## 3. Code review (read of `src/fenc/codecs/twelve.py`, step 2.4 part)

- Overlap rule: `decode` returns every label $(j,n,\iota)$ from the product of per-vertex pattern options
  (`itertools.product` over `_patterns`), with overlap $\prod_x T_x^{(\iota_x)}$; no single-label decoding (do-not-retry item 5 respected). Confirmed
  numerically above (index set == supp(s) on all tested strings).
- Priority: `decode` raises code, then sector (only if target given), then gauss; `classify` writes 3, then 2, then 1 (later overwrites earlier), i.e. the
  same priority. Verified identical on $>10^8$ (string, target) pairs above with reasons compared individually.
- `accepts`/`classify` do not enumerate states: they use link-code bit logic, a per-vertex boolean table of size $2^{2K+2}$ ($K$ link ends, built once from
  `_patterns`) and vectorised numpy over chunks of `CHUNK = 2^20`. Measured $2^{24}$ keys in 3 s.
- `support_count`: sum over classes $(j,n)$ (taken from the basis labels) of the product over vertices of the number of local patterns -- structure based,
  no string enumeration; verified to equal the exact count at all three lattices.
- No hard-coded expected numbers in `src` (only `_TOL = 1e-14`, `CHUNK`); no `except` clause anywhere in the file (no silent catches); `decode` raises
  `ValueError` for out-of-range keys; the lazy import `from skqd.vertex import vertex_tensors` is inside `_patterns`.
- Minor (not blocking): `_patterns` ignores amplitudes below `_TOL = 1e-14` when deciding that a local pattern is carried; at the three lattices this
  never matters (exhaustive agreement with $V$ built with the same cut); `decode` accepts `numpy` integers (cast with `int`).

## Failures

None. The seven failures seen in the first `m1+m2 -m "not slow"` run were exactly the expected `NotImplementedError` from `decoder_stats.single_flip` (step 2.5) and
disappeared when the builder's 2.5 implementation arrived in the working tree during my run; they are not attributable to step 2.4.

## Notes for the coordinator

- Counts: passed 7 (targeted) + 75 (unit) + 61 (m1+m2 not slow, second run) + 4 (m2 slow) + 1 (m1 slow); failed 0; pending 0 (first run: 7 pending
  step-2.5 `NotImplementedError`). New failures versus report 006: none (006 had 16 failed / 31 passed in m2, all of T3-T5 twelve plus D*; T3, T4, T5 twelve
  ids are now green).
- The working tree now also contains step-2.5 and step-3.1 files (`decoder_stats.py`, `scripts/m2_decoder.py`, `sim.py`, `counts.py`, `test_sim_counts.py`);
  I did not review them for this report.
