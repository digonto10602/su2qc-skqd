# Step 5.2 notes (builder, plan 003)
Files: src/fenc/skqd_run.py (circuit_rng, sample; subspace/solve/run_cell remain stubs), tests/unit/test_skqd_sample.py (new, 8 tests),
tests/unit/test_skeleton.py (the `sample` stub assertion removed: it is implemented).
sample: ValueError for shape != (dim,), non-finite or |sum|psi|^2 - 1| > 1e-9; first generator use = rng.multinomial(shots, p) (package
sample_counts); unit codecs = codeword of each drawn label; twelve = class counts n_C then per class (ascending smallest label) multinomial
over strings in ascending key order with q_s = |A(s)|^2/sum; consistency check sum_s|A|^2 = w_C (AssertionError otherwise). Per-class overlap
tables T are cached per process (1 GiB budget, cleared when exceeded).
Slow T1 row [4-3000]: 9.85 s wall alone, 0.18 GiB peak (peakrun, scratch/builder5/t1_2x4.log).
