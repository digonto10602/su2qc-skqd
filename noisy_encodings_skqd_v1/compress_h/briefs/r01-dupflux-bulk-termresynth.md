# Brief: round 1, task `dupflux-bulk`, family `termresynth`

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
| `2x3:diag` | `r00-seed-000` | (18, 5, 19) | `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py` |
| `2x3:diag|hop0` | `r00-seed-001` | (144, 119, 165) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop0` | `r00-seed-001` | (126, 114, 146) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop0>hop1` | `r00-seed-001` | (174, 142, 182) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | `r00-seed-001` | (669, 536, 716) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r00-seed-001` | (687, 537, 735) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r00-seed-001` | (1374, 942, 1470) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r00-seed-001` | (859, 610, 899) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r00-seed-001` | (1718, 1220, 1798) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop1` | `r00-seed-001` | (48, 38, 36) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop1>hop2` | `r00-seed-001` | (149, 119, 118) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop2` | `r00-seed-001` | (101, 90, 82) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop2>hop3` | `r00-seed-001` | (220, 189, 184) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop3` | `r00-seed-001` | (123, 109, 102) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop3>hop4` | `r00-seed-001` | (240, 198, 266) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop4` | `r00-seed-001` | (121, 98, 164) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop4>hop5` | `r00-seed-001` | (231, 184, 314) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop5` | `r00-seed-001` | (110, 88, 150) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop5>hop6` | `r00-seed-001` | (158, 127, 186) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop6` | `r00-seed-001` | (48, 39, 36) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop6>diag` | `r00-seed-001` | (66, 40, 55) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:hop6>plaq0` | `r00-seed-001` | (136, 55, 110) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x3:plaq0` | `r00-seed-000` | (88, 55, 74) | `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py` |
| `2x3:plaq0>plaq1` | `r00-seed-000` | (184, 112, 164) | `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py` |
| `2x3:plaq1` | `r00-seed-000` | (96, 57, 90) | `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py` |
| `2x3:plaq1>diag` | `r00-seed-001` | (106, 61, 109) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:diag` | `r00-seed-000` | (28, 5, 26) | `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py` |
| `2x4:diag|hop0` | `r00-seed-001` | (154, 119, 172) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop0` | `r00-seed-001` | (126, 114, 146) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop0>hop1` | `r00-seed-001` | (174, 142, 182) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | `r00-seed-001` | (1079, 808, 1232) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r00-seed-001` | (1107, 809, 1258) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r00-seed-001` | (2214, 1286, 2516) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r00-seed-001` | (1480, 947, 1606) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r00-seed-001` | (2960, 1840, 3212) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop1` | `r00-seed-001` | (48, 38, 36) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop1>hop2` | `r00-seed-001` | (149, 119, 118) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop2` | `r00-seed-001` | (101, 90, 82) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop2>hop3` | `r00-seed-001` | (261, 195, 272) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop3` | `r00-seed-001` | (164, 128, 190) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop3>hop4` | `r00-seed-001` | (281, 208, 354) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop4` | `r00-seed-001` | (121, 98, 164) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop4>hop5` | `r00-seed-001` | (250, 181, 326) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop5` | `r00-seed-001` | (129, 92, 162) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop5>hop6` | `r00-seed-001` | (252, 195, 264) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop6` | `r00-seed-001` | (123, 109, 102) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop6>hop7` | `r00-seed-001` | (240, 198, 266) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop7` | `r00-seed-001` | (121, 98, 164) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop7>hop8` | `r00-seed-001` | (231, 184, 314) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop8` | `r00-seed-001` | (110, 88, 150) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop8>hop9` | `r00-seed-001` | (158, 127, 186) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop9` | `r00-seed-001` | (48, 39, 36) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop9>diag` | `r00-seed-001` | (76, 40, 62) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:hop9>plaq0` | `r00-seed-001` | (136, 55, 110) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:plaq0` | `r00-seed-000` | (88, 55, 74) | `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py` |
| `2x4:plaq0>plaq1` | `r00-seed-001` | (289, 181, 258) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:plaq0>plaq1>plaq2` | `r00-seed-001` | (385, 234, 348) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:plaq1` | `r00-seed-001` | (201, 126, 184) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:plaq1>plaq2` | `r00-seed-001` | (297, 179, 274) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |
| `2x4:plaq2` | `r00-seed-000` | (96, 57, 90) | `compress_h/programs/dupflux-bulk/seed/000-h3-terms.py` |
| `2x4:plaq2>diag` | `r00-seed-001` | (116, 61, 116) | `compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py` |

## 3. Other families (up to 3 valid entries, newest first)

