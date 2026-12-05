# Brief: round 2, task `dupflux-bulk`, family `termresynth`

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
| `2x3:diag|hop0` | `r01-diagfold-001` | (136, 116, 161) | `compress_h/programs/dupflux-bulk/diagfold/001-diag-frame-match.py` |
| `2x3:hop0` | `r01-frameshare-001` | (126, 114, 142) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop0>hop1` | `r00-seed-001` | (174, 142, 182) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | `r01-frameshare-001` | (653, 524, 692) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r01-frameshare-001` | (671, 525, 711) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r01-frameshare-001` | (1342, 918, 1422) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r01-frameshare-001` | (835, 591, 865) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r01-frameshare-001` | (1643, 1171, 1690) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop1` | `r00-seed-001` | (48, 38, 36) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop1>hop2` | `r01-frameshare-001` | (148, 118, 114) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop2` | `r01-frameshare-001` | (100, 90, 78) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop2>hop3` | `r00-seed-001` | (220, 189, 184) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop3` | `r00-seed-001` | (123, 109, 102) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop3>hop4` | `r00-seed-001` | (240, 198, 266) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop4` | `r01-frameshare-001` | (121, 97, 160) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop4>hop5` | `r01-frameshare-001` | (231, 183, 310) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x3:hop5` | `r00-seed-001` | (110, 88, 150) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop5>hop6` | `r00-seed-001` | (158, 127, 186) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop6` | `r00-seed-001` | (48, 39, 36) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop6>diag` | `r01-diagfold-001` | (62, 39, 51) | `compress_h/programs/dupflux-bulk/diagfold/001-diag-frame-match.py` |
| `2x3:hop6>plaq0` | `r00-seed-001` | (136, 55, 110) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:plaq0` | `r01-termresynth-001` | (74, 38, 80) | `compress_h/programs/dupflux-bulk/termresynth/001-plaq-orflag.py` |
| `2x3:plaq0>plaq1` | `r01-termresynth-001` | (156, 78, 152) | `compress_h/programs/dupflux-bulk/termresynth/001-plaq-orflag.py` |
| `2x3:plaq1` | `r01-termresynth-001` | (82, 40, 72) | `compress_h/programs/dupflux-bulk/termresynth/001-plaq-orflag.py` |
| `2x3:plaq1>diag` | `r01-finish-001` | (104, 61, 107) | `compress_h/programs/dupflux-bulk/finish/001-zy-fuse.py` |
| `2x4:diag` | `r01-diagfold-001` | (24, 5, 22) | `compress_h/programs/dupflux-bulk/diagfold/001-diag-frame-match.py` |
| `2x4:diag|hop0` | `r01-diagfold-001` | (146, 116, 168) | `compress_h/programs/dupflux-bulk/diagfold/001-diag-frame-match.py` |
| `2x4:hop0` | `r01-frameshare-001` | (126, 114, 142) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop0>hop1` | `r00-seed-001` | (174, 142, 182) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | `r01-frameshare-001` | (1055, 789, 1196) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r01-frameshare-001` | (1083, 790, 1222) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r01-frameshare-001` | (2166, 1259, 2444) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r01-frameshare-001` | (1440, 924, 1550) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r01-frameshare-001` | (2826, 1788, 3020) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop1` | `r00-seed-001` | (48, 38, 36) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop1>hop2` | `r01-frameshare-001` | (148, 118, 114) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop2` | `r01-frameshare-001` | (100, 90, 78) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop2>hop3` | `r00-seed-001` | (261, 195, 272) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop3` | `r00-seed-001` | (164, 128, 190) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop3>hop4` | `r00-seed-001` | (281, 208, 354) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop4` | `r01-frameshare-001` | (121, 97, 160) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop4>hop5` | `r01-frameshare-001` | (250, 179, 318) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop5` | `r01-frameshare-001` | (129, 92, 158) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop5>hop6` | `r01-frameshare-001` | (252, 194, 256) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop6` | `r00-seed-001` | (123, 109, 102) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop6>hop7` | `r00-seed-001` | (240, 198, 266) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop7` | `r01-frameshare-001` | (121, 97, 160) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop7>hop8` | `r01-frameshare-001` | (231, 183, 310) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:hop8` | `r00-seed-001` | (110, 88, 150) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop8>hop9` | `r00-seed-001` | (158, 127, 186) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop9` | `r00-seed-001` | (48, 39, 36) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop9>diag` | `r01-diagfold-001` | (72, 39, 58) | `compress_h/programs/dupflux-bulk/diagfold/001-diag-frame-match.py` |
| `2x4:hop9>plaq0` | `r00-seed-001` | (136, 55, 110) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:plaq0` | `r01-termresynth-001` | (74, 38, 80) | `compress_h/programs/dupflux-bulk/termresynth/001-plaq-orflag.py` |
| `2x4:plaq0>plaq1` | `r01-frameshare-001` | (281, 176, 248) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:plaq0>plaq1>plaq2` | `r01-termresynth-001` | (302, 131, 326) | `compress_h/programs/dupflux-bulk/termresynth/001-plaq-orflag.py` |
| `2x4:plaq1` | `r01-termresynth-001` | (146, 57, 174) | `compress_h/programs/dupflux-bulk/termresynth/001-plaq-orflag.py` |
| `2x4:plaq1>plaq2` | `r01-frameshare-001` | (289, 175, 264) | `compress_h/programs/dupflux-bulk/frameshare/001-basis-carry.py` |
| `2x4:plaq2` | `r01-termresynth-001` | (82, 39, 72) | `compress_h/programs/dupflux-bulk/termresynth/001-plaq-orflag.py` |
| `2x4:plaq2>diag` | `r01-diagfold-001` | (114, 60, 114) | `compress_h/programs/dupflux-bulk/diagfold/001-diag-frame-match.py` |

## 3. Other families (up to 3 valid entries, newest first)

- `r01-frameshare-001` (frameshare): carry the interior-vertex coupling basis: the closing edge block of a term (constant single-label multiplexed Ry on the intertwiner wire, controlled by the vertex's three flux bits) is carried past every later term that commutes with it exactly and merged with the next opening block at that vertex into one block (8 CX; 5 two-qubit gates when the product is -1 on the label; nothing when it is +1); blocks are placed in the folded or the raw flux frame per term kind (4 placements), each finished with pp2, and the lowest (n_2q, 2q depth, n_1q) wins.; keys `2x3:diag` (18, 5, 19), `2x3:hop0` (126, 114, 142), `2x3:hop1` (48, 38, 36), `2x3:hop2` (100, 90, 78), `2x3:hop3` (123, 109, 102), `2x3:hop4` (121, 97, 160), `2x3:hop5` (110, 88, 150), `2x3:hop6` (48, 39, 36), `2x3:plaq0` (88, 55, 74), `2x3:plaq1` (96, 57, 90), `2x3:hop0>hop1` (174, 142, 182), `2x3:hop1>hop2` (148, 118, 114), `2x3:hop2>hop3` (220, 189, 184), `2x3:hop3>hop4` (240, 198, 266), `2x3:hop4>hop5` (231, 183, 310), `2x3:hop5>hop6` (158, 127, 186), `2x3:hop6>plaq0` (136, 55, 110), `2x3:plaq0>plaq1` (176, 105, 154), `2x3:plaq1>diag` (106, 61, 109), `2x3:diag|hop0` (144, 119, 161), `2x3:hop6>diag` (66, 40, 55), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (653, 524, 692), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (835, 591, 865), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (671, 525, 711), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1643, 1171, 1690), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (1342, 918, 1422), `2x4:diag` (28, 5, 26), `2x4:hop0` (126, 114, 142), `2x4:hop1` (48, 38, 36), `2x4:hop2` (100, 90, 78), `2x4:hop3` (164, 128, 190), `2x4:hop4` (121, 97, 160), `2x4:hop5` (129, 92, 158), `2x4:hop6` (123, 109, 102), `2x4:hop7` (121, 97, 160), `2x4:hop8` (110, 88, 150), `2x4:hop9` (48, 39, 36), `2x4:plaq0` (88, 55, 74), `2x4:plaq1` (201, 126, 184), `2x4:plaq2` (96, 57, 90), `2x4:hop0>hop1` (174, 142, 182), `2x4:hop1>hop2` (148, 118, 114), `2x4:hop2>hop3` (261, 195, 272), `2x4:hop3>hop4` (281, 208, 354), `2x4:hop4>hop5` (250, 179, 318), `2x4:hop5>hop6` (252, 194, 256), `2x4:hop6>hop7` (240, 198, 266), `2x4:hop7>hop8` (231, 183, 310), `2x4:hop8>hop9` (158, 127, 186), `2x4:hop9>plaq0` (136, 55, 110), `2x4:plaq0>plaq1` (281, 176, 248), `2x4:plaq1>plaq2` (289, 175, 264), `2x4:plaq2>diag` (116, 61, 116), `2x4:diag|hop0` (154, 119, 168), `2x4:hop9>diag` (76, 40, 62), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (1055, 789, 1196), `2x4:plaq0>plaq1>plaq2` (369, 225, 328), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1440, 924, 1550), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1083, 790, 1222), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (2826, 1788, 3020), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (2166, 1259, 2444)
- `r01-finish-001` (finish): pp2 peephole, then every pair CX(c,t) ... CX(c,t) whose middle holds only Z-type (rz/p) or only Y-type (ry) rotations on t plus gates that avoid t and are diagonal on c becomes one rzz(c,t) (Y-type: dressed by rx(+-pi/2) on t), repeated with pp2 to a fixed point.; keys `2x3:diag` (14, 5, 15), `2x3:hop0` (126, 114, 146), `2x3:hop1` (48, 38, 36), `2x3:hop2` (101, 90, 82), `2x3:hop3` (123, 109, 102), `2x3:hop4` (121, 98, 164), `2x3:hop5` (110, 88, 150), `2x3:hop6` (48, 39, 36), `2x3:plaq0` (88, 55, 74), `2x3:plaq1` (96, 57, 90), `2x3:hop0>hop1` (174, 142, 182), `2x3:hop1>hop2` (149, 119, 118), `2x3:hop2>hop3` (220, 189, 184), `2x3:hop3>hop4` (240, 198, 266), `2x3:hop4>hop5` (231, 184, 314), `2x3:hop5>hop6` (158, 127, 186), `2x3:hop6>plaq0` (136, 55, 110), `2x3:plaq0>plaq1` (184, 112, 164), `2x3:plaq1>diag` (104, 61, 107), `2x3:diag|hop0` (136, 116, 161), `2x3:hop6>diag` (62, 39, 51), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (669, 536, 716), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (855, 610, 899), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (674, 541, 732), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1710, 1220, 1798), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (1347, 945, 1465), `2x4:diag` (24, 5, 22), `2x4:hop0` (126, 114, 146), `2x4:hop1` (48, 38, 36), `2x4:hop2` (101, 90, 82), `2x4:hop3` (164, 128, 190), `2x4:hop4` (121, 98, 164), `2x4:hop5` (129, 92, 162), `2x4:hop6` (123, 109, 102), `2x4:hop7` (121, 98, 164), `2x4:hop8` (110, 88, 150), `2x4:hop9` (48, 39, 36), `2x4:plaq0` (88, 55, 74), `2x4:plaq1` (201, 126, 184), `2x4:plaq2` (96, 57, 90), `2x4:hop0>hop1` (174, 142, 182), `2x4:hop1>hop2` (149, 119, 118), `2x4:hop2>hop3` (261, 195, 272), `2x4:hop3>hop4` (281, 208, 354), `2x4:hop4>hop5` (250, 181, 326), `2x4:hop5>hop6` (252, 195, 264), `2x4:hop6>hop7` (240, 198, 266), `2x4:hop7>hop8` (231, 184, 314), `2x4:hop8>hop9` (158, 127, 186), `2x4:hop9>plaq0` (136, 55, 110), `2x4:plaq0>plaq1` (289, 181, 258), `2x4:plaq1>plaq2` (297, 179, 274), `2x4:plaq2>diag` (114, 60, 114), `2x4:diag|hop0` (146, 116, 168), `2x4:hop9>diag` (72, 39, 58), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (1079, 808, 1232), `2x4:plaq0>plaq1>plaq2` (385, 234, 348), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1468, 950, 1606), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1086, 818, 1255), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (2936, 1845, 3212), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (2171, 1299, 2511)
- `r01-diagfold-001` (diagfold): the diag factor becomes one diagonal block per vertex (corner: phase on the parity of its two flux bits; interior: phases on the flux parity P, on P*iw and on iw) plus single-wire phases, all solved once from the diag generator on the valid codes of both sectors; a block may leave the diag across every whole term whose generator commutes with it on both sectors and then enter the tail (head) gates of the next term that commute with it on the whole register; a corner block is one rzz or a cx-p-cx and an interior block a two-CX fold onto any duplicated-flux copy of its wires; position and form of every block are chosen by coordinate descent on the pp2-finished key at fixed reference angles, and the plain H3 circuit is kept unless beaten.; keys `2x3:diag` (14, 5, 15), `2x3:hop0>hop1` (174, 142, 182), `2x3:hop1>hop2` (149, 119, 118), `2x3:hop2>hop3` (220, 189, 184), `2x3:hop3>hop4` (240, 198, 266), `2x3:hop4>hop5` (231, 184, 314), `2x3:hop5>hop6` (158, 127, 186), `2x3:hop6>plaq0` (136, 55, 110), `2x3:plaq0>plaq1` (184, 112, 164), `2x3:plaq1>diag` (104, 60, 107), `2x3:diag|hop0` (136, 116, 161), `2x3:hop6>diag` (62, 39, 51), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (855, 610, 899), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (674, 541, 732), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1710, 1220, 1798), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (1347, 945, 1465), `2x4:diag` (24, 5, 22), `2x4:hop0>hop1` (174, 142, 182), `2x4:hop1>hop2` (149, 119, 118), `2x4:hop2>hop3` (261, 195, 272), `2x4:hop3>hop4` (281, 208, 354), `2x4:hop4>hop5` (250, 181, 326), `2x4:hop5>hop6` (252, 195, 264), `2x4:hop6>hop7` (240, 198, 266), `2x4:hop7>hop8` (231, 184, 314), `2x4:hop8>hop9` (158, 127, 186), `2x4:hop9>plaq0` (136, 55, 110), `2x4:plaq0>plaq1` (289, 181, 258), `2x4:plaq1>plaq2` (297, 179, 274), `2x4:plaq2>diag` (114, 60, 114), `2x4:diag|hop0` (146, 116, 168), `2x4:hop9>diag` (72, 39, 58), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1468, 950, 1606), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1086, 818, 1255), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (2936, 1845, 3212), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (2171, 1299, 2511)

## 4. Last attempts of family `termresynth` (up to 5)

- `r01-termresynth-001`: valid True, reason `ok`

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
- `r01-startreach-001` (dupflux-start): "the dupflux B=1 start is one-hot on 3 qubits (2x3: q2, q13, q16) or 4 (2x4: q2, q13, q17, q27); ry(2a) on the sin-pivot q13, one rzz-form controlled-ry per pair and the parity fan-out q_c2 = 1 xor q_c1 xor q13 prepare it with 3 / 5 two-qubit gates (H3: 4 / 7)."
- `r01-startreach-001` (dupflux-start): "no other c2x4 proposal label (milp variants, framed, bframed, jwc, cb*, cfg, cf2) beats rpkg_lin / cfg_t_lin on any layer-1 term under the reachable block contract at 2x3 (scratch/proposer/r01-startreach/p_labels_2x3.txt); hop6 and plaq1 (2x3) stay at H3."
- `r01-startreach-001` (dupflux-start): "after restriction only 15 two-qubit gates of 2x3 HPD B0 (12 of B1; plus 2 cp of the HD diagonal group seeing 3 pair values) reduce on the structural support, saving 13-21 per case at 2x3 and 14-21 at 2x4 after pp2; a second reduction round after pp2 finds nothing more at 2x3."
- `r01-frameshare-001` (spinnet-bulk): "rccx(t2, v, cb) is the identity at t2 = 0 and CX(v->cb).S_v Z_cb at t2 = 1, so a corner-bit uncompute, recoupling and recompute on the same wire needs no flag at all: two uncontrolled CX around a 3-controlled Ry (8 CX as a Gray-code UCRy on the three corner links) replace 34 CX per shared corner."
- `r01-native2q-001` (spinnet-bulk): "the trivial-corner run cz . ry(phi1) . cx . ry(phi2) . cx of the plaquette wrappers (and cx . ry . cx . cz) is exactly ry(phi2) . cz . ry(phi1) on the same pair for every phi1, phi2 (branch frames I and Z on the Y axis): one constant cz instead of three gates, with no use of phi = pi."
- `r01-native2q-001` (spinnet-bulk): "after this pass no same-pair run is left in the 2x3 HPD layer except the 11 hop-frame runs cx(a,b) .. cx(b,a), whose 4x4 blocks have four distinct magic-basis eigenvalues e^{+-i pi/4}, e^{+-3i pi/4} (two nonzero KAK coefficients), so they need two two-qubit gates."
- `r01-native2q-001` (spinnet-bulk): "5 (2x3) / 8 (2x4) of the fused gates per HPD layer are rzz(0) at every angle set: an rccx uncompute meeting the next rccx compute (cx . p(-pi/4) h | h p(pi/4) . cx); a pass that knows these p gates are constants (F7 wrapedit or F1 finish) deletes them outright."
- `r01-termresynth-001` (spinnet-bulk): "the su2qc wrapper is not needed: on the 2x3 plaquettes one Givens rotation per recoupled vertex bit, controlled by the pivot side and two frame bits (the 3-AND of the corner links seen through the fan-out), puts the generator in X_pivot (x) diag(D) form; 2x3 plaq0 105 -> 77 and plaq1 105 -> 86 two-qubit gates, 2x4 plaq0 105 -> 77."
- `r01-termresynth-001` (spinnet-bulk): "the pivot amplitude D has a 53-term minimal Walsh support on the 7 frame control bits (2x3 plaq0), but two AND-flags (not l1 and not l2; l3 and v9) cut it to about 30 terms; one flag alone gains almost nothing, so flags must be searched in pairs."
- `r01-startreach-001` (spinnet-start): "the spin-network B=1 start is one-hot on 3 qubits at 2x3 (sin pivot q10, cos pair q7 / q11 with s1 on q11) and on 4 at 2x4 (sin pivot q13 and q14 with s2, cos pair q10 / q17 with s1); ry(2a) on the pivot, one rzz-form controlled-ry per pair and the parity fan-out prepare it with 3 / 5 two-qubit gates (H3: 4 / 7), the same construction as for duplicated flux."
- `r01-startreach-001` (spinnet-start): "the term graphs of every layer-1 term split into components of at most 9 strings (3 for hops), but the reachable set touches 600-10500 strings from hop7 on at 2x4 (plaq0 4216 / 4739 against 437 / 317 at 2x3); the block synthesis is tried only up to 500 touched strings (larger sets lose to H3 and cost minutes), and given only the touched strings and their submatrix (never the dense sector matrix)."
- `r01-startreach-001` (spinnet-start): "the linsynth (LinRot) restricted synthesis is exactly affine in theta on a fixed gate list (fitted at 0.37 / 1.37, verified at -0.91 and 2.6 to 1e-12), so it is synthesised once per (lattice, sector, prefix, term) and every further build only evaluates the law; trial 2x3 builds 32 core-s, counts at both lattices 433 core-s."

Inputs: spec and archive indexes, sha256 d1696009ab74fbba350b87888e6588be6ff845de9f8f64d482b1b9ef29b6ff00.
