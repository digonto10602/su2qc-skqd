# Tester report 004 -- M2 step 2.2, LSH codec (mode step)

- Date: 2026-11-16
- Git commit (HEAD): 68f8dcf5; step 2.2 is uncommitted: `src/fenc/codecs/lsh.py` (replaces the stub), new `tests/unit/test_codec_lsh.py`, edited `tests/unit/test_skeleton.py` (stub check narrowed to `twelve`)
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 2, 4.2, 5 step 2.2, 7 T4/T6; conventions `docs/METHODS.md` section 6; research `reports/research/001-ks-encodings-ladder.md` section c
- Mode: step
- Related: `reports/tests/003-m2-step-2-1-spinnet-codec.md`, `reports/tests/002-m1-gate-full.md`
- Raw numbers: `scratch/tester/lsh_check_004.py|json` (seed 20261116 + Lx), `scratch/tester/lsh_check_004b.py`
- Note: `~/.claude/bin/next-num reports/tests ...` returned `001-...` (it ignores the existing 001-003); the caller-specified number 004 is used.

## Commands
STUDY = `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1`
```
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
PT="taskset -c 9-17 $STUDY/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe"
graphify update .                                                              # no topology change
$PT -n 4 $STUDY/tests/acceptance/m2/test_codecs.py -k lsh -p no:cacheprovider -v   # 11 passed, 3 failed (NotImplementedError), 13 s (includes the slow 2x3 scan)
$PT -n 4 $STUDY/tests/unit -p no:cacheprovider -q                              # 51 passed, 4.9 s
$PT -n 4 $STUDY/tests/acceptance/m2 -p no:cacheprovider -v                     # 20 passed, 27 failed (all NotImplementedError), 14 s
$PT -n 4 $STUDY/tests/acceptance/m1 -m "not slow" -p no:cacheprovider -q       # 18 passed, 19.5 s
taskset -c 9-17 python $STUDY/scratch/tester/lsh_check_004.py                  # 23 s
taskset -c 9-17 python $STUDY/scratch/tester/lsh_check_004b.py
cd /home/digimonk/Projects/su2qc-skqd
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                    # empty
(cd $STUDY/vendor/su2qc-encoding-0eb4b72 && sha256sum -c --quiet SHA256SUMS)    # silent, rc 0
~/.claude/bin/acceptance-check                                                  # "tests/acceptance/ does not exist" (tool does not fit this subfolder, STATUS.md; plan 002 section 9 lock commands used instead)
```

## Results

### 1. Test suite
| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| `m2::test_M2_C1_qubit_counts[2,3,4-lsh]` | 12 / 24 / 36 qubits | 3 passed | exact | PASS |
| `m2::test_M2_U1_unit_round_trip_and_injective[2,3,4-lsh]` | pass | 3 passed | exact | PASS |
| `m2::test_M2_L1_lsh_quantum_numbers[2,3,4]` | pass | 3 passed | exact | PASS |
| `m2::test_M2_L2_lsh_valid_codes_are_exactly_the_labels_2x2` (82 of $2^{12}$) | pass | passed | exact | PASS |
| `m2::test_M2_L2_lsh_valid_codes_are_exactly_the_labels_2x3` (slow; 1727 of $2^{24}$) | pass | passed | exact | PASS |
| unit tests (all) | green | 51 passed | - | PASS |
| m1 non-slow | green | 18 passed | - | PASS |
| m2 spinnet (C1 x3, S1 x3, U1 x3) | green | 9 passed | - | PASS |
| m2 remaining failures | only NotImplementedError | 27 failed: 21 `fenc.codecs.twelve` (steps 2.3-2.4), 6 `decoder_stats.single_flip` (step 2.5); 0 other errors | - | PENDING (not failures) |
| LSH-related pending ids | decoder_stats | `D2[2-lsh]`, `D2[3-lsh]`, `D3[lsh]` raise NotImplementedError in `decoder_stats.single_flip` | - | PENDING |
| acceptance lock (diff vs `fenc-acceptance-v1`, untracked in `tests/acceptance`) | empty | empty | - | PASS |
| vendor `sha256sum -c SHA256SUMS` | OK | silent, rc 0 | - | PASS |
| `~/.claude/bin/acceptance-check` | n/a | tool targets `tests/acceptance/` at repo root; not applicable here (see STATUS.md) | - | N/A (lock verified by the two git commands) |

### 2. Independent physics check (`scratch/tester/lsh_check_004.py`)
I implemented the METHODS section 6 rules myself: for each site I enumerate all $2^3$ (corner) or $2^6$ (interior) registers, compute $N_L=n_l+n_o(1-n_i)$, $N_R=n_l+n_i(1-n_o)$, $N_1=\ell_{v1}+\ell_{12}$, $N_2=\ell_{12}+\ell_{2v}$, $N_v=\ell_{2v}+\ell_{v1}$, $n=n_i+n_o$, $\iota=[N_v=2]$, and ask which registers reproduce the basis label (link $2j$'s on the site's ends in link-index order, $n_x$, $\iota_x$) with $N_v=N_L$ imposed. The codec's `encode` must be the unique solution on every site.

