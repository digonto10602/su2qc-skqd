# Research 002 — compressed circuits on the ladder, the SKQD protocol, and a compression loop for the hopping circuits

**Date:** 2026-11-17  **Git commit:** `1d6c2cbe` (su2qc-skqd, master; M3 steps 3.1–3.8 committed, step 3.9 in progress)  **Prompt in force when written:** `prompts/002-ks-encodings-ladder-detailed-plan.md`; this report is the basis of `prompts/003-compressed-skqd-report-hopping-compression-plan.md`.
**Author:** planner.  **Related:** `reports/research/001-ks-encodings-ladder.md` (R001), `docs/METHODS.md` (updated with this report: §4–6, 8–11, 14), `reports/tests/009` (item 3), `016`–`018`, `reports/audits/001` (N4), `002` (N2), `notes/STATUS.md`.

All numbers below were produced on 2026-11-17 by the scripts named with them, in `scratch/planner/` (conda env `coding`, one thread, cores 15–17). Scripts marked *overlay* run the planner's throw-away implementation `scratch/planner/fenc_proto3/` (the committed production package plus prototype code for M4, M5 and M7) with `FENC_SRC` set on purpose; these are **prototype numbers**, not results of the study — milestones M4–M7 re-measure them with production code.

Jargon, once (in addition to R001 and `docs/METHODS.md`). *Archive entry*: one evaluated circuit program of a compression loop, with its cost. *Outer-blind*: a plaquette circuit that touches only the plaquette's own link qubits. *Class*: all labels with the same fluxes and occupations (they differ only in intertwiners). *Shot*: one measured bit string. *Ritz value* $E_R$: lowest eigenvalue of $H$ restricted to the sampled subspace. *Residual* $r_H=\|(H-E_R)\psi_R\|$. *Recall*: fraction of the exact ground state's 99.9 % support that the sampled subspace contains. *Pearson chi-square*: $\sum({\rm observed}-{\rm expected})^2/{\rm expected}$ over bins, a standard test of a sample against a distribution. *Proposer*: the agent that writes candidate circuit programs. *Evaluator*: the deterministic program that decides whether a candidate is exact and what it costs. *Entangling skeleton* (my label): the sequence of multi-qubit gates (names and qubits) of a circuit. *Don't-care* input: a bit pattern no physical state contains, on which a circuit may do anything.

---

## 0. Summary of decisions

| # | Question | Decision | Section |
|---|---|---|---|
| D11 | 12-qubit compressed plaquette | archive `r05-F4-005` exactly as built by the vendored API at $(\alpha,\beta)=(0,\theta/2g^2)$, outer wires removed: 111 CX, 9 rotations, 104 fixed T, 4 ancillas, 16 wires on every plaquette | a |
| D12 | archive best `r05-F2-005` | verdict documented, not used: wrong with outer wires at $\vert0\rangle$; exact after rewiring its 8 outer reads to the Gauss-law parity (111 / 113 / 115 CX) | a |
| D13 | spin-network / LSH compressed | `r02-F1-002` at $(0,-\theta/2g^2)$ gate for gate inside the M3 wrapper (35 / 105 / 175 CX); LSH = transcoder around it (derived row) | a |
| D14 | sampling streams | one generator per circuit, `default_rng([seed, shots, c])`; every encoding makes the same first draw (labels); the 12-qubit encoding then draws strings inside each class | b |
| D15 | shot grid | $\{10,30,100,300,10^3,3\cdot10^3,10^4,3\cdot10^4,10^5\}$ per circuit (two values added), 5 seeds | b |
| D16 | decoder and the sector | SKQD and all decoder statistics decode with the target sector; a companion statistic without sector knowledge is added | b.4 |
| D17 | locked helper | dirty-ancilla norm made exact (merge before squaring) | d |
| D18 | hopping compression | evaluator on the local problem (80 codes for the 12-qubit core; `localize` states for the spin network), cost key (CX, $T(10^{-6})$, depth, wires), entangling-skeleton rule, adoption only through locked lattice tests | c |

---

## a. Compressed circuits of su2qc-encoding on the ladder (M4)

