# Audit 004 — M5 gate (noiseless SKQD comparison of the three Kogut–Susskind encodings)

- Date: 2026-11-17
- Commit audited: `49663548` (range `fenc-milestone-4..49663548`, restricted to `five_encodings_skqd_v1/`, `scratch/` excluded). M5 step 5.1 (`0046a7c4`, `d3ff0eff`) predates the tag but is in scope by request and was reviewed at `49663548`.
- Plan in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (§3.2, §4.2, §5 M5, §7 T13–T19, §10). Methods: `docs/METHODS.md` §10, §11 (source: Yu et al., arXiv:2501.09702, Eq. 1, Sec. II, Theorem 1).
- Related: tester reports `reports/tests/028`, `030`–`034` (steps), `035-m5-gate-full.md` (gate, PASS); previous audit `reports/audits/003-m3-m4-gate.md` (its N1, N5 stay open for M6/M7; its N3, N4, N6 are fixed in this range and re-checked here).
- Auditor's own runs: the committed tree, environment `coding`, `taskset -c 15-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset, each process below 5.3 GB resident. Scripts in the session scratchpad `audit004/` (`an1.py`, `indep_unit.py`, `indep24.py`, `ties.py`, `twelve_spot.py`, `dense24b.py`); the one whose numbers carry the main finding is reproduced in the appendix.

## Verdict: PASS WITH NOTES

No blocking issue. The SKQD pipeline encodes the right physics, and an independent recomputation reproduces the committed records exactly:

- **Unit codecs.** A recomputation that uses only the package (`skqd.exact`, `skqd.krylov`, `skqd.skqd`) and no `fenc` code, with $\Delta t$ from the package's own reference, gives the same subspaces as every committed record it covers. Record by record the `indices_sha256` is equal: 540/540 at 2×2 (`spinnet`, `lsh`, `twelve`), 360/360 at 2×3 (`spinnet`, `lsh`) and 140/140 at 2×4 (`spinnet`, 10–$10^4$ shots, all 4 sectors). $E_R$ agrees to $\le1.1\cdot10^{-14}$ and $r_H$ to $\le2.4\cdot10^{-14}$.
- **`twelve`.** Strings of different classes are disjoint, checked exactly over all 82 and 1727 basis labels at 2×2 and 2×3. Four re-run `twelve` records match bit for bit, and an independent dense solve gives $|\Delta E_R|\le7.1\cdot10^{-15}$.

The notes are about **what the M6 report may claim**:
- recall depends on how ties are broken (N1);
- certificates hold only under a gap condition, which fails for every 2×4 $B=1$ record (N2);
- `twelve` records are reproducible only on this machine (N3);
- shot counts are per circuit (N4);
- how to read the decoder statistic without sector knowledge (N5).

Two cosmetic items follow (N6, N7).

## Checklist

