# Brief: round 1, task `dupflux-start`, family `startreach`

## 1. Specification (verbatim)

# Task `dupflux-start` -- specification (rendered by `python scripts/hc_spec.py --task dupflux-start`; do not edit)

Encoding: `dupflux`.  Class: start-exact segments: the start state (B=0 vacuum; B=1 fixed-symmetry start cos(a) u1 + sin(a) u, every sign pattern, free angle a) followed by the first n factors of layer 1; the circuit applied to |0...0> must equal the ansatz state for all angles, all sign patterns and all a, up to one global phase.

## Contract (plan section 3)

- One file `compress_h/programs/dupflux-start/<family>/NNN-<slug>.py`; docstring with exactly one `SUMMARY:` line, one `WHY:` line (the correctness argument in one sentence) and at most 3 `DISCOVERY:` lines; literal constants `FAMILY`, `PARENT` (None, "best" or an archive entry id), `KIND` ("segment" or "pass"), `SEGMENTS` (list of segment aliases), `RULES` (ids of `compress_h/lean_rules.json`); `def build(ctx)` (segment) or `def rewrite(ir, ctx)` (pass).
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
- X4 coverage: every slot (reachable state before a factor) reaches >= 1e-06 in at least one (angle set, sign pattern), and per sign pattern every slot is covered or a structural zero (<= 1e-12 in every set, at least 3 sets); sets are added up to 10.
- X5: weight outside the valid states, reported.  Guard: -ln P0 on `quantinuum_h2_2` and `quantinuum_helios_1` must not rise when n_2q falls (acceptance rule A5).
- Cost key per case (lexicographic): (n_2q, two-qubit depth, n_1q), worst sign pattern, at angle set 0.

## How a proposal is evaluated (Amendment A1.3)

- Proposer calls run `--trial` (X1 at 2x3) and `--counts` (builds and build-only checks at both lattices, no simulation) only; no full mode inside a proposer call.
- After the round, `scripts/hc_round.py` runs the count gate (X1 in full mode only where your key is strictly smaller than the current best of the case), full mode on the light cases, and the heavy queue (one X1 angle set above 300 core-seconds: the 2x4 segments of one layer or more), which is verified at the end of the round; an entry is tentative until then.

## Cases and the round-0 circuit (seed)

From `results/hc/selftest/seed_dupflux-start_full.json` (seed `compress_h/programs/dupflux-start/seed/000-h3-start.py`, sha256 `20aa4ba8a1b89ba8`): cost key, largest X1 error over the sets.

| case | n_2q | 2q depth | n_1q | largest X1 error |
| --- | --- | --- | --- | --- |
| `2x3:B0:start` | 0 | 0 | 3 | 0.00e+00 |
| `2x3:B1:start` | 4 | 4 | 9 | 3.36e-15 |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 914 | 626 | 902 | 9.42e-13 |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 918 | 626 | 908 | 9.50e-13 |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 730 | 554 | 738 | 7.78e-13 |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 734 | 554 | 744 | 7.65e-13 |
| `2x4:B0:start` | 0 | 0 | 4 | 0.00e+00 |
| `2x4:B1:start` | 7 | 4 | 10 | 5.51e-15 |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 1558 | 972 | 1610 | 4.08e-12 |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 1565 | 972 | 1616 | 4.28e-12 |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 1172 | 833 | 1262 | 1.29e-12 |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 1179 | 833 | 1268 | 1.29e-12 |

After the seed pass `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` (adopted finishing pass of round 0):

| case | n_2q | 2q depth | n_1q |
| --- | --- | --- | --- |
| `2x3:B0:start` | 0 | 0 | 3 |
| `2x3:B1:start` | 4 | 4 | 9 |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 859 | 610 | 902 |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | 863 | 610 | 908 |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 687 | 537 | 738 |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | 691 | 537 | 744 |
| `2x4:B0:start` | 0 | 0 | 4 |
| `2x4:B1:start` | 7 | 4 | 10 |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 1480 | 947 | 1610 |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | 1487 | 947 | 1616 |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 1107 | 809 | 1262 |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | 1114 | 809 | 1268 |

