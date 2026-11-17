# Tester report 036 -- M6 step 6.1, `scripts/m6_report.py` (mode `step`)

- Date: 2026-11-17
- Git commit: `5f73aa79`, working tree with uncommitted step-6.1 changes (`scripts/m6_report.py`, `tests/unit/test_m6_report_script.py`; nothing else outside `scratch/` is modified)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (section 5, M6 row 6.1)
- Related: `reports/audits/003-m3-m4-gate.md`, `reports/audits/004-m5-gate.md`, `reports/tests/035-m5-gate-full.md`; builder notes `scratch/builder6/step-6.1-notes.md`
- Raw numbers and my scripts: `scratch/tester/036/` (`out/` my render, `pick5.py`, `pick5_out.txt`, `numgrep.py`, `numgrep_out.json`, `png/`, `unit.log`, `acc.log`)
- Environment: `PATH=~/miniforge3/envs/coding/bin:$PATH`, `PYTHONDONTWRITEBYTECODE=1`, `unset FENC_SRC`, OMP/OPENBLAS/MKL threads 1, `taskset -c 15-17`.

## Verdict: PASS (with text corrections recommended, none blocks the done-check)

Every item of the row-6.1 done-check holds and every audit constraint is honoured. I found no wrong number. I found four text defects that a reader would notice (a mislabelled column header, a reference to a table that is not in the markdown, a missing statement that the gate counts are for one parameter point only, and an over-compressed statement of the sampled-decoder result), plus a few clarity points. They are listed in section 6 with location and suggested fix; the first four should be fixed before the coordinator renders `results/report` on the clean worktree.

## 1. Checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1a | plan 003 section 9 lock commands: `git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini`; `git ls-files --others --exclude-standard -- tests/acceptance` | no output | no output (run before and after all my commands) | exact | PASS |
| 1b | `sha256sum -c SHA256SUMS --quiet` in `vendor/su2qc-encoding-0eb4b72/` (the file lives there, not at the study root) | no output, rc 0 | rc 0, before and after | exact | PASS |
| 2a | `python scripts/m6_report.py --out scratch/tester/036/out` | 18 files, rc 0 | 18 files (1 md, 14 csv, 3 pdf), 2.4 s | -- | PASS |
| 2a | `--check --out scratch/tester/036/out` | identical | `CHECK PASS: 18 files identical to a fresh render` | byte-exact | PASS |
| 2a | `diff -r scratch/tester/036/out scratch/builder6/report_out` | no difference | no difference (PDFs included) | byte-exact | PASS |
| 2b | provenance table lists every source JSON with sha256 and git commit | 78 of 78 | 78 files in `results/{models,decoder,counts,verify,skqd}`, 78 of 78 sha256 values in the report equal my recomputation (`hashlib` on the file bytes) | exact | PASS |
| 2b | all `git_dirty_study` false | 78 of 78 false | 78 of 78 `False` (I read every JSON myself); `git status results` clean | exact | PASS |
| 2b | 5 sha256 recomputed by me (`random.Random(3601)`): `counts/general_spinnet_2x3`, `verify/twelve_r05_F2_005_2x4`, `counts/compressed_twelve_2x3`, `decoder/twelve_2x3_nosector`, `decoder/twelve_2x2` | match, and git commit equals the JSON's | all 5 hashes and commits (519ba460, 94942b5d, 84e1850d, 0046a7c4, fedebf5a) equal | exact | PASS |
| 2c | 5 numbers, `random.Random(36)` (script `pick5.py`), spread over T2, T4, T6, T7 (two) | each found in a JSON | see section 2 | see there | PASS (5 of 5) |
| 2d | no prototype or plan number | none | see section 3: 177 tokens of the report coincide with tokens of plan section 2/11 or R002; 159 are structural or trivially common; 18 are rounded SKQD values that equal the prototype because the production run reproduces it, and I recomputed each from the JSONs | -- | PASS (judged) |
| 3 | audit constraints (N1, N2, N4, N5 of audit 004; N5, N1 of audit 003; CX with T of the same row; LSH register; reason-split note) | all present | see section 4 | -- | PASS (one wording defect, see 6.2) |
| 4 | independent recomputation of the statements in "What it means" | each supported by its table | see section 5 | -- | PASS |
| 4 | T7a "shots needed" recomputed from the 18 skqd JSONs (max over 5 seeds, smallest grid value) | 72 entries equal | 72 of 72 equal, 0 mismatches | exact | PASS |
| 4 | figures rendered (`pdftoppm -r 90`, one 200 dpi crop) and read | axes, labels, units, curves match the tables | yes (section 5.3); two cosmetic points | -- | PASS |
| 4 | LaTeX: 271 distinct `$...$` segments parsed by matplotlib mathtext; 13 markdown tables checked for column count | no parse error, no ragged row | 2 mathtext-only limitations (`\ge`, `\frac12`, both valid LaTeX); 0 odd `$` lines; 0 ragged table rows | -- | PASS |
| 5 | link direction read from `skqd.lattice.Ladder(Lx).links` | not a number; consistent with the data | corroborated by the data (section 5.4) | -- | PASS (accepted, one hardening suggestion) |
| 6 | `tests/unit -m "not slow"` | green | 389 passed in 66 s | -- | PASS |
| 6 | `tests/unit/test_m6_report_script.py` | covers determinism, dirty refusal, no `kato_temple` | 10 passed in 6.2 s: `test_check_is_deterministic_and_detects_a_change` (byte-identical double render, `--check` rc 0/1, missing folder rc 1), `test_dirty_provenance_is_refused` (dirty flag, `provenance_errors`, missing flag: rc 2, no output written), `test_no_kato_temple_key_anywhere` (regex `kato_temple(?!_exact_E1)` over md and csv, synthetic records contain the key) | -- | PASS |
| regression | `tests/acceptance/m1..m5 -m "not slow"` (milestone-gate PASS in 035 stands; this is the step-mode regression) | green | 253 passed in 65 s | -- | PASS |
| regression | tests of later milestones raising `NotImplementedError` (PENDING) | -- | none collected for m6/m7 (no acceptance tests for M6 by plan) | -- | n/a |

