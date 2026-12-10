# Brief: round 4, task `dupflux-bulk`, family `flagflow`

## 1. Specification (verbatim)

# Task `dupflux-bulk` -- specification (rendered by `python scripts/hc_spec.py --task dupflux-bulk`; do not edit)

Encoding: `dupflux`.  Class: operator-exact segments: a contiguous run of the cyclic HPD or HD factor sequence, at most two layers; the circuit must equal the ansatz unitary of the run on EVERY valid state of both sectors (B=0, B=1), for all angles, up to one global phase, and return every ancilla to |0>.

## Contract (plan section 3)

- One file `compress_h/programs/dupflux-bulk/<family>/NNN-<slug>.py`; docstring with exactly one `SUMMARY:` line, one `WHY:` line (the correctness argument in one sentence) and at most 3 `DISCOVERY:` lines; literal constants `FAMILY`, `PARENT` (None, "best" or an archive entry id), `KIND` ("segment" or "pass"), `SEGMENTS` (list of segment aliases), `RULES` (ids of `compress_h/lean_rules.json`); `def build(ctx)` (segment) or `def rewrite(ir, ctx)` (pass).
- Imports only from: `__future__`, `bisect`, `cmath`, `collections`, `dataclasses`, `fractions`, `functools`, `heapq`, `itertools`, `math`, `numpy`, `operator`, `scipy`, `typing`.  Names not allowed: `__import__`, `breakpoint`, `compile`, `eval`, `exec`, `globals`, `input`, `open`, `vars`; no dunder attributes.
- Gate list: `(name, qubits, parameter)` triples.  Two-qubit gates `cx`, `cz`, `cp`, `rzz`; one-qubit gates `x`, `h`, `s`, `sdg`, `p`, `rz`, `ry`, `rx`, `unitary` (`unitary` = a constant 2x2 matrix); `gphase`.  Rotation parameters and their periods: `cp` 2 pi, `gphase` 2 pi, `p` 2 pi, `rx` 4 pi, `ry` 4 pi, `rz` 4 pi, `rzz` 4 pi.
- Wires: at most the H3 register of the case: dupflux 2x3: 20, dupflux 2x4: 28.
- Forbidden: reading exact amplitudes, energies or the H2 angles; measuring; approximations; reordering terms that do not commute.  **A gate list that depends on the value of an angle is rejected (`skeleton`)**: the gate list must be the same at every angle set, 0 and the tiny sets included (Amendment A1.1).

## What `ctx` carries (src/hc_context.py)

      task, encoding, Lx, lattice ('2x3'), case (key), case_index, segment (canonical id), klass ('operator' | 'start'),
      sector (None | 'B0' | 'B1'), signs (tuple), a (start angle or None), angles {label: angle} (tied, plan section 2),
      factors [{'name', 'kind', 'layer', 'theta'}] in order (first acts first), variants, n_wires (= the wire limit of
      plan section 1, the H3 register), n_data;
      term_ir(name, theta)  the H3 term circuit; for an encoding in CONTINUED_ENCODINGS (the spin network) its affine
                            continuation (plan Amendment A1.1): ONE gate list for every angle, the ordinary gate list of
                            the H3 builder with every rotation parameter a_j + b_j theta (law fitted from raw builder
                            outputs at ordinary reference angles and verified at further ones, see fit_law);
                            duplicated flux returns the raw builder output bit for bit;
      term_ir_raw(name, theta)  the raw builder output (diagnostics; a program built on it is rejected, `skeleton`);
      affine_continuation(fn)   the same construction for a program's own synthesis: fn(angles {label: angle}) -> IR,
                            fitted at reference points, verified at further points, returned at this case's angles;
      start_ir()            the H3 start circuit of this case (start-exact cases);
      baseline_ir()         start (if any) + the H3 term circuits of the segment, unfinished;
      parent_ir()           the parent circuit of this case at this angle set: the evaluator's chain of archived programs
                            (segment program, then passes) folded in order, or baseline_ir() when the chain is empty;
      codes                 codeword integer of every basis state (qubit k = bit k);
      valid_codes(twoB)     codewords of the sector (ancillas 0);
      term_matrix(name, twoB)  sector block of the term generator H_gamma (scipy csr; the target of a factor is
                               exp(-i theta H_gamma) on it);
      reachable()           start cases: codewords that can carry amplitude before each factor (manual section 3i);
      c2x4                  read-only handles: proposals, hopframe, linsynth, sparsemux, reach, plaqfactor, peephole
                            (and P, the c2x4 Problem, for dupflux);
      fenc_terms            five_encodings_skqd_v1 fenc.terms (read only).

- `ctx.term_ir(name, theta)` is the circuit under test: for spinnet the **affine continuation** of the H3 term circuit (one gate list for every angle, parameters a_j + b_j theta fitted at 0.37, 0.38, 1.37 and verified at 0.91, -2.3, 1.7, 3.0, -0.05 to 1e-12 modulo the period); for the other encodings the raw builder output bit for bit.  `ctx.term_ir_raw` is the raw builder output, for diagnostics only: a program built on it, or on a direct call of `fenc.terms.build_term` at the actual angle, is rejected with reason `skeleton`.
- `ctx.affine_continuation(fn)`: give it `fn(angles {label: angle}) -> gate list` (your own numerical synthesis); it evaluates fn at reference points, fits affine parameters, verifies them at further points and returns the gate list at the case's angles (a failed verification is a `build_error`).  A family that synthesises numerically has no other way to pass X2 / X3.

## Validity (src/hc_evaluate.py; plan section 2 and Amendment A1)

- Reasons, in this order per case: `gate_set`, `wires`, `skeleton`, `nonaffine`, `inexact`, `coverage` (program level also `ok`, `contract`, `build_error`, `timeout`).
- X1 exactness: error <= 1e-10 (distance after ONE global phase per case and angle set, common to all checked states of both sectors, + norm outside the valid states + certified pruning bound + rounding bound).  Checked states: all valid states at 2x3; at 2x4 500 seeded valid states per sector and 2 seeded superpositions per sector.  Angle sets: 3 seeded random sets (trial: 1), and in full mode the tiny set s_10.
- X2 skeleton: identical gate list at every built set (zero policy `continued`: the X1 sets and the sets x, y, z, 0, x+y, x+y-z, s_k and s_k+x-z for k = 2, 4, 6, 8, 10, 12).
- X3 affine-angle rule: p(x+y) + p(0) - p(x) - p(y), p(x) + p(y) - p(z) - p(x+y-z) and p(s_k) + p(x) - p(z) - p(s_k+x-z) vanish modulo the period to 1e-09; every `unitary` constant.
- X5: weight outside the valid states, reported.  Guard: -ln P0 on `quantinuum_h2_2` and `quantinuum_helios_1` must not rise when n_2q falls (acceptance rule A5).
- Cost key per case (lexicographic): (n_2q, two-qubit depth, n_1q), worst sign pattern, at angle set 0.

## How a proposal is evaluated (Amendment A1.3)

- Proposer calls run `--trial` (X1 at 2x3) and `--counts` (builds and build-only checks at both lattices, no simulation) only; no full mode inside a proposer call.
- After the round, `scripts/hc_round.py` runs the count gate (X1 in full mode only where your key is strictly smaller than the current best of the case), full mode on the light cases, and the heavy queue (one X1 angle set above 300 core-seconds: the 2x4 segments of one layer or more), which is verified at the end of the round; an entry is tentative until then.

## Cases and the round-0 circuit (seed)

From `results/hc/selftest/seed_dupflux-bulk_full.json` (seed `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py`, sha256 `f8d229149aba275e`): cost key, largest X1 error over the sets.

