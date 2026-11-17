# Tester report 039 -- M6 step 6.3, the builder's fixes for audit 005 (mode `step`)

- Date: 2026-11-17
- Git commit: `fb557357`, working tree with uncommitted `scripts/m6_report.py` and `tests/unit/test_m6_report_script.py`
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (section 5, M6)
- Related: `reports/tests/037-m6-step-6-1-wording-recheck.md`, `reports/tests/038-m6-gate-full.md`, `reports/audits/005-m6-report-gate.md`
- Raw numbers and my scripts: `scratch/tester/039/` (`out/` my render, `recheck.py`, `recheck_out.txt`, `newtext.txt`)
- Environment: `taskset -c 13-17`, one BLAS thread, `unset FENC_SRC`, `PYTHONDONTWRITEBYTECODE=1`, `PATH=~/miniforge3/envs/coding/bin:$PATH`; pytest through `tools/pytest-safe -c $P/pytest.ini --rootdir $P` with absolute paths. No source edited, nothing committed, nothing written outside `scratch/tester/039/` and this report. Every number below was recomputed from `results/*.json` (or `data/enc_compare/`) with my own script, not through the renderer.

## Verdict: FAIL (one narrow numeric defect, D1; everything else PASS)

The builder addressed all of N1 to N9, W1, W2 and the study-question points, the render is deterministic, and the tests are green. I recomputed every new number; all agree except the derived package-plaquette CX of the T5 text (**882 at 2x3 and 66314 at 2x4 should be 886 and 66322**; 14 at 2x2 is right). The error is 4 CX at 2x3 and 8 CX at 2x4 (0.45 % and 0.012 %) and no qualitative statement changes, but the sentence says the numbers are a raw IR count and they are not, so I cannot pass it as printed. The fix is one line in `package_plaquette_facts` (section 3). Four optional wording points (W-a to W-d) follow in section 5.

## 1. Mechanical checks

| # | check | expected | got | result |
|---|---|---|---|---|
| 1 | `python scripts/m6_report.py --out scratch/tester/039/out` | 19 files | 19 files (1 md, 15 csv, 3 pdf; the new csv is `T7_spectral_gaps.csv`) | PASS |
| 2 | `--check --out scratch/tester/039/out`, twice | identical | `CHECK PASS: 19 files identical` both times | PASS |
| 3 | `diff -rq` against `scratch/builder6/report_out` | none | no difference (PDFs included) | PASS |
| 4 | renderer sha256 printed in the report (line 3) vs `sha256sum scripts/m6_report.py` | equal | both `14eaf317badb6fd0c589181c3ccdd326f0daecd5027c473b0c4ea5ba2ecf129f` | PASS |
| 5 | `tests/unit/test_m6_report_script.py` | 17 pass | 17 passed in 5.8 s | PASS |
| 6 | `tests/unit -m "not slow"` | green | 396 passed in 43 s (394 + 2 new) | PASS |
| 7 | plan section 9 lock commands; `sha256sum -c SHA256SUMS --quiet` (vendor) | no output, rc 0 | no output, rc 0 | PASS |

## 2. Audit 005, note by note

