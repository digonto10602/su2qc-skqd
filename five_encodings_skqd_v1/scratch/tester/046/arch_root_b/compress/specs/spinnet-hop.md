# Task `spinnet-hop` -- specification (rendered by `python -m fenc.compress.spec --task spinnet-hop`; do not edit)

Encoding: `spinnet`.  A program builds the hopping term of one link of the spin-network encoding: exp(-i theta h_l) on the support of the link, for every link of the ladders.

One program builds every link (the case key names lattice and link); the cost key is summed over the cases.  Anything is allowed on bit patterns that are not code words.

## Contract

- One file `compress/programs/spinnet-hop/<family>/NNN-<slug>.py`: the module docstring starts with one `SUMMARY:` line and has at most 3 `DISCOVERY:` lines; module constants `FAMILY` (equal to the folder name) and `PARENT` (the program it builds on, or `None`); `def build(ctx)` returning the Builder `ctx.new_builder()`.
- Imports: only `bisect`, `cmath`, `collections`, `dataclasses`, `fractions`, `functools`, `heapq`, `itertools`, `math`, `numpy`, `operator`, `qiskit`, `typing` and `su2plaq.compress.builder`, `su2plaq.compress.oracle`, `su2plaq.compress.spec`; no `open`, `exec`, `eval`, `compile`, `__import__`.  Everything about the problem comes through `ctx`.
- Gates: `cx cz h p rz s sdg t tdg x z` (basic) and the macros `ccx ccz ch cp crx crz rccx swap`; qubits are little-endian, data wires first (wires 0..n_data-1), clean ancillas by `alloc` / `free` after them, at most 62 wires in all; `rz(t) = diag(e^{-it/2}, e^{it/2})`, `p(l) = diag(1, e^{il})`; `append_qiskit` accepts genuine Qiskit gates of this set.  Gates outside it, in any way, are a `gate_set` failure.
- Cost of a macro after the level-0 lowering (CX, fixed T, rotations): `ccx` 6, 7, 0; `ccz` 6, 7, 0; `ch` 1, 2, 0; `cp` 2, 0, 3; `crx` 2, 0, 2; `crz` 2, 0, 2; `cz` 1, 0, 0; `rccx` 3, 4, 0; `swap` 3, 0, 0.

## What `ctx` carries

- `ctx.theta`, `ctx.n_data`, `ctx.task`, `ctx.case`; `ctx.new_builder()` (a Builder with `ctx.n_data` fixed qubits); `ctx.baseline(theta=None)` (the production circuit of the case, lowered to cx h s sdg t tdg x z rz; data wires first).
- `ctx.Lx`, `ctx.link`, `ctx.support` (the register qubits of the link; local wire i = support[i])
- `ctx.roles` (dict: link wire, direction, the vertex and link wires of both ends, the link wires of the sites in between)
- `ctx.states` (int64: the local code patterns; integer = bit w is wire w) and `ctx.h` (complex matrix: the exact generator)

## Validity

A program is valid iff, for every case of the mode and every angle of the mode, its circuit equals the target on the case's basis states up to ONE global phase, with error (distance + exact dirty-ancilla norm + pruning bound) at most 1e-10; the entangling skeleton (the sequence of multi-qubit gates with their qubits) is the same at every angle (one-qubit gates may differ); the data wires are exactly `ctx.n_data`; at most 62 wires in all; every ancilla returns to |0>; every error is finite.  The basis states are pattern complete: they include every bit pattern a physical state of the sectors 2B = 0, 2 can show on your wires, so a circuit that is wrong on one such pattern is invalid already in trial mode.  Angles: 0.37, -0.91, 1.7 (trial mode: the first 2).

Mode `trial` (seconds): the first 2 angles, the cases listed under trial below, no lattice run.  Mode `full`: every case, all angles, and the lattice run: the circuit is embedded in the lattice term it stands for and checked on the pattern-complete cover of both sectors (`fenc.verify.pattern_cover`, never on the label cover) at the first angle.  The verdict is necessary, not sufficient: an adopted circuit must pass the locked lattice tests of the study.

## Cases and the cost of the production circuit (the seed)

Cost key (lexicographic): (CX, T(eps = 1e-06), depth, wires) of the level-0 lowering at theta = 0.37; aggregate over the cases: `sum` of CX and T, maximum of depth and wires.

| case | trial | data wires | local basis states | lattice terms (Lx, index) | CX | T(eps) | depth | wires |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `2x2-hop0` | yes | 6 | 36 | (2, 0) | 68 | 1544 | 362 | 6 |
| `2x2-hop1` | yes | 5 | 18 | (2, 1) | 48 | 1536 | 243 | 5 |
| `2x2-hop2` | yes | 6 | 36 | (2, 2) | 68 | 1544 | 362 | 6 |
| `2x2-hop3` | yes | 5 | 18 | (2, 3) | 48 | 1536 | 219 | 5 |
| `2x3-hop0` | yes | 7 | 78 | (3, 0) | 268 | 9104 | 1573 | 7 |
| `2x3-hop1` | yes | 5 | 18 | (3, 1) | 48 | 1536 | 243 | 5 |
| `2x3-hop2` | yes | 8 | 156 | (3, 2) | 248 | 8032 | 1381 | 8 |
| `2x3-hop3` | yes | 8 | 156 | (3, 3) | 250 | 8032 | 1380 | 8 |
| `2x3-hop4` | yes | 7 | 85 | (3, 4) | 380 | 15392 | 2150 | 7 |
| `2x3-hop5` | yes | 7 | 78 | (3, 5) | 238 | 8128 | 1417 | 7 |
| `2x3-hop6` | yes | 5 | 18 | (3, 6) | 48 | 1536 | 219 | 5 |
| `2x4-hop0` | no | 7 | 78 | (4, 0) | 268 | 9104 | 1573 | 7 |
| `2x4-hop1` | no | 5 | 18 | (4, 1) | 48 | 1536 | 243 | 5 |
| `2x4-hop2` | no | 8 | 156 | (4, 2) | 248 | 8032 | 1381 | 8 |
| `2x4-hop3` | no | 9 | 340 | (4, 3) | 1492 | 68368 | 8412 | 9 |
| `2x4-hop4` | no | 7 | 85 | (4, 4) | 380 | 15392 | 2150 | 7 |
| `2x4-hop5` | no | 9 | 340 | (4, 5) | 532 | 16320 | 3013 | 9 |
| `2x4-hop6` | no | 8 | 156 | (4, 6) | 250 | 8032 | 1380 | 8 |
| `2x4-hop7` | no | 7 | 85 | (4, 7) | 380 | 15392 | 2150 | 7 |
| `2x4-hop8` | no | 7 | 78 | (4, 8) | 238 | 8128 | 1417 | 7 |
| `2x4-hop9` | no | 5 | 18 | (4, 9) | 48 | 1536 | 219 | 5 |

Baseline key over the full-mode cases: (5596, 209760, 8412, 9).

## Commands

```
cd <study folder>   # five_encodings_skqd_v1
env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m fenc.compress.run_candidate compress/programs/spinnet-hop/<family>/NNN-<slug>.py --task spinnet-hop --trial
```

Exit code 0 iff the program is valid; the output names the reason (`contract`, `build_error`, `timeout`, `gate_set`, `wires`, `skeleton`, `inexact`), the error, the key and one line per case.  The seed program is `compress/programs/spinnet-hop/seed/000-general.py` (`ctx.baseline()` re-emitted through the Builder).