| Item | Status | Where | Comment |
|---|---|---|---|
| Equations vs METHODS §11 | OK | `src/fenc/skqd_run.py:186-242` | $E_R=\min{\rm spec}(P_BHP_B)$ (symmetrised block); $r_H=\Vert(H-E_R)\psi_R\Vert$ with the exact $H$ (`:229`); Weinstein $[E_R-r_H,E_R]$; Kato–Temple $E_0\ge E_R-r_H^2/(\beta-E_R)$ for $E_R<\beta\le E_1$ (Kato 1949; Temple 1928) — `kato_temple_exact_E1` (`:236`) uses $\beta=E_1$ (rigorous); `kato_temple` (`:235`) uses the second Ritz value, which by interlacing satisfies $\alpha\ge E_1$, so it is **not** a bound (METHODS states this) |
| Time-evolution sign and ordering | OK | `src/fenc/ks.py:126-136`, package `skqd/krylov.py:44-49` | $\prod_\gamma e^{-i\theta H_\gamma}$, with the first group acting first; one coarse step at $\theta=k\Delta t$ (not $k$ repeated steps), as METHODS §11 and the package's `coarse_states`. Circuit index $c=4i+(k-1)$, $k=1..4$ (`skqd_run.py:246-249,262`); references come from `skqd.krylov.references` in order; $\Delta t=\pi/(E_{\max}-E_0)$ of the sector (`ks.py` `_Ref`) |
| Basis / index conventions | OK | `skqd_run.py:28-69,92-104` | Classes are numbered in ascending order of their smallest label; strings within a class are in ascending key order. Strings of different classes are disjoint (checked exactly: 752 strings at 2×2, 74 560 at 2×3, 0 shared). `encode` lists no exact-zero amplitudes |
| Truncation | N/A | — | $j_{\max}=\tfrac12$ is fixed by the plan; the shot grid is the convergence axis (N4) |
| Normalisation | OK | `skqd_run.py:84-87,97-100` | $\sum\lvert\psi\rvert^2=1$ to $10^{-9}$, else `ValueError`. Per class $\sum_s\lvert A(s)\rvert^2=w_C$ to $10^{-9}$ relative, else `AssertionError` (not caught) |
| Precision | OK | throughout | float64 / complex128 everywhere. A real block is cast to float64 only when every imaginary part is exactly 0 (`:217-218`) |
| Randomness | OK (note N3, N4) | `skqd_run.py:23-25`, `params.py` | `default_rng([seed, shots, c])`; 5 seeds recorded. Statistics are min / mean / max over 5 seeds, not error bars |
| Tests exercise the production path | OK | `tests/acceptance/m5/test_skqd.py` R1–R5 | R1 compares `run_cell` with the package pipeline; T2 compares `sample` with a global (not per-class) string distribution. My independent recomputation (below) agrees |
| Hard-coded numbers / silent exceptions | OK | `skqd_run.py:118` (`Reject` counted per reason; an unknown reason raises `KeyError`), `m5_skqd.py:120` (failure listed, status FAIL, exit 1), `provenance.py:78` (records "unavailable") | no golden numbers in `src/` or `scripts/` |
| Provenance | OK (N7) | `results/skqd/*.json` | 18 files `DONE`, summary `PASS`, single commit `88012b39`, all dirty flags false, threads = 1 recorded |
| Audit 003 fixes | OK | `ks.py:38-82`, `terms/twelve.py:149`, `m4_counts.py:217-245` | N3: seeded ARPACK for 2×4 — $E_0$, $E_1$ agree with the package's unseeded route to $\le1.1\cdot10^{-14}$ in all 4 sectors (`indep24.py`); dense check, see below. N4: the global phase is kept. N6: only the outer-wire `ValueError` counts as "refused" |
| Summary "first grid value" | OK (N4) | `m5_skqd.py:184-193` | Recomputed from the records: 36/36 cells × 2 thresholds equal. **No cell crosses back above a threshold at a larger shot value**, so "first" also means "from there on" in this data set |

Dense check of the 2×4 reference (`dense24b.py`, LAPACK `evd`, all eigenvalues of the 12 843 / 8 934 sector blocks): in all 4 sectors the records' $E_0$ agree to $\le9.2\cdot10^{-14}$ and $E_1$ to $\le1.3\cdot10^{-13}$ (about $10^{-14}\,\Vert H\Vert$, the rounding level of a dense solve of this size). $\Delta t$ in `results/models/ks_references.json` agrees to $\le4.5\cdot10^{-15}$ relative. The seeded ARPACK route therefore misses no level: $E_1$ is the true second eigenvalue, and $E_0$ is non-degenerate (gaps 2.7216, 0.006035, 1.5028, 0.054134 for $g^2=4$ $B=0$, $g^2=4$ $B=1$, $g^2=2$ $B=0$, $g^2=2$ $B=1$). So `gap_assumption_holds` and `kato_temple_exact_E1` use the right $E_1$. Wall time 896 s and 265 s per block on one core

## Notes (all NON-BLOCKING)

### N1 — Recall depends on tie-breaking at the support cut
`skqd.skqd.exact_support` (package `src/skqd/skqd.py:101-106`, called from `skqd_run.py:233`) sorts $\lvert\Omega_b\rvert^2$ with `argsort` and keeps the first $k$ states. When symmetry-related states have equal weight (lattice reflection) and the cut falls inside such a tie set, the rounding noise of the eigensolver (about $10^{-17}$) decides which of them is in $S$. Recall $=\lvert B\cap S\rvert/\lvert S\rvert$ then changes by up to (tie states in $B$)$/\lvert S\rvert$ with no change in the physics.

**Measured** (`ties.py`, `indep24.py`, `spinnet`; `lsh` and `twelve` share the ties):

| Sector | $\lvert S\rvert$ | Tie set at the cut | Records whose recall is not fixed | Largest spread |
|---|---|---|---|---|
| 2×2, $g^2=4$, $B=1$ | 13 | 2 states, 1 inside $S$ | 2 of 45 | $1/13=0.077$ |
| 2×3, $g^2=2$, $B=0$ | 326 | 2 states, 1 inside $S$ | 6 of 45 | $0.003$ |
| 2×4, $g^2=4$, $B=0$ | 305 | 2 states, 1 inside $S$ | 7 of 35 (≤ $10^4$ shots) | $0.0033$ |
| 2×4, $g^2=4$, $B=1$ | 470 | 2 states, 1 inside $S$ | 6 of 35 | $0.0021$ |
| 2×4, $g^2=2$, $B=0$ | 2696 | 4 states, 3 inside $S$ | 10 of 35 | $0.0004$ |

