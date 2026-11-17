# Task `twelve-hop` -- specification (rendered by `python -m fenc.compress.spec --task twelve-hop`; do not edit)

Encoding: `twelve`.  A program builds the hopping core of the 12-qubit encoding: exp(-i theta K) on the local wires of one link, for the three values of eta.

The Jordan-Wigner CZ layers over the sites strictly between the link ends are added OUTSIDE your program by the evaluator (C . core . C); the program never sees the mode qubits of those sites.  Anything is allowed on local bit strings that are not valid codes (they cannot occur in a physical state).

## Contract

- One file `compress/programs/twelve-hop/<family>/NNN-<slug>.py`: the module docstring starts with one `SUMMARY:` line and has at most 3 `DISCOVERY:` lines; module constants `FAMILY` (equal to the folder name) and `PARENT` (the program it builds on, or `None`); `def build(ctx)` returning the Builder `ctx.new_builder()`.
- Imports: only `bisect`, `cmath`, `collections`, `dataclasses`, `fractions`, `functools`, `heapq`, `itertools`, `math`, `numpy`, `operator`, `qiskit`, `typing` and `su2plaq.compress.builder`, `su2plaq.compress.oracle`, `su2plaq.compress.spec`; no `open`, `exec`, `eval`, `compile`, `__import__`.  Everything about the problem comes through `ctx`.
- Gates: `cx cz h p rz s sdg t tdg x z` (basic) and the macros `ccx ccz ch cp crx crz rccx swap`; qubits are little-endian, data wires first (wires 0..n_data-1), clean ancillas by `alloc` / `free` after them, at most 62 wires in all; `rz(t) = diag(e^{-it/2}, e^{it/2})`, `p(l) = diag(1, e^{il})`; `append_qiskit` accepts genuine Qiskit gates of this set.  Gates outside it, in any way, are a `gate_set` failure.
- Cost of a macro after the level-0 lowering (CX, fixed T, rotations): `ccx` 6, 7, 0; `ccz` 6, 7, 0; `ch` 1, 2, 0; `cp` 2, 0, 3; `crx` 2, 0, 2; `crz` 2, 0, 2; `cz` 1, 0, 0; `rccx` 3, 4, 0; `swap` 3, 0, 0.

## What `ctx` carries

- `ctx.theta`, `ctx.n_data`, `ctx.task`, `ctx.case`; `ctx.new_builder()` (a Builder with `ctx.n_data` fixed qubits); `ctx.baseline(theta=None)` (the production circuit of the case, lowered to cx h s sdg t tdg x z rz; data wires first).
- `ctx.eta` (complex: the hopping phase of the link)
- `ctx.wires` (dict: local wire of each of the 7 data qubits)
- `ctx.states` (int64: the valid local codes; integer = bit w is wire w) and `ctx.h` (complex matrix: the exact generator, target exp(-i theta h) on `ctx.states`)
- Wires: `x0` = 0, `x1` = 1, `y0` = 2, `y1` = 3, `qmp` = 4, `qm` = 5, `qj` = 6.

## Validity

A program is valid iff, for every case of the mode and every angle of the mode, its circuit equals the target on the case's basis states up to ONE global phase, with error (distance + exact dirty-ancilla norm + pruning bound) at most 1e-10; the entangling skeleton (the sequence of multi-qubit gates with their qubits) is the same at every angle (one-qubit gates may differ); the data wires are exactly `ctx.n_data`; at most 62 wires in all; every ancilla returns to |0>; every error is finite.  The basis states are pattern complete: they include every bit pattern a physical state of the sectors 2B = 0, 2 can show on your wires, so a circuit that is wrong on one such pattern is invalid already in trial mode.  Angles: 0.37, -0.91, 1.7 (trial mode: the first two).

Mode `trial` (seconds): the first two angles, the cases listed under trial below, no lattice run.  Mode `full`: every case, all angles, and the lattice run: the circuit is embedded in the lattice term it stands for and checked on the pattern-complete cover of both sectors (`fenc.verify.pattern_cover`, never on the label cover) at the first angle.  The verdict is necessary, not sufficient: an adopted circuit must pass the locked lattice tests of the study.

## Cases and the cost of the production circuit (the seed)

Cost key (lexicographic): (CX, T(eps = 1e-06), depth, wires) of the level-0 lowering at theta = 0.37; aggregate over the cases: `max` of CX and T, maximum of depth and wires.

| case | trial | data wires | local basis states | lattice terms (Lx, index) | CX | T(eps) | depth | wires |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `eta=i` | yes | 7 | 80 | (2, 0), (2, 2), (3, 0), (3, 2), (3, 3), (3, 5) | 544 | 1932 | 975 | 12 |
| `eta=+1` | no | 7 | 80 | (2, 1), (3, 1), (3, 6) | 544 | 1932 | 975 | 12 |
| `eta=-1` | no | 7 | 80 | (2, 3), (3, 4) | 544 | 1932 | 975 | 12 |

Baseline key over the full-mode cases: (544, 1932, 975, 12).

## Commands

```
cd <study folder>   # five_encodings_skqd_v1
env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m fenc.compress.run_candidate compress/programs/twelve-hop/<family>/NNN-<slug>.py --task twelve-hop --trial
```

Exit code 0 iff the program is valid; the output names the reason (`contract`, `build_error`, `timeout`, `gate_set`, `wires`, `skeleton`, `inexact`), the error, the key and one line per case.  The seed program is `compress/programs/twelve-hop/seed/000-general.py` (`ctx.baseline()` re-emitted through the Builder).
