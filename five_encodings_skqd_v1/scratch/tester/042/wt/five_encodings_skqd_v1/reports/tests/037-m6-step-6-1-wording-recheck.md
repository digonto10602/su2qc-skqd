# Tester report 037 -- M6 step 6.1, re-check of the wording fixes R1 to R4 (mode `step`)

- Date: 2026-11-17
- Git commit: `11f933ea`, working tree with uncommitted `scripts/m6_report.py`, `tests/unit/test_m6_report_script.py` (and report 036); `HEAD` has no other change outside `scratch/`.
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (section 5, M6 row 6.1)
- Related: `reports/tests/036-m6-step-6-1-report-script.md` (first check and "Re-check after fixes", which defined R1 to R4)
- Raw numbers and my scripts: `scratch/tester/037/` (`out/` my render, `recheck.py` and `recheck_out.txt`, `mp/` monkeypatch test, `spot10.py`, `spot10_json.txt`)
- Environment: `taskset -c 13-17`, one BLAS thread, `unset FENC_SRC`, `PYTHONDONTWRITEBYTECODE=1`, `PATH=~/miniforge3/envs/coding/bin:$PATH`. pytest through `tools/pytest-safe -c $P/pytest.ini --rootdir $P` with absolute test paths. No source edited, nothing committed, nothing written outside `scratch/tester/037/` and this report.

## Verdict: PASS

R1 to R4 are fixed as the builder said, every number is reproduced from `results/*.json` (or, for the two support constants, from the package source), the render is deterministic, and the unit tests are green. I found no wrong number and no remaining overstatement. Two cosmetic wording points are listed in section 6 (not blocking).

## 1. Checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1 | `python scripts/m6_report.py --out scratch/tester/037/out` | 18 files, rc 0 | 18 files (1 md, 14 csv, 3 pdf) | -- | PASS |
| 2 | `--check --out scratch/tester/037/out`, run twice | identical | `CHECK PASS: 18 files identical` both times, rc 0 | byte-exact | PASS |
| 3 | `diff -rq` of my render and `scratch/builder6/report_out` | no difference | identical | byte-exact | PASS |
| 4 | `diff -rq` against my render of report 036 (`scratch/tester/036/out_r2`) | only the md differs (R1 to R4 sentences) | only `five_encodings_report.md` differs; the csv files and the 3 PDFs are unchanged | -- | PASS |
| 5 | R1 | see section 2 | PASS | -- | PASS |
| 6 | R2 | see section 3 | PASS | -- | PASS |
| 7 | R3 | see section 4 | PASS | -- | PASS |
| 8 | R4 | see section 5 | PASS | -- | PASS |
| 9 | `tests/unit/test_m6_report_script.py` | 15 pass | 15 passed in 5.6 s (13 before; new: `test_support_constants_are_read_from_the_package`, `test_certificate_ratio_exclusion_is_counted`) | -- | PASS |
| 10 | `tests/unit -m "not slow"` | green | 394 passed in 45 s (392 before + 2 new) | -- | PASS |
| 11 | plan section 9 lock commands; `sha256sum -c SHA256SUMS --quiet` in `vendor/su2qc-encoding-0eb4b72/` | no output, rc 0 | no output, rc 0 | exact | PASS |
| 12 | spot-check of 10 numbers for traceability | all found in a JSON | section 7: 10 of 10 | -- | PASS |

Counts: passed 394 (unit, includes the 15 of the m6 file); failed 0; pending 0; new failures versus report 036: 0. The acceptance tests of m1 to m5 were not re-run: nothing outside the report script and its test file changed since 036, whose regression run (253 passed) stands; the lock and vendor checks above confirm no acceptance file or vendored file moved.

## 2. R1: decoder sentence is an association, stated conditionally, and the condition holds

Rendered sentence (section 3, decoder bullet): "In these data the encoding with the fewest qubits (spinnet) also has the weakest sector-known detection (0.804-1.000, against 1.000 for the others). This is an association over three encodings, not a cause: what a decoder can detect depends on the redundant checks the encoding carries (the spin-network flags; the LSH Abelian Gauss-law bits; the 12-qubit code and Gauss checks), and the random acceptance $a$ in T2 shows how small the valid set is compared with all $2^{N_q}$ strings; the qubit count alone is not shown to cause it."