Counts: passed 389 (unit) + 253 (acceptance m1-m5, not slow); failed 0; pending 0; new failures versus report 035: 0. `~/.claude/bin/acceptance-check` was not run, because plan 003 section 9 says it does not fit this subfolder; the two section-9 git commands replace it and print nothing.

I could not run one mutation test of my own (corrupt a copy of a results JSON and re-render; the sandbox refused the command). The builder's `test_dirty_provenance_is_refused` and `test_inconsistent_sources_stop_the_run` cover this; I read them and they assert rc 2 and no output file.

## 2. The five numbers (plan done-check c)

Seed: `random.Random(36)`, categories fixed by me beforehand (T2, T4, T6, T7, T7); the random choice picked encoding, lattice, sector, variant and shots. Script and raw output: `scratch/tester/036/pick5.py`, `pick5_out.txt`.

| # | table | value in the report | source JSON and key | value in JSON | result |
|---|---|---|---|---|---|
| 1 | T2, spinnet 2x2 $B=0$ | 32 undetected, detected fraction 0.894737, $a=1.48\cdot10^{-1}$ | `results/decoder/spinnet_2x2.json`, `sectors["B=0"]`: `flips`, `detected`, `random_acceptance` | 304 flips, 272 detected (so 32 undetected), 0.8947368421, 0.1484375 | PASS |
| 2 | T4, twelve 2x2 compressed | 2303 CX, $T(10^{-6})=9332$, 109 rotations, CZ 1859, 6 circuits | `results/counts/compressed_twelve_2x2.json`, `steps[0]`: `logical_whole_step.cx`, `T_1e-6`, `n_rot`, `cz_whole_step.min`, `n_circuits` | 2303, 9332, 109, 1859, 6 | PASS |
| 3 | T6, twelve 2x3 compressed plaquette | verification error $8.86\cdot10^{-14}$, 111 CX, `r05-F4-005` | `results/verify/compressed_twelve_2x3.json`, `terms[plaq*].error` (max over the 4 entries: 2 plaquettes x 2 points) | 8.8618e-14, 111, `r05-F4-005` | PASS |
| 4 | T7b, lsh 2x4 $g^2=4$ $B=1$, $10^5$ shots | mean error $9.08\cdot10^{-4}$, size 2051.4 of 8934, total $1.6\cdot10^6$, `gap_assumption_holds` 0 | `results/skqd/lsh_2x4_g4.json`, `records` with `twoB=2`, `shots=100000`: mean of `error`, `size`; `n_circuits`; `dim` | 9.0844e-4, 2051.4, 16 circuits, 8934, 0 of 5 gap | PASS |
| 5 | T7b, spinnet 2x4 $g^2=2$ $B=1$, $10^4$ shots | $1.84\cdot10^{-2}$, 3529.8, $1.6\cdot10^5$ total | `results/skqd/spinnet_2x4_g2.json`, same keys, `twoB=2`, `shots=10000` | 1.8369e-2, 3529.8, 16 circuits | PASS |

Further spot checks of the same kind: T2 `random_acceptance` $=358/2^{20}=3.414\cdot10^{-4}$ (twelve 2x2 $B=0$) and $38/2^{8}=0.1484$ (spinnet), $38/2^{12}=9.28\cdot10^{-3}$ (lsh): all equal the table. T7c `twelve` 2x3 $g^2=4$ $B=0$ 100 shots mean error $4.0599\cdot10^{-3}$ (5 records) equals the table's $4.06\cdot10^{-3}$.

## 3. Numbers that occur in plan 003 sections 2 and 11 or in R002 (done-check d)

Method (`numgrep.py`): all numeric tokens of the report body (provenance excluded: 1044 distinct) intersected with all numeric tokens of plan sections 2 and 11 plus all of `reports/research/002` (332 distinct): 177 hits. Every hit was then looked up as a token in the raw text of the 78 result JSONs. 159 hits occur in the JSONs (structural numbers: 2, 3, 4, 12, 24, 36, 100, 10000, CX and T counts that the prototype also measured, and so on). The remaining 18 are not JSON tokens; they are rounded values and I traced each:

- Rounded shares and percentages: 8.5 %, 8.6 %, 8.7 % (CX shares and the -8.6 % change). They are computed from CX totals that are in the JSONs; the R002 hits are $8.5\cdot10^{-14}$ etc. (unrelated quantities).
- Rounded SKQD values equal to the prototype table of R002: 3.08, 3.20, 3.29, 4.06, 4.25, 4.63, 4.77, 4.89, 5.16, 6.72, 7.07 ($\cdot10^{-n}$ errors), 0.969, 0.997, 0.998, 1.000 (recall). The R002 prototype used the same seeds and the same sampler, so the production 5-seed means reproduce it to the printed digits. I recomputed the first of these (`twelve` 2x3 $g^2=4$ $B=0$ 100 shots: $4.0599\cdot10^{-3}$) from the JSON, and the five numbers of section 2 above are the same kind. `scripts/m6_report.py` has no numeric literal that equals a report number (its literals are plot sizes, line widths, the thresholds 0.01/0.001, the arXiv id 1403.2975 and the audit numbers 002 to 005).

Judgement: no number is taken from a prototype or from the plan text; the hits are coincidences caused by reproduction of the prototype (which is itself a positive result) or by shared structural integers. One consequence for the reader: none of these needs a "prototype" flag.

