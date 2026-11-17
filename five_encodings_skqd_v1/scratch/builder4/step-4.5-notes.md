# Builder note -- step 4.5 (plan 003), 2026-11-17

Changed (src): terms/twelve.py, terms/spinnet.py, terms/lsh.py -- build_term(kind in diag/hop, variant="compressed") = the general
circuit gate for gate (built by the "general" call), meta["variant"]="compressed".  twelve/spinnet build_step(compressed) already
goes through _plain_step -> build_term.  lsh.build_step(compressed): [T, spin-network terms (compressed plaquettes), T^dag]; T/Td meta
variant set; plaquette terms in the lsh step carry derived=True, archive_id=None, derived_from; their inner_span/inner_wires are the
spin-network circuit's, unshifted (the same circuit object is used between T and T^dag).  "m7" still NotImplementedError.
Tests (unit): tests/unit/test_terms_archive.py now 70 tests (diag/hop general-equality, step structure and CX saving for 3 encodings,
lsh step layout); three older unit tests that asserted "compressed raises NotImplementedError" (test_skeleton::test_other_stubs,
test_terms_lsh::test_only_the_general_..., test_terms_spinnet plaq test) now assert it for "m7".
CX per step, theta = dt(B=0), g2 = 4, general -> compressed: twelve 2486->2303, 4428->4062, 6370->5821 (saving 183 per plaquette);
spinnet 298->275, 1756->1710, 4370->4301 (23); lsh 370->347, 1918->1872, 4622->4553 (23) [2x2, 2x3, 2x4].  T(1e-6) of the step:
twelve 9340/9332, 16096/16056, 23464/23410; spinnet 7074/7598, 55408/56496, 158182/159838; lsh 7138/7662, 55548/56636, 158398/160054.
Acceptance m4: all 68 pass incl. slow (N1 x3, N2 x9, S1 x9).  Slow S1 2x4 rows (single process, peak RSS of the process tree via
scratch/builder4/peakrun.py): twelve 10.1 s / 1.03 GiB, spinnet 25.6 s / 0.49 GiB, lsh 19.7 s / 0.49 GiB.
Regressions: m1 26, m2 43, m3 80 non-slow, m3 slow 45 (step rows 3), unit 321; m5 48 failed/3 passed, m7 79 failed -- all NotImplementedError.
Logs 45-*.log, 45-step-counts.txt, regress45.sh.