The wording is correct: it states the data, calls them an association, and names the mechanism (checks) as the thing that matters, without asserting that length causes weak detection. The earlier "per basis state" phrase is gone.

The condition behind it, recomputed from `results/decoder/*_2x*.json` (sector-known files; `recheck.py`):

| encoding | data qubits (2x2, 2x3, 2x4) | sector-known detected fraction per sector | minimum |
|---|---|---|---|
| spinnet | 8, 13, 18 | 2x2: 0.894737, 1.0; 2x3: 0.830474, 0.907548; 2x4: 0.804096, 0.861752 | 0.804096 (`spinnet_2x4.json`, $B=0$) |
| lsh | 12, 24, 36 | all 1.0 | 1.0 |
| twelve | 20, 33, 46 | all 1.0 (2x4 sampled) | 1.0 |

So spinnet has the fewest qubits at every lattice and the only detected fraction below 1: "0.804-1.000, against 1.000 for the others" is exactly the range of the data (maximum 1.0 at 2x2 $B=1$). The mechanisms named agree with the decoder files' reason keys (`flag`, `sector`; `site`, `agl_virtual`, `agl_link`; `code`, `gauss`, `sector`). The random acceptance $a$ column exists in T2 (spinnet 0.148 at 2x2 $B=0$ against 9.3e-3 `lsh` and 3.4e-4 `twelve`). The `twelve` 2x4 value is a sample; the bullet says so and points to the bound under T2.

## 3. R2: rule of three per sector, computed not typed

Source: `results/decoder/twelve_2x4.json`, `sectors["B=0"]` and `["B=1"]` (the only sampled decoder files; `twelve_2x4_nosector.json` is the sector-blind file of the same lattice).

| sector | mode | `strings_tested` | `flips` | `detected` | stored `detected_fraction_stderr` | $3/n$ |
|---|---|---|---|---|---|---|
| $B=0$ | sampled | 2000 | 92000 | 92000 | 0.0 | 0.0015 |
| $B=1$ | sampled | 2000 | 92000 | 92000 | 0.0 | 0.0015 |

Rendered: "per sector ($B=0$, $B=1$): 0 of 2000 sampled strings had an undetected flip (no undetected flip among 92000, 92000 flips in the respective sectors; stored standard error 0.0, 0.0 in the respective sectors); rule of three: the fraction of strings with an undetected flip is below $3/2000=0.0015$ at 95 % confidence, assuming independent strings." All of 2000, 92000, 0.0 and 0.0015 equal the JSON. The code (`sampled_decoder_text`) takes `n` from `strings_tested`, checks `detected == flips` in every sector and that all sectors have the same `n`, and otherwise falls back to a per-sector count statement; the bound is `3.0 / n`, not a typed constant. The three defects I listed in 036 (unit, "per sector", double sentence) are fixed: the unit is "fraction of strings with an undetected flip", the sentence is given once for both sectors, and the decoder bullet refers to it ("the bound is given once, under T2"). The earlier "184000 flips" pooled number no longer appears.

## 4. R3: false-positive definition and `support_constants()`

Rendered: "*False positives* are sampled labels whose weight in the exact ground state is below $1\cdot10^{-8}$ each; the *exact support* is the smallest set of labels carrying all but $1\cdot10^{-3}$ of $|\Omega|^2$ (both constants are those of `skqd.skqd.support_metrics`, read from the package source), and *exact support size* is the number of labels in it."

Against the package (`src/skqd/skqd.py`): `support_metrics(B, prob_full, eps=1e-3)` has `fp = int(np.sum(prob_full[B] < 1e-8))` and `S = exact_support(prob_full, eps)`; `exact_support` returns "the smallest set carrying $1-\varepsilon$ of the weight" (cumulative sum of the sorted weights reaching $1-\varepsilon$), so "all but $10^{-3}$" is correct, and `exact_support_size = len(S)`. Weight threshold $10^{-8}$ and tail $10^{-3}$ both match. `support_constants()` reads them with `inspect.signature(...).parameters["eps"].default` and a regular expression on `inspect.getsource` (`prob_full[B] < <number>`); it returns (0.001, 1e-08) on the real package.

