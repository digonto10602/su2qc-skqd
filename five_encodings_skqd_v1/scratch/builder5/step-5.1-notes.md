# Step 5.1 notes (builder, plan 003)

Files: src/fenc/decoder_stats.py (sector_known keyword, key "sector_known"; False decodes flips with target_twoB=None and
random_acceptance = sum over all sectors of support_count / 2^n_qubits; True path unchanged: the 18 known rows regenerated in
scratch/builder5/m5_1_out are identical to results/decoder/*.json apart from the new key and wall_s);
scripts/m2_decoder.py (--statistic both|known|nosector, --out DIR, --only enc,L repeatable; writes <enc>_2x<L>_nosector.json whose
rows carry "with_sector"; provenance captured once, command line recorded); tests/unit/test_decoder_stats.py (+3 tests, 2 dummies
updated), tests/unit/test_provenance_once.py (script now writes 18 files).
Run of the script: scratch/builder5/m5_1_out (script log scratch/builder5/m5_1_script.log), 8.8 s wall, 0.21 GiB peak.
For the coordinator: `python scripts/m2_decoder.py --statistic nosector` on a clean tree writes only the 9 new files.
Sectors: 2x2 has sectors beyond 2B = 0, 2 (random_acceptance sums over every sector of the basis, as the acceptance test does).
