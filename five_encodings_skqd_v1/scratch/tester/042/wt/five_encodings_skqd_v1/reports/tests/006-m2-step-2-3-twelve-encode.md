# Tester report 006 -- M2 step 2.3, 12-qubit codec `layout` + `encode` (mode step)

- Date: 2026-11-16
- Git commit (HEAD): 373a13b1 (HEAD moved from 8b5fb9f4 during the run, when step 1.5 was committed; the working tree I tested was
  identical either way). Step 2.3 is uncommitted: `src/fenc/codecs/twelve.py` (stub replaced by `TwelveCodec`: `layout`, `encode`),
  new `tests/unit/test_codec_twelve.py`, edited `tests/unit/test_skeleton.py`.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 3.1, 4.2, 5 step 2.3, 7 T5, 8 items 5 and 8; conventions
  `docs/METHODS.md` section 4; research `reports/research/001-ks-encodings-ladder.md` section a
- Mode: step
- Related: `reports/tests/004-m2-step-2-2-lsh-codec.md`, `reports/tests/003-m2-step-2-1-spinnet-codec.md`. Report 005 (step 1.5, ks.py/provenance etc.) belongs to another tester and is not touched.
- Raw numbers: `scratch/tester/twelve_check_006.py` + `twelve_check_006b.py` (negative controls) -> `scratch/tester/twelve_check_006.json`
  (deterministic, no random numbers, no seed); pytest logs `scratch/tester/t006_twelve.txt`, `t006_m2_all.txt`.
- `~/.claude/bin/acceptance-check` does not fit this subfolder (STATUS.md); the lock commands of plan section 9 are used.

## Commands
STUDY = `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1`
```
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
PT="taskset -c 9-17 $STUDY/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe"
graphify update .
$PT -n 4 $STUDY/tests/acceptance/m2/test_codecs.py -k twelve -p no:cacheprovider -v   # 8 passed, 10 failed (NotImplementedError), 10.6 s wall (slow 2x4 T1 included)
$PT -n 4 $STUDY/tests/acceptance/m2/test_codecs.py -k C2 -p no:cacheprovider -q        # 3 passed, 7.6 s
$PT -n 4 $STUDY/tests/unit -p no:cacheprovider -q                                      # 64 passed, 6.6 s
$PT -n 4 $STUDY/tests/acceptance/m2 -p no:cacheprovider -q                             # 31 passed, 16 failed (all NotImplementedError), 13.8 s
$PT -n 4 $STUDY/tests/acceptance/m1 -m "not slow" -p no:cacheprovider -q               # 18 passed, 17.5 s
taskset -c 9-17 python $STUDY/scratch/tester/twelve_check_006.py                       # 2.8 s
taskset -c 9-17 python $STUDY/scratch/tester/twelve_check_006b.py                      # negative controls
cd /home/digimonk/Projects/su2qc-skqd
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                    # empty
(cd $STUDY/vendor/su2qc-encoding-0eb4b72 && sha256sum -c --quiet SHA256SUMS)                                          # silent, rc 0
```

## 1. Test suite
| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| `m2::test_M2_C1_qubit_counts[2,3,4-twelve]` (20/33/46) | pass | 3 passed | exact | PASS |
| `m2::test_M2_C2_layouts[2,3,4]` | pass | 3 passed | exact | PASS |
| `m2::test_M2_T1_twelve_vectors_carry_the_hamiltonian[2-all, 3-150, 4-40 (slow)]` | pass | 3 passed | $10^{-12}$ in the test | PASS |
| `m2::test_M2_T2_twelve_gram_matrix[2,3]` | pass | 2 passed | $10^{-12}$ | PASS |
| unit tests (all, incl. new `test_codec_twelve.py` 5 tests) | green | 64 passed | - | PASS |
| m1 non-slow | green | 18 passed | - | PASS |
| m2 spinnet (C1, S1, U1) and lsh (C1, U1, L1, L2 2x2) | green | all passed (31 passed in m2 in total) | - | PASS |
| m2 remaining failures | only NotImplementedError | 16 failed: 7 in `codecs/base.py` (twelve `decode`/`accepts`/`support_count`: T3 x2, T4 x3, T5 x2 -> step 2.4), 9 in `decoder_stats.single_flip` (D1 x2, D2 x4, D3 x3 -> step 2.5); 0 other errors | - | PENDING (not failures) |
| lock: diff vs `fenc-acceptance-v1`, untracked in `tests/acceptance` | empty | empty, empty | - | PASS |
| vendor `sha256sum -c SHA256SUMS` | OK | silent, rc 0 | - | PASS |

