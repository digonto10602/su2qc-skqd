# Builder note -- step 4.2 (plan 003), 2026-11-17

Changed: src/fenc/terms/twelve.py -- plaquette_archive now implements outer "zero" (program unchanged; 12 link qubits, n_anc 19,
31 wires) and "gauss" (every cx(outer, target) on the read wires 13, 15, 21, 23 replaced by cx's from the qubits of the new
`gauss_rewiring(codec, index)`: wire 13 / 21 -> first mode qubit of corner c00 / c11, wire 15 / 23 -> second mode qubit plus q_j
of the third link if the corner is 3-valent; those qubits are appended to tc.qubits after the 12 link qubits, n_anc = 3;
ValueError on any other instruction on an outer wire, and for outer "none" as before).  Module constant GAUSS_READS.
tests/unit/test_terms_archive.py -- 16 more tests (map per plaquette, the Gauss-law parity on encoded states of both sectors,
structure of zero/gauss circuits, refusal of a non-cx outer gate); the old "zero raises NotImplementedError" assertion updated.
Numbers (theta = dt, g2 = 4, local covers; 2x4 capped at 400 columns), error / CX:
  2x2 p0: zero 6.12e-02 / 111, gauss 2.45e-14 / 111;  2x3 p0,p1: 3.91e-02 / 111, 7.7e-14, 7.9e-14 / 113
  2x4 p0,p1,p2: 2.87e-02 / 111, gauss 7.6e-14, 2.97e-13, 7.8e-14 / 113, 115, 113.   (111 + 2 per 3-valent corner of c00, c11)
Acceptance F1 (6 rows, 2x4 slow included): 6 passed.  Re-runs: 4.1 ids + F1 + F2 19 passed; m1 26, m2 43, m3 80 non-slow, m3 twelve
slow 15, m4 H 4, tests/unit 277: all pass.  m4/m5/m7 non-slow: 36 failed/17 passed, 48/3, 79/0 -- all failures NotImplementedError
(no other E line).  Logs scratch/builder4/42-*.log, 42-numbers.txt.