| case | n_2q | 2q depth | n_1q | largest X1 error |
| --- | --- | --- | --- | --- |
| `2x3:diag` | 18 | 5 | 19 | 2.46e-14 |
| `2x3:hop0` | 130 | 115 | 146 | 1.50e-13 |
| `2x3:hop1` | 52 | 40 | 36 | 4.17e-14 |
| `2x3:hop2` | 110 | 92 | 82 | 9.37e-14 |
| `2x3:hop3` | 124 | 111 | 102 | 1.25e-13 |
| `2x3:hop4` | 130 | 101 | 164 | 1.58e-13 |
| `2x3:hop5` | 114 | 89 | 150 | 1.43e-13 |
| `2x3:hop6` | 52 | 41 | 36 | 4.17e-14 |
| `2x3:plaq0` | 88 | 55 | 74 | 8.38e-14 |
| `2x3:plaq1` | 96 | 57 | 90 | 1.02e-13 |
| `2x3:hop0>hop1` | 182 | 145 | 182 | 1.90e-13 |
| `2x3:hop1>hop2` | 162 | 123 | 118 | 1.36e-13 |
| `2x3:hop2>hop3` | 234 | 197 | 184 | 2.16e-13 |
| `2x3:hop3>hop4` | 254 | 203 | 266 | 2.83e-13 |
| `2x3:hop4>hop5` | 244 | 188 | 314 | 3.02e-13 |
| `2x3:hop5>hop6` | 166 | 130 | 186 | 1.85e-13 |
| `2x3:hop6>plaq0` | 140 | 55 | 110 | 1.26e-13 |
| `2x3:plaq0>plaq1` | 184 | 112 | 164 | 1.86e-13 |
| `2x3:plaq1>diag` | 114 | 62 | 109 | 1.23e-13 |
| `2x3:diag|hop0` | 148 | 120 | 165 | 1.72e-13 |
| `2x3:hop6>diag` | 70 | 42 | 55 | 6.45e-14 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | 712 | 553 | 716 | 7.47e-13 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 914 | 626 | 899 | 9.54e-13 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 730 | 554 | 735 | 7.70e-13 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 1828 | 1252 | 1798 | 2.01e-12 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 1460 | 973 | 1470 | 1.74e-12 |
| `2x4:diag` | 28 | 5 | 26 | 3.65e-14 |
| `2x4:hop0` | 130 | 115 | 146 | 3.94e-13 |
| `2x4:hop1` | 52 | 40 | 36 | 1.45e-13 |
| `2x4:hop2` | 110 | 92 | 82 | 2.03e-13 |
| `2x4:hop3` | 168 | 129 | 190 | 1.95e-13 |
| `2x4:hop4` | 130 | 101 | 164 | 2.89e-13 |
| `2x4:hop5` | 134 | 95 | 162 | 2.43e-13 |
| `2x4:hop6` | 124 | 111 | 102 | 3.81e-13 |
| `2x4:hop7` | 130 | 101 | 164 | 2.34e-13 |
| `2x4:hop8` | 114 | 89 | 150 | 2.87e-13 |
| `2x4:hop9` | 52 | 41 | 36 | 1.01e-13 |
| `2x4:plaq0` | 88 | 55 | 74 | 6.99e-13 |
| `2x4:plaq1` | 202 | 126 | 184 | 1.67e-12 |
| `2x4:plaq2` | 96 | 57 | 90 | 6.36e-13 |
| `2x4:hop0>hop1` | 182 | 145 | 182 | 6.71e-13 |
| `2x4:hop1>hop2` | 162 | 123 | 118 | 2.14e-13 |
| `2x4:hop2>hop3` | 278 | 202 | 272 | 4.27e-13 |
| `2x4:hop3>hop4` | 298 | 212 | 354 | 4.16e-13 |
| `2x4:hop4>hop5` | 264 | 187 | 326 | 5.92e-13 |
| `2x4:hop5>hop6` | 258 | 200 | 264 | 5.31e-13 |
| `2x4:hop6>hop7` | 254 | 203 | 266 | 6.77e-13 |
| `2x4:hop7>hop8` | 244 | 188 | 314 | 4.39e-13 |
| `2x4:hop8>hop9` | 166 | 130 | 186 | 5.09e-13 |
| `2x4:hop9>plaq0` | 140 | 55 | 110 | 5.08e-13 |
| `2x4:plaq0>plaq1` | 290 | 181 | 258 | 2.30e-12 |
| `2x4:plaq1>plaq2` | 298 | 181 | 274 | 2.85e-12 |
| `2x4:plaq2>diag` | 124 | 62 | 116 | 6.74e-13 |
| `2x4:diag|hop0` | 158 | 120 | 172 | 2.13e-13 |
| `2x4:hop9>diag` | 80 | 42 | 62 | 1.31e-13 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | 1144 | 832 | 1232 | 2.06e-12 |
| `2x4:plaq0>plaq1>plaq2` | 386 | 236 | 348 | 3.13e-12 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 1558 | 972 | 1606 | 6.18e-12 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 1172 | 833 | 1258 | 2.44e-12 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 3116 | 1889 | 3212 | 1.16e-11 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 2344 | 1322 | 2516 | 4.62e-12 |

After the seed pass `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` (adopted finishing pass of round 0):

| case | n_2q | 2q depth | n_1q |
| --- | --- | --- | --- |
| `2x3:diag` | 18 | 5 | 19 |
| `2x3:hop0` | 126 | 114 | 146 |
| `2x3:hop1` | 48 | 38 | 36 |
| `2x3:hop2` | 101 | 90 | 82 |
| `2x3:hop3` | 123 | 109 | 102 |
| `2x3:hop4` | 121 | 98 | 164 |
| `2x3:hop5` | 110 | 88 | 150 |
| `2x3:hop6` | 48 | 39 | 36 |
| `2x3:plaq0` | 88 | 55 | 74 |
| `2x3:plaq1` | 96 | 57 | 90 |
| `2x3:hop0>hop1` | 174 | 142 | 182 |
| `2x3:hop1>hop2` | 149 | 119 | 118 |
| `2x3:hop2>hop3` | 220 | 189 | 184 |
| `2x3:hop3>hop4` | 240 | 198 | 266 |
| `2x3:hop4>hop5` | 231 | 184 | 314 |
| `2x3:hop5>hop6` | 158 | 127 | 186 |
| `2x3:hop6>plaq0` | 136 | 55 | 110 |
| `2x3:plaq0>plaq1` | 184 | 112 | 164 |
| `2x3:plaq1>diag` | 106 | 61 | 109 |
| `2x3:diag|hop0` | 144 | 119 | 165 |
| `2x3:hop6>diag` | 66 | 40 | 55 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | 669 | 536 | 716 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 859 | 610 | 899 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 687 | 537 | 735 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 1718 | 1220 | 1798 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 1374 | 942 | 1470 |
| `2x4:diag` | 28 | 5 | 26 |
| `2x4:hop0` | 126 | 114 | 146 |
| `2x4:hop1` | 48 | 38 | 36 |
| `2x4:hop2` | 101 | 90 | 82 |
| `2x4:hop3` | 164 | 128 | 190 |
| `2x4:hop4` | 121 | 98 | 164 |
| `2x4:hop5` | 129 | 92 | 162 |
| `2x4:hop6` | 123 | 109 | 102 |
| `2x4:hop7` | 121 | 98 | 164 |
| `2x4:hop8` | 110 | 88 | 150 |
| `2x4:hop9` | 48 | 39 | 36 |
| `2x4:plaq0` | 88 | 55 | 74 |
| `2x4:plaq1` | 201 | 126 | 184 |
| `2x4:plaq2` | 96 | 57 | 90 |
| `2x4:hop0>hop1` | 174 | 142 | 182 |
| `2x4:hop1>hop2` | 149 | 119 | 118 |
| `2x4:hop2>hop3` | 261 | 195 | 272 |
| `2x4:hop3>hop4` | 281 | 208 | 354 |
| `2x4:hop4>hop5` | 250 | 181 | 326 |
| `2x4:hop5>hop6` | 252 | 195 | 264 |
| `2x4:hop6>hop7` | 240 | 198 | 266 |
| `2x4:hop7>hop8` | 231 | 184 | 314 |
| `2x4:hop8>hop9` | 158 | 127 | 186 |
| `2x4:hop9>plaq0` | 136 | 55 | 110 |
| `2x4:plaq0>plaq1` | 289 | 181 | 258 |
| `2x4:plaq1>plaq2` | 297 | 179 | 274 |
| `2x4:plaq2>diag` | 116 | 61 | 116 |
| `2x4:diag|hop0` | 154 | 119 | 172 |
| `2x4:hop9>diag` | 76 | 40 | 62 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | 1079 | 808 | 1232 |
| `2x4:plaq0>plaq1>plaq2` | 385 | 234 | 348 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 1480 | 947 | 1606 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 1107 | 809 | 1258 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 2960 | 1840 | 3212 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 2214 | 1286 | 2516 |

## Commands

```
cd noisy_encodings_skqd_v1
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c <core> python scripts/hc_run_candidate.py compress_h/programs/dupflux-bulk/<family>/NNN-<slug>.py --task dupflux-bulk --trial
... --task dupflux-bulk --counts
```

The seed is `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py`.  Exit code 0 iff the program is valid.

Inputs of this render (sha256): `src/hc_evaluate.py` 57f28a5bc367, `src/hc_units.py` dbf9aa062f24, `src/hc_context.py` 814dda20e3d3, `scripts/hc_spec.py` 6b49af9e0938, `results/hc/selftest/seed_dupflux-bulk_full.json` 4c7b3acdf9f7.