New failures vs report 004: none. 004 had 27 pending (21 in `fenc.codecs.twelve`, 6 in `decoder_stats`); now 16 = 27 - 11, the 11 being exactly the twelve C1/C2/T1/T2 ids. The 3 twelve ids D2 x2 + D3 that used to fail at codec construction now fail one level later in `decoder_stats.single_flip` (step 2.5), giving 9 there (6 old + 3).

`test_skeleton.py` change: the old assertion required `get_codec("twelve", 2)` to raise `NotImplementedError` (stub). Now all three codecs
construct, so the test asserts `get_codec(name, 2).name == name` for all three. **Legitimate**: it is the expected consequence of the step,
the stub assertion was the only thing changed, no tolerance moved; the decoder-stub behaviour is kept under test in
`test_codec_twelve.py::test_decoder_still_a_stub`.

## 2. Independent physics check (2x2, 20 qubits, 82 physical states)
`twelve_check_006.py` builds, on the full $2^{20}$ register, sparse matrices of my own (Kronecker chains, qubit $k$ = bit $k$) from METHODS
section 4 / Paulo Eq. 28: link matrices $\tilde U_{ab}$ on the code $(q_j q_m q_{m'})$, Jordan-Wigner $a_\mu=\prod_{\nu<\mu}Z_\nu\sigma^-_\mu$ with
$\mu=2x+i$, $H_{{\rm hop},\ell}=-\tfrac{\eta_\ell}{2}\sum_{ab}a^\dagger_{x,a}\tilde U_{ab}a_{y,b}+{\rm h.c.}$ with $\eta$ from the CLAUDE.md rules
(own site-index rule $x=x_1L_y+x_2$), plaquette $W+W^\dagger$, $W=\sum U_{ij}(b)U_{jk}(r)U_{lk}(t)^\dagger U_{il}(l)^\dagger$ from the loop
$0\to2\to3\to1\to0$ (links asserted against the lattice), mass $\sum_x(-1)^{x_1+x_2}n_x$, electric $\tfrac34\sum_\ell n_{q_j(\ell)}$.
Only `encode(k)` of the codec is called (no src helper, no `qubit_ops`). $V$ = columns `encode(k)`; the target is the package
Hamiltonian block $H_{\rm pkg}$ (`ks.model(2).terms`). Residual $=\max|H_{\rm qubit}V-VH_{\rm pkg}|$ (entries of a $2^{20}\times82$ sparse matrix).

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| my $8\times8$ link $\tilde U_{ab}$ vs vendored `su2plaq paulo_U` (all 16 entries per $(a,b)$) | 0 | 0.0 | $10^{-14}$ | PASS |
| mass: $H_{\rm mass}V=VH_{\rm pkg}$ | 0 | 0.0 | $10^{-12}$ | PASS |
| electric $E^2$ | 0 | 0.0 | $10^{-12}$ | PASS |
| hopping, links 0,1,2,3 (full JW, all 8 colour/h.c. terms each) | $\le10^{-12}$ | 2.2e-16 each | $10^{-12}$ | PASS |
| plaquette (all 16 index terms + h.c.) | $\le10^{-12}$ | 1.3e-15 | $10^{-12}$ | PASS |
| qubit hopping operators Hermitian | 0 | 0.0 | - | PASS |
| $G^z_x$ on every component of every vector, 4 vertices, 82 states (integer $2G^z$) | exactly 0 | 0 (max $|G^z|=0$) | exact | PASS |
| baryon number $2B=\sum_x n_x-N_s$ from the bits vs label `twoB` (sectors $2B=-4..4$) | 0 mismatch | 0 | exact | PASS |
| one baryon number across all components of one vector | 0 spread | 0 | exact | PASS |
| Gram $V^\dagger V$ (82 states) | $\mathbb1$ | max dev 4.4e-16 | $10^{-12}$ | PASS |

Sensitivity (negative controls, `twelve_check_006b.py`; residual would be $\approx0$ if the check were blind): $\|H_{{\rm hop},0}V\|_\infty=0.707$,
$\|H_{\rm plaq}V\|_\infty=2.0$. Hopping with $\eta\to-\eta$: 1.41; with colour $b\to\bar b$: 0.707; with $\eta\to\eta^*$ (link 0, $\eta=i$): 1.41
(link 1 has $\eta=1$ real: 2e-16, expected); plaquette without the $\dagger$ on $U_t$: 2.0, without on $U_l$: 2.0; a deliberately
sign-corrupted copy of $V$ (flip sign where link-0 bit 1 is set): 0.707. So the 1e-15 residuals are not a null result.

Not done: hopping/plaquette at 2x3 by my own operators (33 qubits cannot be built as matrices; key-level re-implementation would duplicate
`qubit_ops`). 2x3 and 2x4 are covered by the acceptance T1 (150 and 40 sampled columns, all hops and plaquettes), which pass.

## 3. Code review (`src/fenc/codecs/twelve.py`)
| item | finding | verdict |
|---|---|---|
| layout: link $l\to(3l,3l+1,3l+2)=(q_{m'},q_m,q_j)$, modes $3N_l+2s+i$, $N_q=3N_l+2N_s$ | as METHODS section 4 and plan 4.2 | OK |
| basis relation: package $m=-\tfrac12\to$ bit 1, sign $+1$; $m=+\tfrac12\to$ bit 0, sign $-1$; 'out' end $\to q_m$, 'in' end $\to q_{m'}$; nothing stored at $j=0$ ends | implemented exactly (`amp *= -1` when $m_i=0$, key bit set when $m_i=1$) | OK |
| Fock $c=2n_0+n_1$: mode-0 bit $=c\gg1$, mode-1 bit $=c\&1$ | as METHODS | OK |
| $q_j$ bit = flux; vertices touch disjoint qubits; outer product via bitwise OR of keys | correct (Gram identity verified above) | OK |
| return types: `(int64 keys ascending distinct, complex128 amps)`; cache returns fresh arrays (unit test mutates a copy) | as plan 4.2 | OK |
| hard-coded expected numbers | none; amplitudes come from `builder.tensor`; `_TOL=1e-14` is a zero cut on tensor entries (smallest non-zero Clebsch amplitude is $O(10^{-1})$) | OK (minor: a documented cut, not a physics number) |
| silent excepts | no `try`/`except` in the file | OK |
| `decode`/`accepts`/`support_count` | inherited NotImplementedError stubs of `Codec` (step 2.4); `reasons=("code","sector","gauss")` set | OK for 2.3 |
| `get_codec` cached via `lru_cache` | yes | OK |

## Verdict
PASS. All step-2.3 acceptance ids green (C1 x3, C2 x3, T1 x3 incl. slow 2x4, T2 x2), unit 64/64, m1 non-slow 18/18, spinnet/lsh green,
independent 2x2 qubit-level check agrees to $\le1.3\times10^{-15}$ on diagonal, all four hops and the plaquette, $G^z=0$ exactly,
$B$ correct; lock and vendor checks clean. Pending (not failures): 7 twelve decoder ids (step 2.4), 9 `decoder_stats` ids (step 2.5).