## Commands

```
cd noisy_encodings_skqd_v1
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c <core> python scripts/hc_run_candidate.py compress_h/programs/dupflux-start/<family>/NNN-<slug>.py --task dupflux-start --trial
... --task dupflux-start --counts
```

The seed is `compress_h/programs/dupflux-start/seed/000-h3-start.py`.  Exit code 0 iff the program is valid.

Inputs of this render (sha256): `src/hc_evaluate.py` 57f28a5bc367, `src/hc_units.py` dbf9aa062f24, `src/hc_context.py` 814dda20e3d3, `scripts/hc_spec.py` 6b49af9e0938, `results/hc/selftest/seed_dupflux-start_full.json` a7e18e90c240.

## 2. Parent: the best archived entry of every case

| case | entry | cost key (n_2q, two-qubit depth, n_1q) | program |
|---|---|---|---|
| `2x3:B0:start` | `r00-seed-000` | (0, 0, 3) | `compress_h/programs/dupflux-start/seed/000-h3-start.py` |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r00-seed-001` | (687, 537, 738) | `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r00-seed-001` | (859, 610, 902) | `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` |
| `2x3:B1:start` | `r00-seed-000` | (4, 4, 9) | `compress_h/programs/dupflux-start/seed/000-h3-start.py` |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | `r00-seed-001` | (691, 537, 744) | `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | `r00-seed-001` | (863, 610, 908) | `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` |
| `2x4:B0:start` | `r00-seed-000` | (0, 0, 4) | `compress_h/programs/dupflux-start/seed/000-h3-start.py` |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r00-seed-001` | (1107, 809, 1262) | `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r00-seed-001` | (1480, 947, 1610) | `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` |
| `2x4:B1:start` | `r00-seed-000` | (7, 4, 10) | `compress_h/programs/dupflux-start/seed/000-h3-start.py` |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | `r00-seed-001` | (1114, 809, 1268) | `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | `r00-seed-001` | (1487, 947, 1616) | `compress_h/programs/dupflux-start/seed/001-pp2-finish.py` |

## 3. Other families (up to 3 valid entries, newest first)

- `r00-seed-001` (seed): c2x4 peephole pass pp2 (merge equal-axis rotations and cancel CX pairs across commuting gates, then CNOT-run resynthesis, then the peephole again), applied to the parent circuit.; keys `2x3:B0:start` (0, 0, 3), `2x3:B1:start` (4, 4, 9), `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (859, 610, 902), `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (863, 610, 908), `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (687, 537, 738), `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (691, 537, 744), `2x4:B0:start` (0, 0, 4), `2x4:B1:start` (7, 4, 10), `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1480, 947, 1610), `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1487, 947, 1616), `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1107, 809, 1262), `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1114, 809, 1268)
- `r00-seed-000` (seed): the start state is prepared by the H3 start circuit (X gates for B0, h_circuits.sparse_prep_ir for the B1 fixed-symmetry start) followed by the H3 term circuits of the first n factors, with no finishing pass.; keys `2x3:B0:start` (0, 0, 3), `2x3:B1:start` (4, 4, 9), `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (914, 626, 902), `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` (918, 626, 908), `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (730, 554, 738), `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` (734, 554, 744), `2x4:B0:start` (0, 0, 4), `2x4:B1:start` (7, 4, 10), `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1558, 972, 1610), `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` (1565, 972, 1616), `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1172, 833, 1262), `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` (1179, 833, 1268)

## 4. Last attempts of family `startreach` (up to 5)

None.

## 5. Every DISCOVERY: line so far (the proposers' words)

None.

Inputs: spec and archive indexes, sha256 21da2698eebd2cdbaa5890f3af5b4f9dad603a7359ca291f61739eb0092cc69a.
