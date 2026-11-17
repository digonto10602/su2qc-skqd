# Builder note -- step 4.3 (plan 003) + follow-up N1 of report 023, 2026-11-17

(a) N1: twelve.plaquette_archive(outer="gauss") now requires every outer-wire instruction to be one of an ADJACENT pair
cx(13,t),cx(15,t) / cx(21,t),cx(23,t) (either order, same non-outer target); otherwise ValueError (message mentions "rewiring").
An entry with no outer read (r05-F4-005) raises ValueError ("reads no outer wire ... use outer='none'") -- no unused read qubits.
Docstring updated.  Unit tests: 6 refused patterns, 4 accepted orders, outer-blind gauss, and the tester's exhaustive parity
check (2x2, 2x3 only; the 2x4 run is minutes) adopted, a few seconds.
(b) 4.3: src/fenc/terms/spinnet.py `_plaquette_compressed` (variant "compressed", kind "plaq"): archive r02-F1-002 at (0, -beta),
outer wires stripped by new `archive.strip_outer`, inserted into `build_wrapped(..., inner=...)`; meta archive_id, program_sha256,
variant, m.  src/fenc/terms/spinnet_wrap.py: when `inner` is supplied, meta["inner_span"] = [start, stop) of the inner circuit in
tc.circuit.data and meta["inner_wires"] = circuit wires of inner data 0..7 then the program's ancillas (general variant unchanged).
src/fenc/terms/archive.py: `strip_outer(qc, n_data, n_outer)`.  Other spinnet kinds with "compressed" and "m7" still NotImplementedError.
Numbers (theta = dt, g2 = 4; compressed vs general): 2x2 p0 35 CX, T(1e-6) 830 vs 58, 306; 2x3 p0/p1 105/105, 1172/1420 vs 128, 628/876;
2x4 p0/p1/p2 105/175/105, 1182/1758/1430 vs 128/198/128, 630/1206/878; t_fixed 16/96/176; 7 ancillas; errors on local covers
1.5e-15..1.7e-14 (2x4 capped at 400 columns).  T higher than general, as plan 003 section 2 predicts.
Acceptance (spinnet C1 x6, C2 x2, C3, A2 x3): 12 passed.  Regressions: 4.1+4.2 ids with the spinnet ids 31 passed; m1 26, m2 43, m3 80
non-slow, m3 spinnet slow 15, m4 H 4, unit 298; m4/m5/m7 non-slow 27/26, 48/3, 79/0 failed/passed, every failure NotImplementedError.
Logs: 43-*.log, 43-numbers.txt, regress43.sh.
