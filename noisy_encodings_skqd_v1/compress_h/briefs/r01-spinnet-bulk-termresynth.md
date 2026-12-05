# Brief: round 1, task `spinnet-bulk`, family `termresynth`

## 1. Specification (verbatim)

# Task `spinnet-bulk` -- specification (rendered by `python scripts/hc_spec.py --task spinnet-bulk`; do not edit)

Encoding: `spinnet`.  Class: operator-exact segments: a contiguous run of the cyclic HPD or HD factor sequence, at most two layers; the circuit must equal the ansatz unitary of the run on EVERY valid state of both sectors (B=0, B=1), for all angles, up to one global phase, and return every ancilla to |0>.

## Contract (plan section 3)

- One file `compress_h/programs/spinnet-bulk/<family>/NNN-<slug>.py`; docstring with exactly one `SUMMARY:` line, one `WHY:` line (the correctness argument in one sentence) and at most 3 `DISCOVERY:` lines; literal constants `FAMILY`, `PARENT` (None, "best" or an archive entry id), `KIND` ("segment" or "pass"), `SEGMENTS` (list of segment aliases), `RULES` (ids of `compress_h/lean_rules.json`); `def build(ctx)` (segment) or `def rewrite(ir, ctx)` (pass).
- Imports only from: `__future__`, `bisect`, `cmath`, `collections`, `dataclasses`, `fractions`, `functools`, `heapq`, `itertools`, `math`, `numpy`, `operator`, `scipy`, `typing`.  Names not allowed: `__import__`, `breakpoint`, `compile`, `eval`, `exec`, `globals`, `input`, `open`, `vars`; no dunder attributes.
- Gate list: `(name, qubits, parameter)` triples.  Two-qubit gates `cx`, `cz`, `cp`, `rzz`; one-qubit gates `x`, `h`, `s`, `sdg`, `p`, `rz`, `ry`, `rx`, `unitary` (`unitary` = a constant 2x2 matrix); `gphase`.  Rotation parameters and their periods: `cp` 2 pi, `gphase` 2 pi, `p` 2 pi, `rx` 4 pi, `ry` 4 pi, `rz` 4 pi, `rzz` 4 pi.
- Wires: at most the H3 register of the case: spinnet 2x3: 20, spinnet 2x4: 25.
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

From `results/hc/selftest/seed_spinnet-bulk_full.json` (seed `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py`, sha256 `f8d229149aba275e`): cost key, largest X1 error over the sets.

