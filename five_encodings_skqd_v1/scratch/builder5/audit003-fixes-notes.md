# Audit 003 fixes N3, N4, N6 (builder)

## N3 -- deterministic 2x4 dt: option 1 (seeded ARPACK inside fenc.ks)
Chosen over option 2 (read ks_references.json): the committed file was itself produced by the unseeded route (its values carry the
same ~1e-15 noise, so they would freeze one random draw), it holds only the two study points while `ks.reference(m=...)` accepts any
mass, and it would add a hidden file dependency to every M1/M3/M4/M5 call. Option 1 keeps `reference()` a pure function of
(Lx, g2, twoB, m) and the m1 tests unchanged.
Code: `src/fenc/ks.py` -- sectors with dim <= skqd.exact.DENSE_MAX (4000: 2x2, 2x3) use the package route unchanged (dense eigh);
larger sectors (2x4) call scipy eigsh (SA, k = 6 levels; LA, k = 1) with v0 = default_rng(SEED=20261116).standard_normal(dim), tol 1e-12
(package: 1e-10 / 1e-8, v0 = None).  `ks.reference_route(Lx, twoB)` names the route.  `EIGENSOLVER_NOTE` (provenance) rewritten.
Evidence (scratch/builder5/dtprobe.py, dtcompare.py; hex of E0, emax, dt for 12 cells):
 - 3 fresh processes at OMP/OPENBLAS/MKL_NUM_THREADS=1: bit-identical for all 12 cells.
 - 3 fresh processes at default threads (3 cores): identical among themselves, but differ from the 1-thread bits in the 2x3 and 2x4 cells
   (BLAS/LAPACK reduction order, also in the package's dense eigh at 2x3): bit identity holds for a FIXED thread count.  Our jobs run
   with the three thread variables = 1.
 - Relative difference of dt to the package route (one draw): 2x2, 2x3 exactly 0 (same dense route); 2x4: 7.3e-16, 1.9e-15, 1.7e-15,
   2.7e-15 (worst 2.7e-15 <= 1e-14).  E0 <= 3.5e-15, Emax <= 3.0e-15 relative.
 - 2x4 dt (g2=4, B=0) = 0.11469820342078275; time of the seeded route 3.3 s (B=0), 0.1 s the others (cached model), 0.13 GiB.
Tests: tests/unit/test_ks_reference_seeded.py (2 fresh subprocesses compare bits; package agreement <= 1e-14; route and 2x2/2x3 identity);
tests/unit/test_provenance_and_full_space.py (note text updated).  m1 acceptance (R1 uses TOL_DT = 1e-9 / 1e-14, K2 1e-12): 27 passed.

## N4 -- global phase
`src/fenc/terms/twelve.py`: `QuantumCircuit(..., global_phase=qc.global_phase)` in the outer none/gauss path ("zero" returns qc itself).
Test: tests/unit/test_terms_archive.py::test_plaquette_archive_keeps_the_global_phase_of_the_program (phase 0.7, modes none/zero/gauss).

## N6 -- refusal check
`scripts/m4_counts.py`: `is_outer_wire_refusal(e)` (ValueError whose text contains "instruction on outer wires"); `run_f2005` re-raises any
other ValueError.  Tests in tests/unit/test_m4_counts_script.py (helper; real refusal recorded; foreign ValueError re-raised).

## Would the committed 2x4 results change?  (spinnet 2x4, regenerated into scratch/builder5/counts_2x4_out, 127 s + 102 s, 1.03 GiB)
Ignoring provenance and wall times, vs results/counts|verify/{general,compressed}_spinnet_2x4.json:
 - CX, CZ (all-to-all and routed), T(1e-6), n_rot, ancillas, wires, statuses: IDENTICAL.
 - rz, n_1q, depth of the transpiled step/term: +-1..4 (e.g. general step rz 4331 -> 4333, depth 11920 -> 11917; compressed rz 4158 -> 4162):
   the same transpiler jitter that the unseeded dt already produced between the committed files.
 - theta in the verify files changes in the 16th digit (0.11469820342078255 -> ...75); step errors move by ~1e-15 (max 1.008e-13 -> 1.014e-13
   general, 8.77e-14 -> 8.76e-14 compressed): same noise, all <= 1e-10.
Verdict: no number that enters a comparison changes; the files differ in 1q counts/depth/theta noise and provenance.  Regenerating is
optional but would make the committed 2x4 theta equal to the one M5 uses (lsh and twelve 2x4 not rerun; the same mechanism applies).

## Regressions (scratch/builder5/regress53.log): m1 full 27 passed (242 s); m3 non-slow 80; m4 non-slow 53; m4 slow 15; m3 slow 45;
tests/unit 353; m5 ids U1/U2/T1/T2 12, D1-D3 9; m5 non-slow 32 failed / 19 passed and m7 non-slow 79 failed, all NotImplementedError.
