# Step 5.4 notes (builder)
run_cell: circuits c = 4 i + (k-1) from ks.coarse_states (cached, 4 cells), sample with circuit_rng(seed, shots, c), merge counts, subspace, solve;
adds name, Lx, g2, m, twoB, shots, seed, n_circuits, shots_total, accepted, rejected, strings; keep=True adds "indices".
solve: new kw route=None|"dense"|"sparse"; auto = sparse for |B| > 4000. Output key "route" in {dense, sparse, dense-degenerate}.
Sparse: eigsh(k=2, SA, tol=1e-12, ncv=min(n,40), v0 = default_rng(20261116).standard_normal(n)); degenerate lowest pair (rel gap <= 1e-8) ->
the block is diagonalised densely with numpy.linalg.eigh and column 0 is used (the package convention); needs a dense block (flag for large |B|;
not expected for |B| > 4000: the sector ground state is non-degenerate).
METHODS section 11: sparse-route sentence + O2 + O1 clauses added (marked coordinator, report 032).
Sparse vs dense, 2x4, g2 = 4 (bench_sparse.log): 2B=2 |B|=4100: |dER| 8.0e-15, |drH| 1.3e-15, |dKT| 1.6e-13 (dense 10.6 s, sparse 0.02 s); 2B=2 5500: 1.7e-14, 6.7e-16;
2B=0 5000: 1.4e-14, 8.0e-15. Whole sectors by the sparse route: 2B=2 |B|=8934 and 2B=0 |B|=12843 in 0.0-0.1 s, ER-E0 = -2.7e-15 / -4.4e-15, rH 2.7e-14 / 1.4e-14.
Timings (cell_time.py, 1 thread): slowest slow acceptance row R1[4-2.0-2-1000] 9.4 s test time (4.7 s standalone, 0.21 GiB); twelve 2x4 g2=4 B=0 1e5 shots:
16.6 s, 0.50 GiB, |B|=3232 (dense), 34679 strings; twelve g2=2 B=0 1e5: 14.3 s, 0.25 GiB, |B|=8927 (sparse); spinnet/lsh same: 7.7 s.
R4 (statistical bound, T16) passed on the first run, no tuning.
Regressions: m5 folder 57 passed incl slow (27 s); unit 369; m1/m3/m4 non-slow 26/80/53; m7 non-slow 79 failed, all NotImplementedError.