## 4. Audit constraints, checked against the text

| constraint | where in the report | verdict |
|---|---|---|
| Audit 004 N1: captured weight primary, recall as a range | T7 intro ("The primary support metric is the captured weight"); T7b columns "captured weight: mean (min) **primary**" and "recall: mean [min, max] (tie-dependent)"; section 4 first bullet | PASS. The range is the min-max over 5 seeds, not the tie-closed range of the audit's appendix; the report says why (needs the exact ground-state vector, not stored in any JSON). Acceptable: the audit offered "captured weight primary" as the first option |
| N2: no `kato_temple` key anywhere | regex `kato_temple(?!_exact_E1)` over md and 14 csv: 0 hits; the only occurrences are 7 of `kato_temple_exact_E1`. The second-Ritz-value variant is named in words and excluded | PASS |
| N2: Weinstein only where `gap_assumption_holds` | T7d: "weinstein contains E0 (among gap holds)", certified width only "over those"; 2x4 $B=1$ rows show "0 of 5" and "none"; text says so in bold | PASS |
| N2: `kato_temple_exact_E1` labelled simulator-only | column headers and the T7d paragraph ("simulator only, it uses the exact $E_1$") | PASS |
| N2: explicit statement that 2x4 $B=1$ has no certified lower bound | T7d bold paragraph ("0 of 270 records") and section 4 second bullet | PASS. I recomputed from the T7d table: 15+20 (Kato-Temple available) and gap 0 in all 90 records of each 2x4 $B=1$ row group |
| N4: total shots given; "shots needed" is a max over 5 seeds | T7a table "shots per circuit (total shots)"; text "5-seed maximum, not a confidence level"; section 4 third bullet. T7b has "(total shots)" in every row | PASS |
| N5 (audit 004) decoder caveats (a) sector-known is operational, (b) denominator depends on the sectors of the basis, (c) sampled `twelve` is an estimate | T2 intro (a, b); section 4 fourth bullet (c) | PASS, but (c) is stated without the number; see 6.4 |
| Audit 003 N5: T synthesis error bound per step | T4 column "synthesis error bound (rotations x 1e-6)" for every row ($1.06\cdot10^{-4}$ ... $2.50\cdot10^{-3}$) plus the explanation and "no re-synthesis at equal total accuracy was done" | PASS. The audit's second request (a column at equal total accuracy) was not done; the report says so and gives the direction of the bias in section 4. The decision to skip it is the builder's and is stated; I list it under 6.7 |
| Audit 003 N1: exactness caveat | section 3 first bullet ("up to the local-cover caveat of section 4") and section 4 "What the verification proves" | PASS |
| Every CX statement paired with $T(10^{-6})$ of the same row | T3, T4, T4 shares, T5, T6, all bullets of section 3: each CX has T in the same row or sentence. The only exception is `r05-F2-005` (CSV only): no T exists in any JSON and the text says "not computed" | PASS (exception stated) |
| LSH register named next to every LSH number | all table rows carry "lsh [12/24/36-qubit unsolved register]"; all 14 CSVs: 0 LSH rows without "register"; prose lines | PASS. One prose sentence in T7c (line 364: "540 of 540 records") has an LSH number without the register; trivial, see 6.9 |
| Exhaustive-vs-sampled reason-split note | bold paragraph after the reason table | PASS for presence; it contains a duplicated and unlabelled pair, see 6.2 |

## 5. Physics content

### 5.1 Is each claim of "What it means" supported by its table?

I recomputed the following myself from the JSONs or CSVs.

- Exactness: 18 of 18 verification files PASS; the largest error is $1.675\cdot10^{-12}$ in `verify/general_twelve_2x3.json` (report: $1.67\cdot10^{-12}$; tolerance $1\cdot10^{-10}$). The 3 `r05-F2-005` files are rightly outside the 18.
- Cheapest step per lattice and variant (T4): 2x2 spinnet 298/7074 and 275/7598 are lowest in CX and in $T$; 2x3 and 2x4 spinnet lowest in CX, `twelve` lowest in $T$. Equal to the printed lines.
- Compressed against general: fewer CX in 9 of 9 rows; $T(10^{-6})$ lower in the three `twelve` rows (9332 against 9340, 16056 against 16096, 23410 against 23464), higher in the six spin-network and LSH rows, where the rotation count also rises (112 to 121 at 2x2). Equal to the text.
- Hopping share 62.7 % to 95.2 %: equal to the T4 shares table.
- `twelve` against the unit codecs: 72 of 72 (cell, shots) pairs with a larger `twelve` mean subspace; 71 pairs with both mean errors above $10^{-12}$; `twelve` lower in 70, higher in 1. My recomputation gives 72, 72, 71, 70, 1. At three cells I also looked at the per-seed ratios of `twelve` to `spinnet` error: 2x4 $g^2=4$ $B=0$ $10^4$ shots: 0.970, 0.950, 0.963, 0.932, 0.937; 2x4 $g^2=2$ $B=0$ $10^5$: 0.862, 0.883, 0.865, 0.846, 0.846; 2x3 $g^2=4$ $B=0$ $10^5$: 0.965, 0.983, 0.986, 0.977, 0.975. So the effect is systematic but small (2 to 15 %), and it comes with a 3 to 19 % larger subspace.
- Shots needed: 72 of 72 recomputed from the skqd JSONs; ranges "30 to 30000" (threshold $10^{-2}$) and "30 to 100000" (threshold $10^{-3}$) and the three unreached entries equal the table.
- Certificates (T7d): counts are consistent with the audit-004 N2 figures (237 records with $E_R\ge E_1$, all 270 records of 2x4 $B=1$ without the gap condition).