| note | addressed? | where in the new report | true? |
|---|---|---|---|
| N1 construction asymmetry; T5 framing | yes | T3: bold "Different constructions are being compared" with the 4 constructions and their CX, rotation and $T$ ranges; T5: "**T5 compares plaquettes only**" and the implied package plaquette CX, "cheaper than the general plaquettes" at 2x2; every "Cheapest step" bullet carries the caveat "ranks constructions as much as encodings" | construction ranges true (section 4.4); plaquette claim true in sign, **numbers D1** |
| N2 spectral gap | yes | new table "Spectral gaps" and `T7_spectral_gaps.csv`; gap column in T7a and T7d; sentences on thresholds, on the missing certificate and on the 237 empty `kato_temple_exact_E1` | true (section 4.1 to 4.3); see W-a |
| N3 SKQD protocol | yes | "SKQD protocol" paragraph: $\Delta t$ range, $k=1..4$, references per cell, classical exact states, per-circuit generators, references always in the subspace, solver routes, degenerate-Ritz convention | true (section 4.5 to 4.7) |
| N4 twelve against the unit codecs | yes | record-by-record 335 / 2 / 23 with a stated tolerance; ratio and subspace ranges; overlap-rule sentence corrected; "**not shown to be an advantage of the 12-qubit encoding itself**" and the control "unit codec with class completion" (listed again under "Not run") | true (section 4.6); see W-b |
| N5 decoder wording | yes | "strings drawn **with replacement**", "**every** single flip of each drawn string" ($2000\times46=92000$); "rejected **first** by" with the order per encoding; rule of three "under the sampling distribution" | true (section 4.8) |
| N6 provenance of the document | yes | line 3: renderer sha256, command, and the three inputs (JSONs, `Ladder.links`, the two `support_metrics` constants) | true (check 4 above) |
| N7 T5 details | yes | one definition of the continuous-angle gates (the column); "not computed (... could be synthesised like rz, which was not done)"; the raw/lowered cx distinction is stated | the text now states the raw-IR convention, which then exposes D1 |
| N8 LSH register sentence | yes | "the decoder statistics, qubit counts (T1) and transcoder costs (T4) of a solved register ... would differ; the physics (energies) would not" | true |
| N9 cosmetics | yes | "one vertex qubit per site, holding $n/2$, a flag or the intertwiner label"; "lattice units ($a=1$ ...)"; CZ at "the highest optimisation level (METHODS §9)" (METHODS §9: `optimization_level=3`, confirmed) | true |
| W1, W2 (tester 037) | yes | "no undetected flip among 92000 flips per sector; stored standard error 0.0 in each sector"; "at least $1-1\cdot10^{-3}$" | true |
| study-question points | yes | "Decoder strength plays no part in these SKQD results" (0 of 571982400 shots rejected); "The compressed circuits: a cost answer and, by design, no SKQD answer"; "Not run" bullet | true (section 4.7) |

No note is left unaddressed.

## 3. D1: derived package plaquette CX (the item you asked me to check)

The renderer subtracts the shared hop and diagonal CX of the `general` spinnet step from the package step CX (`package_plaquette_facts`: `implied = package cx - (general step cx - general plaquette cx)`). Is the sharing real? Yes. Is the subtraction like for like? No.

**The sharing is real** (independent of the renderer): the package per-term file `data/enc_compare/dedup_ir_counts.json` has, at 2x3, hop CX 268, 48, 248, 250, 380, 238, 48 (sum 1480), and the `general_spinnet_2x3.json` hop terms sum to 1480; at 2x2 the package hops are 68, 48, 68, 48 (232) and the general spinnet hops sum to 232. Every hop and diagonal term of the general spinnet step has `construction` "package CircuitFactory.hop_gates / diag_gates". At 2x4 there is no per-term package file (`has_reference: false`); the sharing rests on the identical construction strings.

**The counting differs by $2n_{cp}$.** The package step count is the raw IR count: `cx` 2382 at 2x3 with 2 `cp` gates not lowered (4 at 2x4). The general spinnet diagonal term is lowered: 20 CX at 2x3 and 32 at 2x4, which equal the package's raw diagonal CX plus 2 CX per `cp`:

| lattice | package step cx (raw) | `cp` | general hop sum | general diag (lowered) | package diag (raw) = lowered $-2n_{cp}$ | builder implied (raw minus hop minus lowered diag) | consistent raw count (raw minus hop minus raw diag) |
|---|---|---|---|---|---|---|---|
| 2x2 | 254 | 0 | 232 | 8 | 8 | 14 | **14** |
| 2x3 | 2382 | 2 | 1480 | 20 | 16 | 882 | **886** |
| 2x4 | 70230 | 4 | 3884 | 32 | 24 | 66314 | **66322** |

Independent confirmation at 2x2 and 2x3 from the package per-term file: package plaquettes `plaq0` 14 CX (2x2, equals); `plaq0` 212 and `plaq1` 674 CX (2x3, sum **886**, not 882); package diagonal raw `cx` 16 and `cp` 2 (2x3), `cx` 8 (2x2). The step identity $16+1480+886=2382$ closes exactly. At 2x4 no per-term package data exist; 66322 is the consistent value. A magnitude check for 2x4: the package step has 69108 `ry` and 388 `unitary1q`, and the 2x3 step has 2036 `ry` for 2382 CX, so a CX count of the same size (66322 of 70230, i.e. three large plaquettes of about 22000 CX) is plausible for the dense plaquette synthesis, but I can verify it only through the counts file, not per term.

