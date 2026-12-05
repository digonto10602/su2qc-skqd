# Brief: round 1, task `spinnet-start`, family `startreach`

## 1. Specification (verbatim)

# Task `spinnet-start` -- specification (rendered by `python scripts/hc_spec.py --task spinnet-start`; do not edit)

Encoding: `spinnet`.  Class: start-exact segments: the start state (B=0 vacuum; B=1 fixed-symmetry start cos(a) u1 + sin(a) u, every sign pattern, free angle a) followed by the first n factors of layer 1; the circuit applied to |0...0> must equal the ansatz state for all angles, all sign patterns and all a, up to one global phase.

## Contract (plan section 3)

- One file `compress_h/programs/spinnet-start/<family>/NNN-<slug>.py`; docstring with exactly one `SUMMARY:` line, one `WHY:` line (the correctness argument in one sentence) and at most 3 `DISCOVERY:` lines; literal constants `FAMILY`, `PARENT` (None, "best" or an archive entry id), `KIND` ("segment" or "pass"), `SEGMENTS` (list of segment aliases), `RULES` (ids of `compress_h/lean_rules.json`); `def build(ctx)` (segment) or `def rewrite(ir, ctx)` (pass).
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
- X4 coverage: every slot (reachable state before a factor) reaches >= 1e-06 in at least one (angle set, sign pattern), and per sign pattern every slot is covered or a structural zero (<= 1e-12 in every set, at least 3 sets); sets are added up to 10.
- X5: weight outside the valid states, reported.  Guard: -ln P0 on `quantinuum_h2_2` and `quantinuum_helios_1` must not rise when n_2q falls (acceptance rule A5).
- Cost key per case (lexicographic): (n_2q, two-qubit depth, n_1q), worst sign pattern, at angle set 0.

## How a proposal is evaluated (Amendment A1.3)

- Proposer calls run `--trial` (X1 at 2x3) and `--counts` (builds and build-only checks at both lattices, no simulation) only; no full mode inside a proposer call.
- After the round, `scripts/hc_round.py` runs the count gate (X1 in full mode only where your key is strictly smaller than the current best of the case), full mode on the light cases, and the heavy queue (one X1 angle set above 300 core-seconds: the 2x4 segments of one layer or more), which is verified at the end of the round; an entry is tentative until then.

## Cases and the round-0 circuit (seed)

From `results/hc/selftest/seed_spinnet-start_full.json` (seed `compress_h/programs/spinnet-start/seed/000-h3-start.py`, sha256 `20aa4ba8a1b89ba8`): cost key, largest X1 error over the sets.

| case | n_2q | 2q depth | n_1q | largest X1 error |
| --- | --- | --- | --- | --- |
| `2x3:B0:start` | 0 | 0 | 3 | 0.00e+00 |
| `2x3:B1:start` | 4 | 4 | 9 | 3.36e-15 |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 511 | 354 | 905 | 9.72e-13 |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 515 | 354 | 911 | 9.77e-13 |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 301 | 201 | 537 | 6.03e-13 |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 305 | 201 | 543 | 5.89e-13 |
| `2x4:B0:start` | 0 | 0 | 4 | 0.00e+00 |
| `2x4:B1:start` | 7 | 4 | 10 | 5.51e-15 |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 883 | 576 | 1569 | 2.77e-12 |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 890 | 576 | 1575 | 3.35e-12 |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 498 | 316 | 889 | 9.84e-13 |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 505 | 316 | 895 | 9.75e-13 |

## Commands

```
cd noisy_encodings_skqd_v1
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c <core> python scripts/hc_run_candidate.py compress_h/programs/spinnet-start/<family>/NNN-<slug>.py --task spinnet-start --trial
... --task spinnet-start --counts
```

The seed is `compress_h/programs/spinnet-start/seed/000-h3-start.py`.  Exit code 0 iff the program is valid.

Inputs of this render (sha256): `src/hc_evaluate.py` 57f28a5bc367, `src/hc_units.py` dbf9aa062f24, `src/hc_context.py` 814dda20e3d3, `scripts/hc_spec.py` 6b49af9e0938, `results/hc/selftest/seed_spinnet-start_full.json` 0f37a344d3d9.

## 2. Parent: the best archived entry of every case

| case | entry | cost key (n_2q, two-qubit depth, n_1q) | program |
|---|---|---|---|
| `2x3:B0:start` | `r00-seed-000` | (0, 0, 3) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r00-seed-000` | (301, 201, 537) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r00-seed-000` | (511, 354, 905) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x3:B1:start` | `r00-seed-000` | (4, 4, 9) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r00-seed-000` | (305, 201, 543) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r00-seed-000` | (515, 354, 911) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x4:B0:start` | `r00-seed-000` | (0, 0, 4) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r00-seed-000` | (498, 316, 889) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r00-seed-000` | (883, 576, 1569) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x4:B1:start` | `r00-seed-000` | (7, 4, 10) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r00-seed-000` | (505, 316, 895) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r00-seed-000` | (890, 576, 1575) | `compress_h/programs/spinnet-start/seed/000-h3-start.py` |

## 3. Other families (up to 3 valid entries, newest first)

- `r00-seed-000` (seed): the start state is prepared by the H3 start circuit (X gates for B0, h_circuits.sparse_prep_ir for the B1 fixed-symmetry start) followed by the H3 term circuits of the first n factors, with no finishing pass.; keys `2x3:B0:start` (0, 0, 3), `2x3:B1:start` (4, 4, 9), `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (511, 354, 905), `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (515, 354, 911), `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (301, 201, 537), `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (305, 201, 543), `2x4:B0:start` (0, 0, 4), `2x4:B1:start` (7, 4, 10), `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (883, 576, 1569), `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (890, 576, 1575), `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (498, 316, 889), `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (505, 316, 895)

## 4. Last attempts of family `startreach` (up to 5)

None.

## 5. Every DISCOVERY: line so far (the proposers' words)

None.

Inputs: spec and archive indexes, sha256 d6644d91edebadb4b447bb155b661bbf6e7ea1e56758d0f1c7617dbcd319b65c.