Scripts: `proto_m4.py 2 3`, `proto_m4.py 4` (overlay; locked helpers of `tests/acceptance/conftest.py`) → `proto_m4_2_3.json`, `proto_m4_4.json`. Angle $\theta=\Delta t(B{=}0)$, $g^2=4$; error = the measure of METHODS §8 on the local cover of the plaquette (both sectors; 58 states at 2×2, 577 at 2×3, a seeded 400 of the cover at 2×4).

**a.1 Programs as built by the vendored API.** `module.build(default_spec(enc, "step").with_angles(alpha, beta)).circuit()` gives wires (data, outer, ancillas): `r05-F4-005` 12 + 16 + 4, `r05-F2-005` 12 + 16 + 3, `r02-F1-002` 8 + 8 + 1. At $\alpha=0$ the four electric phases are emitted as `p(0)` (identity). `r05-F4-005` and `r02-F1-002` have no gate on any outer wire. `r05-F2-005` has exactly 8 gates on outer wires, all `cx(outer q_j, target)`: wires 13 and 15 (outer links $o_0,o_1$, corner $c_{00}$) into ancilla 28, twice; wires 21 and 23 ($o_4,o_5$, corner $c_{11}$) into data wire 5, twice.

**a.2 Results.**

| plaquette (3-valent corners) | 12-qubit general → compressed: error / CX / rotations / fixed T / $T(10^{-6})$ / wires | spin network general → compressed | LSH general → compressed (derived) |
|---|---|---|---|
| 2×2 P0 (0) | $3.1\cdot10^{-14}$ / 294 / 6 / 312 / 684 / 34 → $2.6\cdot10^{-14}$ / **111** / 9 / 104 / 676 / 16 | $4.9\cdot10^{-15}$ / 58 / 4 / 56 / 306 / 17 → $1.5\cdot10^{-15}$ / **35** / 13 / 16 / 830 / 11 | 130 / 370 → **107** / 894 |
| 2×3 P0 (2) | $1.2\cdot10^{-13}$ / 294 / … / 692 → $8.7\cdot10^{-14}$ / 111 / … / 672 | 128 / 8 rot / 628 → **105** / 17 rot / 1172 | 252 / 736 → 229 / 1280 |
| 2×3 P1 (2) | $1.1\cdot10^{-13}$ → $8.9\cdot10^{-14}$ / 111 | 128 / 12 rot / 876 → 105 / 21 rot / 1420 | 252 / 984 → 229 / 1528 |
| 2×4 P0 (2) | $1.2\cdot10^{-13}$ → $8.5\cdot10^{-14}$ / 111 / 682 | 128 / 630 → 105 / 1182 | 252 / 738 → 229 / 1290 |
| 2×4 P1 (4) | $5.3\cdot10^{-13}$ → $3.5\cdot10^{-13}$ / 111 / 682 | 198 / 16 rot / 1206 → **175** / 25 rot / 1758 | 374 / 1358 → 351 / 1910 |
| 2×4 P2 (2) | $1.2\cdot10^{-13}$ → $8.6\cdot10^{-14}$ / 111 / 682 | 128 / 878 → 105 / 1430 | 252 / 986 → 229 / 1538 |

(LSH columns: CX / $T(10^{-6})$; all LSH errors $\le2.5\cdot10^{-14}$; spin-network errors $\le1.8\cdot10^{-14}$.) Negative controls on the compressed circuits (reference at $1.5\,\theta$; at $-\theta$): 0.031 / 0.122 (2×2), 0.020 / 0.078 (2×3), 0.014 / 0.057 (2×4), identical for the three encodings as they must be.

Compressed *step* (all terms, variant "compressed"; all references at 2×2 with $k=1,4$ and at 2×3 with $k=1$, first reference of each sector at 2×4): error $\le4.5\cdot10^{-13}$; CX per step general → compressed: 12-qubit 2486 → 2303, 4428 → 4062, 6370 → 5821; spin network 298 → 275, 1756 → 1710, 4370 → 4301; LSH 370 → 347, 1918 → 1872, 4622 → 4553 (2×2, 2×3, 2×4). The saving is $183$ CX per plaquette (12-qubit) and $23$ (spin network, LSH): 7–9 % of the 12-qubit step, 1.6–7.7 % of the spin-network step.