## 2. Parent: the best archived entry of every case

| case | entry | cost key (n_2q, two-qubit depth, n_1q) | program |
|---|---|---|---|
| `2x3:diag` | `r01-diagfold-001` | (14, 5, 15) | `compress_h/programs/dupflux-bulk/diagfold/001-diag-frame-match.py` |
| `2x3:diag|hop0` | `r03-finish-003` | (132, 111, 145) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop0` | `r03-finish-003` | (122, 107, 130) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop0>hop1` | `r03-finish-003` | (170, 135, 161) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | `r03-finish-003` | (641, 507, 611) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r03-finish-003` | (646, 513, 622) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r03-finish-003` | (1290, 891, 1245) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r03-finish-003` | (786, 576, 760) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r03-frameshare-003` | (1561, 1149, 1660) | `compress_h/programs/dupflux-bulk/frameshare/003-layer-seam-carry.py` |
| `2x3:hop1` | `r03-finish-003` | (47, 36, 32) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop1>hop2` | `r03-finish-003` | (146, 113, 107) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop2` | `r03-finish-003` | (99, 87, 75) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop2>hop3` | `r03-finish-003` | (215, 183, 177) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop3` | `r03-finish-003` | (120, 106, 99) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop3>hop4` | `r03-finish-003` | (236, 194, 236) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop4` | `r03-finish-003` | (119, 96, 139) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop4>hop5` | `r03-finish-003` | (228, 180, 265) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop5` | `r03-finish-003` | (109, 86, 127) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop5>hop6` | `r03-finish-003` | (156, 123, 158) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop6` | `r03-finish-003` | (47, 37, 31) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop6>diag` | `r03-finish-003` | (61, 37, 43) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:hop6>plaq0` | `r03-finish-003` | (121, 73, 107) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:plaq0` | `r02-finish-002` | (74, 38, 76) | `compress_h/programs/dupflux-bulk/finish/002-clifford-runs-refuse.py` |
| `2x3:plaq0>plaq1` | `r03-finish-003` | (145, 71, 135) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x3:plaq1` | `r02-finish-002` | (82, 40, 68) | `compress_h/programs/dupflux-bulk/finish/002-clifford-runs-refuse.py` |
| `2x3:plaq1>diag` | `r02-finish-002` | (86, 40, 83) | `compress_h/programs/dupflux-bulk/finish/002-clifford-runs-refuse.py` |
| `2x4:diag` | `r01-diagfold-001` | (24, 5, 22) | `compress_h/programs/dupflux-bulk/diagfold/001-diag-frame-match.py` |
| `2x4:diag|hop0` | `r03-finish-003` | (142, 111, 152) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop0` | `r03-finish-003` | (122, 107, 130) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop0>hop1` | `r03-finish-003` | (170, 135, 161) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | `r03-finish-003` | (1030, 765, 1044) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r03-finish-003` | (1040, 781, 1054) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r03-finish-003` | (2078, 1244, 2109) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r03-finish-003` | (1308, 886, 1334) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r03-frameshare-003` | (2604, 1769, 2966) | `compress_h/programs/dupflux-bulk/frameshare/003-layer-seam-carry.py` |
| `2x4:hop1` | `r03-finish-003` | (47, 36, 32) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop1>hop2` | `r03-finish-003` | (146, 113, 107) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop2` | `r03-finish-003` | (99, 87, 75) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop2>hop3` | `r03-finish-003` | (251, 189, 241) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop3` | `r03-finish-003` | (156, 124, 164) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop3>hop4` | `r03-finish-003` | (273, 202, 303) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop4` | `r03-finish-003` | (119, 96, 139) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop4>hop5` | `r03-finish-003` | (242, 179, 274) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop5` | `r03-finish-003` | (123, 89, 137) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop5>hop6` | `r03-finish-003` | (242, 189, 233) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop6` | `r03-finish-003` | (120, 106, 99) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop6>hop7` | `r03-finish-003` | (236, 194, 237) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop7` | `r03-finish-003` | (119, 96, 140) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop7>hop8` | `r03-finish-003` | (228, 180, 266) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop8` | `r03-finish-003` | (109, 86, 127) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop8>hop9` | `r03-finish-003` | (156, 123, 161) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop9` | `r03-finish-003` | (47, 37, 34) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop9>diag` | `r03-finish-003` | (71, 37, 55) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:hop9>plaq0` | `r03-finish-003` | (121, 64, 110) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:plaq0` | `r02-finish-002` | (74, 38, 76) | `compress_h/programs/dupflux-bulk/finish/002-clifford-runs-refuse.py` |
| `2x4:plaq0>plaq1` | `r03-finish-003` | (205, 87, 220) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:plaq0>plaq1>plaq2` | `r03-finish-003` | (274, 124, 279) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:plaq1` | `r02-finish-002` | (144, 55, 152) | `compress_h/programs/dupflux-bulk/finish/002-clifford-runs-refuse.py` |
| `2x4:plaq1>plaq2` | `r03-finish-003` | (213, 92, 211) | `compress_h/programs/dupflux-bulk/finish/003-phase-region-resynth.py` |
| `2x4:plaq2` | `r02-finish-002` | (82, 39, 68) | `compress_h/programs/dupflux-bulk/finish/002-clifford-runs-refuse.py` |
| `2x4:plaq2>diag` | `r02-finish-002` | (96, 39, 88) | `compress_h/programs/dupflux-bulk/finish/002-clifford-runs-refuse.py` |

## 3. Other families (up to 3 valid entries, newest first)

- `r03-termresynth-003` (termresynth): a pass on the best circuit of each case: every multiplexed-Ry parity walk (a maximal run of cx(c, t) and ry(t) on one target t, extended across gates that avoid t and commute with every later cx of the run, which are moved behind it) is rewritten as the shortest CX walk that visits the same parity masks with the same angles (rotations on equal masks merged) and ends with the same target parity, found by an exact Held-Karp travelling-salesman programme in the Hamming metric (at most 16 distinct masks; skipped when the walk already meets the lower bound), followed by the c2x4 peephole; each case keeps the smaller key of parent and rewrite.; keys `2x3:diag` (14, 5, 15), `2x3:hop0` (122, 107, 130), `2x3:hop1` (47, 36, 32), `2x3:hop2` (97, 85, 75), `2x3:hop3` (120, 106, 99), `2x3:hop4` (119, 96, 139), `2x3:hop5` (109, 86, 127), `2x3:hop6` (47, 37, 31), `2x3:plaq0` (74, 38, 76), `2x3:plaq1` (82, 40, 68), `2x3:hop0>hop1` (170, 135, 161), `2x3:hop1>hop2` (144, 111, 107), `2x3:hop2>hop3` (213, 181, 177), `2x3:hop3>hop4` (236, 194, 236), `2x3:hop4>hop5` (228, 180, 265), `2x3:hop5>hop6` (156, 123, 158), `2x3:hop6>plaq0` (121, 73, 107), `2x3:plaq0>plaq1` (145, 71, 135), `2x3:plaq1>diag` (86, 40, 83), `2x3:diag|hop0` (132, 111, 145), `2x3:hop6>diag` (61, 37, 43), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (639, 505, 611), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (784, 574, 760), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (644, 511, 622), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1557, 1145, 1660), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (1286, 887, 1245), `2x4:diag` (24, 5, 22), `2x4:hop0` (122, 107, 130), `2x4:hop1` (47, 36, 32), `2x4:hop2` (97, 85, 75), `2x4:hop3` (156, 124, 164), `2x4:hop4` (119, 96, 139), `2x4:hop5` (123, 89, 137), `2x4:hop6` (120, 106, 99), `2x4:hop7` (119, 96, 140), `2x4:hop8` (109, 86, 127), `2x4:hop9` (47, 37, 34), `2x4:plaq0` (74, 38, 76), `2x4:plaq1` (144, 55, 152), `2x4:plaq2` (82, 39, 68), `2x4:hop0>hop1` (170, 135, 161), `2x4:hop1>hop2` (144, 111, 107), `2x4:hop2>hop3` (249, 187, 241), `2x4:hop3>hop4` (273, 202, 303), `2x4:hop4>hop5` (242, 179, 274), `2x4:hop5>hop6` (242, 189, 233), `2x4:hop6>hop7` (236, 194, 237), `2x4:hop7>hop8` (228, 180, 266), `2x4:hop8>hop9` (156, 123, 161), `2x4:hop9>plaq0` (121, 64, 110), `2x4:plaq0>plaq1` (205, 87, 220), `2x4:plaq1>plaq2` (213, 92, 211), `2x4:plaq2>diag` (96, 39, 88), `2x4:diag|hop0` (142, 111, 152), `2x4:hop9>diag` (71, 37, 55), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (1028, 764, 1044), `2x4:plaq0>plaq1>plaq2` (274, 124, 279), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1306, 885, 1334), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1038, 780, 1054), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (2600, 1767, 2966), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (2074, 1243, 2109)
- `r03-frameshare-003` (frameshare): two HPD layers, each built as frameshare 002's carried hop run followed by termresynth 002's plaquette group with the diag blocks in its frames (diagfold 003's layer construction, copied verbatim), except that the last closing edge block of every interior vertex in layer 1's plaquette group is pushed by exact pass-through to the end of layer 1, removed there, and handed to layer 2's frameshare carry as a pending raw-frame single-label block, which merges it with the first opening block at that vertex in layer 2's hop run; then pp2.; keys `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1561, 1149, 1660), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (2604, 1769, 2966)
- `r03-finish-003` (finish): a pass on the best circuit of each case that runs the round-2 finish (finish-002: pp2, one-qubit Clifford-run merging and slides, zy-fuse, native2q same-pair fusion, diagonal-pair merge, extended cx cancellation) and frameshare-002's optimal 4-wire CX-block regrouping, then, to a fixed point, gathers every run of cx / p / rz / rzz / cp / cz gates (and ry on wires that are only cx targets, treated in the rx(pi/2) frame) on at most 4 wires across commuting gates and replaces it by a shortest equivalent CNOT + phase circuit (A* over the GF(2) wire map and the set of phase parities already applied: a parity on one wire costs 0, on two wires one rzz, every cx 1), each followed by the round-2 finish again.; keys `2x3:diag` (14, 5, 15), `2x3:hop0` (122, 107, 130), `2x3:hop1` (47, 36, 32), `2x3:hop2` (99, 87, 75), `2x3:hop3` (120, 106, 99), `2x3:hop4` (119, 96, 139), `2x3:hop5` (109, 86, 127), `2x3:hop6` (47, 37, 31), `2x3:plaq0` (74, 38, 76), `2x3:plaq1` (82, 40, 68), `2x3:hop0>hop1` (170, 135, 161), `2x3:hop1>hop2` (146, 113, 107), `2x3:hop2>hop3` (215, 183, 177), `2x3:hop3>hop4` (236, 194, 236), `2x3:hop4>hop5` (228, 180, 265), `2x3:hop5>hop6` (156, 123, 158), `2x3:hop6>plaq0` (121, 73, 107), `2x3:plaq0>plaq1` (145, 71, 135), `2x3:plaq1>diag` (86, 40, 83), `2x3:diag|hop0` (132, 111, 145), `2x3:hop6>diag` (61, 37, 43), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (641, 507, 611), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (786, 576, 760), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (646, 513, 622), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1598, 1130, 1547), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (1290, 891, 1245), `2x4:diag` (24, 5, 22), `2x4:hop0` (122, 107, 130), `2x4:hop1` (47, 36, 32), `2x4:hop2` (99, 87, 75), `2x4:hop3` (156, 124, 164), `2x4:hop4` (119, 96, 139), `2x4:hop5` (123, 89, 137), `2x4:hop6` (120, 106, 99), `2x4:hop7` (119, 96, 140), `2x4:hop8` (109, 86, 127), `2x4:hop9` (47, 37, 34), `2x4:plaq0` (74, 38, 76), `2x4:plaq1` (144, 55, 152), `2x4:plaq2` (82, 39, 68), `2x4:hop0>hop1` (170, 135, 161), `2x4:hop1>hop2` (146, 113, 107), `2x4:hop2>hop3` (251, 189, 241), `2x4:hop3>hop4` (273, 202, 303), `2x4:hop4>hop5` (242, 179, 274), `2x4:hop5>hop6` (242, 189, 233), `2x4:hop6>hop7` (236, 194, 237), `2x4:hop7>hop8` (228, 180, 266), `2x4:hop8>hop9` (156, 123, 161), `2x4:hop9>plaq0` (121, 64, 110), `2x4:plaq0>plaq1` (205, 87, 220), `2x4:plaq1>plaq2` (213, 92, 211), `2x4:plaq2>diag` (96, 39, 88), `2x4:diag|hop0` (142, 111, 152), `2x4:hop9>diag` (71, 37, 55), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (1030, 765, 1044), `2x4:plaq0>plaq1>plaq2` (274, 124, 279), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1308, 886, 1334), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1040, 781, 1054), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (2698, 1786, 2750), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (2078, 1244, 2109)

