# Audit 005 — M6 gate: the cross-encoding report against its JSON and METHODS

- Date: 2026-11-17
- Git commit: `cc254563` (HEAD); milestone range `11f933ea..cc254563` (tag `fenc-milestone-5` to now), restricted to `five_encodings_skqd_v1/`
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md`, M6 rows 6.1 / 6.2 (lock tag `fenc-acceptance-v2`)
- Object audited: `results/report/five_encodings_report.md` (569 lines), `results/report/tables/*.csv`, `results/report/figures/*.pdf`, renderer `scripts/m6_report.py` (1502 lines, new in range), `tests/unit/test_m6_report_script.py`. No `src/` change in range.
- Related: tester `reports/tests/036-m6-step-6-1-report-script.md`, `037-m6-step-6-1-wording-recheck.md`, `038-m6-gate-full.md`; audits `reports/audits/003-m3-m4-gate.md`, `004-m5-gate.md`
- Auditor scratch (independent scripts and their output): `scratch/auditor/005/recompute*.py`, `scratch/auditor/005/recompute_out.txt`
- Environment: `taskset -c 15-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, Python from `~/miniforge3/envs/coding`. Read-only apart from this file and the scratch folder; nothing committed.

## Verdict: PASS WITH NOTES

Every number I recomputed matches the JSON. I recomputed 174 decoder fields, all 18 step totals, all 72 "shots needed" entries, the certificate counts and the ratio ranges, with scripts that do not use the renderer. The constraints from audits 003 and 004 are met:
- the `kato_temple` key is absent;
- `kato_temple_exact_E1` is labelled simulator-only;
- Weinstein bounds are quoted only where `gap_assumption_holds`;
- the report states that 2x4 $B=1$ has no certified lower bound;
- the ratios exclude the rounding-floor records and give their counts;
- every CX number comes with the $T(10^{-6})$ of the same row, and the per-rotation $\varepsilon$ convention is stated.

There is no blocking issue.

Two notes (N1, N2) concern whether the report answers the study question fairly. Fixing them is cheap: renderer prose only, no number changes. I recommend fixing them before the report goes to the owner.

## 1. Checklist

| Item | State | Where / evidence |
|---|---|---|
| Equations in prose match METHODS (H, Δt, angle map, certificates) | OK | report l.411 (Weinstein, gap condition, KT with exact $E_1$) = METHODS §11; l.13/17 sector and coarse-step definitions = METHODS §1. Several method elements are **absent** rather than wrong (N3) |
| Time-evolution sign / ordering, step definition | OK | `fenc/ks.py:129-135` `coarse_states` = one coarse step at angle $k\Delta t$ (k = 1..4), the same as `skqd.krylov.coarse_states`; `verify/*.json` `theta_rule` "step: k dt of the sector at each point, k = 1..4", so report l.274 ("both variants reproduce them to the verification error") is backed |
| Basis / index conventions in the report text | OK with cosmetic note | T1 qubit counts = METHODS §4–6 ($N_q$ 20/33/46, 8/13/18, 12/24/36). l.10 "one flag qubit per site" is imprecise (the site bit holds $n/2$, a flag or $\iota$, METHODS §5) — N9 |
| Truncation scope ($j_{\max}=\tfrac12$, lattices, points, sectors) | OK | l.13, l.15, l.93, l.483; costed point $g^2=4$, $m=0.75$, $\theta=\Delta t_{B=0}$ stated next to T3/T4 |
| Normalisation of statistics (denominators) | OK with notes | T2 denominators correct (recomputed); sampled-row wording errors (N5) |
| Precision / rounding floor | OK | floor $10^{-12}$ in tables, $10^{-13}$ in figures; 0 records lie in $[10^{-13},10^{-9})$ (smallest error above the floor is $4.26\cdot10^{-9}$), so the two floors never disagree |
| Randomness: seeds, error bars, statistic labels | OK | 5 seeds 20261116–20261120 stated; "5-seed maximum, not a confidence level" (l.278, l.477); recall labelled tie-dependent with [min, max]; captured weight primary |
| Shots per circuit vs total | OK | totals printed next to every shots number (T7a/T7b); circuits 20/8, 32/12, 44/16 recomputed from `n_circuits` |
| Certificates (audit 004 N2) | OK | bare `kato_temple` appears 0 times in report and CSVs (`grep -o "kato_temple[a-zA-Z0-9_]*"`); `kato_temple_exact_E1` 5×, always "simulator only"; Weinstein only on gap-holds records |
| 2x4 $B=1$: no certified lower bound | OK (scope note N2) | l.452–454, l.476; 0 of 270 records recomputed. The physical reason (small $E_1-E_0$) is not given |
| Ratio $r_H/(E_R-E_0)$ excludes floor records, counts given | OK | 2x2 60/60, 2x3 5/60, 2x4 0/30; ranges 271.7–41847.1 and 109.6–322.1 recomputed |
| CX always with $T(10^{-6})$; $\varepsilon$ per rotation stated (audit 003 N5) | OK | T3/T4/T6 and all of §3; T4 has a "synthesis error bound" column ($N_{\rm rot}\cdot10^{-6}$). Exceptions are stated and justified: T5 package (wording N7), `r05-F2-005` (not computed) |
| Compressed spinnet/lsh have more T than general | OK, honest | l.464: "lower in 3 rows and higher in 6 rows (in 6 of those 6 rows the number of rotations is also higher)"; T6 per-plaquette 35 CX / T 830 vs 58 CX / T 306 |
| Decoder T2: sector-known vs blind, LSH register, exhaustive vs sampled, rule of three | OK with notes | all present; wording errors in the sampled-row description and reason attribution (N5) |
| Tests test the claim (renderer) | OK | `--check` re-rendered byte-identical on my run ("CHECK PASS: 18 files"); no result numbers hard-coded in `m6_report.py` (literal scan: only thresholds, shot grid for display, colours) |
| Provenance | OK with note | 78 source files with sha256 + commit, all clean. The renderer's own commit/sha256 and command are not in the report (N6) |
| Fair answer to the study question | PASS WITH NOTES | §6 below; N1, N2, N4 |

## 2. Independent recomputation (my scripts, not the renderer)

All of the following come from `scratch/auditor/005/recompute{2,3,4}.py` reading `results/**/*.json` directly. Output is in `scratch/auditor/005/recompute_out.txt`.

| Quantity | Report | Recomputed | Result |
|---|---|---|---|
| T2: 29 rows × 6 fields (flips, undetected known/blind, strings, detected fractions, $a$ known/blind) + $a=\dim/2^{N_q}$ for unit codecs | table | 174 fields, 0 mismatches (tolerance $10^{-12}$ relative) | OK |
| T4 step CX / $T(10^{-6})$ / rotations / CZ / ancillas / wires, 18 rows | table | identical in every field, e.g. spinnet 2x4 compressed 4301 / 159838 / 2501 / 3411 / 7 / 25 | OK |
| $\theta$ at 2x2/2x3/2x4 | 0.245, 0.156, 0.115 | 0.24501, 0.15644, 0.11470 (`counts/*.json` `parameters.theta`) | OK |
| CZ seed spread | 0 | largest max−min over 222 term/step entries = 0 | OK |
| Largest verification error | $1.67\cdot10^{-12}$ (general twelve 2x3), 18/18 PASS | $1.675\cdot10^{-12}$, `general_twelve_2x3.json`; 18 variant files PASS (+3 `r05` files) | OK |
| T6 compressed plaquette max error, both points | e.g. twelve 2x4 $3.83\cdot10^{-13}$ | $3.826\cdot10^{-13}$; both $g^2$ present in every file | OK |
| T7a shots needed (72 entries) | table | identical, incl. 3 × "not reached" at 2x4 $g^2=2$ $B=1$, $10^{-3}$ | OK |
| spinnet = lsh `indices_sha256`; 2x2 all equal; rejected; variational_ok | 540/540; 180/180; 0; 1620/1620 | same | OK |
| twelve vs spinnet mean error, 2x3/2x4 | lower 70 / higher 1 of 71; larger size 72/72 | same, but the "higher" pair is a **rounding tie** (N4) | OK, wording |
| Certificates: gap holds, KT available, widths | T7d | identical per (cell, encoding); KT empty 237 of 1620, all with $E_R\ge E_1$ | OK |
| Weinstein width range at $10^5$; fall factor 2x4 $10^4\to10^5$ | $6.42\cdot10^{-16}$–$6.30\cdot10^{-2}$; 4.1–8.6 | same; 4.08–8.56 | OK |
| T7b spot: twelve 2x4 $g^2=2$ $B=1$ $10^5$ | $4.17\cdot10^{-3}$ [$4.00$, $4.29$]$\cdot10^{-3}$, size 6846.8, cw 0.998962, fp 1059, total 1600000 | same | OK |
| Report determinism | `--check` PASS | my run: `CHECK PASS: 18 files identical` | OK |

**Additional numbers not in the report** (from `results/models/ks_references.json`, $E_1-E_0$ in lattice units, i.e. units of $1/a$):

| cell | $B=0$, $g^2=4$ | $B=1$, $g^2=4$ | $B=0$, $g^2=2$ | $B=1$, $g^2=2$ |
|---|---|---|---|---|
| 2x2 | 2.68 | $4.18\cdot10^{-2}$ | 1.50 | $1.44\cdot10^{-1}$ |
| 2x3 | 2.71 | $2.44\cdot10^{-2}$ | 1.50 | $1.14\cdot10^{-1}$ |
| 2x4 | 2.72 | $6.03\cdot10^{-3}$ | 1.50 | $5.41\cdot10^{-2}$ |

Package per-term baseline (`../data/enc_compare/dedup_ir_counts.json`):
- At 2x2 the package hop terms are 68/48/68/48 CX and its plaquette is **14 CX**.
- At 2x3 the hop terms are 268, 48, 248, 250, 380, 238, 48 CX and the plaquettes 212 and 674 CX.
- The general spinnet hop terms (`counts/general_spinnet_*.json`, construction "package CircuitFactory.hop_gates (exact block synthesis…)") have identical CX counts.

## 3. Issues

### N1 — the cost comparison across encodings partly compares circuit constructions, and T5 mis-frames the package baseline (NON-BLOCKING; fix before the owner report)

**Where:**
- report l.95 / T3: only the `twelve` hop construction is named;
- l.232 (T5 text): "a generic synthesis … not an optimised design, so it is a baseline for counting rather than a competitor";
- l.461–463: "Cheapest step … fewest $T(10^{-6})$ twelve";
- l.466;
- renderer `scripts/m6_report.py` (T5 / §3 prose).

**Facts:**
1. **Different hop constructions.** The `spinnet` and `lsh` hopping circuits of both variants are the package's generic block synthesis (`CircuitFactory.hop_gates`; METHODS §5; the `construction` field of every spinnet hop term in `counts/general_spinnet_*.json`). The `twelve` step uses a hand-structured singlet-frame construction: 544/552 CX and 22 rotations per hop, against 1158/1166 CX and 936 rotations for its own block synthesis (T3).
   - Hopping carries 77.9–90.3 % of the spinnet step CX and 52304 of 55408 $T(10^{-6})$ at 2x3 (T4).
   - So "fewest $T$: twelve" at 2x3/2x4 mostly reflects that twelve's hop was hand-built and spinnet's was not. It is not a property of the encodings.
2. **T5 compares plaquettes only, and the package wins at 2x2.** The package step and the `general` spinnet step share the same hop and diagonal circuits (hop CX identical term by term; diag 8 CX at 2x2, $16+2\,\mathrm{cp}=20$ CX at 2x3 after lowering). The T5 difference is therefore **entirely the plaquette**.
   - At 2x2 the package's plaquette is 14 CX, cheaper than both the vendored general plaquette (58 CX, $T=306$) and the archive "compressed" one (35 CX, $T=830$). That is why the package step (254 CX) beats both variants (298, 275).
   - At 2x3/2x4 the package plaquette grows (212 and 674 CX at 2x3), because the plaquette is not a matching in the package basis beyond 2x2 (METHODS §5).
   - Calling the package "a baseline … rather than a competitor" while it is the cheapest spin-network plaquette at 2x2 is editorial, and misleads by omission.

**Fix (prose only, no number changes):**
- One sentence under T3/T4: "`spinnet`/`lsh` hops are the package's generic block synthesis; the `twelve` hop is the structured construction (its block synthesis costs 1158/1166 CX); cross-encoding CX/T differences in the hop share reflect this choice (the M7 loop targets it)."
- In T5: "package and general step share hop and diagonal circuits; the difference is the plaquette; at 2x2 the package plaquette (14 CX) is the cheapest". The per-term numbers already sit in `data/enc_compare/dedup_ir_counts.json`, which the T5 row reads through `counts/table_variants.json` (`enc_compare_file`). If the renderer may only read `results/`, state it qualitatively and cite T3.

### N2 — no spectral-gap context: absolute thresholds and missing certificates are not interpreted (NON-BLOCKING; recommended)

**Where:** T7a (l.276–305), l.452–456, l.470.

**Facts:**
- The thresholds $10^{-2}$ and $10^{-3}$ are absolute energies. In the $B=1$ sectors the gap $E_1-E_0$ is small: $6.03\cdot10^{-3}$ at 2x4 $g^2=4$, $2.44\cdot10^{-2}$ at 2x3 $g^2=4$ (table in §2).
- At 2x4 $g^2=4$ $B=1$ the $10^{-2}$ threshold is larger than the gap, so meeting it does not show that the ground state is resolved from the first excited state.
- The same small gaps explain two statements the report makes without a reason:
  - "no certified lower bound at 2x4 $B=1$". Weinstein certifies $E_0$ only if $r_H<E_1-E_R$, and with $E_1-E_0=6.03\cdot10^{-3}$ the residuals in the grid are far larger (the smallest certified $r_H$ at 2x4 $B=0$ is $3.2\cdot10^{-2}$).
  - "237 records with empty `kato_temple_exact_E1`". These all have $E_R\ge E_1$ and lie in the four small-gap cells only.

The Weinstein bound states that $\exists\,\lambda\in{\rm spec}(H)$ with $|\lambda-E_R|\le r_H$. It identifies $\lambda=E_0$ only when $r_H<E_1-E_R$ (Kato, J. Phys. Soc. Jpn. 4, 334 (1949); METHODS §11).

**Fix:** add an $E_1-E_0$ column to T7a and T7d (from `models/ks_references.json`, `energies`), and one sentence: "at 2x4 $B=1$ the gap is $6.0\cdot10^{-3}$ / $5.4\cdot10^{-2}$, so the residuals of this grid cannot certify; at 2x4 $g^2=4$ $B=1$ the $10^{-2}$ threshold exceeds the gap."

### N3 — the SKQD protocol is not described in the report (NON-BLOCKING)

**Where:** §1–2 of the report.

What the report says about the method agrees with METHODS §11; I found no contradiction. But these elements are **absent**:
- $\Delta t=\pi/(E_{\max}-E_0)$ of the sector;
- the Krylov states are $S(k\Delta t)|b_r\rangle$ with $k=1..4$, one coarse step at angle $k\Delta t$ (the circuit count only implies this);
- **the references are always in the subspace** ($B$ = decoded labels ∪ references), which matters for reading the small-shot rows;
- the sampled states are classical exact coarse-step states (`fenc.ks.coarse_states`), not circuit simulations;
- per-circuit generators `default_rng([seed, shots, c])` give common random numbers across encodings, so the twelve-vs-unit comparison is paired;
- the solver routes (dense `eigh` for $|B|\le4000$, ARPACK `tol=1e-12` above) and the degenerate-Ritz convention.

**Fix:** one paragraph "SKQD protocol (METHODS §11)" in §2.

### N4 — `twelve` against the unit codecs: a rounding tie counted as "higher", a garbled decoder description, and the framing (NON-BLOCKING)

**Where:** l.469, l.380.

1. "twelve mean error … higher in 1": the one pair is 2x4 $g^2=4$ $B=1$ at 10 shots, $0.42433828344855246$ against $0.4243382834485523$, a relative difference of $4\cdot10^{-16}$. It should read "equal to rounding in 1". A tie test such as $|\Delta|\le10^{-12}\max(1,|E|)$ belongs in the renderer.
2. "the decoder takes every string that overlaps the target sector" is wrong as written. The overlap rule returns every *label* of the target sector whose encoded vector overlaps the measured *string* (METHODS §4; report l.9 says it correctly).
3. **Framing.**
   - The paired per-record comparison is stronger than the comparison of means: $E_R^{\rm twelve}<E_R^{\rm spinnet}$ in 335, $>$ in 2 and equal in 23 of 360 records at 2x3/2x4 (my count).
   - The effect (mean-error ratio twelve/spinnet 0.80–1.00 over all 71 non-floor (cell, shots) pairs; 0.86–1.00 at the shot values printed in T7c) goes with a mean subspace 0.1–18.8 % larger. It comes from the overlap rule adding intertwiner partners within a sampled class. That is a decoder/subspace-expansion policy. A unit codec could apply the same policy classically, by adding the class-mates of each sampled label.
   - The report should say this is not a demonstrated advantage of the 12-qubit encoding itself. A "unit codec + class completion" control would settle it; that is an M7/planner item, not an M6 fix.

### N5 — decoder wording: what is sampled, what a reason split means, and what the rule of three bounds (NON-BLOCKING)

**Where:** l.89, l.66.

1. l.89: "the strings are drawn (…) and the flips are drawn with replacement" is wrong. The *strings* are drawn with replacement, and *every* one of the $N_q=46$ flips of each string is tested ($2000\times46=92000$; `decoder_stats.py` docstring l.4–7, l.106–112).
2. l.66: "fraction … caught by that check" is really the first check that rejects the flip in the decoder's order (`decoder_stats._reason_codes`: one code per flip). Examples: twelve "sector 0.400" (2x2) are flips that the `gauss` check would also reject (sector-blind: gauss 0.773); spinnet "sector 0.421" are flips that only the sector rejects. Say "rejected first by", and give the order (twelve: code → sector → gauss).
3. The rule-of-three bound (l.89, $3/2000=0.0015$ at 95 %; Hanley & Lippman-Hand, JAMA 249, 1743 (1983)) bounds the fraction of strings with an undetected flip **under the sampling measure** (uniform label × Born probability), not uniformly over the 2704486 / 1795632 accepted strings. Add "under the sampling distribution".

### N6 — provenance of the rendered document (NON-BLOCKING)

**Where:** l.3, l.486–488.

- The report lists the 78 source files, their sha256 and commits. It does not record the renderer's own commit (`468196c6`) or the script's sha256, nor the render command (`python scripts/m6_report.py --out results/report`). Derived numbers (means, ratios, shots needed) are therefore traceable only through `git log`.
  - Suggested fix: print the sha256 of `m6_report.py` and the command line. This keeps `--check` deterministic, which a commit hash would not.
- l.3 "from 78 JSON files … and from nothing else" is contradicted by l.95 (`Ladder.links` from the package) and l.274 (support constants read from `skqd/skqd.py`). Fix: "and from the package's `Ladder.links` and `support_metrics` constants".

### N7 — T5 details (cosmetic)

- l.232 says "198 generic rotations / one-qubit unitaries" ($\mathrm{ry}+\mathrm{unitary1q}$). The T5 column says 216 ($+\,\mathrm{p}+\mathrm{cp}$). Use one definition.
- Package "CX" is the raw IR `cx` count. Its `cp` gates (2 at 2x3, 4 at 2x4) are 2 CX each after lowering, so the package CX is understated by 4 and 8. This is negligible against 2382 and 70230, but it is not the same count as the other columns.
- The package circuit includes the reference-preparation X gates (2–4 X, no CX), which do not change CX.
- "package $T(10^{-6})$ not defined" should read "not computed". Every `ry` and ZYZ `unitary1q` could be synthesised like the `rz` of the other circuits.

### N8 — LSH register sentence overclaims (NON-BLOCKING)

**Where:** l.11.

"the decoder statistics of a solved register … would differ, the physics and the circuits would not". The energies would not differ. The circuits would: a solved 12/22/32-qubit register changes the data-qubit count (T1), the transcoder and its CX (T4 transcoder column). Every LSH row is already labelled with its register, so no number is mis-scoped. Fix: "the physics would not; the qubit counts and transcoder costs would". Audit 002 N3's table entry has the same imprecision.

### N9 — cosmetic

- l.10 spinnet "one flag qubit per site": the site bit holds $n/2$, a flag or the intertwiner (METHODS §5).
- l.274 "lattice units (the units in which the hopping term has coefficient ½)": say "lattice units, $a=1$ (energies in units of $1/a$; $H$ as in METHODS §1)".
- l.17: the CZ transpile setting omits `optimization_level=3` (METHODS §9).

### Tester 037 optional points

- **W1** ("92000, 92000 flips", "0.0, 0.0"): cosmetic. The numbers are correct; print a value once when the sectors agree. No physics content.
- **W2** ("all but $10^{-3}$"): cosmetic, but worth fixing. The package definition (`skqd/skqd.py:104-109`, `searchsorted(cs, 1-eps, side="left")+1`) is the smallest set with weight $\ge1-10^{-3}$. "All but" can be read as exactly $1-10^{-3}$. Say "at least $1-10^{-3}$".

## 4. Methods agreement (requested list)

| Element | In report? | Agrees with METHODS? |
|---|---|---|
| Sampling rule (multinomial over labels; twelve two-stage, class then string) | partly (l.380, l.469) | yes, apart from the garbled overlap sentence (N4.2) |
| $\Delta t=\pi/W$ | no | — (N3) |
| Krylov $k=1..4$ | implied by circuit counts only | — (N3) |
| Subspace includes references | no | — (N3) |
| Solver routes, degenerate convention | no | — (N3) |
| Certificates | yes | yes (l.411 = METHODS §11, incl. why the 2nd-Ritz KT is not rigorous) |
| Reproducibility §11 (twelve $10^{-33}$ weights, one BLAS thread) | yes (l.482, l.488) | yes |
| $T(\varepsilon)$ per rotation, $N_{\rm rot}\varepsilon$ bound | yes | yes (METHODS §9; audit 003 N5) |
| Local-cover caveat (audit 003 N1) | yes (l.480) | yes |

## 5. Severity summary

- BLOCKING: none.
- NON-BLOCKING, recommended before the owner report: N1 (construction asymmetry; T5 framing), N2 (gap context).
- NON-BLOCKING: N3, N4, N5, N6, N8.
- Cosmetic: N7, N9, W1, W2.

All are prose or column additions in `scripts/m6_report.py`. None needs a new computation beyond reading `energies` from `models/ks_references.json` (N2) and a tie tolerance (N4.1).

## 6. Does the report fairly answer the study question?

The question was to compare SKQD results for 3 lattices × 3 encodings and their compressed circuits.

- **Gate cost (T1, T3–T6).** Complete for the one costed point, and honest about $T$ rising for compressed spinnet/lsh, the per-rotation $\varepsilon$, and hopping dominating (62.7–95.2 % of CX). It does not tell the reader that the cross-encoding hop comparison pits a hand-structured twelve hop against a generic block-synthesised spinnet hop, or that the package beats both archive plaquettes at 2x2 (N1). Without that, "fewest T: twelve" and "package = baseline, not competitor" can be read as statements about the encodings and the archive; they are statements about constructions.
- **Decoder strength (T2).** Correct and properly scoped: operational = sector-known, LSH register named, rule-of-three bound for the sampled rows. However, noiseless SKQD rejects 0 shots in 1620 records, so decoder strength plays no part in T7. The report gives the 0 but never says this outright; one sentence should.
- **SKQD (T7).** The report says plainly (l.274) that noiseless SKQD cannot distinguish `general` from `compressed`: the sampled states are exact coarse-step states, and both variants reproduce them to $\le1.7\cdot10^{-12}$. It also says that `spinnet` ≡ `lsh` by construction and that all three coincide at 2x2. What remains is one comparison: `twelve` against the unit codecs at 2x3/2x4. That difference is a decoder-policy effect: a 0–20 % lower mean error with a 0.1–19 % larger mean subspace (N4.3). The "compressed circuits" half of the question therefore has a cost answer and, by design, no SKQD answer. That should be stated in §3/§4 as a result, not only in the T7 preamble. A meaningful SKQD comparison of the variants needs a noise model or hardware, which the plan excludes.
- **Certificates.** Correctly restricted. The missing gap context (N2) leaves "no certified bound at 2x4 $B=1$" unexplained, and leaves the $10^{-2}$ threshold uninterpreted where it exceeds the gap.

Overall the report is numerically sound and careful about scope. The notes improve how it reads; none changes a number.

VERDICT: PASS WITH NOTES