**a.3 Reading.**
1. Both archive circuits carry over unchanged. The 12-qubit one saves 62 % of the plaquette's CX at about the same $T$ count (672–682 against 684–700). The spin-network one saves 23 CX per plaquette but **costs more T gates** (13 rotations against 4 inside the wrapper: 830 against 306 at 2×2): su2qc-encoding's archive ranks by CX first. The report must show CX and $T$ side by side.
2. `r05-F2-005` (archive best by depth and qubits): with its outer wires at $|0\rangle$ the error is 0.061 / 0.039 / 0.029 (2×2 / 2×3 / 2×4) — wrong, as R001 §e predicted (there: 1.15 at the larger angle $\beta=0.61$). Rewired (each read of outer wire 13 → the first mode qubit of the corner site; of wire 15 → its second mode qubit and, at a 3-valent corner, $q_j$ of the third link; the same at $c_{11}$ for wires 21, 23) it is exact ($\le2.9\cdot10^{-13}$) at 111 CX (2×2), 113 (one 3-valent corner among $c_{00},c_{11}$), 115 (two; 2×4 P1). This uses only that the circuit depends on the outer bits through the two parities, which holds because every read comes as the pair `cx(13,·), cx(15,·)` / `cx(21,·), cx(23,·)` on the same target. No reason to prefer it over `r05-F4-005`.
3. Nothing on the ladder had to be re-solved inside either archive circuit.

---

## b. SKQD protocol (M5)

### b.1 Method and its source

