# Builder note -- step 4.4 (plan 003), 2026-11-17

Changed: src/fenc/terms/lsh.py build_term -- variant "compressed", kind "plaq" = the unchanged transcoder wrapper `_wrap` around the
compressed spin-network plaquette (`build_term("spinnet", ..., "compressed")`); meta derived True, archive_id None, derived_from;
meta["inner"] = the spin-network term's meta (its inner_span/inner_wires index the spin-network circuit).  Compressed diag/hop, build_step
compressed and "m7" still NotImplementedError (step 4.5 / M7).  tests/unit/test_terms_archive.py: 8 more tests.
Numbers (theta = dt, g2 = 4): lsh compressed CX / n_rot / t_fixed / T(1e-6) / wires / local-cover error (general CX / T):
 2x2 p0 107/13/80/894/19/5.8e-15 (130/370); 2x3 p0,p1 229/17,21/204/1280,1528/25/1.3e-14,1.4e-14 (252/736,984);
 2x4 p0,p1,p2 229,351,229 / 17,25,21 / 204,328,204 / 1290,1910,1538 / 25,31,25 / 1.4e-14,2.4e-14,1.4e-14 (252,374,252 / 738,1358,986).
Transcoder CX around the plaquette (T + T^dag = lsh minus spinnet compressed): 72 (2x2), 124 (2 corners 3-valent), 176 (4).
Acceptance lsh C1 x6, C2 x2, C3, A3 x3: 12 passed.  Regressions: ids 4.1-4.4 43 passed, m1 26, m2 43, m3 80 non-slow, m3 lsh slow 15,
unit 305, H 4; m4/m5/m7 non-slow 18/35, 48/3, 79/0 failed/passed, all NotImplementedError.  Logs 44-*.log, regress44.sh.
