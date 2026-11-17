# Builder note -- step 4.1 (plan 003), 2026-11-17

Changed: src/fenc/terms/archive.py (entry: reads vendored JSON, ValueError on missing entry / invalid / sha256 mismatch;
program_circuit: executes the hashed bytes via compile()+exec from memory -- no __pycache__ in vendor, no disk cache);
src/fenc/terms/twelve.py (plaquette_archive implemented for outer="none": outer wires 12..27 removed, ValueError on any
instruction touching one, ancillas follow the 12 link qubits, meta archive_id/program_sha256/outer/variant "compressed";
"zero"/"gauss" -> NotImplementedError (step 4.2), other -> ValueError; build_term(variant="compressed", kind="plaq") calls it
with params.ARCHIVE["twelve"]; compressed diag/hop and "m7" still NotImplementedError (step 4.5 / M7); lru_cache decorator on
_hop_local_gates left in place).  New: tests/unit/test_terms_archive.py (10 tests incl. sha256 mismatch on a tmp copy).
Observed: every plaquette of 2x2, 2x3, 2x4: 111 CX, 9 rot, 104 fixed T, 4 ancillas, 16 wires; local-cover error 2.6e-14..3.5e-13.
Acceptance (m4 twelve + F2, slow incl.): 13 passed (C1 x6, C2 x2, C3, A1 x3, F2); the 7 other twelve ids (N1, N2 x3, S1 x3) fail
NotImplementedError (step 4.5).  Regressions: m1 26, m2 43, m3 80 non-slow, m3 twelve slow 15, m4 H 4, tests/unit 261: all pass.
m4 non-slow 39 failed/14 passed, m5 48/3, m7 79/0: only NotImplementedError.
Logs: scratch/builder4/41-*.log.
