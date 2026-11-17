# Task `lsh-transcoder` -- specification (rendered by `python -m fenc.compress.spec --task lsh-transcoder`; do not edit)

Encoding: `lsh`.  A program builds the site maps of the loop-string-hadron transcoder: a reversible circuit that sends every site-valid local code to the 'flux form' (phase-free up to one global phase per case).

Two cases: the corner site map and the interior site map.  The lattice transcoder is assembled by the evaluator from your two circuits (every site map, then one CX per link copy) and checked on every code word of both sectors; every LSH hopping and plaquette term is rebuilt with it and checked too.  The task has no angle: the evaluator still builds each case at every angle of the mode, the builds are identical duplicates, and the skeleton check is trivially satisfied.

## Contract

- One file `compress/programs/lsh-transcoder/<family>/NNN-<slug>.py`: the module docstring starts with one `SUMMARY:` line and has at most 3 `DISCOVERY:` lines; module constants `FAMILY` (equal to the folder name) and `PARENT` (the program it builds on, or `None`); `def build(ctx)` returning the Builder `ctx.new_builder()`.
- Imports: only `bisect`, `cmath`, `collections`, `dataclasses`, `fractions`, `functools`, `heapq`, `itertools`, `math`, `numpy`, `operator`, `qiskit`, `typing` and `su2plaq.compress.builder`, `su2plaq.compress.oracle`, `su2plaq.compress.spec`; no `open`, `exec`, `eval`, `compile`, `__import__`.  Everything about the problem comes through `ctx`.
- Gates: `cx cz h p rz s sdg t tdg x z` (basic) and the macros `ccx ccz ch cp crx crz rccx swap`; qubits are little-endian, data wires first (wires 0..n_data-1), clean ancillas by `alloc` / `free` after them, at most 62 wires in all; `rz(t) = diag(e^{-it/2}, e^{it/2})`, `p(l) = diag(1, e^{il})`; `append_qiskit` accepts genuine Qiskit gates of this set.  Gates outside it, in any way, are a `gate_set` failure.
- Cost of a macro after the level-0 lowering (CX, fixed T, rotations): `ccx` 6, 7, 0; `ccz` 6, 7, 0; `ch` 1, 2, 0; `cp` 2, 0, 3; `crx` 2, 0, 2; `crz` 2, 0, 2; `cz` 1, 0, 0; `rccx` 3, 4, 0; `swap` 3, 0, 0.

## What `ctx` carries

- `ctx.theta`, `ctx.n_data`, `ctx.task`, `ctx.case`; `ctx.new_builder()` (a Builder with `ctx.n_data` fixed qubits); `ctx.baseline(theta=None)` (the production circuit of the case, lowered to cx h s sdg t tdg x z rz; data wires first).
- `ctx.kind` (`corner` or `interior`)
- `ctx.codes` (list of (site-valid code, flux-form code); integer = bit w is wire w)
- `ctx.states` (the inputs), `ctx.outputs` (their flux-form codes), `ctx.amps` (all 1: target |input> -> amps |output>)

## Validity

A program is valid iff, for every case of the mode and every angle of the mode, its circuit equals the target on the case's basis states up to ONE global phase, with error (distance + exact dirty-ancilla norm + pruning bound) at most 1e-10; the entangling skeleton (the sequence of multi-qubit gates with their qubits) is the same at every angle (one-qubit gates may differ); the data wires are exactly `ctx.n_data`; at most 62 wires in all; every ancilla returns to |0>; every error is finite.  The basis states are pattern complete: they include every bit pattern a physical state of the sectors 2B = 0, 2 can show on your wires, so a circuit that is wrong on one such pattern is invalid already in trial mode.  Angles: 0.37, -0.91, 1.7 (trial mode: the first 2).

Mode `trial` (seconds): the first 2 angles, the cases listed under trial below, no lattice run.  Mode `full`: every case, all angles, and the lattice run: the circuit is embedded in the lattice term it stands for and checked on the pattern-complete cover of both sectors (`fenc.verify.pattern_cover`, never on the label cover) at the first angle.  The verdict is necessary, not sufficient: an adopted circuit must pass the locked lattice tests of the study.

## Cases and the cost of the production circuit (the seed)

Cost key (lexicographic): (CX, T(eps = 1e-06), depth, wires) of the level-0 lowering at theta = 0.37; aggregate over the cases: `sum` of CX and T, maximum of depth and wires.

| case | trial | data wires | local basis states | lattice terms (Lx, index) | CX | T(eps) | depth | wires |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `corner` | yes | 3 | 6 | - | 8 | 8 | 20 | 3 |
| `interior` | yes | 6 | 13 | - | 21 | 19 | 33 | 6 |

Baseline key over the full-mode cases: (29, 27, 33, 6).

Lattices of the lattice run (`full` mode): 2x2, 2x3, 2x4; the terms `evaluate.embedded_terms(..., "trial")` builds for an independent re-check: 2x2, 2x3.

## Commands

```
cd <study folder>   # five_encodings_skqd_v1
env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m fenc.compress.run_candidate compress/programs/lsh-transcoder/<family>/NNN-<slug>.py --task lsh-transcoder --trial
```

Exit code 0 iff the program is valid; the output names the reason (`contract`, `build_error`, `timeout`, `gate_set`, `wires`, `skeleton`, `inexact`), the error, the key and one line per case.  The seed program is `compress/programs/lsh-transcoder/seed/000-general.py` (`ctx.baseline()` re-emitted through the Builder).