- `r00-seed-001` (seed): c2x4 peephole pass pp2 (merge equal-axis rotations and cancel CX pairs across commuting gates, then CNOT-run resynthesis, then the peephole again), applied to the parent circuit.; keys `2x3:diag` (18, 5, 19), `2x3:hop0` (126, 114, 146), `2x3:hop1` (48, 38, 36), `2x3:hop2` (101, 90, 82), `2x3:hop3` (123, 109, 102), `2x3:hop4` (121, 98, 164), `2x3:hop5` (110, 88, 150), `2x3:hop6` (48, 39, 36), `2x3:plaq0` (88, 55, 74), `2x3:plaq1` (96, 57, 90), `2x3:hop0>hop1` (174, 142, 182), `2x3:hop1>hop2` (149, 119, 118), `2x3:hop2>hop3` (220, 189, 184), `2x3:hop3>hop4` (240, 198, 266), `2x3:hop4>hop5` (231, 184, 314), `2x3:hop5>hop6` (158, 127, 186), `2x3:hop6>plaq0` (136, 55, 110), `2x3:plaq0>plaq1` (184, 112, 164), `2x3:plaq1>diag` (106, 61, 109), `2x3:diag|hop0` (144, 119, 165), `2x3:hop6>diag` (66, 40, 55), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (669, 536, 716), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (859, 610, 899), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (687, 537, 735), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1718, 1220, 1798), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (1374, 942, 1470), `2x4:diag` (28, 5, 26), `2x4:hop0` (126, 114, 146), `2x4:hop1` (48, 38, 36), `2x4:hop2` (101, 90, 82), `2x4:hop3` (164, 128, 190), `2x4:hop4` (121, 98, 164), `2x4:hop5` (129, 92, 162), `2x4:hop6` (123, 109, 102), `2x4:hop7` (121, 98, 164), `2x4:hop8` (110, 88, 150), `2x4:hop9` (48, 39, 36), `2x4:plaq0` (88, 55, 74), `2x4:plaq1` (201, 126, 184), `2x4:plaq2` (96, 57, 90), `2x4:hop0>hop1` (174, 142, 182), `2x4:hop1>hop2` (149, 119, 118), `2x4:hop2>hop3` (261, 195, 272), `2x4:hop3>hop4` (281, 208, 354), `2x4:hop4>hop5` (250, 181, 326), `2x4:hop5>hop6` (252, 195, 264), `2x4:hop6>hop7` (240, 198, 266), `2x4:hop7>hop8` (231, 184, 314), `2x4:hop8>hop9` (158, 127, 186), `2x4:hop9>plaq0` (136, 55, 110), `2x4:plaq0>plaq1` (289, 181, 258), `2x4:plaq1>plaq2` (297, 179, 274), `2x4:plaq2>diag` (116, 61, 116), `2x4:diag|hop0` (154, 119, 172), `2x4:hop9>diag` (76, 40, 62), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (1079, 808, 1232), `2x4:plaq0>plaq1>plaq2` (385, 234, 348), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1480, 947, 1606), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1107, 809, 1258), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (2960, 1840, 3212), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (2214, 1286, 2516)
- `r00-seed-000` (seed): every operator-exact segment is built as the H3 term circuits (src/h_circuits.py builders) concatenated in factor order, with no finishing pass.; keys `2x3:diag` (18, 5, 19), `2x3:hop0` (130, 115, 146), `2x3:hop1` (52, 40, 36), `2x3:hop2` (110, 92, 82), `2x3:hop3` (124, 111, 102), `2x3:hop4` (130, 101, 164), `2x3:hop5` (114, 89, 150), `2x3:hop6` (52, 41, 36), `2x3:plaq0` (88, 55, 74), `2x3:plaq1` (96, 57, 90), `2x3:hop0>hop1` (182, 145, 182), `2x3:hop1>hop2` (162, 123, 118), `2x3:hop2>hop3` (234, 197, 184), `2x3:hop3>hop4` (254, 203, 266), `2x3:hop4>hop5` (244, 188, 314), `2x3:hop5>hop6` (166, 130, 186), `2x3:hop6>plaq0` (140, 55, 110), `2x3:plaq0>plaq1` (184, 112, 164), `2x3:plaq1>diag` (114, 62, 109), `2x3:diag|hop0` (148, 120, 165), `2x3:hop6>diag` (70, 42, 55), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (712, 553, 716), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (914, 626, 899), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (730, 554, 735), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1828, 1252, 1798), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (1460, 973, 1470), `2x4:diag` (28, 5, 26), `2x4:hop0` (130, 115, 146), `2x4:hop1` (52, 40, 36), `2x4:hop2` (110, 92, 82), `2x4:hop3` (168, 129, 190), `2x4:hop4` (130, 101, 164), `2x4:hop5` (134, 95, 162), `2x4:hop6` (124, 111, 102), `2x4:hop7` (130, 101, 164), `2x4:hop8` (114, 89, 150), `2x4:hop9` (52, 41, 36), `2x4:plaq0` (88, 55, 74), `2x4:plaq1` (202, 126, 184), `2x4:plaq2` (96, 57, 90), `2x4:hop0>hop1` (182, 145, 182), `2x4:hop1>hop2` (162, 123, 118), `2x4:hop2>hop3` (278, 202, 272), `2x4:hop3>hop4` (298, 212, 354), `2x4:hop4>hop5` (264, 187, 326), `2x4:hop5>hop6` (258, 200, 264), `2x4:hop6>hop7` (254, 203, 266), `2x4:hop7>hop8` (244, 188, 314), `2x4:hop8>hop9` (166, 130, 186), `2x4:hop9>plaq0` (140, 55, 110), `2x4:plaq0>plaq1` (290, 181, 258), `2x4:plaq1>plaq2` (298, 181, 274), `2x4:plaq2>diag` (124, 62, 116), `2x4:diag|hop0` (158, 120, 172), `2x4:hop9>diag` (80, 42, 62), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (1144, 832, 1232), `2x4:plaq0>plaq1>plaq2` (386, 236, 348), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1558, 972, 1606), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1172, 833, 1258), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (3116, 1889, 3212), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (2344, 1322, 2516)

## 4. Last attempts of family `termresynth` (up to 5)

None.

## 5. Every DISCOVERY: line so far (the proposers' words)

None.

Inputs: spec and archive indexes, sha256 1fafb96e2de974cd927a1ef49008c22632a6380332251568b550bbfbfce99547.