### 5.2 Fairness of the comparison

Same settings for all encodings: I compared `provenance.parameters` and `provenance.seeds` of the 18 counts files; they are identical except the fields that must differ (encoding, Lx, variant, archive id): `eps_T` $10^{-6}$, transpiler seeds 7/8/9, $g^2=4$, $m=0.75$, one $\theta$ per lattice (the $B=0$ time step of $g^2=4$: 0.2450, 0.1564, 0.1147 at 2x2, 2x3, 2x4), whole-step CZ mode in every row of T4. For SKQD all 18 files use seeds 20261116 to 20261120 and the same nine shot values. The comparison is therefore like for like, with the one convention caveat that the report already gives (per-rotation $\varepsilon$). The CZ counts do not depend on the transpiler seed in any circuit (largest spread 0 in every T3 and T4 row), so seeds 7/8/9 add no information; the report prints the zero column but never says "all three seeds gave identical counts".

### 5.3 Anything overstated?

- "Decoder strength" bullet: `twelve` and `lsh` show "1.000-1.000" sector known. For `twelve` at 2x4 this is a 2000-string sample whose stored standard error is 0.0 (zero failures in 92000 flips), so the quoted $\pm0$ carries no information; the bullet does not mention that the largest `twelve` lattice is sampled. Also the bullet compares detection strength without the qubit count (spinnet 8 to 18 data qubits, `lsh` 12 to 36, `twelve` 20 to 46): a stronger decoder here is partly a longer register. T1 has the qubits, but the bullet should carry them. See 6.4 and 6.5.
- "Against the package's own spin-network synthesis": the numbers are right. At 2x2 the package circuit is smaller (254 CX against 298), at 2x3 and 2x4 much larger (2382, 70230 against 1756, 4370). The text does not say that the package circuit is a generic single-qubit-rotation synthesis (156 `ry` and 42 `unitary1q` at 2x2, 69108 `ry` at 2x4) and so is a baseline, not a competitor. See 6.8.
- Gate counts (T3 to T6) are for one parameter point, $g^2=4$, $m=0.75$, with $\theta$ equal to the $B=0$ time step of that point. Section 1 and the T3 to T6 texts list two parameter points and never say that the counts exist for one only; $T(10^{-6})$ depends on $\theta$. This could make a reader believe the cost table also covers $g^2=2$. See 6.3.
- Section 3 has no bullet on SKQD convergence or on the certificates. The reader gets the numbers but not their meaning (for example, the Weinstein width $r_H$ at the largest shots is $7\cdot10^{-3}$ to $6\cdot10^{-2}$ at 2x3 and 2x4, two to three orders above the actual error $10^{-4}$ to $10^{-5}$: a certified bracket exists but is much wider than the error). See 6.6.
- SKQD results do not distinguish `general` and `compressed` circuits, and the report never says so. They come from the exact term exponentials in the sector basis; the circuits tested in T3 and T4 are verified to reproduce these. A one-line statement would remove the question "which circuit produced the SKQD energies?".

### 5.4 Figures (PNG renders in `scratch/tester/036/png/`)

- Figure 1 (stacked CX per step): bars for 3 encodings x 2 variants per lattice, segments hop / plaq / diag / transcoder; the printed totals (2486 / $T=9340$, 2303 / 9332, 298 / 7074, ...) equal T4; the legend and the "T=" abbreviation of $T(10^{-6})$ is explained in the caption. y axis "CX per step" has a different range in every panel; acceptable, noted in the caption only by "per lattice".
- Figure 2 (error against shots): axes are shots per circuit (log) and $E_R-E_0$ (log, labelled "lattice units"); dotted lines at $10^{-2}$ and $10^{-3}$; solid for $g^2=4$, dashed for $g^2=2$. I read the 2x2 $B=0$ curve at 10, 30, 100 shots: $7\cdot10^{-3}$, $7.8\cdot10^{-4}$, $2.3\cdot10^{-4}$, equal to the CSV (0.00713, 0.000778, 0.000229). At 300 shots the curve drops to the $10^{-13}$ floor (raw value $-4\cdot10^{-15}$). The 2x3 $B=1$, $g^2=2$ panel shows `twelve` (blue) falling to the floor at $10^5$ shots while `spinnet` stays at $1.4\cdot10^{-7}$, as in T7c. Fine. At 2x2 all three encodings overlap exactly, so only the last drawn (`lsh`) is visible; the caption says so.
- Figure 3 (subspace size against shots): y linear at 2x2 and log elsewhere, dash-dotted line at the sector dimension; at 2x3 the log axis shows only the tick "100", so the sector dimensions 677 and 426 cannot be read off the axis (cosmetic, 6.10).
- Units: the figure y-label says "lattice units" and the T7 tables give no unit at all for errors. The Hamiltonian's energy unit should be named in the T7 intro (6.10).

### 5.5 Builder's flag: link direction from `skqd.lattice.Ladder(Lx).links`

Judgement: acceptable; it does not violate the plan's intent ("from JSON only" is there so that no number is typed in or taken from a prototype). What I did: I read `Ladder(Lx).links` and compared with the data. The `twelve` hop circuits have 14 wires for some links and 12 wires for others (`counts/general_twelve_2x*.json`, `terms[hop*].wires`); the sequence of directions from `Ladder` (2x2: x y x y; 2x3: x y x x y x y; 2x4: x y x x y x x y x y) reproduces that wire pattern exactly in all three lattices (x-links 14, y-links 12). So the geometry input is corroborated by the results themselves. Remaining weakness: the import path is `STUDY.parent/src` (whatever package source is checked out) while the provenance table prints the package commit `1c95aafe` from the JSONs; if `Ladder.links` ever changed, the report would change silently. Suggested hardening (optional): assert in the renderer that the number of x-links and y-links found equals the number of hop terms with 14 and 12 wires for `twelve`, or store the link direction in the counts JSON when they are next regenerated.

