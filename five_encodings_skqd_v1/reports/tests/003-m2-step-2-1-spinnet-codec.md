# Tester report 003 -- M2 step 2.1, spinnet codec (mode step)

- Date: 2026-11-16
- Git commit (HEAD): 8e2553d1; step 2.1 is uncommitted: `src/fenc/codecs/spinnet.py` (replaces the stub), new `tests/unit/test_codec_spinnet.py`, edited `tests/unit/test_skeleton.py`
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 4.2, section 5 M2 step 2.1, section 7 T4
- Mode: step
- Related: `reports/tests/002-m1-gate-full.md`, `reports/tests/001-m1-steps-1-1-1-2.md`
- Raw numbers (scratch): `scratch/tester/check_spinnet.py|json`, `check_spinnet_extra.py|json` (seed 20261116)

## Commands
STUDY = `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1`
```
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
PT="taskset -c 9-17 $STUDY/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe"
$PT -n 4 -m "not slow" -q -rf --tb=line $STUDY/tests/acceptance/m2/test_codecs.py   # 9 passed, 34 failed (all NotImplementedError), 9.3 s
$PT -n 4 -q $STUDY/tests/unit                                                        # 41 passed, 1.2 s
$PT -n 4 -m "not slow" -q $STUDY/tests/acceptance/m1                                 # 18 passed, 14.7 s
taskset -c 9-17 python -I $STUDY/scratch/tester/check_spinnet.py                     # 10 s
taskset -c 9-17 python -I $STUDY/scratch/tester/check_spinnet_extra.py
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # (repo root) empty
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                     # empty
cd $STUDY/vendor/su2qc-encoding-0eb4b72 && sha256sum -c --quiet SHA256SUMS                                             # rc 0
```

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| m2 `C1_qubit_counts[2,3,4-spinnet]` | pass | 3 passed | exact | PASS |
| m2 `S1_spinnet_is_the_package_dedup_codec[2,3,4]` | pass | 3 passed | exact | PASS |
| m2 `U1_unit_round_trip_and_injective[2,3,4-spinnet]` | pass | 3 passed | exact | PASS |
| remaining m2 spinnet failures (D1 x2, D3 x1) | NotImplementedError from decoder_stats only | 3 x `fenc.decoder_stats.single_flip: plan 002 step 2.5` | -- | PASS (pending) |
| other m2 failures | NotImplementedError of later steps | 12 lsh (step 2.2), 19 twelve (steps 2.3-2.4), 3 decoder_stats; 34 in all, no other exception type | -- | PENDING (not failures) |
| unit tests | all pass | 41 passed (31 earlier + 10 new) | -- | PASS |
| m1 non-slow regression | all pass | 18 passed | -- | PASS |
| n_qubits Lx = 2,3,4 | 8 / 13 / 18 | 8 / 13 / 18 (equal to `DedupCodec.n_qubits`) | exact | PASS |
| key == little-endian int of `DedupCodec.encode(label)`, all labels | 0 mismatches | 0 mismatches over dim 82 / 1727 / 37165; keys distinct; dtypes int64 / complex128, amp exactly 1 | exact | PASS |
| `decode(encode(k)) = k`, overlaps (1.0,) | all k | 0 failures, all three lattices | exact | PASS |
| `accepts` vs package decode, all 2^8 strings, targets None/0/2 | 0 mismatches | 0 / 0 / 0 (accepted 82 / 38 / 20) | exact | PASS |
| `accepts` vs package decode, all 2^13 strings, targets None/0/2 | 0 mismatches | 0 / 0 / 0 (accepted 1727 / 677 / 426) | exact | PASS |
| `accepts` vs package decode, 10^5 random + 37165 codeword 2^18 strings (seed 20261116) | 0 mismatches | 0 / 0 / 0 | exact | PASS |
| extra: exhaustive all 2^18 strings, targets None/0/2 | 0 mismatches | 0 / 0 / 0 (accepted 37165 / 12843 / 8934) | exact | PASS |
| decode rejection reason equals package reason (all 2^8, 2^13, 2^18 sample of 10^5 and 20000 more) | equal | 0 mismatches; reasons seen: flag, sector (never "unknown", as in the package) | exact | PASS |
| `support_count(0), (2)` vs `len(basis.sector(.))` | equal | 38/20, 677/426, 12843/8934 | exact | PASS |
| `accepts` on 2^24 keys (chunks of 2^20) | works | 0.40 s, 12902 accepted at target 0 | -- | PASS |
| lock check (git diff vs `fenc-acceptance-v1`, untracked in acceptance) | empty | empty | -- | PASS |
| vendor `sha256sum -c --quiet SHA256SUMS` | silent | silent, rc 0 | -- | PASS |

## Code review (plan section 4.2)
- Signature conformance: `name`, `Lx`, `n_qubits`, `unit=True`, `basis` (= `ks.model(Lx).basis`, tested identical object), `reasons = ("flag","sector","unknown")` taken from `skqd.codec_dedup.REASONS`; `layout()` = `{"links": {l: l}, "sites": {s: N_l+s}}` as in 4.2; `encode(k)` -> (`int64[1]`, `complex128[1]` = 1); `decode` raises the fenc `Reject` with `str(e)` = package reason (verified equal on every tested string); `accepts` vectorised, chunked by `CHUNK = 1<<20`; `support_count`. `get_codec` caching verified (`is`).
- Wrapping: `DedupCodec` is used both for codewords (`encode`) and `decode`; `accepts` is a sorted-codeword membership test, justified in the docstring and verified here exhaustively at 2x2, 2x3, 2x4 (not only 2x2/2x3 as the unit test does). Equivalence relies on "a string with no flagged vertex is the codeword of its decoded label", which the exhaustive run confirms (no "unknown" occurs at these sizes). Note for later: at a lattice where `unknown` can occur the equivalence still holds by construction, since decode ends with a basis lookup.
- No hard-coded expected numbers in `spinnet.py`. The only literals are `CHUNK = 1<<20` (plan 4.2). The unit test hard-codes 2x2 facts (8 qubits, layout, reasons) that come from the plan.
- No silent exception swallowing: the only `except` converts the package `Reject` to the fenc `Reject` with the reason preserved (`from None` drops the chain, harmless); the constructor raises `AssertionError` if codewords are not injective. Out-of-range keys raise `ValueError` in `decode` (extra strictness, allowed).
- `tests/unit/test_skeleton.py` edit: one line, the stub loop `for name in ("twelve","spinnet","lsh")` narrowed to `("twelve","lsh")`; the `NotImplementedError` check is kept for the two codecs that are still stubs, and spinnet's implemented behaviour is covered by the new `test_codec_spinnet.py`. This is legitimate (the stub claim became false), not a weakening. Verified by `git diff`: no other change.
- Unit tests live under `tests/unit`, not `tests/acceptance`; no tolerance, skip or xfail added.

## Failures
None. Pending (later steps, all `NotImplementedError`): m2 lsh 12 (step 2.2), twelve 19 (steps 2.3-2.4), `decoder_stats.single_flip` 3 incl. spinnet D1[2], D1[3], D3[spinnet] (step 2.5).

## Verdict: PASS