Monkeypatch test (`scratch/tester/037/mp/run_mp.py`, loads `m6_report.py` by path, replaces `skqd.skqd.support_metrics` by test functions from `scratch/tester/037/mp/fake_sm.py`, then restores it; the package is not edited):

| patched function | `support_constants()` | expected | result |
|---|---|---|---|
| same shape (`eps: float = 1e-3`, `< 1e-8`) | (0.001, 1e-08) | read | PASS |
| `thr = 1e-8` then `prob_full[B] < thr` (pattern absent) | `ReportError: cannot read the constants of skqd.skqd.support_metrics` | raises | PASS |
| `eps=1` (default not a float) | `ReportError` (same message) | raises | PASS |
| `eps = 5e-3`, threshold `2e-7` | (0.005, 2e-07) | follows the source, proving nothing is typed | PASS |
| after restoring | (0.001, 1e-08) | restored | PASS |
| `main(["--out", ...])` with the pattern missing | rc 2, `REPORT ERROR: cannot read the constants...`, no `five_encodings_report.md` written | stops without output | PASS |

Note: these two constants are code constants of the package, not values in a results JSON; the report says "read from the package source" and the provenance table lists the package commit `1c95aafe`. I accept this (it is the same kind of input as the link direction of 036, section 5.5), and the failing-loudly behaviour is now tested by the new unit test `test_support_constants_are_read_from_the_package` and by my monkeypatch.

## 5. R4: rounding-floor exclusion counts

Rendered: "Records at the rounding floor (error below $1\cdot10^{-12}$) are left out of the ratio because it is then undefined: 2x2: 60 of 60; 2x3: 5 of 60; 2x4: 0 of 30 records with the gap condition."

Recomputed from `results/skqd/*_2x*_g*.json` (all encodings, both points, both sectors, 5 seeds), records with `shots == 100000` and `gap_assumption_holds`:

| lattice | records with the gap condition | with error $<10^{-12}$ | with error $\le10^{-12}$ | records in the ratio | ratio $r_H/(E_R-E_0)$ min, max |
|---|---|---|---|---|---|
| 2x2 | 60 | 60 | 60 | 0 | -- |
| 2x3 | 60 | 5 | 5 | 55 | 271.71, 41847.09 |
| 2x4 | 30 | 0 | 0 | 30 | 109.57, 322.08 |

The counts 60/60, 5/60, 0/30 equal the report, and the ratios equal "2x3: 271.7-41847.1; 2x4: 109.6-322.1". There is no boundary ambiguity: the 65 floor records all have $|{\rm error}|<4.0\cdot10^{-15}$ (largest $2.2\cdot10^{-16}$, smallest $-4.0\cdot10^{-15}$, all at least a factor 250 below the cut), and the smallest error kept in the ratio sample (85 records) is $4.26\cdot10^{-9}$, more than three orders above the cut, so "below" and "at or below" give the same counts. The new unit test `test_certificate_ratio_exclusion_is_counted` covers the arithmetic.

## 6. Remaining wording points (not blocking)

| # | location | point | suggested fix |
|---|---|---|---|
| W1 | T2 note, R2 sentence | "no undetected flip among 92000, 92000 flips ...; stored standard error 0.0, 0.0 in the respective sectors" is correct but reads awkwardly when both sectors give the same number | when all sectors agree, print once: "no undetected flip among 92000 flips per sector; stored standard error 0.0 in both" (the code already compares the sectors for $n$; extend it to flips and the error) |
| W2 | T7 intro, `exact support` | the support tail is described as "all but $1\cdot10^{-3}$ of $|\Omega|^2$"; precisely it is the smallest set whose weight is at least $1-10^{-3}$ | optional "at least $1-10^{-3}$"; no number changes |

## 7. Ten numbers traced to JSON (`spot10.py`, seed `random.Random(37)` for the table rows; raw output `spot10_json.txt`, `recheck_out.txt`)