## 6. Recommended corrections (text and presentation; none changes a number)

Items 6.1 to 6.4 should be fixed before the coordinator renders `results/report`. All locations are in `five_encodings_report.md` of the render, and the strings come from `scripts/m6_report.py`.

| # | location | problem | suggested fix |
|---|---|---|---|
| 6.1 | T2, header of the second table, column "reasons, sector known (fraction of detected flips)" | The label is wrong. In the spin-network rows the entries sum to the detected fraction, not to 1 (2x2 $B=0$: flag 0.474 + sector 0.421 = 0.895 = detected fraction; in the JSON `detected_by` is 3656 + 3653 of 8801 flips). They are fractions of all single flips tested. For `twelve` and `lsh` the sum is 1 only because every flip is detected | Rename to "fraction of all single flips caught by each check (sums to the detected fraction)"; same for the "sector blind" column |
| 6.2 | T2, bold note on reason splits | The parenthesis reads "(`twelve` at 2x4: 2000 strings of 1795632; `twelve` at 2x4: 2000 strings of 2704486)": the same label twice, no sector, numbers in $B=1$, $B=0$ order | "(`twelve` at 2x4, $B=0$: 2000 of 2704486 strings; $B=1$: 2000 of 1795632)" |
| 6.3 | Section 1 (parameters line) and the intros of T3, T4, T5, T6 | Gate counts, $T(10^{-6})$ and CZ exist for $g^2=4$, $m=0.75$ only, with $\theta$ equal to the $B=0$ time step of that point (0.2450, 0.1564, 0.1147 at 2x2, 2x3, 2x4; JSON `parameters.theta`). The report lists two parameter points and does not say this | Add one sentence to T3: "gate counts are computed at $g^2=4$, $m=0.75$ and $\theta=\Delta t$ of the $B=0$ sector ($\theta=0.245, 0.156, 0.115$ at 2x2, 2x3, 2x4); CX and CZ do not depend on $\theta$, $T(10^{-6})$ does; the $g^2=2$ point was not costed". The values of $\theta$ must be read from the counts JSONs |
| 6.4 | T2 note, section 4 "Decoder without sector knowledge" and section 3 "Decoder strength" bullet | The reader is told that the sampled `twelve` value "has a string-level standard error stored in decoder/twelve_2x4.json", but that error is 0.0 (zero failures in 92000 flips of 2000 strings) and is not quoted; the bullet shows "1.000" without flagging the sampled rows | Quote "0 undetected in 92000 flips (2000 strings per sector); stored standard error 0.0, so a one-sided bound is not given by it: at string level, rule of three, undetected fraction below $3/2000=1.5\cdot10^{-3}$ at 95 % confidence" (a number derived in code from `strings_tested`); and in the bullet write "`twelve` 2x4 is a sample" |
| 6.5 | Section 3 "Decoder strength" bullet | Detection strength compared without the register size | Add the data-qubit counts next to each encoding (from T1: spinnet 8/13/18, `lsh` 12/24/36, `twelve` 20/33/46) and one sentence that the longer registers buy the detection |
| 6.6 | Section 3 | No bullet on SKQD convergence and certificates | Add two computed bullets: (i) lattice and sector order of the shots needed (2x2: 30 to 100; 2x3: 100 to 3000; 2x4: $10^3$ to not reached; $g^2=2$ harder than $g^2=4$ at 2x4) and the number of grid values at which the mean error falls by about a factor of 6 per decade at 2x4, if the builder wants a slope (computed from the CSV); (ii) "where `gap_assumption_holds`, the certified bracket width $r_H$ at the largest shots is between $6.4\cdot10^{-16}$ (2x2) and $6.3\cdot10^{-2}$ (2x4 $g^2=2$ $B=0$) and exceeds the actual error by one to three orders at 2x3 and 2x4" |
| 6.7 | T4 intro, section 4 "T count at equal accuracy" | Audit 003 N5 asked for a column at a fixed total budget; the report states the bias but gives no estimate | Optional: add one sentence with the audit's leading-order estimate computed in code, $\Delta T\approx 3\log_2(N_{\rm rot}/N_{\rm rot}^{\rm ref})$ per rotation (Ross-Selinger, arXiv:1403.2975), labelled "an estimate, not a synthesis". If the coordinator prefers not to, it should accept this deviation explicitly |
| 6.8 | T5 intro and section 3 package bullet | The package circuit is not explained as a generic synthesis | Add "the package circuit is built from generic rotations and a dense 1-qubit unitary per term; it is a baseline for counting, not an optimised design" and that at 2x2 it is smaller (254 CX) than the general circuit (298), by 44 CX |
| 6.9 | T7c prose line "540 of 540 records" | LSH number without the register | "...`lsh` [12/24/36-qubit unsolved register by lattice]..." |
| 6.10 | T7 intro, figures 2/3 | (a) no energy unit; (b) Figure 3 2x3 panels show only the tick 100 | (a) "errors are energies of the package Hamiltonian in lattice units"; (b) add explicit y tick labels at the sector dimension |
| 6.11 | whole report, language for a plain-English reader | (a) audit ids ("audit 002 N3", "audit 004 N1", "audit 003 N5") appear without a path or a meaning in the body; (b) never defined: "class" and "label" (`twelve` two-stage sampling), "false positives" and "exact support size" (T7b last column), "Krylov index $k$" and the number of circuits per reference (circuits = references x Krylov depth; 20 = 5 x 4 at 2x2 $B=0$), "reference state"; (c) "Paulo's notes" is not explained; (d) "unsolved register" is explained once in section 1 only | (a) at first use write "audit 004 (`reports/audits/004-m5-gate.md`), note N1" and add a short legend in section 1 or 4; (b) add 1-line definitions in section 1 ("a reference state is a basis state used as the starting vector of the Krylov sequence; circuits = references x 4 Krylov steps"; "false positives = sampled labels outside the exact support of the ground state"); (c) cite the source of the 12-qubit encoding; (d) repeat "(unsolved register: one Abelian Gauss-law check bit kept)" once more in T2 |
| 6.12 | T4, CZ columns; T3 column "largest seed spread" | All zeros; reads like missing data | Replace the zero columns by one sentence "the three transpiler seeds 7/8/9 gave identical CZ counts in every circuit of this report (largest max-min 0)", computed from the data; keep the columns in the CSV |
| 6.13 | T7 intro or T7c | The report does not say that SKQD energies do not depend on `general` or `compressed` | One sentence: "The sampled states come from the exact term exponentials in the sector basis; the general and the compressed circuits reproduce them to the verification error (section 3, first bullet), so SKQD does not distinguish the variants" |
| 6.14 | `m6_report.py`, `link_dirs` | `Ladder.links` import is the only non-JSON input | Optional hardening as in 5.5 |