**Suggested fix** (renderer, one line): subtract the raw diagonal (`general diag cx - 2 * cp`) or add $2n_{cp}$ to the package step before subtracting; then 2x3 and 2x4 read 886 and 66322 (or, in the lowered convention, 890 and 66330, if the step is lowered too: $2382+4=2386$ and $70230+8=70238$). The sentence "raw IR `cx` count; its `cp` gates are not lowered: 2x2: 0, 2x3: 2, 2x4: 4" is then true. The qualitative statements ("cheaper than ... at 2x2", "costlier ... at 2x3/2x4", "the package step is the cheapest spin-network step in CX at 2x2") are unaffected.

## 4. Independent recomputation of the other new numbers

All from `results/*.json` by `scratch/tester/039/recheck.py` (raw output `recheck_out.txt`).

### 4.1 Spectral gaps $E_1-E_0$ (`models/ks_references.json`, `cells[...]["energies"]`)

| cell | $g^2=4$ $B=0$ | $g^2=4$ $B=1$ | $g^2=2$ $B=0$ | $g^2=2$ $B=1$ |
|---|---|---|---|---|
| 2x2 | 2.6785 | $4.184\cdot10^{-2}$ | 1.5045 | $1.444\cdot10^{-1}$ |
| 2x3 | 2.7140 | $2.436\cdot10^{-2}$ | 1.4980 | $1.136\cdot10^{-1}$ |
| 2x4 | 2.7216 | $6.0345\cdot10^{-3}$ | 1.5028 | $5.413\cdot10^{-2}$ |

The report prints the same values (CSV to full precision; markdown rounded, e.g. $6.03\cdot10^{-3}$, $5.41\cdot10^{-2}$, $1.14\cdot10^{-1}$). "Every $B=1$ gap below every $B=0$ gap": largest $B=1$ gap $1.444\cdot10^{-1}$, smallest $B=0$ gap 1.498: TRUE. "Threshold $10^{-2}$ exceeds the gap in 2x4 $g^2=4$ $B=1$ ($6.03\cdot10^{-3}$)": TRUE; the other cells have gaps above $10^{-2}$ (smallest other $B=1$ gap $2.44\cdot10^{-2}$), and no gap is below $10^{-3}$, so the threshold $10^{-3}$ is always below the gap.

### 4.2 Smallest $r_H$ in the two uncertified cells

All 135 records of each cell, all encodings, shots and seeds: 2x4 $g^2=4$ $B=1$: smallest $r_H=7.931\cdot10^{-2}$; 2x4 $g^2=2$ $B=1$: smallest $r_H=1.316\cdot10^{-1}$; `gap_assumption_holds` is true in 0 of 270. The report's "7.93e-2" and "1.32e-1" are equal. The logic is rigorous: the condition is $r_H<E_1-E_R$ and $E_1-E_R\le E_1-E_0$, so a smallest $r_H$ above the gap ($7.93\cdot10^{-2}>6.03\cdot10^{-3}$; $1.32\cdot10^{-1}>5.41\cdot10^{-2}$) makes the condition impossible in every record.

### 4.3 Empty `kato_temple_exact_E1`

237 records, by cell: 2x3 $g^2=2$ $B=1$: 30; 2x3 $g^2=4$ $B=1$: 42; 2x4 $g^2=2$ $B=1$: 75; 2x4 $g^2=4$ $B=1$: 90 (sum 237). Report: same four cells and counts, with gaps $1.14\cdot10^{-1}$, $2.44\cdot10^{-2}$, $5.41\cdot10^{-2}$, $6.03\cdot10^{-3}$ (equal). In all 237 $E_R\ge E_1$, and conversely every record with $E_R<E_1$ has the key present (both checked).

### 4.4 Hop constructions (2x4, `counts/general_*_2x4.json`)

