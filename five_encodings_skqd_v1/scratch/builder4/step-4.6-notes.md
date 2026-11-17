# Builder note -- step 4.6 (plan 003), 2026-11-17

New: scripts/m4_counts.py (imports step-3.9 helpers from scripts/m3_counts.py: row helpers, timed step CZ, package baseline; fenc.counts,
fenc.verify).  CLI: --only enc,L (repeatable), --what counts|verify|f2005|table|all, --out DIR (default results/), --general-dir DIR
(where general_*.json are READ for the table; default results/counts), --step-cz-timeout, --dry-run (needs --out != results/).
Writes counts/compressed_<enc>_2x<L>.json, verify/compressed_<enc>_2x<L>.json, verify/twelve_r05_F2_005_2x<L>.json (twelve),
counts/table_variants.json.  Provenance once per run (provenance + derive); no logging into the study folder.
Note: table_variants.json lists exactly the selected (enc, L); per-(enc,L) jobs with --what all overwrite it, so the committed table must
come from a run covering all nine (e.g. a last `--what table` call over the finished counts files).  Package synthesis row: spinnet only
(m3_counts.baseline_row, checked against data/enc_compare); lsh/twelve get an explanatory note.
Tests: tests/unit/test_m4_counts_script.py (9 tests, tiny dry runs: file set, row formats, --only validation, missing-source reporting).
Full run into scratch/builder4/m4_out (not results/), cores 15-17, one job per (enc, L), peak RSS = max over the process tree:
 twelve 2/3/4: 15.1/39.5/212.3 s, 0.25/0.36/2.57 GiB; spinnet: 6.6/24.3/90.2 s, 0.27/0.28/1.03 GiB; lsh: 7.9/21.5/82.0 s, 0.27/0.29/1.03 GiB.
All 21 files status PASS.  Max verify errors (terms + steps): twelve 3.1e-13/1.6e-12/7.6e-13, spinnet 1.3e-14/7.5e-14/8.8e-14,
lsh 1.7e-14/8.9e-14/9.6e-14 (2x2/2x3/2x4).  r05-F2-005: zero error min 0.061/0.039/0.029 (g2 = 4; 0.206/0.128/0.092 at g2 = 2), gauss
max 2.5e-14/8.1e-14/3.2e-13; gauss CX 111, 113, 113/115/113 (zero 111).  Step CX general -> compressed (whole-step CZ mode for all):
twelve 2486->2303, 4428->4062, 6370->5821; spinnet 298->275, 1756->1710, 4370->4301 (package synthesis 254, 2382, 70230); lsh 370->347,
1918->1872, 4622->4553.  Logs m4_logs_*.log, m4_full_run.log, run45full.sh.
