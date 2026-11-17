# Tester report 017 -- M3 step 3.7, LSH term circuits `T^dagger C_spinnet T` (mode step)

- Date: 2026-11-17
- Git commit: HEAD was dba7ca24 when the run started and moved to 906197f1 (builder B / tester 016, twelve step 3.6b) during it. Step 3.7 files are **uncommitted** on top: modified `src/fenc/terms/lsh.py` (279 lines, sha256 `ea0b9d09...bfe94b4`, mtime 00:50, unchanged during the run), modified `tests/unit/test_skeleton.py`, untracked `tests/unit/test_terms_lsh.py` (sha256 `1e53acec...b507904`). Twelve files and `scratch/builder*/` were not judged.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` sections 3.3, 4.3, 5 step 3.7, 7 T7-T8, 8 item 9; `docs/METHODS.md` sections 3, 6, 8; research `reports/research/001-ks-encodings-ladder.md` section c
- Related reports: 004 (LSH codec), 009 (sim/counts, locked-helper slack note), 013 (spin-network terms, the circuits that are wrapped here), 015/016 (twelve, concurrent, ignored)

## Verdict: PASS

(0 failed, 0 new failures; the only pending acceptance ids are the three `S1` rows of step 3.8, `NotImplementedError`.)

## Commands (from `five_encodings_skqd_v1/`, conda env `coding`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, `taskset -c 9-17` or a subset; `S=$PWD; PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe`; `RC=.../tools/run-capped`)
```
taskset -c 9-17 $PS -n 2 -q <38 absolute ids: every lsh id of m3/test_circuits.py except S1: T1 2x2/2x3/2x4 (30, slow rows included), T2 (2), T3, P1 (3), N1, N3>   # 38 passed in 33.6 s
taskset -c 13-17 $PS -n 2 -q $S/tests/unit/test_terms_lsh.py $S/tests/unit/test_skeleton.py                   # 37 passed
taskset -c 13-17 $PS -n 2 -q $S/tests/unit                                                                      # 241 passed
taskset -c 13-17 $PS -n 2 -q $S/tests/acceptance/m1 -m "not slow"                                               # 18 passed
taskset -c 13-17 $PS -n 2 -q $S/tests/acceptance/m2 -m "not slow"                                               # 43 passed
taskset -c 13-17 $PS -n 2 -q $S/tests/acceptance/m3 -m "not slow" --tb=line                                     # 74 passed, 6 failed (all NotImplementedError "step 3.8")
PER_JOB_MEM=8G  taskset -c 9-17 $RC python scratch/tester/lsh_017_T.py                # (a)   3.7 s
PER_JOB_MEM=8G  taskset -c 9-17 $RC python scratch/tester/lsh_017_terms.py 2,3        # (b)   39 s
PER_JOB_MEM=10G taskset -c 9-17 $RC python scratch/tester/lsh_017_terms.py 4          # (b)   122 s
PER_JOB_MEM=12G taskset -c 9-17 $RC python scratch/tester/lsh_017_terms.py 4 full     # (b)   193 s, ALL 37165 labels, 14 terms
PER_JOB_MEM=6G  taskset -c 13-17 $RC python scratch/tester/lsh_017_neg.py              # (c)
python scratch/tester/lsh_017_phase_raise.py ; python scratch/tester/lsh_017_counts.py # review / counts
(repo root) git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
(repo root) git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                       # empty
(vendor) sha256sum -c SHA256SUMS                                                                                                      # 287 OK, 0 not OK
~/.claude/bin/acceptance-check   # -> "FAIL: tests/acceptance/ does not exist" : the tool does not fit this subfolder (notes/STATUS.md, "Lock tools"); the plan 002 section 9 git commands above are the lock check
```
Raw numbers (all JSON include the commit): `scratch/tester/lsh_017_T.json`, `lsh_017_terms_23.json`, `lsh_017_terms_4.json`, `lsh_017_terms_4_full.json`, `lsh_017_neg.json`, `lsh_017_counts.json`; logs next to them. Seeds: `17_000_000 + 100 Lx + 10 point` (labels, random theta), `17_500_000 + 100 Lx` (controls). Machine: i7-8750H laptop, cores 9-17, no GPU used.

## Results

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| Locked lsh ids: T1 `diag0`, `hop*`, `plaq*` at 2x2 (6), 2x3 (10), 2x4 (14, slow) ; T2 `[2-lsh]`, `[3-lsh]`; T3 `[lsh]`; P1 `[2/3/4-lsh]`; N1 `[lsh]`; N3 `[lsh]` | all pass | 38 passed, 0 failed (33.6 s) | `TOL_EXACT` 1e-10 | PASS |
| Unit tests: `test_terms_lsh.py` + `test_skeleton.py`; whole `tests/unit` | green | 37 passed; 241 passed (includes the concurrent twelve unit tests) | all | PASS |
| acceptance m1 / m2, non-slow | green | 18 passed / 43 passed | all | PASS |
| acceptance m3, non-slow | only S1 pending | 74 passed, 6 failed = `S1` for twelve, spinnet, lsh at 2x2 and 2x3; the 6 failure lines are 2 x `lsh step: ... step 3.8`, 2 x `spinnet step ... step 3.8`, 2 x `twelve step ... step 3.8`; no other error type | n/a | PENDING 6 (no new failure; S1 = step 3.8) |
| `test_skeleton.py` edit legitimate | only stubs that are now implemented removed; nothing weakened | removed: `build_term("lsh", 2, "hop"/"plaq", ...)`, `build_term("lsh", 2, "diag", ...)`, `build_prepare("lsh", 2, 0)` raising `NotImplementedError` (all implemented in 3.7). Kept: `build_step` stubs for all three encodings, `ValueError` for a bad kind, `variant="compressed"` diag raises; the compressed check is **extended** to `lsh` (loop over twelve, spinnet, lsh); the comment line updated. Net: one stub family removed (legitimately), one assertion family added | n/a | PASS |
| (a) transcoder on ALL labels, $T\lvert{\rm lsh\ code}\rangle\lvert0\rangle=+\lvert{\rm spinnet\ code}\rangle\lvert0\rangle$ with phase exactly $+1$; spin-network codes rebuilt from `skqd.codec_dedup.DedupCodec` (not `fenc.codecs.spinnet`), wire of spin qubit $q$ from `T.meta["spin_wire"]` (checked to be a bijection onto spin qubits 0..N-1) | exact keys, $\lvert a-1\rvert\le10^{-12}$ | 2x2: 82 labels, 2x3: 1727, **2x4: all 37165 labels (all twist sectors $2B=-8..8$)**: keys identical, all other wires 0, T injective on the codes; phase error (own classical simulator reading the circuit, rccx phases from `Operator(RCCXGate())`): **0.0** at all three lattices; `fenc.sim.apply`: 1.4e-15, 2.7e-15, 3.7e-15 (slack 7e-16 .. 1.9e-15); one output string per input, clean ancillas; $T^\dagger T=1$ on the codes (keys identical, phase product error 0.0) | 1e-12 | PASS |
| (b) every term at 2x2 and 2x3, ALL labels (82 / 1727, both sectors $B=0$ and $B=1$ included), both points $(g^2,m)=(4,0.75),(2,0.375)$, $\theta=\Delta t$ and a seeded random $\theta$; `fenc.sim.apply` on LSH codes vs `expm_multiply(-i theta H_term) e_b`, **no global phase removed**, leakage and slack included | $\le10^{-10}$ | 2x2 (24 term x point x theta rows): max err 1.15e-14 (diag, $\theta$=1.88); 2x3 (40 rows): max err 1.57e-13 (diag, $\theta$=1.80), every hop and plaquette $\le1.1\times10^{-14}$; max err + slack 1.6e-13; best-global-phase variant same to the digits; max column-norm deviation 1.1e-14 | 1e-10 | PASS |
| (b) 2x4, seeded 1500 random + up to 500 labels active for the term (1500-1994 distinct columns per term), both points, two $\theta$ | $\le10^{-10}$ | 56 rows (14 terms x 2 points x 2 $\theta$): max err 4.9e-14 (diag, $\theta$=2.45), hops $\le1.6\times10^{-14}$, plaquettes $\le1.5\times10^{-14}$; max err + slack 5.0e-14 | 1e-10 | PASS |
| (b) 2x4 ALL 37165 labels, 10 hops + 3 plaquettes + diag, point $(4,0.75)$, $\theta=2.1134$ | $\le10^{-10}$ | max err 6.9e-13 (diag), hops $\le1.3\times10^{-14}$, plaquettes $\le1.5\times10^{-14}$; with slack 6.9e-13 | 1e-10 | PASS |
| (d) no leakage: weight on strings that are not LSH codewords, in another component, or in a dirty ancilla | $\le10^{-10}$ (0 ideal) | **exactly 0.0** in all 134 rows (64 + 56 + 14); 0 output strings off the codeword table in all runs; max simulator slack 1.1e-14 | 1e-10 | PASS |
| (c) negative control: link-copy clear omitted (`_changed_links -> []`), all hops and plaquettes, 2x2/2x3/2x4, $\theta=\Delta t$, $\le$700 labels | $\gg10^{-3}$ | err 0.087-0.343 (2x2), 0.055-0.220 (2x3), 0.041-0.162 (2x4); 27 of 27 terms | 1e-3 | PASS |
| (c) negative control: wrong angle (circuit at $-\theta$, reference at $+\theta$), all 30 terms | $\gg10^{-3}$ | err 0.122-1.99 (2x2), 0.078-1.99 (2x3), 0.057-2.00 (2x4); diag included | 1e-3 | PASS |
| (c) negative control: spin-wire map of the two link ends of corner site 0 exchanged (wrong corner map, gates unchanged) | $\gg10^{-3}$ | every term that touches corner 0 and is built: err 0.061-0.365 (2x2), 0.039-0.234 (2x3), 0.029-0.172 (2x4); the other terms raise `KeyError` in my patch (link absent from the spin map), none is silently fine | 1e-3 | PASS |
| (c) negative control: transcoder phase fix-ups dropped (`_profile -> zeros`) | $\gg10^{-3}$ where an rccx phase matters | err up to 0.485 (2x2), 0.220 (2x3), 0.162 (2x4) for the terms through the corner map; terms with no rccx phase on their sites (diag, hops 3 at 2x2, 2/4/6 at 2x3, ...) stay at 1e-15 as they must | 1e-3 | PASS |
| (c) negative control: corner flux-wire order swapped, last corner gate dropped, two corner gates swapped; interior last gate dropped | numeric error or loud failure | all of them raise `RuntimeError: lsh site map corner/interior: code ... -> ..., expected ...` from `_profile` (the first term built); the few terms that do not use the changed site build and are exact (1e-14), as they must | raise | PASS |
| review 4: `_profile` raises, never silently passes | raise when rccx phases are not a one-qubit diagonal function | each rccx of both maps turned into ccx one at a time, and the interior's final ccx into rccx: 6 of 6 raise `RuntimeError: ... rccx phases are not a one-qubit diagonal function of the output` | raise | PASS |
| `_RCCX_PHASE = {(1,1,0):1,(1,0,1):2,(1,1,1):3}` hard-coded table | equals Qiskit's rccx | $\mathrm{rccx}$ from `Operator`: $\lvert c_1c_2t\rangle=110\to i\lvert111\rangle$ (exp 1), $101\to-\lvert101\rangle$ (exp 2), $111\to -i\lvert110\rangle$ (exp 3), all others phase 1: equal (a model constant, validated by (a) at the phase level) | exact | PASS |
| Counts: $\mathrm{CX}(\text{lsh term})=\mathrm{CX}(\text{spinnet term})+2\,\mathrm{CX}(T_{\rm touched})$ via `fenc.counts.logical`; touched sites and changed links derived in my script from the lattice (diag all sites; hop $x..y$ with link $\ell$; plaq four corners with links b, r, t, l) | identity | holds for all 6 + 10 + 14 = 30 terms (2x2: diag 72 = 8 + 64, hops 118/82/118/82, plaq 130 = 58 + 72; 2x3 diag 168 = 20 + 148, hops 344/82/350/352/466/314/82, plaq 252/252; 2x4 diag 264, hops 344/82/350/1620/466/660/352/466/314/82, plaq 252/374/252); rotation counts equal the spin-network circuit's; builder's `meta["transcoded_sites"]` equals mine | exact | PASS |
| T CX per site type | corner 8, interior 21 | 8 and 21 (2x3 and 2x4) | exact | PASS |
| full-register T CX | 36 / 81 / 126 | 36 (2x2), 81 (2x3), 126 (2x4) = $8N_c+21N_i+N_\ell$ (4+0+4, 4+2+7, 4+4+10 sites/links) | exact | PASS |
| Total CX, one application of every term (info) | -- | lsh 602 / 2662 / 5878 vs spin network 298 / 1756 / 4370 (2x2 / 2x3 / 2x4) | n/a | info |
| Code review 4: gate set | no `unitary`, no mcx with $\ge3$ controls | union over all 30 terms: {x, s, sdg, cx, ccx, rccx, cz, cp, cry, ry, rz, h, p} (+ `z` allowed in `_emit`); no `unitary`, no `mcx`; the `_emit` fallback raises `ValueError` for any other name | exact | PASS |
| Code review 4: wires | $\le62$ | max 37 (2x4 middle plaquette), 31 for the other plaquettes; $T$ alone 12/24/36, no ancilla | 62 | PASS |
| Code review 4: silent excepts / hard-coded expected numbers | none | no `try`/`except` in `lsh.py`; the module computes the site-map validity and the phase profile (`_profile`, `_valid_codes`) and raises `RuntimeError` / `AssertionError` (`_wrap`: a changed link with an end outside the transcoded sites, or a spin qubit not covered) instead of correcting; the only constants are the searched site-map gate lists (validated at first use against the valid codes by `_profile`) and the rccx phase table above | n/a | PASS |
| Lock check (repo root) | prints nothing | both git commands print nothing (twice: after the m3 runs and at the end) | none | PASS |
| Vendor sha256 | all OK | 287 OK, 0 failed | none | PASS |

## Notes (not failures)
- Diagonal-term error grows with $\theta$ (1e-14 at $\theta\approx0.1$, 4.9e-14 at 2.4 on 1500 labels, 6.9e-13 at 2.11 on all 37165 labels, 1.6e-13 at 2x3). Presumably the rounding of the Rz angles and of the reference exponential times $\theta\lvert E_{\rm diag}\rvert$; four orders below tolerance, not a structural error. The diag circuit is the spin-network diag wrapped by the full transcoder on 2x4 (264 CX against 32).
- At 2x4 the transcoder overhead of the diagonal group is 232 of 264 CX (88 %): the diag term transcodes the whole register (116 CX of site maps, no link clears) at both ends. This is the cost that step 3.8 (transcoder once at each end of the step) is meant to remove; it is not a defect of 3.7.
- Negative-control coverage depends on the site type: terms that do not touch corner 0 (resp. any corner at all, the 2x4 middle plaquette) are exact under corner-map damage; this is expected and the table says which are affected. The interior-map damage reached 12 of 14 2x4 terms as a loud `RuntimeError`, never as a wrong number.
- The "phase_fixups_dropped" control shows that the S/Sdg/Z fix-ups and the global phase of T matter for correctness of $T^\dagger C T$ (up to 0.485 error), not only for the cosmetic "+1 exactly".
- Report-013 slip, found while counting: its 2x4 hop list `268, 48, 248, 250, 380, 238, 250, 380, 238, 48` is wrong in positions 3 and 5 (`250, 238` should read `1492, 532` for hop3 and hop5; `fenc.counts.logical` now gives `268, 48, 248, 1492, 380, 532, 250, 380, 238, 48`, sum 3884). The sum 3884 quoted in 013 is right; no code problem.
- `reports/tests/` number: `next-num` returned 001 from this folder (it looks outside the study); the caller's path 017 is used.