At 2×2, $g^2=4$, $B=1$ the committed recall takes the values $\{0.692,0.769,0.846,0.923,1\}$. Two of these 45 records could equally be one step ($1/13$) higher or lower, depending on a rounding bit.

**Captured weight** $\sum_{b\in B}\lvert\Omega_b\rvert^2$ needs no ordering, so it is well defined. Ties in $\Omega$ do not matter because $E_0$ is non-degenerate in all 12 sectors: the smallest $E_1-E_0$ is $6.0\cdot10^{-3}$, at 2×4, $g^2=4$, $B=1$.

Plan T15 already admits a recall *range* for the locked test. The summary and M6 quote a single number.

*Fix for M6 (no recomputation of records needed):*
- make captured weight the primary support metric, or
- report recall with a tie-closed support $S^\ast=\{b:\lvert\Omega_b\rvert^2\ge\lvert\Omega_{s_k}\rvert^2(1-10^{-9})\}$, or as the range $[r_{\min},r_{\max}]$ (formula in the appendix),

and say which one is used.

### N2 — Certificates: what M6 may quote
- `weinstein` is stored as $[E_R-r_H,E_R]$ for every record. It is a bound on $E_0$ only when `gap_assumption_holds` ($r_H<E_1-E_R$). That condition is **false in 497 of 1620 records**, including **all 135 records of 2×4 $B=1$ at both points, up to $10^5$ shots**.
- In 237 records $E_R\ge E_1$: the SKQD energy lies above the exact first excited level. These are the $B=1$ sectors at 2×3 and 2×4, up to $3\cdot10^3$ shots. In these records `kato_temple_exact_E1` is `None`.
- `kato_temple` (second Ritz value) never excluded $E_0$ in the production grid. It is still not a bound (report 032 found 3 misses in 56 random subsets) and must not appear in M6.

*Fix for M6:* quote only `variational_ok`, `weinstein` when `gap_assumption_holds`, and `kato_temple_exact_E1`, each labelled "simulator only, uses exact $E_1$". State explicitly that 2×4 $B=1$ has no certified lower bound at any shot value in this grid.

### N3 — `twelve` bit-reproducibility (report 034 N1): accepted as documented; no weight floor needed before M6
The effect is real. Exact-zero string weights computed through `T @ psi` (`skqd_run.py:98`) come out as about $10^{-33}$ on some BLAS builds. `Generator.multinomial` then consumes an extra random number, so every later draw of that circuit shifts.

The sampled law is unchanged: the total-variation distance is at most about $10^{-33}$ per class. Each regenerated `twelve` record is therefore a new, equally valid sample. Three reasons this does not block the gate:
- the plan's own criterion for `twelve` is "within the seed range";
- M6 renders from the committed JSON (`--check` re-renders and does not re-sample);
- M7 does not re-run SKQD.

A relative floor ($\lvert A(s)\rvert^2<10^{-24}w_C\to0$) changes the law by less than $10^{-19}$ expected draws at $10^5$ shots and, per report 034 §4, restores cross-pipeline agreement (8/8). It changes the `twelve` streams, though, so it needs a planner change and a grid regeneration.

*Recommendation:* adopt the floor only if `twelve` records will ever be regenerated on another machine (Perlmutter or the desktop). M6 should state that `twelve` numbers are reproducible bit for bit only on the recorded machine and BLAS build.

### N4 — "Shots needed" is per circuit, and the circuit count differs by cell
`first_shots_max_error_le` and every per-shots statistic are indexed by shots **per circuit**. The number of circuits is 20/8, 32/12, 44/16 for $B=0/1$ at 2×2/2×3/2×4, so comparisons across lattices or sectors must also give the total (`shots_total` = circuits × shots).

The definition is "smallest grid value at which the maximum over 5 seeds is $\le$ the threshold". It holds monotonically in this data set (checked), but it is a 5-seed maximum, not a confidence level. M6 should call it that. Three cells have `None` at $10^{-3}$.

### N5 — The decoder statistic without sector knowledge is the right companion quantity, with three caveats
It is self-consistent: a flip counts as undetected iff it decodes to a state of *any* sector of the basis, and `random_acceptance` counts exactly that set. Checked:
- 2×2: $0.3203\cdot2^8=82$ basis states for `spinnet`, $0.02002\cdot2^{12}=82$ for `lsh`;
- `twelve`: $7.172\cdot10^{-4}\cdot2^{20}=752$ strings, my exact count over all labels.

Including $\lvert2B\rvert\ge4$ is correct: a sector-blind decoder accepts those strings.

