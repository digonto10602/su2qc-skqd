# Tester report 028 -- M5 step 5.1 (`single_flip(..., sector_known=False)` and `scripts/m2_decoder.py --statistic/--out/--only`), mode `step`

- Date: 2026-11-17
- Git: `e97810c0` (HEAD), working tree with uncommitted step-5.1 changes (modified: `src/fenc/decoder_stats.py`, `scripts/m2_decoder.py`, `tests/unit/test_decoder_stats.py`, `tests/unit/test_provenance_once.py`; `git status` under `results/`, `vendor/`, `tests/acceptance/` is empty before and after my runs)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), §5 M5 row 5.1, §4.2, §3.2, METHODS §10 "Sector knowledge" / §11, audit 002 N2
- Related reports: `reports/tests/027-m4-step-4-6-m4-counts.md` (previous step). Builder note read: `scratch/builder5/step-5.1-notes.md`. Every number below was measured by me (the builder's outputs were only used as a comparison).
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17`, 1 OMP/BLAS/MKL thread, `PYTHONDONTWRITEBYTECODE=1`, pytest via `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2`. Scripts, logs, my outputs: `scratch/tester/028/` (`indep.py`, `indep.json`, `spin.py`, `cmp.py`, `*.log`, `out/`, `out_known/`). Nothing written into `results/`.
- Orientation: `graphify query "single_flip sector_known decoder_stats"` (the only caller of `single_flip` in the study is `scripts/m2_decoder.py`, the locked `test_decoder_sector.py` and the unit tests, all run below).

## Verdict: PASS

All locked ids D1, D2, D3 are green (9/9, slow row included). My independent no-sector loop over every single-bit flip reproduces the builder's counts exactly for all six cells I could loop exhaustively. `twelve` and `lsh` detect every flip without the sector. The `known` statistic is identical to the committed `results/decoder/*.json`. No regression: unit 337 passed, m2 47 passed, m4 non-slow 53 passed, m5 non-slow 8 passed + 43 `NotImplementedError` (pending), m7 non-slow 79 `NotImplementedError` (pending). No failures. Observations O1-O4 below.

## Commands run (all from `five_encodings_skqd_v1/`, env as above)

```
git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # repo root; empty
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                    # empty
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)                                                  # rc 0, before and after all runs
taskset -c 15-17 vendor/.../tools/pytest-safe -n 2 -v $S/tests/acceptance/m5/test_decoder_sector.py                    # 9 passed in 2.63 s
taskset -c 15-17 python -I scratch/tester/028/indep.py        # independent loop (codec API only)
taskset -c 15-17 python -I scratch/tester/028/spin.py         # spinnet known vs no-sector, own loop
taskset -c 15-17 python scratch/builder4/peakrun.py python scripts/m2_decoder.py --statistic nosector --out scratch/tester/028/out   # 9.3 s, 0.21 GiB
taskset -c 15-17 python scratch/builder4/peakrun.py python scripts/m2_decoder.py --statistic known   --out scratch/tester/028/out_known # 7.5 s, 0.22 GiB
python -I scratch/tester/028/cmp.py                           # file comparison, script vs mine
pytest-safe -n 2 -q $S/tests/unit                             # 337 passed in 48.1 s
pytest-safe -n 2 -q $S/tests/acceptance/m2                    # 47 passed in 14.6 s (slow included)
pytest-safe -n 2 -q -m "not slow" $S/tests/acceptance/m4      # 53 passed in 33.6 s
pytest-safe -n 2 -q -m "not slow" $S/tests/acceptance/m5      # 8 passed, 43 failed (all NotImplementedError)
pytest-safe -n 2 -q -m "not slow" -rfE $S/tests/acceptance/m7 # 79 failed (all NotImplementedError)
```

## Check table

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1a | lock: `git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini` | empty | empty | exact | PASS |
| 1b | lock: untracked files in `tests/acceptance` | empty | empty | exact | PASS |
| 1c | `sha256sum -c SHA256SUMS --quiet` (vendor), before and after | rc 0, no output | rc 0, no output | exact | PASS |
| 2 | `m5/test_decoder_sector.py` D1 (4 rows), D2 (2x2, 2x3 slow), D3 (3 rows) | 9 passed | 9 passed, 0 skipped | exact | PASS |
| 3a | `twelve` 2x2 no sector, own loop (scalar `decode(key, None)`), 2B=0 / 2B=2 | all flips detected | 7160/7160, 3600/3600 | exact | PASS |
| 3b | `lsh` 2x2, same | all detected | 456/456, 240/240 | exact | PASS |
| 3c | `lsh` 2x3, same | all detected | 16248/16248, 10224/10224 | exact | PASS |
| 3d | `twelve` 2x3, own loop with vectorised `accepts(keys, None)` (1005180 and 605583 flips) | all detected | 1005180/1005180, 605583/605583; 0 mismatches of 20000 + 20000 flips against scalar `decode(key, None)` (seed 28) | exact | PASS |
| 3e | random_acceptance, own brute-force count over all $2^n$ strings with `accepts(., None)`: `twelve` 2x2 ($n=20$), `lsh` 2x2 ($n=12$), `lsh` 2x3 ($n=24$), `spinnet` 2x2, 2x3 | $\#\text{accepted}/2^n$ equals the script's `random_acceptance` | 752/$2^{20}$ = 7.1716e-4; 82/$2^{12}$ = 2.0020e-2; 1727/$2^{24}$ = 1.0294e-4; 82/$2^{8}$ = 0.3203125; 1727/$2^{13}$ = 0.2108154 | $<10^{-18}$ absolute | PASS |
| 3f | random_acceptance `twelve` 2x3 ($n=33$, no brute force possible): own union of `encode` supports (74560) and $\sum_{2B'} $`support_count` $/2^{33}$ | equal | both 74560 → 8.67993e-6; script 8.67993e-6 | $<10^{-18}$ | PASS |
| 3g | `spinnet` drop at 2x2 2B=0 (own loop, scalar `decode` with target vs `None`) | 0.894737 → 0.473684 | 272/304 = 0.894737 → 144/304 = 0.473684 | exact counts | PASS |
| 3h | `spinnet` other cells, own loop | script = mine | 2x2 2B=2: 1.000 → 96/160 = 0.600; 2x3 2B=0: 0.830474 → 3656/8801 = 0.415407; 2x3 2B=2: 0.907548 → 2875/5538 = 0.519140 | exact counts | PASS |
| 4a | `--statistic nosector --out DIR` writes only the 9 `*_nosector.json` files | 9 files, none else | 9 files (`{twelve,spinnet,lsh}_2x{2,3,4}_nosector.json`), 0 known files | exact | PASS |
| 4b | script nosector rows = my independent counts (12 cells, flips, detected, random_acceptance) | equal | 12/12 OK (`cmp.py`) | exact | PASS |
| 4c | `--statistic known --out DIR`: 9 files equal committed `results/decoder/{enc}_2x{L}.json` (ignoring `provenance`, `wall_s`, `wall_s_total`, `sector_known`) | identical | 9/9 IDENTICAL; every new `sector_known` is `true` at file and row level | exact | PASS |
| 4d | committed `results/decoder/` unchanged and has no `*_nosector*` | 0 nosector files | 0; `git status results` empty | exact | PASS |
| 4e | provenance captured once | all provenance fields (except per-file `parameters`) identical across the 9 files | same `git_commit`, dirty flags, `timestamp_utc`, `command`, `seeds`, `sha256` in all 9; `command` = `python scripts/m2_decoder.py --statistic nosector --out ...`; `git_dirty_study` True (my uncommitted tree, expected) | exact | PASS |
| 5 | `git diff tests/unit/*`: changes follow from the new outputs, no physics assertion weakened | see "Unit-test edits" | follows; nothing weakened | review | PASS |
| 6a | `tests/unit` | all pass | 337 passed (330 of report 027 + 7 new parametrised rows) | - | PASS |
| 6b | m2 full (47 tests, slow included) | all pass | 47 passed | - | PASS |
| 6c | m4 non-slow | all pass | 53 passed | - | PASS |
| 6d | m5 non-slow | 8 pass (D1 x4, D2 2x2, D3 x3), rest NotImplementedError | 8 passed, 43 failed, 43/43 `NotImplementedError` (20 step 5.2 `sample`, 5 step 5.3 `solve`, 18 step 5.4 `run_cell`) | - | PENDING (not failures) |
| 6e | m7 non-slow | NotImplementedError only | 79 failed, 79/79 `NotImplementedError` (step 7.1 evaluator, M7 variant) | - | PENDING (not failures) |

Detected fraction without the sector, all lattices (script output, `scratch/tester/028/out/*.json`; row `B=0` is 2B=0, `B=1` is 2B=2):

| encoding | 2x2 B=0 / B=1 | 2x3 B=0 / B=1 | 2x4 B=0 / B=1 | mode |
|---|---|---|---|---|
| `twelve` | 1 / 1 | 1 / 1 | 1 / 1 (string-level stderr 0.0; 2000 strings per sector, 92000 flips at B=0) | exhaustive, 2x4 sampled |
| `lsh` (12/24/36 register) | 1 / 1 | 1 / 1 | 1 / 1 | exhaustive |
| `spinnet` (known in brackets) | 0.473684 / 0.6 (0.894737 / 1) | 0.415407 / 0.51914 (0.830474 / 0.907548) | 0.385588 / 0.466669 (0.804096 / 0.861752) | exhaustive |

## The "all sectors" question (check 3, builder's flag)

At 2x2 the basis has $2B\in\{-4,-2,0,2,4\}$ (2x3: $\{-6,\dots,6\}$), not only the two studied sectors $2B=0,2$. Reading: "random_acceptance over all sectors" $=\sum_{2B'\in\text{basis}}$`support_count`$(2B')/2^{n}$, i.e. every `twoB` of the basis. **I agree with the builder's reading, for three reasons, each measured.**
1. It is the exact acceptance probability of the decoder with `target_twoB=None`: my brute force over all $2^n$ strings counted 752 / 82 / 82 / 1727 / 1727 accepted strings (twelve 2x2, lsh 2x2, spinnet 2x2, lsh 2x3, spinnet 2x3), equal to $\sum_{2B'}$`support_count` in each case, and the supports of different sectors do not overlap (`support_union` = sum). A sum over only $2B=0,2$ would not be the acceptance of that decoder (for `lsh` 2x2: 58 of 82 strings).
2. It is what the locked test asserts: D1 uses `len(allw)/2**n` with `allw` = codewords of every basis state; D2 uses `sorted(set(skqd_model(Lx).basis.twoB))`.
3. METHODS §10 words it as "over all sectors". Plan §4.2's one-line wording is compatible. Sectors outside the basis cannot arise: the brute force shows the no-sector decoder accepts no string beyond the basis supports.

## Unit-test edits (check 5), from `git diff`

- `test_provenance_once.py`: test renamed `..._nine_outputs_...` → `..._eighteen_outputs_...`; `len(files) == 9` → `18`, because `main()` with the default `--statistic both` now writes 9 known + 9 `*_nosector` files; added an assertion that the nine `*_nosector.json` names are exactly the expected set; dummy `single_flip` gained `sector_known=True` and the key `n_strings` (the script copies `n_strings` into `with_sector`). All previous assertions (dirty flag false, one `timestamp_utc`, three encodings, seeds, script hash) remain unchanged and now run over 18 files. Nothing weakened.
- `test_decoder_stats.py::test_script_modes`: same dummy changes; the mode assertion `f.name == "twelve_2x4.json"` became `f.name.startswith("twelve_2x4")`, which is needed so that `twelve_2x4_nosector.json` is also required to be `sampled`. This is stricter (applies to 2 files instead of 1), not weaker. Three new tests added (default key, an independent 2x2 hand loop for all three encodings with `target_twoB=None`, sampled subset property); they pass and I checked their assertions against my own loop.

## Observations

- O1. `--statistic nosector` still computes the known statistic (it is embedded as `with_sector` in each nosector row) but writes only the nosector files; this is as intended and I confirmed the file list (4a). Its 9.3 s wall vs 7.5 s for `known`.
- O2. `twelve` 2x4 uses 2000 sampled strings per sector; detected fraction 1 exactly gives string-level stderr 0.0, so only "no undetected flip among $2000\times46$" is established there (plan: "2x4 `twelve`: sampled"). The 2x4 numbers of all encodings and the $n=46$/36/18 `random_acceptance` rely on `support_count`, which I did not brute-force (impossible for $n=46$; the same function was verified against brute force at every smaller size above). `spinnet`/`lsh` 2x4 counts are the script's and were not independently re-looped by me.
- O3. `scripts/m2_decoder.py --only` was not exercised by me (the builder's unit test covers parsing indirectly); not needed for the done-check.
- O4. `~/.claude/bin/next-num reports/tests ...` returned `001` for this repo layout; I used `028` as instructed.

Raw numbers: `scratch/tester/028/indep.json` (per cell: support per sector, brute-force acceptance, flips, undetected), logs `nosector.log`, `known.log`, `unit.log`, `m2.log`, `m4.log`, `m5.log`, `m7.log`. Seed of the only stochastic piece (cross-check subset): 28; the script's own seed 20261116.
