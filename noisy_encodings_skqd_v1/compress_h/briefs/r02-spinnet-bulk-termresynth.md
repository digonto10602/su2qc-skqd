# Brief: round 2, task `spinnet-bulk`, family `termresynth`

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
| `2x3:diag` | `r01-native2q-001` | (14, 11, 19) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x3:diag|hop0` | `r01-native2q-001` | (60, 42, 109) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x3:hop0` | `r00-seed-000` | (46, 33, 90) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1` | `r00-seed-000` | (69, 48, 128) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | `r00-seed-000` | (281, 189, 509) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r01-native2q-001` | (294, 197, 529) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r01-native2q-001` | (588, 392, 1058) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r01-native2q-001` | (445, 300, 801) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r01-native2q-001` | (890, 598, 1602) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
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
| `2x3:hop6>diag` | `r01-native2q-001` | (36, 26, 59) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x3:hop6>plaq0` | `r01-native2q-001` | (117, 84, 220) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x3:plaq0` | `r01-termresynth-001` | (77, 63, 82) | `compress_h/programs/spinnet-bulk/termresynth/001-plaq-pivot-mux.py` |
| `2x3:plaq0>plaq1` | `r01-native2q-001` | (151, 104, 271) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x3:plaq1` | `r01-termresynth-001` | (86, 72, 91) | `compress_h/programs/spinnet-bulk/termresynth/001-plaq-pivot-mux.py` |
| `2x3:plaq1>diag` | `r01-native2q-001` | (112, 81, 207) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:diag` | `r01-native2q-001` | (24, 16, 30) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:diag|hop0` | `r01-native2q-001` | (70, 42, 120) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:hop0` | `r00-seed-000` | (46, 33, 90) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1` | `r00-seed-000` | (69, 48, 128) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | `r00-seed-000` | (466, 304, 847) | `compress_h/programs/spinnet-bulk/seed/000-h3-terms.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r01-native2q-001` | (489, 312, 878) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r01-native2q-001` | (978, 618, 1756) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r01-native2q-001` | (758, 464, 1361) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r01-native2q-001` | (1516, 921, 2722) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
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
| `2x4:hop9>diag` | `r01-native2q-001` | (46, 26, 71) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:hop9>plaq0` | `r01-native2q-001` | (117, 68, 221) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:plaq0` | `r01-termresynth-001` | (77, 63, 82) | `compress_h/programs/spinnet-bulk/termresynth/001-plaq-pivot-mux.py` |
| `2x4:plaq0>plaq1` | `r01-native2q-001` | (213, 147, 396) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:plaq0>plaq1>plaq2` | `r01-native2q-001` | (269, 180, 482) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:plaq1` | `r01-native2q-001` | (160, 121, 313) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:plaq1>plaq2` | `r01-native2q-001` | (216, 154, 399) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:plaq2` | `r01-native2q-001` | (98, 71, 188) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |
| `2x4:plaq2>diag` | `r01-native2q-001` | (122, 83, 218) | `compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py` |

## 3. Other families (up to 3 valid entries, newest first)

- `r01-native2q-001` (native2q): a pass that finds every run of two-qubit gates on one qubit pair (cx, cz, cp, rzz; one-qubit gates on the two wires and, for a chosen control wire c, other two-qubit gates that touch c only through its Z basis may sit in between) in which c is a Z-control of every run gate and carries only diagonal one-qubit gates, writes the run as sum_k |k><k|_c (x) e^{i g_k} R_P(psi_k) C_k by a symbolic Clifford-frame normal form (C_k constant Clifford, psi_k and g_k affine in the gate parameters with exact rational coefficients), and re-emits it as one rzz (C_1 C_0^dag a rotation of P by a multiple of pi/2), one cx / cz (C_1 C_0^dag = R_P(k pi/2) Q, Q a Pauli anticommuting with P), or one-qubit gates only when the branches agree.; keys `2x3:diag` (14, 11, 19), `2x3:hop0` (46, 33, 90), `2x3:hop1` (23, 18, 38), `2x3:hop2` (48, 32, 90), `2x3:hop3` (50, 33, 90), `2x3:hop4` (55, 38, 102), `2x3:hop5` (36, 25, 60), `2x3:hop6` (23, 18, 39), `2x3:plaq0` (94, 68, 181), `2x3:plaq1` (98, 71, 188), `2x3:hop0>hop1` (69, 48, 128), `2x3:hop1>hop2` (71, 47, 128), `2x3:hop2>hop3` (98, 65, 180), `2x3:hop3>hop4` (105, 71, 192), `2x3:hop4>hop5` (91, 62, 162), `2x3:hop5>hop6` (59, 42, 99), `2x3:hop6>plaq0` (117, 84, 220), `2x3:plaq0>plaq1` (151, 104, 271), `2x3:plaq1>diag` (112, 81, 207), `2x3:diag|hop0` (60, 42, 109), `2x3:hop6>diag` (36, 26, 59), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (281, 189, 509), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (445, 300, 801), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (294, 197, 529), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (890, 598, 1602), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (588, 392, 1058), `2x4:diag` (24, 16, 30), `2x4:hop0` (46, 33, 90), `2x4:hop1` (23, 18, 38), `2x4:hop2` (48, 32, 90), `2x4:hop3` (71, 39, 133), `2x4:hop4` (55, 38, 102), `2x4:hop5` (59, 38, 104), `2x4:hop6` (50, 33, 90), `2x4:hop7` (55, 38, 100), `2x4:hop8` (36, 25, 60), `2x4:hop9` (23, 18, 40), `2x4:plaq0` (94, 68, 181), `2x4:plaq1` (160, 121, 313), `2x4:plaq2` (98, 71, 188), `2x4:hop0>hop1` (69, 48, 128), `2x4:hop1>hop2` (71, 47, 128), `2x4:hop2>hop3` (119, 71, 223), `2x4:hop3>hop4` (126, 77, 235), `2x4:hop4>hop5` (114, 76, 206), `2x4:hop5>hop6` (109, 71, 194), `2x4:hop6>hop7` (105, 71, 190), `2x4:hop7>hop8` (91, 62, 160), `2x4:hop8>hop9` (59, 42, 100), `2x4:hop9>plaq0` (117, 68, 221), `2x4:plaq0>plaq1` (213, 147, 396), `2x4:plaq1>plaq2` (216, 154, 399), `2x4:plaq2>diag` (122, 83, 218), `2x4:diag|hop0` (70, 42, 120), `2x4:hop9>diag` (46, 26, 71), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (466, 304, 847), `2x4:plaq0>plaq1>plaq2` (269, 180, 482), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (758, 464, 1361), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (489, 312, 878), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1516, 921, 2722), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (978, 618, 1756)
- `r01-frameshare-001` (frameshare): between two consecutive spin-network plaquettes P, Q the wrapper tail V_P^dag and head V_Q are fused: at every interior corner s that both plaquettes share (same three links a, b, c, same vertex bit v), the two 17-CX corner blocks (3-AND flag, corner-bit uncompute/compute, recoupling cry) become one 10-CX block S_v Z_w . CX(v,w) . UCRy_{abc->v}(r_Q^T r_P) . CX(v,w) . S_v^dag Z_w, with Q's corner-bit wires relabelled so that both plaquettes use the same corner wire w; unshared corners, gauge CZs and the inner circuits are the continued H3 gates unchanged.; keys `2x3:plaq0>plaq1` (161, 113, 263), `2x3:hop0>hop1` (69, 48, 128), `2x3:hop1>hop2` (71, 47, 128), `2x3:hop2>hop3` (98, 65, 180), `2x3:hop3>hop4` (105, 71, 192), `2x3:hop4>hop5` (91, 62, 162), `2x3:hop5>hop6` (59, 42, 99), `2x3:hop6>plaq0` (128, 93, 223), `2x3:plaq1>diag` (125, 90, 209), `2x3:diag|hop0` (66, 45, 115), `2x3:hop6>diag` (43, 30, 64), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (462, 313, 797), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (924, 623, 1594), `2x4:plaq0>plaq1` (231, 163, 391), `2x4:plaq0>plaq1>plaq2` (287, 196, 470), `2x4:hop0>hop1` (69, 48, 128), `2x4:hop1>hop2` (71, 47, 128), `2x4:hop2>hop3` (119, 71, 223), `2x4:hop3>hop4` (126, 77, 235), `2x4:hop4>hop5` (114, 76, 206), `2x4:hop5>hop6` (109, 71, 194), `2x4:hop6>hop7` (105, 71, 190), `2x4:hop7>hop8` (91, 62, 160), `2x4:hop8>hop9` (59, 42, 100), `2x4:hop9>plaq0` (128, 77, 224), `2x4:plaq1>plaq2` (231, 168, 391), `2x4:plaq2>diag` (137, 93, 222), `2x4:diag|hop0` (78, 45, 128), `2x4:hop9>diag` (55, 30, 78), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (785, 483, 1355), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1570, 957, 2710)
- `r00-seed-000` (seed): every operator-exact segment is built as the H3 term circuits (src/h_circuits.py builders) concatenated in factor order, with no finishing pass.; keys `2x3:diag` (20, 15, 25), `2x3:hop0` (46, 33, 90), `2x3:hop1` (23, 18, 38), `2x3:hop2` (48, 32, 90), `2x3:hop3` (50, 33, 90), `2x3:hop4` (55, 38, 102), `2x3:hop5` (36, 25, 60), `2x3:hop6` (23, 18, 39), `2x3:plaq0` (105, 77, 184), `2x3:plaq1` (105, 77, 184), `2x3:hop0>hop1` (69, 48, 128), `2x3:hop1>hop2` (71, 47, 128), `2x3:hop2>hop3` (98, 65, 180), `2x3:hop3>hop4` (105, 71, 192), `2x3:hop4>hop5` (91, 62, 162), `2x3:hop5>hop6` (59, 42, 99), `2x3:hop6>plaq0` (128, 93, 223), `2x3:plaq0>plaq1` (210, 154, 368), `2x3:plaq1>diag` (125, 90, 209), `2x3:diag|hop0` (66, 45, 115), `2x3:hop6>diag` (43, 30, 64), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` (281, 189, 509), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (511, 354, 902), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (301, 201, 534), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (1022, 705, 1804), `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (602, 399, 1068), `2x4:diag` (32, 21, 38), `2x4:hop0` (46, 33, 90), `2x4:hop1` (23, 18, 38), `2x4:hop2` (48, 32, 90), `2x4:hop3` (71, 39, 133), `2x4:hop4` (55, 38, 102), `2x4:hop5` (59, 38, 104), `2x4:hop6` (50, 33, 90), `2x4:hop7` (55, 38, 100), `2x4:hop8` (36, 25, 60), `2x4:hop9` (23, 18, 40), `2x4:plaq0` (105, 77, 184), `2x4:plaq1` (175, 135, 312), `2x4:plaq2` (105, 77, 184), `2x4:hop0>hop1` (69, 48, 128), `2x4:hop1>hop2` (71, 47, 128), `2x4:hop2>hop3` (119, 71, 223), `2x4:hop3>hop4` (126, 77, 235), `2x4:hop4>hop5` (114, 76, 206), `2x4:hop5>hop6` (109, 71, 194), `2x4:hop6>hop7` (105, 71, 190), `2x4:hop7>hop8` (91, 62, 160), `2x4:hop8>hop9` (59, 42, 100), `2x4:hop9>plaq0` (128, 77, 224), `2x4:plaq0>plaq1` (280, 212, 496), `2x4:plaq1>plaq2` (280, 212, 496), `2x4:plaq2>diag` (137, 93, 222), `2x4:diag|hop0` (78, 45, 128), `2x4:hop9>diag` (55, 30, 78), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` (466, 304, 847), `2x4:plaq0>plaq1>plaq2` (385, 289, 680), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (883, 576, 1565), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (498, 316, 885), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1766, 1143, 3130), `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (996, 624, 1770)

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

Inputs: spec and archive indexes, sha256 35e6d75789b10f8e71219e55ab3aad86bed4b033d39d8846ee6eb3b0ae4a0e95.