| check | expected | got (2x2 / 2x3 / 2x4) | tolerance | verdict |
|---|---|---|---|---|
| labels checked (all; 2x4: 3000 seeded without replacement) | - | 82 / 1727 / 3000 | - | - |
| site register equals the unique independent solution | 0 mismatches | 0 / 0 / 0 | exact | PASS |
| solution unique per site (no gauge ambiguity of the code) | 0 non-unique | 0 / 0 / 0 | exact | PASS |
| Abelian Gauss law on physical links: both ends' fluxes equal the link $2j$ | 0 violations | 0 / 0 / 0 | exact | PASS |
| virtual-link law $N_v=N_L$ at interior sites | 0 violations | 0 / 0 / 0 | exact | PASS |
| codewords distinct | = dim | 82 / 1727 / 37165 | exact | PASS |
| layout per site contiguous, METHODS bit order | holds | holds | - | PASS |
| single bit flips of all encoded labels accepted (no sector target) | 0 of $N_q\cdot\dim$ (T6: detection fraction exactly 1) | 0 of 984 / 0 of 41448 / not run | exact | PASS (2x2, 2x3) |
| same, flips of the $2B=0,2$ sector codewords with the sector target | 0 | 0 / 0 | exact | PASS |
| flip rejection reasons (code = index into `reasons` + 1; 1 site, 2 agl_virtual, 3 agl_link) | - | 2x2: site 328, agl_link 656; 2x3: site 12578, agl_virtual 11868, agl_link 17002 | - | info |

2x4 rules-accepted count (own transfer sum: for every assignment of the 10 link fluxes $\in\{0,1\}$ multiply per-site counts of registers with those end fluxes and $N_v=N_L$, weighted by $2B$; my implementation reproduces 82 and 1727 at 2x2, 2x3):

| quantity | expected | got | verdict |
|---|---|---|---|
| rules-accepted strings of $2^{36}$ (site + agl_virtual + agl_link, no label lookup) | 37165 = dim | 37165 | PASS |
| by $2B=-8,\dots,8$ | basis counts | 8, 350, 2869, 8934, 12843, 8934, 2869, 350, 8 (equal to the basis count in every sector) | PASS |
| every one of the 37165 codewords is rules-accepted | True | True (`lsh_check_004b.py`) | PASS |

Since the 37165 distinct codewords are a subset of a rules-accepted set of exactly 37165 strings, rules $\Leftrightarrow$ codewords at 2x4 is **proved** (not only sampled), also sector by sector. The builder's assumption is correct; the same counting argument reproduces the exhaustive 2x2 and 2x3 results.

Random-string test of `accepts` $=$ `rules_accept` $\wedge$ (key is a codeword), plus agreement of the codec's rules with my independent rules:

| lattice | strings | rules-accepted | accepted | codewords | accepts == rules and codeword | rules-accepted non-codewords | codewords not rules-accepted | codec rules == own rules |
|---|---|---|---|---|---|---|---|---|
| 2x2 uniform | 200000 | 3802 | 3802 | 3802 | True | 0 | 0 | True |
| 2x3 uniform | 200000 | 19 | 19 | 19 | True | 0 | 0 | True |
| 2x4 uniform | $10^6$ | 0 | 0 | 0 | True | 0 | 0 | True |
| 2x2 structured (random link fluxes, random valid register per site) | 20000 | 20000 | 20000 | 20000 | True | 0 | 0 | True |
| 2x3 structured | 20000 | 20000 | 20000 | 20000 | True | 0 | 0 | True |
| 2x4 structured | 200000 | 200000 | 200000 | 200000 | True | 0 | 0 | True |

Uniform 2x4 sampling hits no accepted string (acceptance probability $37165/2^{36}=5.4\times10^{-7}$, expected 0.54 in $10^6$), which is why the structured sample (rules-accepted by construction) and the exact count are the real tests at 2x4. Extra checks (`lsh_check_004b.py`): with target $2B\in\{0,2,-2\}$ all 12843 / 8934 / 8934 sector codewords are accepted and `support_count` equals them; a wrong target accepts 0 of the 12843 $2B=0$ codewords; `accepts` on $3\cdot2^{20}+17+37165$ keys equals the concatenation of calls on 777777-key pieces (chunk invariant; 1.6 s for the big call).

### 3. Code review (`src/fenc/codecs/lsh.py`)
- Signatures match plan section 4.2 (`layout`, `encode -> (int64 keys, complex128 amps)`, `decode(key, target_twoB) -> Decoded`/`Reject`, `accepts(keys, target_twoB)`, `support_count(twoB)`); extra `rules_accept`, `classify`. PASS.
- Chunking `CHUNK = 1 << 20` used in `rules_accept` and `classify`. PASS.
- No hard-coded expected numbers; qubit counts derive from the lattice ends (`{2: 3, 3: 6}`); injectivity assertion `AssertionError`. `except KeyError` in `_matter_bits` re-raises `ValueError` with a message (not silent). No bare/silent catching. PASS.
- Vectorised priority (site, then agl_virtual per site in site order, then agl_link, sector, unknown) matches scalar `decode`; confirmed exhaustively over all $2^{12}$ strings by the unit test for targets None/0/2/-2.
- Remark (not a failure): `support_count` returns the basis count rather than a count of accepted strings; this is valid because rules $\Leftrightarrow$ codewords, which I proved at 2x4 above (the docstring says "tested at 2x2, 2x3" only). Rejection-reason `REASONS` order is as in METHODS section 6.

## Verdict
PASS. 0 new failures. Pending (not failures): 21 `twelve` (steps 2.3-2.4) and 6 `decoder_stats.single_flip` (step 2.5; includes `D2[2-lsh]`, `D2[3-lsh]`, `D3[lsh]`). Counts: m2 20 passed / 27 pending; unit 51 passed; m1 non-slow 18 passed. Lock check clean; vendor checksums OK.