| # | report location | value in the report | source and key | value found | result |
|---|---|---|---|---|---|
| 1 | T1, spinnet 2x2 (random row) | 8 data qubits, 21 / 15 wires, 13 / 7 ancillas | `counts/{general,compressed}_spinnet_2x2.json`: `n_qubits`, `steps[0].wires`, `steps[0].ancillas` | 8; 21 / 15; 13 / 7 | PASS |
| 2 | T3, lsh 2x3 general plaq (random row) | 252 CX, 8-12 rotations, T 736-984, CZ 238-252, depth 268-277, 13 ancillas, 31 wires | `counts/general_lsh_2x3.json`, `terms[plaq0, plaq1]`: `logical.cx`, `logical.n_rot`, `T_1e-6`, `cz_all_to_all.median`, `logical.depth`, `ancillas`, `wires` | 252, 8 and 12, 736 and 984, 238 and 252, 277 and 268, 13, 31 | PASS |
| 3 | T2, twelve 2x2 $B=1$ (random row) | 180 strings, 3600 flips, 0 undetected, $a=1.717\cdot10^{-4}$ | `decoder/twelve_2x2.json`, `sectors["B=1"]` | 180, 3600, detected 3600, 0.000171661 | PASS |
| 4 | T4 shares, spinnet 2x4 compressed (random row) | 4301 CX, $T=159838$, hop CX 3884 (90.3 %), plaq 385, diag 32 | `counts/compressed_spinnet_2x4.json`: `steps[0]` and sum over `terms` by `kind` | 4301, 159838, 3884 (0.90305), 385, 32 | PASS |
| 5 | T7d, spinnet 2x4 $g^2=4$ $B=1$ (random row) | 45 records, gap holds 0, `kato_temple_exact_E1` available 15, contains $E_0$ 15 | `skqd/spinnet_2x4_g4.json`, `records` with `twoB=2` | 45, 0, 15, 15 | PASS |
| 6 | T7c, 2x3 $g^2=2$ $B=1$ at 1000 shots (random row) | error ratio 0.7957, size ratio 1.0511 (error means $3.06\cdot10^{-3}$, $3.85\cdot10^{-3}$; sizes 395.0, 375.8) | `skqd/{twelve,spinnet}_2x3_g2.json` | 0.003060028, 0.003845696, 395.0, 375.8 | PASS |
| 7 | T3 note, $\theta$ | 0.245, 0.156, 0.115 at 2x2, 2x3, 2x4 | `counts/*.json`, `provenance.parameters.theta` | 0.24501, 0.15644, 0.11470 | PASS |
| 8 | R2 sentence | 2000, 92000, 0.0, 0.0015 | `decoder/twelve_2x4.json` | section 3 | PASS |
| 9 | R4 sentence and certificate bullet | 60/60, 5/60, 0/30; 271.7-41847.1; 109.6-322.1; $r_H$ $6.42\cdot10^{-16}$ to $6.30\cdot10^{-2}$ | `skqd/*.json` | section 5 and 036 section C | PASS |
| 10 | R3 sentence | $1\cdot10^{-8}$, $1\cdot10^{-3}$ | package source `src/skqd/skqd.py` `support_metrics` (code constants, not a JSON) | 1e-8, 1e-3 | PASS (source named) |

I also scanned the new and changed sentences (the `diff` of the non-table text between 036's and this render: 5 paragraphs) for numbers: every number in them is in the list above or is a count/range from sections 2 to 5.

## 8. Return summary

VERDICT: PASS. Render deterministic (`--check` twice; byte-identical to the builder's `report_out`). Tests: 15 of 15 in `test_m6_report_script.py`, 394 passed in `tests/unit -m "not slow"`, failed 0, pending 0, new failures 0. R1: association stated conditionally, condition holds (spinnet 8/13/18 qubits, min detected fraction 0.804096, the others 1.0). R2: 0 of 2000 strings per sector, 92000 flips per sector, $3/2000=0.0015$, derived from `strings_tested`. R3: constants 1e-8 and 1e-3 equal `skqd.skqd.support_metrics`; `support_constants()` raises `ReportError` under monkeypatching when the pattern is missing (and `main` returns 2 without output). R4: 60/60, 5/60, 0/30, ratios 271.7-41847.1 and 109.6-322.1 recomputed. Two optional wording points (W1, W2).