| encoding | construction | CX | rotations | $T(10^{-6})$ | report |
|---|---|---|---|---|---|
| twelve | `structured-singlet-frame` | 544-552 | 22 | 1972 | equal |
| twelve | `block-synthesis` (not used in the step) | 1158-1166 | 936 | 59392 | equal |
| spinnet | package `hop_gates` (exact block synthesis) | 48-1492 | 24-1088 | 1512-68608 | equal |
| lsh | $T^\dagger C_{\rm spinnet}T$ | 82-1620 | 24-1088 | 1544-68722 | equal |

### 4.5 SKQD protocol numbers

| quantity | report | recomputed | result |
|---|---|---|---|
| $\Delta t$ over the 12 cells | 0.115 to 0.559 | 0.114698 to 0.559003 (`dt` of the cells; 2x4 $g^2=4$ $B=0$ and 2x2 $g^2=2$ $B=1$) | PASS |
| Krylov index $k$ | 1..4, "the largest $k$ in the verification files" | `verify/*_2x*.json` `steps[].k` values {1, 2, 3, 4} | PASS |
| references per cell (circuits / 4) | $B=0$: 5, 8, 11; $B=1$: 2, 3, 4 | `n_circuits`/4: (2x2, 2x3, 2x4) $B=0$: 5, 8, 11; $B=1$: 2, 3, 4, in every record | PASS |
| generators | seeded with (seed, shots, $c$) | `src/fenc/skqd_run.py:24-25` `default_rng([seed, shots, c])`; `spinnet` = `lsh` subspaces equal in 540 of 540 records (checked in earlier reports) | PASS |
| routes | dense 1540 (sizes up to 3898), sparse 80 (from 4134), 0 degenerate | `route` field: `dense` 1540, sizes 12 to 3898; `sparse` 80, sizes 4134 to 8940; no `dense-degenerate` record; consistent with METHODS §11 ($|B|\le4000$ dense) | PASS |
| rejected shots | 0 of 571982400 in 1620 records | $\sum$ `shots_total` over all 1620 records $=571982400$; `accepted` sums to the same; $\sum$ over the per-check `rejected` dicts $=0$; `accepted + rejected = shots_total` in every record; `n_circuits * shots = shots_total` in every record. The denominator is the right one: the total over all three encodings, all cells, all 9 shot values and 5 seeds | PASS |
| `twelve` 2x4 string-flip count | $2000\times46=92000$ per sector | `n_qubits` 46, `strings_tested` 2000, `flips` 92000 | PASS |

### 4.6 `twelve` against the unit codecs (2x3 and 2x4: 4 files per encoding, 360 paired records)

| quantity | report | recomputed (same cell, shots, seed) | result |
|---|---|---|---|
| lower / higher / equal Ritz value | 335 / 2 / 23 of 360 (tolerance $10^{-12}\max(1,|E_0|)$) | 335 / 2 / 23. The split is stable: identical at tolerance $10^{-14}$; 334/2/24 at $10^{-10}$; 329/2/29 at $10^{-8}$. The 23 equal records are the whole-sector ones; the two "higher" are 2x3 $g^2=4$ $B=0$, 30 shots, seed 20261116 ($\Delta E_R=4.1\cdot10^{-5}$, sizes 95 against 92) and 100 shots, seed 20261119 ($1.2\cdot10^{-4}$, sizes 147 against 144) | PASS |
| mean-error ratio twelve/spinnet over the 71 pairs above $10^{-12}$ | 0.80-1.00 | 0.7957 to 1.0000 | PASS |
| mean subspace larger | by 0.1-18.8 % over cells and shots (72 pairs) | 0.15 % to 18.78 % (the smallest ratio is $1.0015$, printed as 0.1) | PASS |

### 4.7 Remaining statements

"Decoder strength plays no part in these SKQD results", "compressed circuits: a cost answer and no SKQD answer": both follow from the 0 rejected shots (4.5) and from the classical exact states (METHODS §11; audit 004 appendix); the explicit "Not run" bullet names the missing control.

### 4.8 Decoder wording

