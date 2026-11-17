# Step 6.1 notes (builder, plan 003 section 5 M6 row 6.1)

Files
- `scripts/m6_report.py` (new): renderer and `--check`.
- `tests/unit/test_m6_report_script.py` (new): 10 tests on a synthetic JSON set (built in the test file).
- `scratch/builder6/report_out/`: trial render from the committed `results/` (not committed material; the coordinator renders `results/report` on a clean worktree).

Commands (cores 15-17, BLAS threads 1, FENC_SRC unset, PYTHONDONTWRITEBYTECODE=1)
- render: `python scripts/m6_report.py --out scratch/builder6/report_out`
- check: `python scripts/m6_report.py --check --out scratch/builder6/report_out` (default `--out` for --check is `results/report`)
- options: `--results DIR` (default `results/`; folders models/ decoder/ counts/ verify/ skqd/)
- unit: `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2 $PWD/tests/unit/test_m6_report_script.py`

Results
- trial render 3 s, 18 files (1 md, 14 csv, 3 pdf); `--check` PASS twice, and with PYTHONHASHSEED=1 / 12345, TZ=Asia/Tokyo, LC_ALL=C.
- tests/unit not slow: 389 passed (72 s); tests/acceptance/m5 not slow: 51 passed (8 s).

Decisions and points to flag
- The ONLY non-JSON input is `skqd.lattice.Ladder(Lx).links` (direction x or y of link l, to group hopping terms by link type). Everything else comes from results/*.json. Flagged because the plan says "JSON only".
- Source gate: `git_dirty_study` must be exactly False (a missing flag also fails) and `provenance_errors` empty, else `ReportError` and exit 2, no output written. All 78 committed files pass.
- Cross-checks that stop the run: decoder blind-file `with_sector` block equals the known file; n_qubits equal across counts/decoder; step shares add up to the step total; `table_variants.json` agrees with the counts files; eps_T of every counts file is 1e-6 (the column names say T(1e-6)). `skqd/summary.json` "first shots" is compared with the renderer's own value and the number of agreeing entries is printed (72 of 72).
- Recall is shown only as a secondary, tie-dependent number (mean, min, max over seeds); the primary support metric is the captured weight. A tie-closed range cannot be computed from the JSONs (needs the exact ground-state vector), so the report says so.
- Certificates: no `kato_temple` key anywhere (regex-tested, the synthetic records contain it); `kato_temple_exact_E1` labelled "simulator only"; `weinstein`-based numbers (T7d width) only over records with `gap_assumption_holds`; explicit sentence for 2x4 B=1 (0 of 270 records have the gap condition).
- T count: T(1e-6) is per rotation; T4 has "rotations x 1e-6" per step. No equal-total-accuracy column (needs re-synthesis; not in any JSON).
- r05-F2-005 rows have no T(1e-6) (verify JSON counts CX only); the table says "not computed". The package-synthesis baseline has no T either (continuous angles); the table says so.
- Audit 003 N1 (local cover) is quoted as a cited caveat without a number; no audit number appears in the report. Audit numbers N5 etc. are not used. No prototype or plan number appears (the strings in the prose that look like numbers are derived from JSON in code; "12-qubit", "3- or 6-qubit register" etc. are encoding definitions from METHODS 4-6).
- Markdown shows the T7b table only at shots 100 / 10^4 / 10^5 (constant SHOW_SHOTS) and merges rows whose subspaces are identical for every seed (computed from indices_sha256): at 2x2 all three coincide, at larger lattices spinnet = lsh. The CSV has every shot value and every encoding separately.
- Provenance table in the md lists the sha256 in full; includes `timestamp_utc` from each JSON (not the render time).

Determinism
- sorted file order; `math.fsum` for means; floats via repr (CSV) or fixed format; no render time, no absolute paths in the output (the check message prints the results path, the files do not).
- figures via `matplotlib.figure.Figure` (no pyplot, no backend), `layout="constrained"`, DejaVu Sans, Type 3 fonts, `savefig(format="pdf", metadata={"CreationDate": None, "Creator": ..., "Producer": "matplotlib"})`; byte-identical across processes, hash seeds, TZ and locale on this machine and matplotlib 3.10.9. Different matplotlib versions can change PDF bytes (the check is for one environment).