| case | n_2q | 2q depth | n_1q | largest X1 error |
| --- | --- | --- | --- | --- |
| `2x3:diag` | 20 | 15 | 25 | 2.90e-14 |
| `2x3:hop0` | 46 | 33 | 90 | 1.06e-13 |
| `2x3:hop1` | 23 | 18 | 38 | 4.22e-14 |
| `2x3:hop2` | 48 | 32 | 90 | 1.03e-13 |
| `2x3:hop3` | 50 | 33 | 90 | 1.01e-13 |
| `2x3:hop4` | 55 | 38 | 102 | 1.15e-13 |
| `2x3:hop5` | 36 | 25 | 60 | 6.79e-14 |
| `2x3:hop6` | 23 | 18 | 39 | 4.27e-14 |
| `2x3:plaq0` | 105 | 77 | 184 | 1.96e-13 |
| `2x3:plaq1` | 105 | 77 | 184 | 1.95e-13 |
| `2x3:hop0>hop1` | 69 | 48 | 128 | 1.44e-13 |
| `2x3:hop1>hop2` | 71 | 47 | 128 | 1.46e-13 |
| `2x3:hop2>hop3` | 98 | 65 | 180 | 2.02e-13 |
| `2x3:hop3>hop4` | 105 | 71 | 192 | 2.15e-13 |
| `2x3:hop4>hop5` | 91 | 62 | 162 | 1.86e-13 |
| `2x3:hop5>hop6` | 59 | 42 | 99 | 1.10e-13 |
| `2x3:hop6>plaq0` | 128 | 93 | 223 | 2.38e-13 |
| `2x3:plaq0>plaq1` | 210 | 154 | 368 | 3.90e-13 |
| `2x3:plaq1>diag` | 125 | 90 | 209 | 2.22e-13 |
| `2x3:diag|hop0` | 66 | 45 | 115 | 1.34e-13 |
| `2x3:hop6>diag` | 43 | 30 | 64 | 7.19e-14 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | 281 | 189 | 509 | 5.75e-13 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 511 | 354 | 902 | 9.89e-13 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 301 | 201 | 534 | 5.94e-13 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 1022 | 705 | 1804 | 1.99e-12 |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 602 | 399 | 1068 | 1.23e-12 |
| `2x4:diag` | 32 | 21 | 38 | 4.48e-14 |
| `2x4:hop0` | 46 | 33 | 90 | 1.03e-13 |
| `2x4:hop1` | 23 | 18 | 38 | 4.26e-14 |
| `2x4:hop2` | 48 | 32 | 90 | 1.06e-13 |
| `2x4:hop3` | 71 | 39 | 133 | 1.54e-13 |
| `2x4:hop4` | 55 | 38 | 102 | 1.14e-13 |
| `2x4:hop5` | 59 | 38 | 104 | 1.17e-13 |
| `2x4:hop6` | 50 | 33 | 90 | 1.01e-13 |
| `2x4:hop7` | 55 | 38 | 100 | 1.16e-13 |
| `2x4:hop8` | 36 | 25 | 60 | 6.76e-14 |
| `2x4:hop9` | 23 | 18 | 40 | 4.27e-14 |
| `2x4:plaq0` | 105 | 77 | 184 | 1.95e-13 |
| `2x4:plaq1` | 175 | 135 | 312 | 3.37e-13 |
| `2x4:plaq2` | 105 | 77 | 184 | 1.95e-13 |
| `2x4:hop0>hop1` | 69 | 48 | 128 | 1.46e-13 |
| `2x4:hop1>hop2` | 71 | 47 | 128 | 1.46e-13 |
| `2x4:hop2>hop3` | 119 | 71 | 223 | 2.55e-13 |
| `2x4:hop3>hop4` | 126 | 77 | 235 | 2.72e-13 |
| `2x4:hop4>hop5` | 114 | 76 | 206 | 2.35e-13 |
| `2x4:hop5>hop6` | 109 | 71 | 194 | 2.17e-13 |
| `2x4:hop6>hop7` | 105 | 71 | 190 | 2.17e-13 |
| `2x4:hop7>hop8` | 91 | 62 | 160 | 1.83e-13 |
| `2x4:hop8>hop9` | 59 | 42 | 100 | 1.10e-13 |
| `2x4:hop9>plaq0` | 128 | 77 | 224 | 2.38e-13 |
| `2x4:plaq0>plaq1` | 280 | 212 | 496 | 5.32e-13 |
| `2x4:plaq1>plaq2` | 280 | 212 | 496 | 5.33e-13 |
| `2x4:plaq2>diag` | 137 | 93 | 222 | 2.37e-13 |
| `2x4:diag|hop0` | 78 | 45 | 128 | 1.48e-13 |
| `2x4:hop9>diag` | 55 | 30 | 78 | 8.51e-14 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | 466 | 304 | 847 | 9.47e-13 |
| `2x4:plaq0>plaq1>plaq2` | 385 | 289 | 680 | 7.26e-13 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 883 | 576 | 1565 | 4.98e-12 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 498 | 316 | 885 | 9.82e-13 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 1766 | 1143 | 3130 | 3.69e-12 |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 996 | 624 | 1770 | 2.71e-12 |

## Commands

```
cd noisy_encodings_skqd_v1
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c <core> python scripts/hc_run_candidate.py compress_h/programs/spinnet-bulk/<family>/NNN-<slug>.py --task spinnet-bulk --trial
... --task spinnet-bulk --counts
```