J. Yu et al., *Quantum-Centric Algorithm for Sample-Based Krylov Diagonalization*, arXiv:2501.09702 (v3, 17 Sep 2025; read from the arXiv HTML): Krylov states $|\psi_k\rangle=e^{-ikH\Delta t}|\psi_0\rangle$, $k=0..d-1$ (their Eq. 1); each is measured in the computational basis, the sampled bit strings span a subspace, $H$ is projected onto it classically and diagonalised (Sec. II, steps 2–5); with $\Delta t=\pi/(E_{N-1}-E_0)$ and a ground state that is $(\alpha_L,\beta_L)$-sparse (Definition 1, Eqs. 2–4), all $L$ important strings are found with probability $\ge1-\eta$ once each Krylov state gets more than $d^2\log(L/\eta)/\big(|\gamma_0|^2(\beta_L-2\sqrt{\tilde\varepsilon})\big)$ shots (Theorem 1), $\gamma_0$ the overlap of the reference with the ground state. The noiseless estimate satisfies $0\le\tilde E_0-E_0$ (their Sec. V / Eq. S6). The method of selecting a subspace by sampling and diagonalising classically goes back to quantum-selected configuration interaction (Kanno et al., arXiv:2302.11320 — cited through the SKQD paper's references and a review; I did not open it).

The package's variant (manual Steps 4.2–4.4 and 5; `skqd.krylov`, `skqd.skqd`): several reference configurations instead of one, one coarse product-formula step $S(k\Delta t)$ per circuit instead of $k$ Trotter steps, and certificates computed with the exact $H$: $E_R\ge E_0$ (variational), an exact eigenvalue within $r_H$ of $E_R$ (Weinstein), and, if $r_H<E_1-E_R$, $E_0\in[E_R-r_H,E_R]$. The study reuses these functions unchanged.

### b.2 What had to be fixed for three encodings (decision D14)

- *Unit codecs* (spin network, LSH): a shot is a label; sampling = `skqd.krylov.sample_counts` (multinomial over labels), then `encode`, then `decode`.
- *12-qubit*: a shot is one of up to $20\,736$ strings of a label. Two-stage exact sampling (R001 §a.5): class $C$ with probability $w_C=\sum_{b\in C}|\psi_b|^2$, then a string of the class with $|A(s)|^2/w_C$, $A(s)=\sum_{b\in C}\psi_b\langle s|{\rm enc}(b)\rangle$.
- **Coupling.** If the class is taken from the *same label draw* the unit codecs make (class counts $n_C=\sum_{b\in C}$ draws$[b]$), the three encodings see the same classes with the same counts for the same seed. Then (i) `spinnet` and `lsh` are identical by construction, (ii) the 12-qubit encoding differs from them only through the string drawn inside a class and the overlap rule — the comparison has no sampling noise between encodings at class level (common random numbers), and (iii) there are exact identities to lock. For this the first draw of every circuit must come from the same generator state in every encoding: one generator per circuit, `numpy.random.default_rng([seed, shots, c])`, $c=4\,i_{\rm ref}+(k-1)$.
- At 2×2 every vertex is 2-valent, every class has exactly one label, and the three encodings give **identical** subspaces (measured: all 210 + 210 runs at $g^2=4$ and $2$).

### b.3 Prototype grid

Script `proto_m5_grid.py Lx g2 [shots] [seeds] [encodings]` (overlay) → `proto_m5_grid_2x<L>_g<g2>.json`; seeds 20261116..20261120; error $=E_R-E_0$, mean over seeds [min, max]; $|B|$ = mean subspace size.

| cell ($g^2=4$) | shots per circuit | `twelve`: error / $\vert B\vert$ | `spinnet` = `lsh`: error / $\vert B\vert$ | recall (unit) |
|---|---|---|---|---|
| 2×2 $B=0$ (20 circuits, dim 38) | 10 | $7.1\cdot10^{-3}$ / 27 | identical | 0.963 |
| | 100 | $2.3\cdot10^{-4}$ [0, $5.3\cdot10^{-4}$] / 37 | identical | 1.000 |
| | $\ge300$ | 0 / 38 (whole sector) | identical | 1.000 |
| 2×3 $B=0$ (32, dim 677) | 100 | $4.06\cdot10^{-3}$ [3.6, 4.8] / 155 | $4.25\cdot10^{-3}$ [3.9, 4.7] / 146 | 0.956 |
| | $10^3$ | $3.22\cdot10^{-4}$ / 311 | $3.75\cdot10^{-4}$ / 290 | 1.000 |
| | $10^4$ | $4.89\cdot10^{-5}$ [2.9, 6.6] / 494 | $5.16\cdot10^{-5}$ [3.2, 6.7] / 464 | 1.000 |
| 2×3 $B=1$ (12, dim 426) | $10^3$ | $1.86\cdot10^{-3}$ / 212 | $2.04\cdot10^{-3}$ / 195 | 0.973 |
| | $10^4$ | $3.08\cdot10^{-4}$ [2.1, 5.8] / 334 | $3.20\cdot10^{-4}$ [2.1, 5.9] / 314 | 0.998 |
| 2×4 $B=0$ (44, dim 12 843) | $10^3$ | $4.71\cdot10^{-3}$ / 724 | $4.82\cdot10^{-3}$ / 669 | 0.961 |
| | $10^4$ | $6.72\cdot10^{-4}$ [6.6, 6.9] / 1642 | $7.07\cdot10^{-4}$ [6.9, 7.4] / 1476 | 0.997 |
| | $3\cdot10^4$ (2 seeds) | $3.08\cdot10^{-4}$ / 2294 | $3.29\cdot10^{-4}$ / 2032 | 0.997 |
| | $10^5$ (2 seeds) | $1.09\cdot10^{-4}$ / 3176 | $1.19\cdot10^{-4}$ / 2812 | 0.998 |
| 2×4 $B=1$ (16, dim 8934) | $10^4$ | $4.63\cdot10^{-3}$ [4.3, 5.1] / 1124 | $4.77\cdot10^{-3}$ [4.4, 5.2] / 1024 | 0.969 |
| | $10^5$ (2 seeds) | $8.67\cdot10^{-4}$ / 2298 | $9.56\cdot10^{-4}$ / 2042 | 0.997 |

At $g^2=2$, $m=0.375$ the states are less concentrated: 2×3 $B=0$ needs $10^4$ shots for $2\cdot10^{-5}$ (subspace 662–668 of 677); 2×4 $B=0$ is at $6.3\cdot10^{-2}$ with 300 shots per circuit (subspace 1230–1452) and at $2.5\cdot10^{-2}$ with 1000 (subspace 2128–2518) (`logs/m5_grid_2x4_g2.log`; I stopped that run there: with the package's dense diagonalisation the larger shot values of this cell take minutes per run, so the production `solve` switches to a sparse eigensolver above 4000 basis states, as the package's exact reference does — plan 003 §3.2).

Checks over all prototype runs (1066): $E_R\ge E_0$ in every run; no shot rejected; the Weinstein interval $[E_R-r_H,E_R]$ contains $E_0$ in every run (the gap condition $r_H<E_1-E_R$ holds in 750 of them); `spinnet` and `lsh` subspaces identical in every run.

Reading. From 100 shots per circuit on, at 2×3 and 2×4, the 12-qubit subspace is 1–13 % larger than the unit-codec one at equal shots (each string adds every label that overlaps it), and its mean error is 0–20 % smaller — the same statement as R001 §a.5, now without sampling noise between the encodings. The three encodings are equivalent as *noiseless* samplers; they differ in qubits, gates and decoder strength.

**Shot grid (D15).** At 2×4 the error at $10^4$ shots per circuit is still $7\cdot10^{-4}$ ($B=0$) and $4.6\cdot10^{-3}$ ($B=1$); the two added values $3\cdot10^4$ and $10^5$ bring it to $1.1\cdot10^{-4}$ and $8.7\cdot10^{-4}$ and show the approach to $E_0$. Cost measured: 34 s and 58 s per run for `twelve` at 2×4 $B=0$ (20 s and 34 s for the unit codecs).

**Sampler test (tolerance T14 of the plan).** `proto_m5_chi2.py` (overlay) → `proto_m5_chi2.json`: Pearson chi-square of the 12-qubit sampler against the exact string distribution of a random state of the $B=0$ sector, strings with expected count below 20 pooled. 2×2, $2\cdot10^5$ shots, 358 strings: statistic 296–374 for 357 degrees of freedom over 4 seeds ($1-10^{-9}$ quantile: 541). 2×3, $10^6$ shots, 30 460 strings: 11 767–12 098 for 11 864 degrees of freedom (quantile 12 811). Against the *incoherent* distribution $\sum_b|\psi_b|^2|\langle s|{\rm enc}(b)\rangle|^2$ (probabilities added instead of amplitudes) the same samples give 51 090–52 369 at 2×3, 3.8–3.9 times the quantile: the test separates the two. At 2×2 the two distributions are the same (no intertwiner multiplicity), so the interference test must be at 2×3.

### b.4 The decoder and the sector (D16; audit 002 N2)

Every decoder statistic of M2 and the SKQD subspace decode with the target sector given. For SKQD this is the operational setting (the sector is an input). For the *code* comparison it flatters the spin network: the auditor measured that the sector check supplies 47–56 % of its rejections at 2×4. Decision: keep the sector-aware decoder everywhere and add the companion statistic `single_flip(..., sector_known=False)` (flips decoded with `target_twoB=None`; random acceptance over all sectors). The 12-qubit and LSH codes detect every single flip without it (a flipped mode bit changes the occupation parity of its vertex, which no singlet of the same fluxes carries; a flipped LSH matter bit breaks an Abelian Gauss law) — the overlay confirms 1.000 exhaustively at 2×2 and 2×3; the spin-network numbers are locked against a brute-force count over all codewords.

---

## c. A compression loop for the hopping circuits (M7)

### c.1 Source and what is reused

A. Gu, A. H. Kemeny, S. F. Yelin, M. D. Lukin, *Discovering state-of-the-art quantum circuits with large language models*, arXiv:2610.22367 (15 Oct 2026; abstract read): an evolutionary framework in which language models propose circuit designs and an independent evaluator verifies and scores them. I did not re-read the full text; the loop structure used here (task specification, families, rounds, archive, program contract with `SUMMARY:` / `DISCOVERY:` lines) is the one su2qc-encoding built from it and that the vendored copy contains (`vendor/…/src/su2plaq/compress/`, `compress/specs/TEMPLATE.md`), and the `proposer` agent definition follows it. Reused read-only: `su2plaq.compress.builder.Builder` (gate set, ancilla allocator, `append_qiskit`), `su2plaq.compress.evaluate.load_program` / `skeleton` (contract and import scan), the lowering and T-count routines. Not reusable: the vendored evaluator, oracle and round driver are tied to its single-plaquette encodings.

Related methods for hopping terms (context for the proposer, not used by the evaluator): Davoudi, Shaw, Stryker, arXiv:2212.14030 (Quantum 7, 1213; abstract read) diagonalise Hamiltonian terms by a singular-value decomposition and implement the resulting diagonal unitaries; Kan, Nam, arXiv:2107.12769 give instruction-level circuits for U(1), SU(2), SU(3) lattice gauge theories (found by search; not opened, no number taken from it).

### c.2 The targets today

Script `proto_m7_structure.py` (production code only) → `proto_m7_structure.json`, $\theta=0.37$.

*12-qubit hopping core* (one circuit for every link of every lattice, $\eta\in\{i,\pm1\}$): 544 CX, 22 rotations, 568 fixed T, $T(10^{-6})=1932$, depth 975, 7 + 5 wires; a term costs 544 ($y$-links) or 552 CX ($x$-links: 8 CZ of Jordan–Wigner sign). Local generator: 80 valid codes, spectrum $\{0,\pm\tfrac12,\pm1\}$, 12 three-state components and one six-state component (R001 §a.6). Share of the step: 86–88 % of its CX (2192 / 3840 / 5488 of 2486 / 4428 / 6370).

*Spin-network hopping* (package block synthesis; one local problem per link):

| link type (direction; valence of $x$, $y$) | where | wires | local codewords | components (size: number) | CX | rotations | $T(10^{-6})$ |
|---|---|---|---|---|---|---|---|
| $y$; 2, 2 | all lattices, end rungs | 5 | 18 | 1: 4, 2: 4, 3: 2 | 48 | 24 | 1 536 |
| $x$; 2, 2 | 2×2 | 6 | 36 | 1: 8, 2: 8, 3: 4 | 68 | 24 | 1 544 |
| $x$; 2, 3 (`hop0`) | 2×3, 2×4 | 7 | 78 | 1: 16, 2: 12, 3: 10, 4: 2 | 268 | 144 | 9 104 |
| $x$; 2, 3 / 3, 2 (`hop2`, `hop3`/`hop6`) | 2×3, 2×4 | 8 | 156 | 1: 32, 2: 24, 3: 20, 4: 4 | 248 / 250 | 128 | 8 032 |
| $x$; 3, 2 (last) | 2×3, 2×4 | 7 | 78 | 1: 22, 2: 16, 3: 8 | 238 | 128 | 8 128 |
| $y$; 3, 3 | 2×3, 2×4 | 7 | 85 | 1: 23, 2: 12, 3: 10, 4: 2 | 380 | 240 | 15 392 |
| $x$; 3, 3 (`hop5`) | 2×4 | 9 | 340 | 1: 92, 2: 48, 3: 40, 4: 8 | 532 | 256 | 16 320 |
| $x$; 3, 3 (`hop3`) | 2×4 | 9 | 340 | 1: 64, 2: 32, 3: 52, 4: 8, 6: 4 | **1 492** | 1 088 | **68 368** |

Sums per step: 232 / 1480 / 3884 CX (2×2 / 2×3 / 2×4) — 78 %, 84 %, 89 % of the spin-network step. Every component has at most 6 states and the couplings take at most 9 distinct moduli ($\tfrac1{2\sqrt2},\tfrac12,\tfrac1{\sqrt2}$ times recoupling factors). The cost is not in the size of the problem but in the multiplexers of the generic synthesis and — in T gates — in its many distinct rotation angles: one 2×4 hopping term costs 35 times the T count of the 12-qubit core. This is new information for the comparison: per step, in CX the 12-qubit hopping is the more expensive at all three sizes (2192 / 3840 / 5488 against 232 / 1480 / 3884), but **in T gates the spin network's hopping is the expensive one from 2×3 on** ($T(10^{-6})$ summed over the links at $\theta=0.37$: 6160 / 51 760 / 151 840 against 7728 / 13 524 / 19 320 for the 12-qubit encoding).

*LSH*: transcoder site maps 8 CX (corner), 21 CX (interior), one CX per link: 36 / 81 / 126 CX per application, twice per step (19 %, 8 %, 5 % of the LSH step). The diagonal term as a stand-alone circuit costs 72 / 168 / 264 CX through the transcoder against 8 / 20 / 32 for the spin network; inside a step the transcoder is applied once at each end, so this matters for the per-term table only.

### c.3 Evaluator design (decision D18)

1. **Local problem, lattice cross-check.** A hopping term acts on its support only; exactness of the local circuit on the local basis states (the 80 valid codes; the `localize` codewords) with clean ancillas implies exactness on every physical state (METHODS §8). The evaluator therefore simulates the candidate on each local basis state with `fenc.sim.apply` (exact dirty-ancilla norm) and compares with the dense $e^{-i\theta h}$, one global phase per circuit, tolerance $10^{-10}$. In `full` mode it also embeds the circuit in the lattice term and runs `fenc.verify.term_error` on the full local cover — a cross-check of the embedding, not a second definition.
2. **Angles.** Three generic angles $(0.37,-0.91,1.7)$; the hopping generators do not depend on $g^2$ or $m$.
3. **Skeleton rule.** su2qc-encoding requires the identical gate skeleton at all angles. The study's own production circuits fail that rule: the structured 12-qubit core emits 16, 22, 18 `rz` gates at $\theta=0.37,-0.91,1.7$ (zero angles of a numerically decomposed rotation are dropped) while its CX sequence is the same (544 CX; checked gate by gate after lowering for $0.37$ against $-0.91$). The rule that expresses the intent — the cost must not depend on a special angle — is: **the sequence of multi-qubit gates (names and qubits) is identical at all angles**; one-qubit gates may differ. $T$ counts are taken at the nominal angle.
4. **Cost key** (CX, $T(10^{-6})$, depth, wires), lexicographic, from the level-0 lowering; `twelve-hop`: maximum over $\eta$; `spinnet-hop`: CX and $T$ summed over the 21 links (one program must build all of them, so a general construction and a special-cased improvement of `hop3` are scored on the same scale).
5. **Don't-cares.** The 48 invalid local 7-bit patterns (12-qubit) and all non-codewords (spin network) are free.
6. **Adoption.** Evaluator validity is necessary, not sufficient: a circuit enters the study only as `variant="m7"` after the locked lattice tests pass (`tests/acceptance/m7/test_m7_variant.py`), which use the locked helpers and not the evaluator.

Prototype (`fenc_proto3/fenc/compress/`, tasks `twelve-hop` and `spinnet-hop`; the two LSH tasks are specified in the plan but not prototyped): the seed programs (production circuits through `ctx.baseline()`) are valid with error $\le10^{-10}$ and keys 544 CX (`twelve-hop`) and 5596 CX (`spinnet-hop`, full mode, 52 s); a wrong angle, a dirty ancilla, a gate outside the set, a broken contract, an angle-dependent entangling skeleton and a wrong number of data wires are each rejected with the stated reason; a gate acting only on invalid codes keeps the program valid (`tests/acceptance/m7/test_evaluator.py`, 12 tests, all pass on the overlay).

### c.4 Ideas to hand to the proposer (not verified here)

- 12-qubit core: after the singlet frame the generator is 12 pairs with the *same* coupling $\tfrac12$ and one three-state chain; a reversible relabelling that makes all 12 pairs differ in one pivot qubit would turn 12 controlled rotations into one rotation with a single indicator (the "frame + walk" pattern of su2qc-encoding's spin-network circuits). The present circuit spends most of its CX on indicator ladders (138 `rccx`).
- Spin network: recouple the two end vertices into the pairing (hopping link, quark | rest) before the rotation (R001 §b.4: chains shorten to 3 states and the recoupling factors leave the couplings), as the plaquette wrapper does for plaquettes; `hop3` at 2×4 is the case where the package's intertwiner pairing is furthest from that.
- LSH: the occupation bits $n_i,n_o$ are explicit, so a native hopping circuit may not need the transcoder at all; the transcoder site maps were found by a meet-in-the-middle search over `x/cx/ccx` and are not known to be optimal.

---

## d. The locked helper (D17; report 009 item 3)

`conftest.apply_term_circuit` squared the amplitudes of dirty-ancilla outputs entry by entry, before entries of different input keys that land on the same output were merged. Tester 009 showed: a coherent leak is under-reported by up to $\sqrt N$ ($N$ = keys of the encoded state, $\le576$), and a leak that cancels in superposition is reported as an error (false FAIL). The helper now merges equal (column, spectator bits, local output) entries before squaring — the exact norm, as `fenc.sim.apply` always computed. Checked: all tests of `m1`, `m2`, `m3` (slow included) pass with the changed helper on the committed code (`logs/final_m123_full_production.log`; `logs/c1_m3_full.log`: the 125 tests of `m3` in 76 s; before the change: `logs/baseline_m123_notslow.log`, 141 non-slow passed); new self-checks `tests/acceptance/m4/test_helper_selfcheck.py` (4 tests, pass on the committed code): the two examples of report 009 (cancelling leak → slack 0; coherent leak → $\sin\varepsilon$ instead of $\sin\varepsilon/\sqrt2$) and agreement with `fenc.sim.apply` to $10^{-12}$ on seeded random circuits.

---

## e. Things that turned out differently from plan 002

1. `r05-F2-005` rewired costs 111 / 113 / 115 CX (plan 002 guessed 112–114); the error of the unrewired circuit at the study's small angles is 0.03–0.06, not 1.15.
2. The spin-network archive circuit is cheaper in CX but more expensive in T gates than the general one.
3. Spin-network hopping at 2×4 costs up to 68 368 T gates per term; the T-count comparison between the encodings is the reverse of the CX comparison at small lattices.
4. The identical-skeleton rule of su2qc-encoding cannot be applied to numerically decomposed circuits; replaced by the entangling-skeleton rule.
5. The shot grid needs two more values at 2×4.

## f. Sources

- J. Yu, J. Robledo Moreno, J. T. Iosue, et al. (20 authors, incl. W. Kirby, A. Mezzacapo, K. Sharma), arXiv:2501.09702 — Eq. 1, Sec. II, Definition 1, Theorem 1, Sec. V / Eq. S6 (read from https://arxiv.org/html/2501.09702v3; the last third of the page, including Sec. VI on Trotter error, was not read).
- A. Gu, A. H. Kemeny, S. F. Yelin, M. D. Lukin, arXiv:2610.22367 — abstract.
- Z. Davoudi, A. F. Shaw, J. R. Stryker, arXiv:2212.14030, Quantum 7, 1213 (2023), DOI 10.22331/q-2023-12-20-1213 — abstract.
- K. Kanno et al., arXiv:2302.11320 and A. Kan, Y. Nam, arXiv:2107.12769 — named for context only (search results; not opened).
- SU2QC Project 2 manual rev. 2, Steps 4.2–4.4, 5; package `../src/skqd/{krylov,skqd,exact,circuits_ir,codec_dedup}.py`.
- Vendored su2qc-encoding `0eb4b72`: `src/su2plaq/compress/{builder,evaluate,spec,synth}.py`, `compress/specs/{TEMPLATE,twelve-step}.md`, `compress/archive/{twelve,spinnet}/entries/*.json`, `compress/programs/…`.
- `~/.claude/agents/proposer.md` (the proposer's contract); `reports/tests/009`, `016`, `017`, `018`; `reports/audits/001`, `002`.

## g. Prototype index (`scratch/planner/`, this report)

`fenc_proto3/` (overlay implementation: `README.md` there) · `proto_m4.py` → `proto_m4_2_3.json`, `proto_m4_4.json` (a) · `proto_m5_grid.py` → `proto_m5_grid_2x{2,3,4}_g{4,2}.json`, `proto_m5_grid_2x4_g4_ext.json` (b.3) · `proto_m5_chi2.py` → `proto_m5_chi2.json` (b.3) · `proto_m7_structure.py` → `proto_m7_structure.json` (c.2) · `logs/` (test runs: `baseline_m123_notslow.log`, `c1_m3_full.log`, `proto_m4_m5_m7_full.log`, `prod_new_tests_notslow.log`, grid logs).