## 4. Last attempts of family `flagflow` (up to 5)

- `r03-flagflow-003`: valid False, reason `build_error` -- 2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag set0 signs=[]: IndexError: list index out of range /tmp/hc-build-04w74zj7/program.py", line 1016, in rewrite     plan = _plan2(cir)            ^^^^^^^^^^^   File "/tmp/hc-build-04w74zj7/program.py", line 813, in _plan2     
- `r02-flagflow-002`: valid True, reason `ok`
- `r01-flagflow-001`: valid False, reason `timeout` -- build exceeded 6354 s

## 5. Every DISCOVERY: line so far (the proposers' words)

- `r01-diagfold-001` (dupflux-bulk): "the valid codes of duplicated flux span a 13-dim affine space at 2x3 whose only linear constraints are the 7 duplicated-flux equalities; even with don't-cares an interior vertex needs both P and P^iw (P*iw is 1 only on flux 111 with iw=1), so an isolated interior block stays at 5 two-qubit gates, while a corner drops from cx-p-cx (2) to one rzz."
- `r01-diagfold-001` (dupflux-bulk): "the mass block of a vertex (corner parity; interior P, P*iw and iw phases together, but not without the iw phase) commutes on both sectors with every plaquette and every hop that does not end at that vertex, so it can sit inside the last hop at the vertex and reuse that hop's fold (2x3: hop5's tail holds P of vertex 3, the block costs one cp there)."
- `r01-diagfold-001` (dupflux-bulk): "at 2x3 the diag now costs net 2 two-qubit gates in an HPD layer (855 against 853 for the layer without diag, was 859) and 5 in an HD layer (674 against 669, was 687); a fixed-angle pp2 key search over block placement is enough to find this."
- `r01-finish-001` (dupflux-bulk): "after pp2 the only CX-rotation-CX runs on one pair left in duplicated flux are the corner `cx p cx` of the diagonal term (4 per diag); the Gray-code multiplexor walks and the Ry-Margolus gates never repeat a CX pair with only a rotation between, and no control-side (X/Y on c) run exists, so rule F1(i) is worth -4 per diag only where pp2 has not already cancelled those CX against the neighbouring plaquette (0 in the 2x3 HPD layer, -2 in the 2x4 HPD layer)."
- `r01-finish-001` (dupflux-bulk): "fusing before pp2 is worse (2x3 HPD layer 863 vs 859): a CX pair cancelled by pp2 saves 2, a fusion saves 1, so the pass must run after the peephole."
- `r01-flagflow-001` (dupflux-bulk): "every flag chain of the duplicated-flux cb1 hops (2x3: hop0, hop4, hop5; 2x4: hop0, hop3, hop4, hop5, hop7, hop8) holds exactly one uncompute/recompute pair with a CX/X-only middle; taking as shared outer control the AND literal that the middle does not touch cancels both outer halves, and the merged core (4 pi/4 parities, 1 pi/2 parity, the middle's CX) needs 5 CX + 1 CZ, so the pair plus its middle costs 8 instead of 13 two-qubit gates (5 per such hop)."
- `r01-flagflow-001` (dupflux-bulk): "the optimal circuit for the merged core walks the phases on an inner control wire, not on the flag wire t; the walk restricted to t needs 7 (6 CX into t plus the middle's CX)."
- `r01-flagflow-001` (dupflux-bulk): "the other flag pairs have a constant multiplexed Ry on an inner control in the middle; there the outer halves can cancel only with the third literal as outer, which conflicts with the classical pair's choice on the shared AND, and the cores cannot merge, so at most 2 would be saved; not taken."
- `r01-frameshare-001` (dupflux-bulk): "every interior-vertex edge block of duplicated flux acts on the raw all-flux label 111 only, as Ry(+-2pi/3) or Ry(-4pi/3); consecutive blocks at one vertex merge to Ry(k 2pi/3) with k in {0,1,2,3}, and k=3 is the sign -1 on label 111 (a CCZ on the three flux bits, 5 two-qubit gates), e.g. plaq1 close then the next layer's hop0 open at vertex 2."
- `r01-frameshare-001` (dupflux-bulk): "diag, hop2 at vertex 2 and hop3 at vertex 3 (2x3; at 2x4 also hop3 at v3, hop5 at v4, hop6 at v5) commute exactly with every operator on the all-flux label of that vertex, so the carry crosses them; every other term touching a vertex without opening a block there (hop4 at v2, hop5 and plaq0 at v3, ...) does not commute and forces the basis back."
- `r01-termresynth-001` (dupflux-bulk): "in the duplicated-flux plaquette frame every interior corner has its dark state at (x, third, q) = (0, 1, 1) and never occupies (1, 0, 1), so the dark indicator is the 2-literal AND (third XOR x) AND q, and the frame table is Phi = Phi_nd(x) [no corner dark] with Phi_nd a function of the 3 independent x bits only (2x4 plaq1: 1/4, +-1/8, -1/16); dark corners co-occur (2x4 plaq1: 432 / 90 / 12 / 1 of 1183 occupied pairs have 1 / 2 / 3 / 4 dark corners), so the flag must be an OR, not a parity."
- `r01-termresynth-001` (dupflux-bulk): "with one OR'd dark flag the 2x4 plaq1 multiplexor needs 4 controls and a 16-CX walk instead of 7 controls and a 92-CX walk; the flag costs 25 CX per side (4 folds, 4 Margolus, OR tree 3 + 6) plus 1 CX per spare wire; together with the CCZ move below, 2x4 plaq1 goes from 201 to 146 two-qubit gates."
- `r01-termresynth-001` (dupflux-bulk): "a CCZ sign correction in a plaquette frame, (-1)^(p_a (NOT x) third) conjugating the generator, equals flipping the multiplexor target by (NOT x) AND third around the diagonal parity walk, which a relative-phase Toffoli does with 3 CX per side instead of 5."
- `r02-diagfold-002` (dupflux-bulk): "in the termresynth 001 plaquette frame the interior diag block (P, P*iw and iw phases together) commutes with the closing edge block as a whole, so it slides to the frame's middle, where the fold has put P on one flux wire (2x3 plaq1: wire 6 for vertex 0, wire 10 for vertex 1), and costs one two-qubit gate; corners (14,15) and (17,18) are free (the frame's cx(14,15), cx(17,18) hold their parity on wires 15, 18) and corners (0,1), (3,4) stay one rzz: 2x3 plaq1>diag 104 -> 86, 2x4 plaq2>diag 114 -> 96."
- `r02-diagfold-002` (dupflux-bulk): "since the mass blocks commute with every plaquette, in an HPD layer every diag block reaches a plaquette frame and the diag costs 2 (2x3) / 4 (2x4) two-qubit gates intrinsically; with H3 hops the layer is 827 at 2x3 (best 835), 1383 at 2x4 (1440) and the 2x4 two-layer case 2766 (2826), but the 2x3 two-layer case is 1654 = 2 x 827 against the carried 1643: without the coupling-basis carry the layer seam gains nothing."
- `r02-diagfold-002` (dupflux-bulk): "a block of a vertex that no term of the segment touches stays at 5 (interior) or 1 (corner) two-qubit gates, so diag|hop0 gains only 1 (2x3 135, 2x4 145) and hop6>diag / hop9>diag gain nothing (62 / 72); the remaining diag cost at the layer-2 start is therefore set by which terms touch the vertex, not by the frames."
- `r02-finish-002` (dupflux-bulk): "the duplicated-flux circuits carry no Z-relation a known-value pass can use: tracking the full GF(2) span of affine relations among wire values (the 7 / 10 duplicated-flux equalities at the segment ends, carried through x and cx, cut by every non-diagonal gate) simplifies no cx, cz, cp or rzz in any 2x3 case, forward or backward; the flag ancillas of dupflux are the duplicated copies themselves, cleared and refilled inside a term."
- `r02-finish-002` (dupflux-bulk): "the best round-1 circuits hold about 10% removable one-qubit gates (2x3 HPD layer 865 -> 781, HD layer 711 -> 624): x x on Toffoli controls between uncompute and recompute, h p h around Margolus targets (one rx), p h h p (one rz); merging them also exposes cz cz and cx ry x cx pairs on one wire pair, worth 2x3 HD / HPD layer 671 -> 664 / 835 -> 831 and 2x4 1083 -> 1068 / 1440 -> 1424 two-qubit gates (2x4 hop3 and hop5 -4 each)."
- `r02-flagflow-002` (dupflux-bulk): "the round-1 timeout of 001 was its literal selection, a product over 3^(pairs in transitions): 3^12 (3.6 s per build) in one 2x3 or 2x4 layer and 3^24 in a 2x4 two-layer case, which never finishes; the transitions form disjoint paths (one per flag chain), so a dynamic program per path gives the same optimum in milliseconds."
- `r02-flagflow-002` (dupflux-bulk): "on the round-1 best circuits the transition still saves exactly 5 two-qubit gates per cb1 hop (2x3 hop0, hop4, hop5; 2x4 hop0, hop3, hop4, hop5, hop7, hop8): the frameshare carry and the diagfold placement leave the 18-gate AND blocks and their CX-only middles intact."
- `r02-frameshare-002` (dupflux-bulk): "with the edge blocks carried, the 2x3 HD layer diag costs 5 two-qubit gates net (652 against 647 for the hops alone, was 671 - 653 = 18): each interior vertex term on the flux parity P becomes one p on a wire that already holds P in the last hop's unfold (hop4 tail: wire 8 for vertex 2; hop5 tail: wire 12 for vertex 3) and its P xor iw term one rzz(P, iw); corner (3,4)'s parity is free on wire 4, corners (0,1), (14,15), (17,18) stay one rzz each; letting the mask add duplicated-flux copy relations at term seams moved no term further (and lost 2 at 2x4 HPD through ties), so it is not used."
- `r02-frameshare-002` (dupflux-bulk): "pp2's gaussian CX-run resynthesis misses one CNOT per hop in the frame transitions between a hop's sub-rotations (hop1: cx(2,1) cx(2,3) cx(2,5) cx(1,2) cx(1,3) is the 4-CNOT cx(1,3) cx(2,1) cx(2,5) cx(1,2)); optimal 4-wire block synthesis across commuting gates removes 6 per 2x3 hop layer and 7 at 2x4."
- `r02-frameshare-002` (dupflux-bulk): "the three don't-care local states of an interior vertex (one flux bit set, intertwiner 1) do not shorten the 8-CNOT single-label edge block to 4 CNOT into the intertwiner with free one-qubit gates (numerical search over all control-mask sequences, best residual 0.89); choosing a fold frame per carried block gains only 1 CNOT on the 2x3 hop layer."
- `r02-termresynth-002` (dupflux-bulk): "between consecutive duplicated-flux plaquettes, the closing edge block of one and the opening edge block of the next at a shared interior vertex act on the same raw flux label once carried through the frames' fold CX (2x4 plaq0>plaq1 at site 2: Ry(-2pi/3) and Ry(+2pi/3) in different intertwiner bases); they merge into one Ry(4pi/3)-type block (8 two-qubit gates saved per junction) but never cancel, and a free Z/Rz on the intertwiner wire at a frame end (allowed because it does not touch the pivot) cannot make them cancel."
- `r02-termresynth-002` (dupflux-bulk): "adjacent plaquettes do not commute in the truncated encoding (max |[plaq0, plaq1]| = 0.047 at 2x3 and 2x4; plaq0 and plaq2 commute at 2x4), so the group must keep its order; the 2x4 middle plaquette shares 2 of its 4 spare link copies with its neighbours ((15,22) with plaq0, (6,0) with plaq2), and each shared spare saves its restore/clear pair (2 gates)."
- `r02-termresynth-002` (dupflux-bulk): "the CX runs around plaquette boundaries sit 0-3 above the changed-row lower bound on the valid hull (2x4 plaq0>plaq1: 16 CX, bound 13, IDA* optimum 15), so linear re-synthesis gains only 1-2 per boundary; the cp(pi) sign gate in the middle plaquettes' frames maps to a sign on a non-control wire (x10 at 2x4 plaq1), so moving it into the walk costs the same 2 gates."
- `r03-diagfold-003` (dupflux-bulk): "in termresynth 002's junction-merged plaquette group the diag costs 2 (2x3) and 4 (2x4) two-qubit gates, its intrinsic minimum: the corner blocks (0,1), (3,4) become single-wire phases inside plaq0's frame (wires 1 and 4), the far corners inside the last plaquette's frame (2x3 wires 15, 18; 2x4 wires 23, 26), and each interior block one rzz(P, iw) on the wire where the frame's fold holds P; 2x3 plaq0>plaq1 147 -> 149 with the diag, 2x4 plaq0>plaq1>plaq2 279 -> 283."
- `r03-diagfold-003` (dupflux-bulk): "concatenating the two best runs (frameshare 002 hops, operator-exact on their own) with that tail gives the HPD layer 794 at 2x3 (best case 820, assembled level 797) and 1329 at 2x4 (best 1365, level 1337), with -ln P0 1.0552 / 1.7297 and 1.7630 / 2.8863 on H2-2 / Helios-1 (best 1.0893 / 1.7896 and 1.8086 / 2.9683); the seam hop6 -> plaq0 gives only 2 more by pp2 (796 -> 794, 1331 -> 1329): the finished frameshare hops end in no pattern termresynth 002's edge-block merge recognises."
- `r03-finish-003` (dupflux-bulk): "on the round-2 best chains (most end in a pass other than finish-002) the round-2 finish plus frameshare-002's 4-wire CX regrouping alone already gives 2x3 HPD layer 820 -> 814 and the 2x3 two-layer HPD case 1627 -> 1615; the phase-region re-synthesis adds 814 -> 811 and 1615 -> 1598 (2x4: HPD layer 1365 -> 1351, two-layer 2725 -> 2698, hop3 160 -> 156), the largest gains in the cb1 hops (2 per hop) and at the layer seam."
- `r03-finish-003` (dupflux-bulk): "5-wire regions (A* cap 30000) are mixed, not better: 2x3 hop2 97 and HPD layer 808 (4 wires: 99, 811) but hop0 123 and hop4 120 (122, 119), at about 10x the build time (up to 55 s per 2x3 layer), because the greedy gathering closes regions at other places; 4 wires are kept."
- `r03-flagflow-003` (dupflux-bulk): "the round-2 transition matched only untouched 18-gate blocks, so on the best circuits (after finish 002's one-qubit fusion, e.g. p(-pi/4) h h p(pi/4) -> rz(0), and literal X gates slid into the block windows) it found 0-2 of the 6 blocks per cb1 hop; matching the CX skeleton on the flag wire recovers all of them and the 5 two-qubit gates per cb1 hop again: 2x3 hop0/hop4/hop5 -5, HD layer 652 -> 637, HPD layer 820 -> 805, two-layer HPD 1627 -> 1597, HD 1301 -> 1271; 2x4 layers 1044 -> 1014, 1055 -> 1025, 1365 -> 1335, two-layer 2725 -> 2665, 2107 -> 2047."
- `r03-flagflow-003` (dupflux-bulk): "in 2x3 hop5 the classical transition middle holds a constant one-qubit gate on wire 12 right after cx(12,19); it touches neither the flag nor a literal and no later middle gate, so it moves behind the region, which makes the middle CX/X-only and the transition applicable."
- `r03-flagflow-003` (dupflux-bulk): "the second transition of each chain (middle = the constant multiplexed Ry on a literal, 2x3 hop4: Ry on wire 9 controlled by 8, 10, 13) commutes with exactly one outer literal (10 in hop4, 18 in hop5), which saves 2 but forces the shared pair off the outer (9 / 13) that the classical transition needs for its 5; with the X on that literal the cancelled halves leave a non-diagonal (Z - Y)/sqrt2 on the flag between the two cores (11 instead of 8), so one transition per chain stays the optimum of this construction."
- `r03-frameshare-003` (dupflux-bulk): "the last plaquette's closing edge blocks pass every later gate of their layer's tail structurally (2x3: plaq1 at (6,7,8|9) and (10,11,12|13), raw label 111, Ry(-+2pi/3)) and merge with layer 2's first openings (2x3: hop0 at v0, hop2 at v1, across the diag and the non-touching hop0/hop1); the seam saves 27 two-qubit gates at 2x3 (two concatenated diagfold-003 layers + pp2 1588 -> 1561, best 1627) and 54 at 2x4 (2658 -> 2604, best 2725)."
- `r03-frameshare-003` (dupflux-bulk): "inside a layer no hop closing block reaches the plaquettes: the terms that touch a vertex without an edge block and do not commute with its label-111 operator are 2x3 hop4 at v0, hop5 at v1 and 2x4 hop3, hop4 at v0, hop5 at v1, hop7 at v2, hop8 at v3 (plaq0 at v1 and plaq1 at v3 too), so the layer seam is the only carry left for one- and two-layer units."
- `r03-frameshare-003` (dupflux-bulk): "CX-run re-synthesis on the valid affine hull (the 7 duplicated-flux copy equalities, propagated through CX/X and reset at every term seam) gains only 2 on the 2x3 HD layer after frameshare 002's 4-wire regrouping (652 -> 650): the copy relations are spent at hop seams."
- `r03-termresynth-003` (dupflux-bulk): "the c2x4 parity walks in the best duplicated-flux hop and plaquette circuits are already shortest Hamming tours except one: the 12-mask Ry walk on wire 5 of hop2 (bframed_lin, identical at 2x3 and 2x4) uses 16 CX where the exact tour needs 14, so every case containing hop2 drops by 2 two-qubit gates per hop2 (2x3 HPD layer 820 -> 818, 2x4 HPD layer 1365 -> 1363); every other walk (up to 20 masks, hop3/hop6 included) is optimal."
- `r03-termresynth-003` (dupflux-bulk): "conjugating a walk by one control-control CX (cx(a,b) before and after, masks re-expressed in the new coordinates) shortens no walk of up to 16 masks in the best 2x3 hops, so the certificates' walk gap (464 against 440 at 2x3) is not reachable by re-ordering walks or by one linear change of their controls."
- `r03-termresynth-003` (dupflux-bulk): "hop2's two angle multiplexors on wire 4 are 8c Z6 [w5=0][w10=1][w13=0] and 8c Z6 [w5=1][w10=1][w13=0] (8 masks each, complementary in w5; their sum would need 4), but moving the first one with its frame past the chain basis change between them (cx(4,10), cx(13,5), the constant multiplexor on 13 controlled by 4) is wrong by 0.70 on the valid states, so they cannot merge."
- `r01-startreach-001` (dupflux-start): "the dupflux B=1 start is one-hot on 3 qubits (2x3: q2, q13, q16) or 4 (2x4: q2, q13, q17, q27); ry(2a) on the sin-pivot q13, one rzz-form controlled-ry per pair and the parity fan-out q_c2 = 1 xor q_c1 xor q13 prepare it with 3 / 5 two-qubit gates (H3: 4 / 7)."
- `r01-startreach-001` (dupflux-start): "no other c2x4 proposal label (milp variants, framed, bframed, jwc, cb*, cfg, cf2) beats rpkg_lin / cfg_t_lin on any layer-1 term under the reachable block contract at 2x3 (scratch/proposer/r01-startreach/p_labels_2x3.txt); hop6 and plaq1 (2x3) stay at H3."
- `r01-startreach-001` (dupflux-start): "after restriction only 15 two-qubit gates of 2x3 HPD B0 (12 of B1; plus 2 cp of the HD diagonal group seeing 3 pair values) reduce on the structural support, saving 13-21 per case at 2x3 and 14-21 at 2x4 after pp2; a second reduction round after pp2 finds nothing more at 2x3."
- `r02-startreach-002` (dupflux-start): "on the codewords reachable before the layer-1 diagonal group, H_diag is a sum of few parities: 2x3 HD 4 two-wire parities (4 rzz against 16 two-qubit gates after round 1), 2x3 HPD 2 rzz plus one 4-wire parity (7 against 18), 2x4 HD 4 rzz plus one 3-wire parity (7), 2x4 HPD 2 rzz plus two 4-wire parities (12, H3 28); allowing every wire pair as well does not lower these minima."
- `r02-startreach-002` (dupflux-start): "tracking the must-act strings round by round inside a restricted hop saves only on B=1 (2x3 hop4 84 -> 74, hop2 and hop3 46 -> 44) and on B=0 hop0 (14 -> 12); trying every flip bit as multiplexor target, and re-solving every closed CX/rotation walk on the simulated support (control masks reduced modulo the support's parity annihilator), save nothing more."
- `r02-startreach-002` (dupflux-start): "termresynth-002's edge-block merge also works inside start segments on the restricted layer: 8 two-qubit gates per HPD case at 2x3 and 16 at 2x4; turning 2x3 plaq0 into the termresynth plaquette to create one more junction loses (+6 net)."
- `r03-startreach-003` (dupflux-start): "after 002's reduction and pp2 the CNOT frames of the restricted hops still hold removable CX: blocks gathered across commuting gates on 3-7 wires whose structural support spans fewer dimensions than the block has wires, resynthesised to the BFS optimum on that span, save 12 (2x3 B0 HD, 215 -> 203 before the diag) and 18 (2x3 B1 HD, 266 -> 248) two-qubit gates; 10 of the 14 B1 replacements need the backward gather (support after the block)."
- `r03-startreach-003` (dupflux-start): "the diagonal group folds back poorly: in 2x3 B1 HD only 1 of 4 two-wire parities ((10,11), onto wire 8 inside hop5) and in 2x3 B0 HD none reach a single carrier wire before a hop's Y-basis walk blocks the backward track, even with parity switching on the support; but on the end support 7 pairs of one-wire terms are equal (duplicated-flux copies 0~6, 1~3, 4~10, 7~14, 8~11, 12~17, 15~18) and 3 terms have x = 0, so the diag's rz count falls from 20 to 11."
- `r03-startreach-003` (dupflux-start): "at every closed CX/ry walk input of the 2x3 B1 HD circuit all 2^m control labels occur on the structural support, so refitting the multiplexors with don't-care labels saves nothing; the slack left after round 2 is in the CNOT frames, not in the walks."
- `r01-frameshare-001` (spinnet-bulk): "rccx(t2, v, cb) is the identity at t2 = 0 and CX(v->cb).S_v Z_cb at t2 = 1, so a corner-bit uncompute, recoupling and recompute on the same wire needs no flag at all: two uncontrolled CX around a 3-controlled Ry (8 CX as a Gray-code UCRy on the three corner links) replace 34 CX per shared corner."
- `r01-native2q-001` (spinnet-bulk): "the trivial-corner run cz . ry(phi1) . cx . ry(phi2) . cx of the plaquette wrappers (and cx . ry . cx . cz) is exactly ry(phi2) . cz . ry(phi1) on the same pair for every phi1, phi2 (branch frames I and Z on the Y axis): one constant cz instead of three gates, with no use of phi = pi."
- `r01-native2q-001` (spinnet-bulk): "after this pass no same-pair run is left in the 2x3 HPD layer except the 11 hop-frame runs cx(a,b) .. cx(b,a), whose 4x4 blocks have four distinct magic-basis eigenvalues e^{+-i pi/4}, e^{+-3i pi/4} (two nonzero KAK coefficients), so they need two two-qubit gates."
- `r01-native2q-001` (spinnet-bulk): "5 (2x3) / 8 (2x4) of the fused gates per HPD layer are rzz(0) at every angle set: an rccx uncompute meeting the next rccx compute (cx . p(-pi/4) h | h p(pi/4) . cx); a pass that knows these p gates are constants (F7 wrapedit or F1 finish) deletes them outright."
- `r01-termresynth-001` (spinnet-bulk): "the su2qc wrapper is not needed: on the 2x3 plaquettes one Givens rotation per recoupled vertex bit, controlled by the pivot side and two frame bits (the 3-AND of the corner links seen through the fan-out), puts the generator in X_pivot (x) diag(D) form; 2x3 plaq0 105 -> 77 and plaq1 105 -> 86 two-qubit gates, 2x4 plaq0 105 -> 77."
- `r01-termresynth-001` (spinnet-bulk): "the pivot amplitude D has a 53-term minimal Walsh support on the 7 frame control bits (2x3 plaq0), but two AND-flags (not l1 and not l2; l3 and v9) cut it to about 30 terms; one flag alone gains almost nothing, so flags must be searched in pairs."
- `r02-finish-002` (spinnet-bulk): "after frameshare and native2q the constant-0 corner-bit wires of the 2-valent corners are still Gray-code controls of the plaquette pivot multiplexors and AND-controls of the corner-copy rccx; with no knowledge of which parameters are constants, 2x3 plaq0>plaq1 goes 151 -> 139, the 2x3 HPD layer 445 -> 435 and 2x4 plaq2 98 -> 92; 2x4 plaq1 (no 2-valent corner) and every hop keep all their two-qubit gates."
- `r02-finish-002` (spinnet-bulk): "the known-ancilla edits turn rccx(a, b; t) with one control known into cx(a, t) . x(t) . cx(a, t) runs under p phases on t, which the native2q c-diagonal fusion then shrinks to one rzz (2 further gates in 2x3 plaq0>plaq1), so the two steps must alternate to a fixed point."
- `r02-frameshare-002` (spinnet-bulk): "at the shared corner of two consecutive plaquettes both pivot frames rotate the vertex bit under the same 3-AND of the corner links (2x3 plaq0|plaq1: l0 l3 l4 on v9 by -2pi/3 then +2pi/3), so the pair costs one 2-control Ry by 4pi/3 instead of two (-4 two-qubit gates per shared rotating corner); the frames' flag functions differ (r_P = l3 AND (l0 == l4), r_Q = l0 AND (l3 == l4)) only off the pivot-1 half, by NOT l4 AND (l0 XOR l3), which one rccx on a CX-made parity implements with exactly the phase i^(r_Q - r_P) of the replaced pair (5 instead of 6)."
- `r02-frameshare-002` (spinnet-bulk): "the qiskit-form rccx (h, p(pi/4) ... h) is an involution and on a clean target multiplies by i^(a AND b) on compute and (-i)^(a AND b) on uncompute, so flag transitions need no phase correction gates in these junctions."
- `r02-native2q-002` (spinnet-bulk): "rccx(q0,q1;t) and rccx(q1,q0;t) differ only by (-1)^{t (q0 xor q1)}, which is +1 on t = 0 and on t = q0 q1, so the outer control of a compute from a clean flag or of an uncompute to a clean flag is free; choosing the control shared with the neighbouring rccx on the same flag makes uncompute.compute telescope to 4 CX (6 before, 5 with 001's rzz(0)): 2x3 HPD layer 445 -> 438, 2x4 HPD layer 758 -> 746, 2x4 plaq1 160 -> 149, 2x3 hop2>hop3 98 -> 96."
- `r02-native2q-002` (spinnet-bulk): "with the slopes of the affine laws known, 001's rzz(0) gates vanish and the constant one-qubit runs shrink (2x3 HPD layer n_1q 801 -> 669, 2x4 HPD layer 1361 -> 1094) with no two-qubit cost; the nested corner flags t2 of consecutive plaquette corner blocks share their outer control t1 but cannot telescope, because the t1 recompute sits between them."
- `r02-native2q-002` (spinnet-bulk): "the evaluator's noise step (traj_sparse._u1, used for -ln P0) has no s / sdg gate although the spec lists both; a program that emits them fails with ValueError, so emit p(+-pi/2)."
- `r02-termresynth-002` (spinnet-bulk): "in the spin-network pivot frame a plaquette's zero-amplitude ("dark") states are exactly the OR over 3-valent corners of e AND v AND (a == b) (e the outside link, v the recoupled vertex bit, a, b the corner's plaquette links); on the bright states |D| depends only on the fanned-out link bits and the sign on outside links as well (2x4 plaq1: 16 Walsh terms on 5 bits once the dark set is a flag, against 377 terms on the 11 raw bits)."
- `r02-termresynth-002` (spinnet-bulk): "the flag r = e AND (a == b) serves twice: the recoupling is Ry on v controlled by r and the pivot (4 CX instead of an 8-CX 3-control walk) and the dark flag is T = r AND v (3 CX instead of 6); at 2x3 plaq1 the multiplexor needs 12 Walsh terms with N = NOT OR T as control and 15 with T1, T2 directly, and the latter is cheaper overall (65 two-qubit gates)."
- `r02-termresynth-002` (spinnet-bulk): "dark corners co-occur in every combination (2x4 plaq1: all 16 patterns of the four T flags appear), so the flag must be an OR; with only 7 ancillas the 2x4 plaq1 frame can keep at most one r flag alive, and uncomputing r right after T (13 CX per corner and side instead of 14 for the r-free walk) is worth 4 gates there."
- `r03-finish-003` (spinnet-bulk): "the round-2 one-qubit run merging is what makes the X1 simulation heavy: merging h . h on an ancilla between an rccx uncompute and the next compute (or a closing h with a later x) keeps the wire in superposition across the idle stretch; with it the 2x3 two-layer HPD case reached 4.0M simulated support against the parent's 0.39M on 32 columns, and with phase regions of 5-6 wires (which give 2x3 HPD layer 416, plaq1>diag 75) the layer still rose 1.5-4x; without these steps every 2x4 case stays within 0.87-1.07x of the parent (HPD layer 750 -> 750 two-qubit, n_1q 1363 -> 1322) and the 2x3 cases within 1.0x except the HPD layer (1.52x, inside the parent's own 0.95-1.6x prune-alignment spread)."
- `r03-finish-003` (spinnet-bulk): "the evaluator's support depends on where its 32-gate prune points fall: shifting the unchanged 2x3 HPD-layer parent by 4-16 leading gphase(0) gates moves the 32-column peak between 165k and 280k entries, because near-zero amplitudes left by inexact cancellation survive until the next prune; padding free gphase(0) so that matched two-qubit gates keep the parent's index brought a rewritten layer from 275k back to 173k."
- `r03-finish-003` (spinnet-bulk): "the two-qubit gains of the support-safe finish are seam gains only: cx-rotation-cx and same-pair fusion give 2x3 plaq1>diag 85 -> 79, plaq0>plaq1 126 -> 125, HPD layer 427 -> 420, two-layer HPD 854 -> 840, 2x4 plaq2>diag 97 -> 89; no hop loses a two-qubit gate."
- `r03-frameshare-003` (spinnet-bulk): "the closing rotation of hop0 at v9 and the opening rotation of hop3 at v9 (2x3; same pattern at 2x3 v10 and 2x4 v12, v13, v14, v15) multiply to Rz(-pi/2) on v times p(-pi/2) on one link times the two rccx phases i^(f_b) (-i)^(f_a) on every link configuration except the 3-AND, where one extra Ry(-4pi/3) remains: the two 7-gate cones become 4 CX (telescoped flag transition f_a -> f_b on a shared outer control) + one 4-CX walk on (link, flag)."
- `r03-frameshare-003` (spinnet-bulk): "every spin-network hop circuit is block-diagonal, as a full unitary on all inputs, in every wire it does not flip (all links and vertex bits other than its own link and two vertex bits, and its flag ancilla), so vertex-local frame pieces commute through whole hops exactly, not only on the valid states."
- `r03-native2q-003` (spinnet-bulk): "the flag copies of the H3 hop circuits form certified uncompute/compute pairs across hop seams even where a control wire is changed and restored while the flag lives (hop2: cx(4,5) ... cx(4,5)), which a per-wire "untouched" rule misses; a GF(2) sum-over-paths certificate allows the control swap, 2 CX per seam telescope, and the 001 fusion re-run on the shorter list adds more: 2x3 HPD layer 427 -> 417, 2x3 hop2>hop3 98 -> 96, 2x4 hop layer 466 -> 460, 2x4 HPD layer 750 -> 744, 2x4 two-layer HPD 1508 -> 1502."
- `r03-native2q-003` (spinnet-bulk): "the round-2 X1 out-of-memory of native2q-002 is reproduced by one-qubit merges across idle stretches: an h that returns a wire to a basis state cancels against the h that re-opens it 200 gates later, the wire stays in superposition in between, and several such wires multiply the simulator support (2x4 HPD layer, X1 batch 0: parent 3.12M amplitudes in 8.2 s; this pass without run splitting 6.88M, 30.9 s, 0.97 GB peak); splitting runs at idle gaps of more than 6 gates and placing a merged gate at the last gate it replaces gives 3.13M, 8.2 s, 0.67 GB with the same two-qubit count."
- `r03-native2q-003` (spinnet-bulk): "moving whole rccx blocks to close telescoping gaps must be checked against the gates actually crossed in the current list: checking each move against the original gap only let one block jump over a block moved earlier and produced a wrong 2x4 HPD layer of 720 two-qubit gates (distance 1.07 from the parent on 32 basis inputs), while the 2x3 trial stayed exact."
- `r03-termresynth-003` (spinnet-bulk): "the 002 recoupling rotation (Ry on the vertex bit under r AND pivot) need not be closed: ending its Gray walk on {r} leaves v XOR= r, a classical, pivot-free change of the frame that the dark flag absorbs by a negated literal (T = r AND NOT v'), so every rotating corner saves 1 CX per frame side (2 per plaquette) and the Walsh support keeps its size (2x3 plaq1 still 15 terms, 19 walk gates)."
- `r03-termresynth-003` (spinnet-bulk): "the open residual survives the frameshare junction machinery: at a merged shared corner the residual cx of P's inverse rotation stays adjacent and re-fuses (merged corner unchanged at 4), the other corners keep their saving, and with the cx.p.cx -> rzz fusion of the diag (20 -> 14, 32 -> 24) the HPD layers drop to 417 (2x3, was 427) and 741 (2x4, was 750) two-qubit gates."
- `r01-startreach-001` (spinnet-start): "the spin-network B=1 start is one-hot on 3 qubits at 2x3 (sin pivot q10, cos pair q7 / q11 with s1 on q11) and on 4 at 2x4 (sin pivot q13 and q14 with s2, cos pair q10 / q17 with s1); ry(2a) on the pivot, one rzz-form controlled-ry per pair and the parity fan-out prepare it with 3 / 5 two-qubit gates (H3: 4 / 7), the same construction as for duplicated flux."
- `r01-startreach-001` (spinnet-start): "the term graphs of every layer-1 term split into components of at most 9 strings (3 for hops), but the reachable set touches 600-10500 strings from hop7 on at 2x4 (plaq0 4216 / 4739 against 437 / 317 at 2x3); the block synthesis is tried only up to 500 touched strings (larger sets lose to H3 and cost minutes), and given only the touched strings and their submatrix (never the dense sector matrix)."
- `r01-startreach-001` (spinnet-start): "the linsynth (LinRot) restricted synthesis is exactly affine in theta on a fixed gate list (fitted at 0.37 / 1.37, verified at -0.91 and 2.6 to 1e-12), so it is synthesised once per (lattice, sector, prefix, term) and every further build only evaluates the law; trial 2x3 builds 32 core-s, counts at both lattices 433 core-s."
- `r02-startreach-002` (spinnet-start): "restricted to the strings the reachable set touches, the pivot-frame plaquette keeps its Walsh term count but loses frame gates: 2x3 plaq0 67 -> 47 (B0) / 49 (B1); 2x4 plaq0 65 -> 47, plaq1 139 -> 105 / 104 two-qubit gates, against 105 / 175 for the continued H3 terms that round 1 had to keep at 2x4 (more than 500 touched strings); the restricted 2x4 plaq2 frame (64 / 62) passes the frame-transport self-check of the termresynth code yet is wrong by 4e-2 on the reachable set (cause not found), so only a build-time simulation against expm_multiply makes this family safe."
- `r02-startreach-002` (spinnet-start): "the reachable codewords before the diagonal span the whole data space over GF(2) (no linear relation), yet the diagonal is exact there with far fewer Walsh terms than on all valid codes: 2x3 HD ZZ on (0,1), (2,4), (3,6), (5,10) (4 two-qubit gates), 2x3 HPD (1,2), (5,6), (0,3,4,9) (7), 2x4 HD 7 and HPD 12, against 20 / 32 for the H3 diagonal."
- `r03-startreach-003` (spinnet-start): "after the round-2 start pipeline the region values that the structural support carries make many CNOT-phase blocks (relative-phase Toffoli interiors, hop multiplexor walks, cone frames) cheaper once their phase function is refitted on those values only: 2x3 HD B0 / B1 170 / 202 -> 162 / 175 and HPD 285 / 319 -> 277 / 291, 2x4 HD 279 / 325 -> 252 / 290 and HPD 501 / 546 -> 469 / 507 two-qubit gates."
- `r03-startreach-003` (spinnet-start): "the pass pays only when a block's phase is fitted as one affine family in the angles (the span of its values at 8-10 sample points, where all constant frame phases collapse into one direction) instead of spanning every parity separately: per-parity spanning gave 2x3 B1 HD 202 -> 197, the family fit 175; the block's own network with gates deleted, Gray-synth and a TSP parity walk into one wire each win some of the blocks."
- `r03-startreach-003` (spinnet-start): "_tsp_walk of termresynth-002 (copied into startreach-002) can drop a term: a node that has become the rzz anchor of a removed term can itself be removed later, and the terms attached to it are never emitted (seen in a 2x3 B0 HPD region walk, parity 0b111 missing); its plaquette uses are guarded by the build-time simulation, and the region pass uses a copy that never removes an anchor."

Inputs: spec and archive indexes, sha256 d3efb0f3b981a78f217451e44928ab50103d7e752676e0c56169fe946043363b.
