# Step 5.5 notes (builder)
Report-033 fixes: N1 (METHODS Kato-Temple direction: alpha >= E1 by interlacing, KT needs alpha <= E1), N2 (tol 1e-12, ncv=min(|B|,40), gap absolute for |w0|<1),
N3 (skqd_run.DEGENERATE_DENSE_MAX = 6000: ValueError above it; unit tests; METHODS clause).
scripts/m5_skqd.py: job = (enc, L, g2); records from run_cell + wall_s; file rewritten after each record (PARTIAL -> DONE/INCOMPLETE/FAIL);
parts (--sector/--shots/--seeds restrictions) get a suffix _B<b> _s<shots> _r<seeds>; --time-limit-s lists the rest under not_run; exceptions under failures
(exit 1); --what summary merges every record file (duplicates checked, conflicts FAIL) and writes summary.json with per-cell/shots mean/min/max,
first grid value with max error <= 1e-2 / 1e-3 (needs all 5 seeds), and the machine checks (1620 records or missing with measured reasons, variational_ok,
zero rejected, spinnet = lsh sha, 2x2 triples equal, provenance clean, single commit).  Status PASS / INCOMPLETE / FAIL.
Trial (all 18 jobs into scratch/builder5/m5_out, three streams in parallel on cores 9-17): 1620/1620 records, every check True except provenance_clean
(False because the trial output sits inside the study folder, which has uncommitted changes) -> status FAIL for that reason only.  540 spinnet/lsh pairs and
180 2x2 triples equal.  Reproduces R002 b.3: twelve 2x3 g2=4 B=0, 1e4 shots error 2.9e-5..6.6e-5 (planner prototype 2.9e-5..6.7e-5).
Job wall times (s) / peak RSS (GiB), g2=4 | g2=2:  2x2 all encodings 0.3-0.9 | 0.3-0.9 (0.07);  2x3 lsh 2.3 | 4.0, spinnet 2.1 | 3.3, twelve 5.3 | 12.1 (0.10);
2x4 lsh 58.6 | 125.7 (0.43|0.59), spinnet 56.1 | 124.0 (0.42|0.59), twelve 88.6 | 153.1 (0.52|0.68; 134 s standalone).  Sum = about 640 s for the 18 jobs.
Longest job 153 s << 30 min: no splitting needed; part files exist for it.