The seed is `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py`.  Exit code 0 iff the program is valid.

Inputs of this render (sha256): `src/hc_evaluate.py` 57f28a5bc367, `src/hc_units.py` dbf9aa062f24, `src/hc_context.py` 814dda20e3d3, `scripts/hc_spec.py` 6b49af9e0938, `results/hc/selftest/seed_spinnet-bulk_full.json` 7f43b59d79e4.

## 2. Parent: the best archived entry of every case

| case | entry | cost key (n_2q, two-qubit depth, n_1q) | program |
|---|---|---|---|
| `2x3:diag` | `r00-seed-000` | (20, 15, 25) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:diag|hop0` | `r00-seed-000` | (66, 45, 115) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0` | `r00-seed-000` | (46, 33, 90) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1` | `r00-seed-000` | (69, 48, 128) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | `r00-seed-000` | (281, 189, 509) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r00-seed-000` | (301, 201, 534) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r00-seed-000` | (602, 399, 1068) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r00-seed-000` | (511, 354, 902) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r00-seed-000` | (1022, 705, 1804) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop1` | `r00-seed-000` | (23, 18, 38) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop1>hop2` | `r00-seed-000` | (71, 47, 128) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop2` | `r00-seed-000` | (48, 32, 90) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop2>hop3` | `r00-seed-000` | (98, 65, 180) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop3` | `r00-seed-000` | (50, 33, 90) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop3>hop4` | `r00-seed-000` | (105, 71, 192) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop4` | `r00-seed-000` | (55, 38, 102) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop4>hop5` | `r00-seed-000` | (91, 62, 162) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop5` | `r00-seed-000` | (36, 25, 60) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop5>hop6` | `r00-seed-000` | (59, 42, 99) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop6` | `r00-seed-000` | (23, 18, 39) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop6>diag` | `r00-seed-000` | (43, 30, 64) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop6>plaq0` | `r00-seed-000` | (128, 93, 223) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:plaq0` | `r00-seed-000` | (105, 77, 184) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:plaq0>plaq1` | `r00-seed-000` | (210, 154, 368) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:plaq1` | `r00-seed-000` | (105, 77, 184) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:plaq1>diag` | `r00-seed-000` | (125, 90, 209) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:diag` | `r00-seed-000` | (32, 21, 38) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:diag|hop0` | `r00-seed-000` | (78, 45, 128) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0` | `r00-seed-000` | (46, 33, 90) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1` | `r00-seed-000` | (69, 48, 128) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | `r00-seed-000` | (466, 304, 847) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r00-seed-000` | (498, 316, 885) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r00-seed-000` | (996, 624, 1770) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r00-seed-000` | (883, 576, 1565) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r00-seed-000` | (1766, 1143, 3130) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop1` | `r00-seed-000` | (23, 18, 38) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop1>hop2` | `r00-seed-000` | (71, 47, 128) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop2` | `r00-seed-000` | (48, 32, 90) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop2>hop3` | `r00-seed-000` | (119, 71, 223) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop3` | `r00-seed-000` | (71, 39, 133) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop3>hop4` | `r00-seed-000` | (126, 77, 235) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop4` | `r00-seed-000` | (55, 38, 102) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop4>hop5` | `r00-seed-000` | (114, 76, 206) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop5` | `r00-seed-000` | (59, 38, 104) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop5>hop6` | `r00-seed-000` | (109, 71, 194) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop6` | `r00-seed-000` | (50, 33, 90) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop6>hop7` | `r00-seed-000` | (105, 71, 190) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop7` | `r00-seed-000` | (55, 38, 100) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop7>hop8` | `r00-seed-000` | (91, 62, 160) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop8` | `r00-seed-000` | (36, 25, 60) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop8>hop9` | `r00-seed-000` | (59, 42, 100) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop9` | `r00-seed-000` | (23, 18, 40) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop9>diag` | `r00-seed-000` | (55, 30, 78) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop9>plaq0` | `r00-seed-000` | (128, 77, 224) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:plaq0` | `r00-seed-000` | (105, 77, 184) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:plaq0>plaq1` | `r00-seed-000` | (280, 212, 496) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:plaq0>plaq1>plaq2` | `r00-seed-000` | (385, 289, 680) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:plaq1` | `r00-seed-000` | (175, 135, 312) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:plaq1>plaq2` | `r00-seed-000` | (280, 212, 496) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:plaq2` | `r00-seed-000` | (105, 77, 184) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:plaq2>diag` | `r00-seed-000` | (137, 93, 222) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |

## 3. Other families (up to 3 valid entries, newest first)

- `r00-seed-000` (seed): every operator-exact segment is built as the H3 term circuits (src/h_circuits.py builders) concatenated in factor order, with no finishing pass.; keys `2x3:diag` (20, 15, 25), `2x3:hop0` (46, 33, 90), `2x3:hop1` (23, 18, 38), `2x3:hop2` (48, 32, 90), `2x3:hop3` (50, 33, 90), `2x3:hop4` (55, 38, 102), `2x3:hop5` (36, 25, 60), `2x3:hop6` (23, 18, 39), `2x3:plaq0` (105, 77, 184), `2x3:plaq1` (105, 77, 184), `2x3:hop0>hop1` (69, 48, 128), `2x3:hop1>hop2` (71, 47, 128), `2x3:hop2>hop3` (98, 65, 180), `2x3:hop3>hop4` (105, 71, 192), `2x3:hop4>hop5` (91, 62, 162), `2x3:hop5>hop6` (59, 42, 99), `2x3:hop6>plaq0` (128, 93, 223), `2x3:plaq0>plaq1` (210, 154, 368), `2x3:plaq1>diag` (125, 90, 209), `2x3:diag|hop0` (66, 45, 115), `2x3:hop6>diag` (43, 30, 64), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (281, 189, 509), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (511, 354, 902), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (301, 201, 534), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1022, 705, 1804), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (602, 399, 1068), `2x4:diag` (32, 21, 38), `2x4:hop0` (46, 33, 90), `2x4:hop1` (23, 18, 38), `2x4:hop2` (48, 32, 90), `2x4:hop3` (71, 39, 133), `2x4:hop4` (55, 38, 102), `2x4:hop5` (59, 38, 104), `2x4:hop6` (50, 33, 90), `2x4:hop7` (55, 38, 100), `2x4:hop8` (36, 25, 60), `2x4:hop9` (23, 18, 40), `2x4:plaq0` (105, 77, 184), `2x4:plaq1` (175, 135, 312), `2x4:plaq2` (105, 77, 184), `2x4:hop0>hop1` (69, 48, 128), `2x4:hop1>hop2` (71, 47, 128), `2x4:hop2>hop3` (119, 71, 223), `2x4:hop3>hop4` (126, 77, 235), `2x4:hop4>hop5` (114, 76, 206), `2x4:hop5>hop6` (109, 71, 194), `2x4:hop6>hop7` (105, 71, 190), `2x4:hop7>hop8` (91, 62, 160), `2x4:hop8>hop9` (59, 42, 100), `2x4:hop9>plaq0` (128, 77, 224), `2x4:plaq0>plaq1` (280, 212, 496), `2x4:plaq1>plaq2` (280, 212, 496), `2x4:plaq2>diag` (137, 93, 222), `2x4:diag|hop0` (78, 45, 128), `2x4:hop9>diag` (55, 30, 78), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (466, 304, 847), `2x4:plaq0>plaq1>plaq2` (385, 289, 680), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (883, 576, 1565), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (498, 316, 885), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1766, 1143, 3130), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (996, 624, 1770)

## 4. Last attempts of family `termresynth` (up to 5)

None.

## 5. Every DISCOVERY: line so far (the proposers' words)

None.

Inputs: spec and archive indexes, sha256 765e087387e10932e61e3a39a0e1c0d42fe3ed7e6cd941282f841827de2d908b.