## 7. Numbers checked (summary)

78 sha256 values and 78 `git_dirty_study` flags (all false); 5 chosen numbers (section 2) plus 4 `random_acceptance` ratios; 72 of 72 "shots needed" entries; 72 / 71 / 70 / 1 counts of the `twelve` against `spinnet` comparison; maximum verification error $1.675\cdot10^{-12}$; CX, T, rotations, CZ of the nine T4 rows against the counts files for the three picked cases; byte-identity of the builder's render and mine; link-direction pattern against the `twelve` wire counts; 389 unit tests, 253 acceptance tests (m1 to m5, not slow) green.

## 8. Return summary

VERDICT: PASS. Passed 389 unit + 253 acceptance + 10 new tests (included in the 389); failed 0; pending 0; new failures versus 035: 0. Text corrections 6.1 to 6.4 recommended before the render of `results/report`.

---

# Re-check after fixes (builder's fixes 6.1-6.6, 6.8-6.14 and the `r05-F2-005` table; 6.7 skipped by the coordinator)

- Date: 2026-11-17; same working tree, `scripts/m6_report.py` and `tests/unit/test_m6_report_script.py` modified, still uncommitted; `HEAD` `5f73aa79`.
- Same machine rules: `taskset -c 15-17`, one thread, `PYTHONDONTWRITEBYTECODE=1`, `unset FENC_SRC`.
- My new render: `scratch/tester/036/out_r2/`; old render kept in `out/` for the diff; PNG of Figure 3 `png/sub_r2-1.png`.

## Verdict: PASS

Determinism holds, every fixed item is fixed, and every new number traces to a JSON or is derived in code. No number is wrong. I have four remaining wording corrections (R1 to R4 below) and four optional ones. They are text only; R1 is the one I would make before the render because the new sentence about register length is easy to read as a causal law.

## A. Determinism and tests

| check | expected | got | result |
|---|---|---|---|
| `python scripts/m6_report.py --out scratch/tester/036/out_r2` | 18 files | 18 files (1 md, 14 csv, 3 pdf) | PASS |
| `--check --out scratch/tester/036/out_r2`, twice | identical | `CHECK PASS: 18 files identical` both times | PASS |
| `diff -r out_r2 scratch/builder6/report_out` | none | no difference (PDFs included) | PASS |
| `diff -rq out out_r2` | only the intended files change | md, `T2_decoder.csv`, `T6_r05_F2_005.csv`, `subspace_size_vs_shots.pdf`, and the T3 table columns (see B) | PASS |
| `tests/unit -m "not slow"` | green | 392 passed in 53 s (was 389; 13 tests in `test_m6_report_script.py`) | PASS |
| lock git commands, `sha256sum -c SHA256SUMS --quiet` (vendor) | no output, rc 0 | no output, rc 0 | PASS |
| `git status`, files modified outside `scratch/` | only the 3 new files | only `scripts/m6_report.py`, `tests/unit/test_m6_report_script.py`, this report | PASS |

## B. Section-6 items, one by one

