# Step 5.3 notes (builder)
O2: provenance() now records "threads" (OMP/OPENBLAS/MKL_NUM_THREADS and threadpoolctl's pools); EIGENSOLVER_NOTE carries the thread caveat;
docs/METHODS.md section 11 has the one-sentence reproducibility caveat marked (coordinator, audit 003 N3/O2).
ks._reference (2x4 route) now also returns the ground state (needed by solve for recall/captured weight; it must be seeded too, because
ties between symmetry-related |psi_b|^2 are broken by rounding): bits of E0/emax/dt unchanged (checked against dt_proc1.json).
subspace: decode(key, twoB) per measured string; rejects counted per reason; B = decoded labels + references.
solve (dense route): H block -> real if imag == 0 -> Hermitian symmetrise -> LAPACK evr with subset_by_index [0,1] (E_R, second Ritz value, psi_R)
-> r_H with the exact sparse H; support metrics from skqd.skqd.support_metrics with the exact ground state; extra key kato_temple_exact_E1.
Degenerate lowest value (relative gap <= 1e-8): falls back to numpy.linalg.eigh column 0 = the package's vector, because r_H depends on the
vector chosen inside the eigenspace (locked test V2 with 3 symmetry-related references hit this; evr gave r_H 1.458 vs eigh 1.620).
Identical to skqd.skqd.ritz: |dER| <= 5.3e-15, |drH| <= 3.1e-15 at |B| = 250..6000.
Timing: scratch/builder5/bench_solve.log (2x4, B = 1, g2 = 4, random subsets, 1 thread, cores 15-17; solve vs package ritz = full eigh):
  |B| 250: 0.01 / 0.01 s; 500: 0.03 / 0.08; 1000: 0.23 / 1.24; 2000: 2.12 / 13.8; 4000: 20.7 / 83.5; 6000: 63.9 / 263.6 (peak 3.6 GiB).