Caveats for the M6 text:
- (a) The SKQD subspaces use the **sector-known** decoder (`skqd_run.py:117`), so the sector-known number is the operational one. The sector-blind number shows how much of the spin network's detection comes from the sector alone (2×2: 0.895 → 0.474 for $B=0$).
- (b) The denominator depends on which sectors the $j_{\max}=\tfrac12$ basis contains. It is the same for all three encodings, so comparisons are fair. Absolute values are not those of a decoder for "any gauge-invariant string".
- (c) `twelve` at 2×4 is a 2000-string sample, so its "1.000000" is an estimate with a string-level standard error. Its "detects every flip" claim rests on the structural argument plus exhaustive 2×2 and 2×3.

### N6 — `kato_temple` for $\lvert B\rvert=1$ (cosmetic)
`skqd_run.py:234-235`: with one state, $\alpha=+\infty$ gives `kato_temple` $=[E_R,E_R]$, an interval of zero width. This cannot happen in production, because every cell has at least 2 references. Return `None` when there is no second Ritz value, as the package's `ritz` result would.

### N7 — 2×4 count/verify files have no thread record (cosmetic)
The 13 files regenerated at `94942b5d` predate the `threads` provenance block (`8f23bdfb`). Their CX/CZ/T counts do not depend on threads; rz counts at 2×4 can move by ±1 with the last bits of $\Delta t$. A sentence in the M6 provenance table is enough.

## Independent computations (numbers and commands)

| Check | Command | Result |
|---|---|---|
| Package-only recompute, unit codecs + `twelve` at 2×2 | `taskset -c 15 python audit004/indep_unit.py 2` | 540/540 `indices_sha256` equal; $\max\lvert\Delta E_R\rvert=6.7\cdot10^{-15}$, $\max\lvert\Delta r_H\rvert=4.7\cdot10^{-15}$; recall and captured weight equal |
| Same at 2×3 (`spinnet`, `lsh`) | `indep_unit.py 3` | 360/360 equal; $1.1\cdot10^{-14}$, $1.3\cdot10^{-14}$ |
| Same at 2×4 (`spinnet`, 10–$10^4$ shots, the package's own unseeded-ARPACK $\Delta t$) | `indep24.py` | 140/140 equal (4 sectors × 7 shot values × 5 seeds); $\max\lvert\Delta E_R\rvert=8.9\cdot10^{-15}$, $\max\lvert\Delta r_H\rvert=2.4\cdot10^{-14}$ (dense blocks $\le4000$); package $E_0$, $E_1$ vs records $\le1.1\cdot10^{-14}$ |
| `twelve` re-run + independent dense solve | `twelve_spot.py` | 4/4 sha equal (2×3 ×3, 2×4 ×1); $\lvert\Delta E_R\rvert\le7.1\cdot10^{-15}$, $\lvert\Delta r_H\rvert\le3.6\cdot10^{-15}$ |
| Records analysis | `an1.py` | routes: dense 1540, sparse 80, dense-degenerate 0. Whole-sector records 435, $\max\lvert E_R-E_0\rvert=4.0\cdot10^{-15}$, $\max r_H=3.0\cdot10^{-15}$. Summary statistics recomputed exactly. `twelve` vs unit at 2×3/2×4: `twelve` larger in 341/360, `twelve` error higher in 2 |

## Appendix — recall range used in N1
With $T$ the tie set at the cut ($\lvert\Omega_b\rvert^2$ within $10^{-9}$ relative of the $k$-th weight; $10^{-7}$ at 2×4 for the ARPACK vector), $t=\lvert T\cap S\rvert$ and $a=\lvert B\cap(S\setminus T)\rvert$:

$$r_{\max}=\frac{a+\min(\lvert B\cap T\rvert,t)}{k},\qquad r_{\min}=\frac{a+\max\big(0,\,t-\lvert T\setminus B\rvert\big)}{k}.$$

Core of `indep_unit.py`, the package-only recomputation, which imports no `fenc` code:

```python
M = Model(L); H = M.H(g2, m); groups = term_groups(M.terms, g2, m)
ref = M.reference(g2, twoB, m=m); dt = np.pi / (ref.emax - ref.energies[0])
refs = [int(r) for r in references(M.basis, twoB)]
states = [s for r in refs for s in coarse_states(groups, basis_vector(M.basis.dim, r), dt, 4)[1:]]   # c = 4 i + (k - 1)
B = set(refs)
for c, psi in enumerate(states):
    B.update(sample_counts(psi, shots, np.random.default_rng([seed, shots, c])).keys())
B = np.array(sorted(B), dtype=np.int64)
res = ritz(H, B); sm = support_metrics(B, prob, 1e-3)
sha = hashlib.sha256(B.astype('<i8').tobytes()).hexdigest()       # compared with the record's indices_sha256
```