| item | fixed? | evidence |
|---|---|---|
| 6.1 reason-table label | yes | header is now "fraction of all single flips caught by each check ... (sums to the detected fraction)"; the intro sentence says the entries of a row sum to the detected fraction of the first table, "which is 1 only where every flip is caught". Matches the JSON (3656 + 3653 of 8801) |
| 6.2 duplicated label | yes | "(`twelve` at 2x4, $B=0$: 2000 of 2704486 strings; $B=1$: 2000 of 1795632 strings)", numbers equal `decoder/twelve_2x4.json` `n_strings` |
| 6.3 cost point | yes | bold sentence at the top of T3, repeated in the T4, T5 and T6 intros. $\theta=0.245, 0.156, 0.115$ at 2x2, 2x3, 2x4: equal to `parameters.theta` of the counts files (0.24501, 0.15644, 0.11470). "CX and CZ do not depend on $\theta$, $T(10^{-6})$ does" is the counts files' own `theta_rule` statement. "The point $g^2=2$, $m=0.375$ was not costed; T6 and T7 cover all points": true (T6 verification covers both points; the counts files have $g^2=4$ only; the skqd files have both) |
| 6.4 rule of three | yes, number correct | $3/2000=0.0015$ derived from `strings_tested`; 0 undetected of 92000 flips per sector (184000 in the bullet) from `detected = flips`; stored standard error 0.0 is quoted and declared uninformative. See remaining item R2 for the wording of the unit |
| 6.5 register sizes in the decoder bullet | yes | "twelve (20/33/46), spinnet (8/13/18), lsh (12/24/36 ... unsolved register)", equal to T1 |
| 6.6 convergence and certificate bullets | yes, numbers correct | recomputed independently, see C |
| 6.8 package baseline | yes | text "generic synthesis ... not an optimised design"; package minus general CX: $254-298=-44$, $2382-1756=+626$, $70230-4370=+65860$, and the counts of generic rotations/one-qubit unitaries 198, 2180, 69496 equal ry + unitary1q of the gate lists (156+42, 2036+144, 69108+388); `p`, `cp`, `x` are rightly left out |
| 6.9 LSH register in the T7c prose | yes | "`lsh` [12/24/36-qubit unsolved register by lattice] ... 540 of 540" |
| 6.10 unit and Figure 3 ticks | yes | the unit sentence is checked in E; Figure 3 now has explicit tick labels at the sector dimension (38, 20, 677, 426, 12843, 8934); the 2x2 panels are now on a log axis with ticks 25 and 38 and 15 and 20, which reads fine |
| 6.11 language | mostly | audit legend added in section 1 (paths of the three audits and what N1, N2... refer to), "Paulo's notes" now cited to METHODS §4 and the vendored archive, `label`, `class` (equal to METHODS §11: $C=(\{j\},\{n\})$), `intertwiner`, `reference state`, `Krylov index`, `false positives` and `exact support size` defined. One definition is imprecise, see R3 |
| 6.12 seed-spread columns | yes | the all-zero column is gone; one sentence says the three transpiler seeds gave identical CZ counts "for every term and every step". I checked all 222 term and step records of the 18 counts files: `min == max` and all three per-seed values equal in 222 of 222 |
| 6.13 SKQD independent of variant | yes | sentence in the T7 intro. Consistent with the code (the sampled states come from the exact coarse-step exponentials in the sector basis, audit 004 appendix) and with the verification errors |
| 6.14 optional hardening | not done | `Ladder.links` is still the only non-JSON input; accepted as before |
| `r05-F2-005` table | yes | now in the markdown (3 rows), identical to `tables/T6_r05_F2_005.csv`; the dangling reference is replaced by "table below ... the same table is `tables/T6_r05_F2_005.csv`". Note the two blank lines around the table in the source markdown (cosmetic) |
| 6.7 equal-accuracy $T$ estimate | skipped by the coordinator's decision | the deviation from audit 003 N5 stays stated in T4 and in section 4 ("No re-synthesis at equal total accuracy was done"). I record it as an accepted deviation; it needs the owner's or coordinator's explicit acceptance in STATUS |

## C. Independent recomputation of the new numbers

| quantity (report location) | expected from the JSONs | report | result |
|---|---|---|---|
| "mean error falls by a factor 4.1-8.6 between 10000 and 100000 shots per circuit" at 2x4 (section 3, convergence bullet) | for the 12 files and sector combinations: mean over 5 seeds at $10^4$ divided by mean at $10^5$ | min 4.084 (`twelve_2x4_g2`, $B=1$), max 8.564 (`twelve_2x4_g2`, $B=0$), 12 values (3 encodings x 2 points x 2 sectors) | PASS |
| $r_H/(E_R-E_0)$ at $10^5$ shots, records with `gap_assumption_holds` and error above $10^{-12}$, 2x3 | min 271.7, max 41847.1 over 55 records | "2x3: 271.7-41847.1" | PASS |
| same, 2x4 | min 109.57, max 322.08 over 30 records | "2x4: 109.6-322.1" | PASS |
| $r_H$ range at $10^5$ shots with the gap condition | $6.416\cdot10^{-16}$ to $6.304\cdot10^{-2}$ | "$6.42\cdot10^{-16}$ to $6.30\cdot10^{-2}$" | PASS |
| shots needed ranges per lattice (convergence bullet) | 2x2: 30 and 30-100; 2x3: 100-1000 and 1000-3000; 2x4: 1000-30000 and 10000-100000, 3 of 12 not reached | equal | PASS |
| "At 2x4 the point $g^2=2$ needs more shots than the other point" | in T7a every 2x4 cell and threshold: $g^2=2$ shots are larger (1000 against 10000; 10000 against 100000; 10000 against 30000; 100000 against not reached) | true | PASS |
| `twelve` 2x4 sample: 184000 flips | $2\times92000$ | equal | PASS |

The ratio $r_H/(E_R-E_0)$ is not a table value, it is derived in code from `rH` and `error` per record; I reproduced it from the raw JSON. Its meaning is correct: a ratio above 1 says the certified bracket is much wider than the real error. A ratio of 100 to $4\cdot10^4$ is the physics result the earlier section-6 item 6.6 asked for.

## D. Judgement of the new claims