"Rejected first by", order per encoding: read from the key order of `detected_by` in `results/decoder/*.json` (identical at every lattice, sector known and blind): twelve `code, sector, gauss`; spinnet `flag, sector`; lsh `site, agl_virtual, agl_link, sector` (`unknown` omitted by the renderer). I also checked the meaning: `fenc/codecs/twelve.py` `classify` assigns "the priority of `decode`" and the scalar spinnet route records the exception that `decode` raises first, so each flip is counted once, at the first check that rejects it. The sentence "a check late in the order ... may also reject flips an earlier check already caught, which the sector-blind rows show" is consistent with the data (twelve `gauss` 0.773 sector blind against 0.373 sector known at 2x2 $B=0$). The rule-of-three text is now "under the sampling distribution (a uniform label of the sector, then a string with its Born probability), not uniformly over all accepted strings", with $3/2000=0.0015$ computed from `strings_tested`.

## 5. Wording judgement (no causal overclaim?)

Checked for causal overclaims. Three points are well worded, one phrase is stronger than the data, and two more are slightly strong:

- **"not shown to be an advantage of the 12-qubit encoding itself"**: correct and sufficient. The text correctly attributes the larger subspace to the overlap rule (METHODS §11: same classes, counts; the difference is only the string drawn inside a class and the overlap rule) and proposes the control.
- **Rule of three under the sampling distribution**: correct; I have no further point.
- **"rejected first by"** with the order read from the JSON: correct (section 4.8).

Optional corrections (none changes a number):

| # | location | point | suggested fix |
|---|---|---|---|
| W-a | "Why no certificate there ... With a small gap a subspace that is still short of the ground state has a Ritz value above $E_1$" | The gap alone does not decide it. 2x2 $g^2=4$ $B=1$ has a gap of $4.2\cdot10^{-2}$ (smaller than 2x3 $g^2=2$ $B=1$, $1.14\cdot10^{-1}$) and has no empty `kato_temple_exact_E1`, while 2x3 $g^2=2$ $B=1$ has 30; what matters is the gap relative to the error of the sampled subspace, which depends on the dimension | "relative to the error of the subspace" or "a small gap compared with the error of an incomplete subspace" |
| W-b | `twelve` bullet: "so the larger subspace, and with it the lower error, comes from this classical post-processing choice" | The larger subspace follows from the overlap rule by construction; "the lower error comes from it" is an inference. The subspaces of the two codecs are not nested (two records have the spinnet value lower) and no control was run | "is most likely due to" or "is consistent with"; the next sentence (not shown to be an advantage ...) already says it, so the two should agree |
| W-c | T3: "cross-encoding differences ... largely reflect which hop construction was used, not a property of the encoding" | Supported in direction (hops are 62-95 % of CX), but "not a property" is categorical; a hand-structured hop may be impossible for some encodings | "not necessarily a property of the encoding" |
| W-d | T5 (2x4) | the sharing of hop and diagonal circuits at 2x4 rests on the identical construction strings, as there is no per-term package file at 2x4 (verified term by term at 2x2 and 2x3) | optional: "(verified term by term at 2x2 and 2x3)" |

## 6. Return summary

VERDICT: FAIL, one numeric defect (D1, fix in `package_plaquette_facts`; qualitative conclusions unchanged). Unit tests: 17 of 17 (m6 file), 396 passed (`tests/unit -m "not slow"`), failed 0, pending 0, new failures 0. Render deterministic (`--check` twice, byte-identical to the builder's `report_out`; renderer sha256 in the report equals `sha256sum`). New numbers recomputed and equal: gaps (including $6.03\cdot10^{-3}$ and "every $B=1$ gap below every $B=0$ gap"), smallest $r_H$ $7.93\cdot10^{-2}$ and $1.32\cdot10^{-1}$, 237 empty `kato_temple_exact_E1` in 30/42/75/90, `twelve` against `spinnet` 335/2/23 of 360 with ratio 0.7957-1.0000 and subspace +0.15 to +18.78 %, 0 of 571982400 shots rejected (right total, right denominator), routes dense 1540 (up to 3898) / sparse 80 (from 4134) / 0 degenerate, $\Delta t$ 0.1147-0.5590, $2000\times46=92000$. Not equal: the derived package plaquette CX at 2x3 (report 882, consistent raw count 886 = 212 + 674 from `data/enc_compare/dedup_ir_counts.json`) and 2x4 (report 66314, consistent 66322); 2x2 (14) is right.