1. "**The encoding with the shortest register (spinnet) has the weakest sector-known detection: the stronger decoders spend more qubits per basis state.**" The first half is true in these data: spinnet 0.804-1.000, the other two 1.000 (sector known). The second half is a causal explanation that the three encodings cannot establish. Three data points cannot separate "more qubits" from "which redundant checks the encoding carries". The measurement behind it is the random acceptance (spinnet $a=0.148$ at 2x2 $B=0$, `lsh` $9.3\cdot10^{-3}$, `twelve` $3.4\cdot10^{-4}$, all computed from the number of valid strings over $2^{N_q}$): detection follows from how small the set of valid strings is compared to all strings, which depends on the checks (spin-network flags only, the LSH Abelian Gauss-law bits, the 12-qubit code and Gauss checks), not on the qubit count as such. Also "per basis state" is not a defined quantity. **Needs rewording (R1).** Overstated as a causal statement; fine as an association.
2. "At 2x4 the point $g^2=2$, $m=0.375$ needs more shots than the other point": true and computed. Note that these are different Hamiltonians with different gaps and supports, so "needs more shots" is a statement about this grid, which the text already says.
3. "The ratio ... a ratio above 1 means the certified bracket is wider than the real error": correct; but the ratio is over records with error above $10^{-12}$ (see R4).
4. "The stored standard error is 0 when no failure was seen and gives no bound, hence the rule-of-three line": correct statement. The claim "below $3/2000=0.0015$ at 95 % confidence" is the standard rule of three, valid for independent strings; see R2 for the unit and pooling.
5. "SKQD does not distinguish the variants": correct as stated (exact coarse-step states).
6. "The package circuit is a generic synthesis ... a baseline for counting rather than a competitor": consistent with the gate lists.
7. "`false positives` are sampled labels that carry almost no weight in the exact ground state": loosely correct but imprecise, see R3.

## E. Energy-unit sentence against METHODS §1

The sentence is: "Energies are those of the package Hamiltonian $H$ of METHODS §1, in lattice units (the units in which the hopping term has coefficient $\tfrac12$)". METHODS §1 gives $H=-\tfrac12\sum_\ell[\eta_\ell\,\psi^\dagger U\psi+{\rm h.c.}]+m\sum(-1)^{x_1+x_2}n_x+\tfrac{g^2}{2}\sum j(j+1)-\tfrac{1}{2g^2}\sum(W+W^\dagger)$, so the hopping coefficient is indeed $\tfrac12$ and $m$ and $g^2$ are in the same units. The sentence is consistent with METHODS §1. It is slightly circular ("lattice units" are defined by the coefficient). A clearer form: "in units of $1/a$ with the lattice spacing $a=1$ (METHODS §1: hopping coefficient $\tfrac12$, mass $m$ and coupling $g^2$ are the parameters in those units)". Optional (O1).

## F. Remaining wording corrections

| # | location | problem | suggested fix |
|---|---|---|---|
| R1 | section 3, decoder bullet, sentence "The encoding with the shortest register (spinnet) has the weakest sector-known detection: the stronger decoders spend more qubits per basis state." | The first half is data; the second half is a causal claim from three encodings, and "qubits per basis state" is not defined | "In these data the encoding with the fewest qubits (spinnet) also has the weakest sector-known detection (0.804-1.000, against 1.000 for the other two). This is an association over three encodings: what the decoder can detect depends on which redundant checks the encoding carries (the spin-network flags; the LSH Abelian Gauss-law bits; the 12-qubit code and Gauss checks), and the table of random acceptance $a$ in T2 shows the size of the valid set compared to all $2^{N_q}$ strings; the qubit count alone is not shown to cause it." |
| R2 | T2 note and decoder bullet, the rule-of-three sentence | (a) the unit "undetected fraction ... per string" is ambiguous (a string counts as failing if at least one of its 46 flips is undetected; it is a bound on strings, not on flips); (b) the bullet pools 184000 flips but uses $3/2000$ per sector, which is correct per sector and conservative if pooled, but the bullet does not say "per sector"; (c) the T2 note repeats the same sentence for $B=0$ and $B=1$ | "per sector, 0 of 2000 sampled strings had an undetected flip (0 of 92000 flips); rule of three: the fraction of strings with an undetected flip is below $3/2000=1.5\cdot10^{-3}$ at 95 % confidence, assuming independent strings"; give the sentence once for both sectors |
| R3 | T7 intro, definition of false positives | The package defines a false positive as a sampled label with exact weight $|\Omega_b|^2<10^{-8}$ (`support_metrics`: `prob_full[B] < 1e-8`), not as "almost no weight" and not as "outside the support"; the support itself is defined at the $10^{-3}$ tail | "*False positives* are sampled labels whose weight in the exact ground state is below $10^{-8}$ each; the *exact support* is the smallest set carrying all but $10^{-3}$ of $|\Omega|^2$." The $10^{-8}$ and $10^{-3}$ are code constants of `skqd.skqd.support_metrics`, so cite the function |
| R4 | section 3, certificate bullet | The ratio is computed only over records at $10^5$ shots with the gap condition **and** error above $10^{-12}$; 2x2 is not shown (all 60 such records are at the rounding floor) and 5 records at 2x3 are excluded for the same reason. This exclusion is not said, so "2x3: 271.7-41847.1" looks like all gap-holding records | Add "(records at the rounding floor, error $\le10^{-12}$, are left out: all 60 at 2x2 and 5 at 2x3, because the ratio is then undefined)"; compute the two counts in code |

Optional (not needed for the PASS):
- O1: energy-unit wording as in E.
- O2: T6, the `r05-F2-005` table in the markdown source is surrounded by two blank lines; harmless.
- O3: the rule-of-three text for $B=0$ and $B=1$ is identical and could be merged (R2c).
- O4: 6.7 (equal-accuracy estimate) remains open by the coordinator's decision; if the owner wants audit 003 N5 closed fully, it must be done in M7 or a later report step.

## G. Return summary of the re-check

VERDICT: PASS. Unit tests 392 passed (was 389), failed 0, pending 0, new failures 0. Render deterministic (`--check` twice, builder's render byte-identical). All recomputed numbers equal the report: factors 4.08-8.56, ratios 271.7-41847.1 (2x3) and 109.6-322.1 (2x4), $r_H$ range $6.42\cdot10^{-16}$ to $6.30\cdot10^{-2}$, package minus general CX $-44$, $+626$, $+65860$, $\theta=0.245, 0.156, 0.115$, rule of three $3/2000$. Remaining wording corrections R1 to R4 (R1 first: the register-length sentence is an association, not a cause).
