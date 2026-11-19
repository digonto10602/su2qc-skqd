# Three Kogut–Susskind encodings on the 2×L ladder: gate cost, decoder strength and noiseless SKQD

Rendered by `scripts/m6_report.py` (sha256 `92d6062c97a924e674e4c60a4483023d1f762776026fb8a3596540437f680f71`) with the command `python scripts/m6_report.py --with-m7 --out results/report`. Inputs, exactly: (1) the 131 JSON files in `results/{models,decoder,counts,verify,skqd,compress,angles,rerank}`, listed with their sha256 and git commits in the last section; (2) the link directions of the package class `skqd.lattice.Ladder` (`Ladder(Lx).links`), a geometry fact that is cross-checked against the hop wire counts of the counts files; (3) the two constants of the package function `skqd.skqd.support_metrics` (the support tail and the false-positive weight threshold), read from the package source; (4) with `--with-m7` only, in T8: the angles of the compression-loop evaluator and its $(\theta,g^2,m)$ points (`fenc.compress.tasks`) and the package line $m=\tfrac{3}{16}g^2$ (`skqd.exact.mass_default`), read from the code. Nothing else. Every number below is read from those inputs or computed from numbers read from them. `python scripts/m6_report.py --with-m7 --check` re-renders this folder and compares it byte for byte.

## 1. What was asked

Compare three ways of writing the same SU(2) lattice gauge theory with staggered quarks on a $2\times L_x$ ladder as qubits, for the same Hamiltonian $H$ (the package's Hamiltonian; all three encodings describe the same basis states, so their exact energies are identical):

- `twelve`: the 12-qubit encoding of Paulo's notes (three qubits per link, two quark-mode qubits per site; a plaquette acts on twelve link qubits; one basis state can be represented by several bit strings, so the decoder keeps every label that overlaps a measured string),
- `spinnet`: the spin-network encoding (one qubit per link and one vertex qubit per site, holding the matter occupation $n/2$, a flag or the intertwiner label; the package's compact code; one bit string per basis state),
- `lsh`: the loop-string-hadron encoding (a 3- or 6-qubit register per site; one bit string per basis state), implemented here as a transcoder wrapped around the spin-network circuits. **LSH register:** every LSH number in this report belongs to the unsolved register of 12/24/36 qubits at 2x2, 2x3, 2x4, in which the virtual Abelian Gauss law is kept as a check bit (note N3 of audit 002); the decoder statistics, qubit counts (T1) and transcoder costs (T4) of a solved register with one bit fewer per interior vertex would differ; the physics (energies) would not.

Three questions: (a) what does one *coarse step* (a product-formula or Trotter step: the exponential $e^{-i\theta H_\gamma}$ of every term group $\gamma$ applied once, with one angle $\theta$) cost in gates (variants `general` = the vendored general plaquette circuit, `compressed` = the vendored archive plaquette circuit, `m7` = `compressed` with the hopping, LSH transcoder and LSH diagonal circuits of the compression loop where those are cheaper (T8)); (b) how well does each code detect a single flipped bit (decoder strength, with and without knowledge of the sector); (c) with ideal, noise-free sampling, how does the sample-based Krylov quantum diagonalisation (SKQD) energy approach the exact ground-state energy as the number of shots grows. Lattices: 2x2, 2x3, 2x4; parameter points: $g^2=4$, $m=0.75$; $g^2=2$, $m=0.375$; sectors: $B=0$, $B=1$ (the matter-number sector $2B=\sum_x(n_x-n_x^{\rm vac})$ is stored as $2B$; $B=0,1$ here); no device noise and no hardware.

**Gate counts, $T(10^{-6})$ and CZ exist for one parameter point only: $g^2=4$, $m=0.75$, with the angle $\theta=\Delta t$ of the $B=0$ sector of that point ($\theta=0.245, 0.156, 0.115$ at 2x2, 2x3, 2x4; `parameters.theta` of the counts files).** CX and CZ do not depend on $\theta$, $T(10^{-6})$ does (the rotation angles change). The point $g^2=2$, $m=0.375$ was not costed; the verification (T6) and SKQD (T7) cover all points.

Terms used once: a **shot** is one measured bit string; a **circuit** here is one of the circuits whose output state is sampled: a *reference state* (a basis state used as the starting vector of the Krylov sequence) evolved for a *Krylov index* $k$ (the $k$-th multiple of the time step $\Delta t$), so the circuits of a cell are references times Krylov steps (their number is in T7a), and *shots per circuit* times *circuits* is the *total shots*; a **label** is the package's name of one physical basis state (link spins, matter occupations, intertwiners), a **class** is the set of labels with the same link spins and occupations (they differ only in the intertwiner, the choice of singlet at a vertex); the **sector** is fixed by $2B$ as above; **CX** = controlled-NOT, the entangling gate whose number is the main cost; **CZ all-to-all** = the number of controlled-Z gates after Qiskit's `transpile` to {rz, sx, x, cz} with no connectivity restriction, at the highest optimisation level (METHODS §9) (seeds 7, 8, 9 of the transpiler; mean and spread over those seeds are quoted); **T(1e-6)** = the number of T gates after approximating every non-Clifford rotation by Clifford+T gates to accuracy $\varepsilon=1\cdot10^{-6}$ *per rotation* (pygridsynth, Ross–Selinger arXiv:1403.2975) plus the T gates that are already there; **rotations** = rotations that are not multiples of $\pi/4$; the **sector dimension** is the number of basis states of the sector.

Notes cited as 'audit NNN, note Nk' are the auditor's notes in `reports/audits/002-m2-gate.md` (decoder statistics, LSH register), `reports/audits/003-m3-m4-gate.md` (circuits and counts: local cover N1, T count per rotation N5) and `reports/audits/004-m5-gate.md` (SKQD: recall ties N1, certificates N2, `twelve` reproducibility N3, shots per circuit N4, decoder without sector N5). The 12-qubit encoding follows Paulo's notes as implemented in the vendored su2qc-encoding archive (METHODS §4).

## 2. What was done

Tables and figures are in `tables/*.csv` (raw values, every term and every record) and `figures/*.pdf`; the markdown tables are summaries of the CSVs.

### T1. Qubits

Data qubits are the register that holds the state; a step needs extra clean ancilla qubits, which is why the wires of a step are more. LSH rows name the register.

| encoding | lattice | data qubits | wires of a step, general | wires of a step, compressed | ancillas, general | ancillas, compressed | dim B=0 | dim B=1 |
|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | 20 | 42 | 25 | 22 | 5 | 38 | 20 |
| spinnet | 2x2 | 8 | 21 | 15 | 13 | 7 | 38 | 20 |
| lsh [12-qubit unsolved register] | 2x2 | 12 | 25 | 19 | 13 | 7 | 38 | 20 |
| twelve | 2x3 | 33 | 55 | 38 | 22 | 5 | 677 | 426 |
| spinnet | 2x3 | 13 | 26 | 20 | 13 | 7 | 677 | 426 |
| lsh [24-qubit unsolved register] | 2x3 | 24 | 37 | 31 | 13 | 7 | 677 | 426 |
| twelve | 2x4 | 46 | 68 | 51 | 22 | 5 | 12843 | 8934 |
| spinnet | 2x4 | 18 | 31 | 25 | 13 | 7 | 12843 | 8934 |
| lsh [36-qubit unsolved register] | 2x4 | 36 | 49 | 43 | 13 | 7 | 12843 | 8934 |

### T2. Decoder strength, with and without knowledge of the sector

A *single flip* is the change of one bit of an accepted string; it is *detected* if the decoder rejects the flipped string. $a$ is the *random acceptance*: the fraction of all $2^{N_q}$ bit strings the decoder would accept. **The sector-known columns are the operational ones**, because the SKQD subspace uses the decoder with the target sector given. The sector-blind columns decode with no sector and show how much of the detection comes from the sector alone. The denominator depends on which sectors the $j_{\max}=\frac12$ basis contains (sector-blind: every sector of the basis), identically for all three encodings, so comparisons between encodings are fair but absolute values are not those of a decoder for "any gauge-invariant string". `lsh` rows are for the unsolved register (12/24/36 qubits; one Abelian Gauss-law check bit is kept).

| encoding | lattice | sector | mode | strings tested | strings in the sector | single flips tested | undetected, sector known | detected fraction, sector known (operational) | random acceptance a, sector known | undetected, sector blind | detected fraction, sector blind | random acceptance a, sector blind |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | $B=0$ | exhaustive | 358 | 358 | 7160 | 0 | 1.000000 | $3.41\cdot10^{-4}$ | 0 | 1.000000 | $7.17\cdot10^{-4}$ |
| twelve | 2x2 | $B=1$ | exhaustive | 180 | 180 | 3600 | 0 | 1.000000 | $1.72\cdot10^{-4}$ | 0 | 1.000000 | $7.17\cdot10^{-4}$ |
| spinnet | 2x2 | $B=0$ | exhaustive | 38 | 38 | 304 | 32 | 0.894737 | $1.48\cdot10^{-1}$ | 160 | 0.473684 | $3.20\cdot10^{-1}$ |
| spinnet | 2x2 | $B=1$ | exhaustive | 20 | 20 | 160 | 0 | 1.000000 | $7.81\cdot10^{-2}$ | 64 | 0.600000 | $3.20\cdot10^{-1}$ |
| lsh [12-qubit unsolved register] | 2x2 | $B=0$ | exhaustive | 38 | 38 | 456 | 0 | 1.000000 | $9.28\cdot10^{-3}$ | 0 | 1.000000 | $2.00\cdot10^{-2}$ |
| lsh [12-qubit unsolved register] | 2x2 | $B=1$ | exhaustive | 20 | 20 | 240 | 0 | 1.000000 | $4.88\cdot10^{-3}$ | 0 | 1.000000 | $2.00\cdot10^{-2}$ |
| twelve | 2x3 | $B=0$ | exhaustive | 30460 | 30460 | 1005180 | 0 | 1.000000 | $3.55\cdot10^{-6}$ | 0 | 1.000000 | $8.68\cdot10^{-6}$ |
| twelve | 2x3 | $B=1$ | exhaustive | 18351 | 18351 | 605583 | 0 | 1.000000 | $2.14\cdot10^{-6}$ | 0 | 1.000000 | $8.68\cdot10^{-6}$ |
| spinnet | 2x3 | $B=0$ | exhaustive | 677 | 677 | 8801 | 1492 | 0.830474 | $8.26\cdot10^{-2}$ | 5145 | 0.415407 | $2.11\cdot10^{-1}$ |
| spinnet | 2x3 | $B=1$ | exhaustive | 426 | 426 | 5538 | 512 | 0.907548 | $5.20\cdot10^{-2}$ | 2663 | 0.519140 | $2.11\cdot10^{-1}$ |
| lsh [24-qubit unsolved register] | 2x3 | $B=0$ | exhaustive | 677 | 677 | 16248 | 0 | 1.000000 | $4.04\cdot10^{-5}$ | 0 | 1.000000 | $1.03\cdot10^{-4}$ |
| lsh [24-qubit unsolved register] | 2x3 | $B=1$ | exhaustive | 426 | 426 | 10224 | 0 | 1.000000 | $2.54\cdot10^{-5}$ | 0 | 1.000000 | $1.03\cdot10^{-4}$ |
| twelve | 2x4 | $B=0$ | sampled (2000 of 2704486 strings) | 2000 | 2704486 | 92000 | 0 | 1.000000 | $3.84\cdot10^{-8}$ | 0 | 1.000000 | $1.05\cdot10^{-7}$ |
| twelve | 2x4 | $B=1$ | sampled (2000 of 1795632 strings) | 2000 | 1795632 | 92000 | 0 | 1.000000 | $2.55\cdot10^{-8}$ | 0 | 1.000000 | $1.05\cdot10^{-7}$ |
| spinnet | 2x4 | $B=0$ | exhaustive | 12843 | 12843 | 231174 | 45288 | 0.804096 | $4.90\cdot10^{-2}$ | 142036 | 0.385588 | $1.42\cdot10^{-1}$ |
| spinnet | 2x4 | $B=1$ | exhaustive | 8934 | 8934 | 160812 | 22232 | 0.861752 | $3.41\cdot10^{-2}$ | 85766 | 0.466669 | $1.42\cdot10^{-1}$ |
| lsh [36-qubit unsolved register] | 2x4 | $B=0$ | exhaustive | 12843 | 12843 | 462348 | 0 | 1.000000 | $1.87\cdot10^{-7}$ | 0 | 1.000000 | $5.41\cdot10^{-7}$ |
| lsh [36-qubit unsolved register] | 2x4 | $B=1$ | exhaustive | 8934 | 8934 | 321624 | 0 | 1.000000 | $1.30\cdot10^{-7}$ | 0 | 1.000000 | $5.41\cdot10^{-7}$ |

Which check rejects the flips first: the decoder applies its checks in a fixed order and assigns each rejected flip to the **first** check that rejects it (order: twelve: code → sector → gauss; spinnet: flag → sector; lsh: site → agl_virtual → agl_link → sector). Each entry is the fraction of **all** single flips tested that is rejected first by that check; the entries of a row sum to the detected fraction of the first table (1 only where every flip is detected). A check late in the order (for example `gauss` of `twelve`, or `sector`) may also reject flips that an earlier check already caught, which the sector-blind rows show. `agl_*` = Abelian Gauss-law checks of the LSH register, `flag` = the spin-network validity flags, `code`, `gauss`, `sector`, `site` as named in the decoder files:

| encoding | lattice | sector | fraction of all single flips caught by each check, sector known (sums to the detected fraction) | fraction of all single flips caught by each check, sector blind |
|---|---|---|---|---|
| twelve | 2x2 | $B=0$ | code 0.227; sector 0.400; gauss 0.373 | code 0.227; gauss 0.773 |
| twelve | 2x2 | $B=1$ | code 0.217; sector 0.400; gauss 0.383 | code 0.217; gauss 0.783 |
| spinnet | 2x2 | $B=0$ | flag 0.474; sector 0.421 | flag 0.474 |
| spinnet | 2x2 | $B=1$ | flag 0.600; sector 0.400 | flag 0.600 |
| lsh [12-qubit unsolved register] | 2x2 | $B=0$ | site 0.333; agl_link 0.667 | site 0.333; agl_link 0.667 |
| lsh [12-qubit unsolved register] | 2x2 | $B=1$ | site 0.333; agl_link 0.667 | site 0.333; agl_link 0.667 |
| twelve | 2x3 | $B=0$ | code 0.234; sector 0.364; gauss 0.402 | code 0.234; gauss 0.766 |
| twelve | 2x3 | $B=1$ | code 0.232; sector 0.364; gauss 0.404 | code 0.232; gauss 0.768 |
| spinnet | 2x3 | $B=0$ | flag 0.415; sector 0.415 | flag 0.415 |
| spinnet | 2x3 | $B=1$ | flag 0.519; sector 0.388 | flag 0.519 |
| lsh [24-qubit unsolved register] | 2x3 | $B=0$ | site 0.303; agl_virtual 0.286; agl_link 0.411 | site 0.303; agl_virtual 0.286; agl_link 0.411 |
| lsh [24-qubit unsolved register] | 2x3 | $B=1$ | site 0.304; agl_virtual 0.286; agl_link 0.410 | site 0.304; agl_virtual 0.286; agl_link 0.410 |
| twelve | 2x4 | $B=0$ | code 0.282; sector 0.348; gauss 0.370 | code 0.282; gauss 0.718 |
| twelve | 2x4 | $B=1$ | code 0.286; sector 0.348; gauss 0.366 | code 0.286; gauss 0.714 |
| spinnet | 2x4 | $B=0$ | flag 0.386; sector 0.419 | flag 0.386 |
| spinnet | 2x4 | $B=1$ | flag 0.467; sector 0.395 | flag 0.467 |
| lsh [36-qubit unsolved register] | 2x4 | $B=0$ | site 0.290; agl_virtual 0.378; agl_link 0.332 | site 0.290; agl_virtual 0.378; agl_link 0.332 |
| lsh [36-qubit unsolved register] | 2x4 | $B=1$ | site 0.290; agl_virtual 0.379; agl_link 0.331 | site 0.290; agl_virtual 0.379; agl_link 0.331 |

**Reason splits are not comparable between exhaustive and sampled rows.** In the exhaustive rows every accepted string of the sector counts once; in the sampled rows (`twelve` at 2x4, $B=0$: 2000 of 2704486 strings; $B=1$: 2000 of 1795632 strings) the strings are drawn **with replacement** (a uniform basis state of the sector, then a string with its Born probability) and **every** single flip of each drawn string is tested (`twelve` 2x4: 2000 strings $\times$ 46 bits = 92000 flips per sector), so the reason fractions of those rows estimate a differently weighted average. The sampled rows' detected fraction is an estimate: `twelve` 2x4, per sector ($B=0$, $B=1$): 0 of 2000 sampled strings had an undetected flip (no undetected flip among 92000 flips per sector; stored standard error 0.0 in each sector); rule of three: the fraction of strings with an undetected flip is below $3/2000=0.0015$ at 95 % confidence, assuming independent strings, under the sampling distribution (a uniform label of the sector, then a string with its Born probability), not uniformly over all accepted strings. The stored standard error is 0 when no failure was seen and gives no bound, hence the rule-of-three line. The claim 'every flip is detected' for the sampled lattice therefore rests on that bound, the exhaustive rows at the smaller lattices and the structural argument (a flipped mode or matter bit also breaks a vertex singlet or an Abelian Gauss law).

### T3. Gates per term type

**Gate counts, $T(10^{-6})$ and CZ exist for one parameter point only: $g^2=4$, $m=0.75$, with the angle $\theta=\Delta t$ of the $B=0$ sector of that point ($\theta=0.245, 0.156, 0.115$ at 2x2, 2x3, 2x4; `parameters.theta` of the counts files).** CX and CZ do not depend on $\theta$, $T(10^{-6})$ does (the rotation angles change). The point $g^2=2$, $m=0.375$ was not costed; the verification (T6) and SKQD (T7) cover all points.

One row per term type (the CSV `T3_terms.csv` has every term). Hopping terms are split by the direction of their link (x along the ladder, y across a rung; direction from the package's `Ladder.links`, the only input that is not a result file). A range means the minimum–maximum over the terms of the type. `twelve` has two constructions of its hopping term; the one marked 'not used in the step' is the alternative block synthesis, kept for comparison. In `lsh` rows every term circuit carries its own transcoder (T-dagger, spin-network circuit, T); inside a step the transcoder appears only once at each end (table T4). CZ all-to-all: mean over the transpiler seeds, then the range over the terms of the type. $T(10^{-6})$ accompanies every CX number.

The three transpiler seeds (7, 8, 9) gave identical CZ counts for every term and every step of this report (largest max-minus-min over seeds: 0); the per-seed values are in the CSV files.

| encoding | lattice | variant | term type | terms | CX per term | rotations per term | T(1e-6) per term | CZ all-to-all, mean over seeds 7/8/9, per term | logical depth per term | ancillas | wires |
|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | general | diag | 1 | 0 | 12 | 768 | 0 | 1 | 0 | 12 |
| twelve | 2x2 | general | hop, x-links, structured | 2 | 552 | 22 | 1972 | 444 | 985 | 5 | 14 |
| twelve | 2x2 | general | hop, x-links, block (not used in the step) | 2 | 1166 | 936 | 58464 | 1090 | 6411 | 0 | 9 |
| twelve | 2x2 | general | hop, y-links, structured | 2 | 544 | 22 | 1972 | 431 | 975 | 5 | 12 |
| twelve | 2x2 | general | hop, y-links, block (not used in the step) | 2 | 1158 | 936 | 58464 | 1082 | 6404 | 0 | 7 |
| twelve | 2x2 | general | plaq | 1 | 294 | 6 | 684 | 290 | 292 | 22 | 34 |
| twelve | 2x2 | compressed | diag | 1 | 0 | 12 | 768 | 0 | 1 | 0 | 12 |
| twelve | 2x2 | compressed | hop, x-links | 2 | 552 | 22 | 1972 | 444 | 985 | 5 | 14 |
| twelve | 2x2 | compressed | hop, y-links | 2 | 544 | 22 | 1972 | 431 | 975 | 5 | 12 |
| twelve | 2x2 | compressed | plaq | 1 | 111 | 9 | 676 | 111 | 138 | 4 | 16 |
| twelve | 2x2 | m7 | diag | 1 | 0 | 12 | 768 | 0 | 1 | 0 | 12 |
| twelve | 2x2 | m7 | hop, x-links | 2 | 84 | 16 | 1048 | 84 | 124 | 1 | 10 |
| twelve | 2x2 | m7 | hop, y-links | 2 | 76 | 16 | 1048 | 76 | 116 | 1 | 8 |
| twelve | 2x2 | m7 | plaq | 1 | 111 | 9 | 676 | 111 | 138 | 4 | 16 |
| twelve | 2x3 | general | diag | 1 | 0 | 19 | 1216 | 0 | 1 | 0 | 19 |
| twelve | 2x3 | general | hop, x-links, structured | 4 | 552 | 22 | 1928 | 444 | 985 | 5 | 14 |
| twelve | 2x3 | general | hop, x-links, block (not used in the step) | 4 | 1166 | 936 | 59328 | 1090 | 6411 | 0 | 9 |
| twelve | 2x3 | general | hop, y-links, structured | 3 | 544 | 22 | 1928 | 431 | 975 | 5 | 12 |
| twelve | 2x3 | general | hop, y-links, block (not used in the step) | 3 | 1158 | 936 | 59328 | 1082 | 6404 | 0 | 7 |
| twelve | 2x3 | general | plaq | 2 | 294 | 6 | 692 | 290 | 292 | 22 | 34 |
| twelve | 2x3 | compressed | diag | 1 | 0 | 19 | 1216 | 0 | 1 | 0 | 19 |
| twelve | 2x3 | compressed | hop, x-links | 4 | 552 | 22 | 1928 | 444 | 985 | 5 | 14 |
| twelve | 2x3 | compressed | hop, y-links | 3 | 544 | 22 | 1928 | 431 | 975 | 5 | 12 |
| twelve | 2x3 | compressed | plaq | 2 | 111 | 9 | 672 | 111 | 138 | 4 | 16 |
| twelve | 2x3 | m7 | diag | 1 | 0 | 19 | 1216 | 0 | 1 | 0 | 19 |
| twelve | 2x3 | m7 | hop, x-links | 4 | 84 | 16 | 1048 | 84 | 124 | 1 | 10 |
| twelve | 2x3 | m7 | hop, y-links | 3 | 76 | 16 | 1048 | 76 | 116 | 1 | 8 |
| twelve | 2x3 | m7 | plaq | 2 | 111 | 9 | 672 | 111 | 138 | 4 | 16 |
| twelve | 2x4 | general | diag | 1 | 0 | 26 | 1644 | 0 | 1 | 0 | 26 |
| twelve | 2x4 | general | hop, x-links, structured | 6 | 552 | 22 | 1972 | 444 | 985 | 5 | 14 |
| twelve | 2x4 | general | hop, x-links, block (not used in the step) | 6 | 1166 | 936 | 59392 | 1090 | 6411 | 0 | 9 |
| twelve | 2x4 | general | hop, y-links, structured | 4 | 544 | 22 | 1972 | 431 | 975 | 5 | 12 |
| twelve | 2x4 | general | hop, y-links, block (not used in the step) | 4 | 1158 | 936 | 59392 | 1082 | 6404 | 0 | 7 |
| twelve | 2x4 | general | plaq | 3 | 294 | 6 | 700 | 290 | 292 | 22 | 34 |
| twelve | 2x4 | compressed | diag | 1 | 0 | 26 | 1644 | 0 | 1 | 0 | 26 |
| twelve | 2x4 | compressed | hop, x-links | 6 | 552 | 22 | 1972 | 444 | 985 | 5 | 14 |
| twelve | 2x4 | compressed | hop, y-links | 4 | 544 | 22 | 1972 | 431 | 975 | 5 | 12 |
| twelve | 2x4 | compressed | plaq | 3 | 111 | 9 | 682 | 111 | 138 | 4 | 16 |
| twelve | 2x4 | m7 | diag | 1 | 0 | 26 | 1644 | 0 | 1 | 0 | 26 |
| twelve | 2x4 | m7 | hop, x-links | 6 | 84 | 16 | 1048 | 84 | 124 | 1 | 10 |
| twelve | 2x4 | m7 | hop, y-links | 4 | 76 | 16 | 1048 | 76 | 116 | 1 | 8 |
| twelve | 2x4 | m7 | plaq | 3 | 111 | 9 | 682 | 111 | 138 | 4 | 16 |
| spinnet | 2x2 | general | diag | 1 | 8 | 12 | 768 | 8 | 10 | 0 | 8 |
| spinnet | 2x2 | general | hop, x-links | 2 | 68 | 24 | 1504 | 56–62 | 362 | 0 | 6 |
| spinnet | 2x2 | general | hop, y-links | 2 | 48 | 24 | 1496 | 42–44 | 219–243 | 0 | 5 |
| spinnet | 2x2 | general | plaq | 1 | 58 | 4 | 306 | 58 | 67 | 13 | 17 |
| spinnet | 2x2 | compressed | diag | 1 | 8 | 12 | 768 | 8 | 10 | 0 | 8 |
| spinnet | 2x2 | compressed | hop, x-links | 2 | 68 | 24 | 1504 | 56–62 | 362 | 0 | 6 |
| spinnet | 2x2 | compressed | hop, y-links | 2 | 48 | 24 | 1496 | 42–44 | 219–243 | 0 | 5 |
| spinnet | 2x2 | compressed | plaq | 1 | 35 | 13 | 830 | 33 | 48 | 7 | 11 |
| spinnet | 2x2 | m7 | diag | 1 | 8 | 12 | 768 | 8 | 10 | 0 | 8 |
| spinnet | 2x2 | m7 | hop, x-links | 2 | 25 | 9 | 566 | 25 | 43 | 0 | 6 |
| spinnet | 2x2 | m7 | hop, y-links | 2 | 23 | 9 | 566 | 23 | 43 | 0 | 5 |
| spinnet | 2x2 | m7 | plaq | 1 | 35 | 13 | 830 | 33 | 48 | 7 | 11 |
| spinnet | 2x3 | general | diag | 1 | 20 | 25 | 1600 | 20 | 24 | 0 | 13 |
| spinnet | 2x3 | general | hop, x-links | 4 | 238–268 | 128–144 | 8128–9232 | 152–188 | 1380–1573 | 0 | 7–8 |
| spinnet | 2x3 | general | hop, y-links | 3 | 48–380 | 24–240 | 1488–15552 | 42–342 | 219–2150 | 0 | 5–7 |
| spinnet | 2x3 | general | plaq | 2 | 128 | 8–12 | 628–876 | 118–128 | 205–214 | 13 | 21 |
| spinnet | 2x3 | compressed | diag | 1 | 20 | 25 | 1600 | 20 | 24 | 0 | 13 |
| spinnet | 2x3 | compressed | hop, x-links | 4 | 238–268 | 128–144 | 8128–9232 | 152–188 | 1380–1573 | 0 | 7–8 |
| spinnet | 2x3 | compressed | hop, y-links | 3 | 48–380 | 24–240 | 1488–15552 | 42–342 | 219–2150 | 0 | 5–7 |
| spinnet | 2x3 | compressed | plaq | 2 | 105 | 17–21 | 1172–1420 | 93–103 | 190–197 | 7 | 15 |
| spinnet | 2x3 | m7 | diag | 1 | 20 | 25 | 1600 | 20 | 24 | 0 | 13 |
| spinnet | 2x3 | m7 | hop, x-links | 4 | 36–50 | 11–19 | 706–1178 | 36–50 | 48–83 | 0–1 | 7–9 |
| spinnet | 2x3 | m7 | hop, y-links | 3 | 23–55 | 9–24 | 570–1492 | 23–55 | 42–88 | 0–1 | 5–8 |
| spinnet | 2x3 | m7 | plaq | 2 | 105 | 17–21 | 1172–1420 | 93–103 | 190–197 | 7 | 15 |
| spinnet | 2x4 | general | diag | 1 | 32 | 38 | 2396 | 32 | 33 | 0 | 18 |
| spinnet | 2x4 | general | hop, x-links | 6 | 238–1492 | 128–1088 | 8160–68608 | 152–1234 | 1380–8412 | 0 | 7–9 |
| spinnet | 2x4 | general | hop, y-links | 4 | 48–380 | 24–240 | 1512–15552 | 42–342 | 219–2150 | 0 | 5–7 |
| spinnet | 2x4 | general | plaq | 3 | 128–198 | 8–16 | 630–1206 | 118–190 | 205–366 | 13 | 21–25 |
| spinnet | 2x4 | compressed | diag | 1 | 32 | 38 | 2396 | 32 | 33 | 0 | 18 |
| spinnet | 2x4 | compressed | hop, x-links | 6 | 238–1492 | 128–1088 | 8160–68608 | 152–1234 | 1380–8412 | 0 | 7–9 |
| spinnet | 2x4 | compressed | hop, y-links | 4 | 48–380 | 24–240 | 1512–15552 | 42–342 | 219–2150 | 0 | 5–7 |
| spinnet | 2x4 | compressed | plaq | 3 | 105–175 | 17–25 | 1182–1758 | 93–165 | 190–351 | 7 | 15–19 |
| spinnet | 2x4 | m7 | diag | 1 | 32 | 38 | 2396 | 32 | 33 | 0 | 18 |
| spinnet | 2x4 | m7 | hop, x-links | 6 | 36–71 | 11–32 | 710–1988 | 36–71 | 48–92 | 0–2 | 7–11 |
| spinnet | 2x4 | m7 | hop, y-links | 4 | 23–55 | 9–24 | 568–1516 | 23–55 | 43–88 | 0–1 | 5–8 |
| spinnet | 2x4 | m7 | plaq | 3 | 105–175 | 17–25 | 1182–1758 | 93–165 | 190–351 | 7 | 15–19 |
| lsh [12-qubit unsolved register] | 2x2 | general | diag | 1 | 72 | 12 | 832 | 72 | 46 | 0 | 12 |
| lsh [12-qubit unsolved register] | 2x2 | general | hop, x-links | 2 | 118 | 24 | 1552 | 106–112 | 400–401 | 0 | 9 |
| lsh [12-qubit unsolved register] | 2x2 | general | hop, y-links | 2 | 82 | 24 | 1528 | 76–78 | 258–282 | 0 | 6 |
| lsh [12-qubit unsolved register] | 2x2 | general | plaq | 1 | 130 | 4 | 370 | 130 | 101 | 13 | 25 |
| lsh [12-qubit unsolved register] | 2x2 | compressed | diag | 1 | 72 | 12 | 832 | 72 | 46 | 0 | 12 |
| lsh [12-qubit unsolved register] | 2x2 | compressed | hop, x-links | 2 | 118 | 24 | 1552 | 106–112 | 400–401 | 0 | 9 |
| lsh [12-qubit unsolved register] | 2x2 | compressed | hop, y-links | 2 | 82 | 24 | 1528 | 76–78 | 258–282 | 0 | 6 |
| lsh [12-qubit unsolved register] | 2x2 | compressed | plaq | 1 | 107 | 13 | 894 | 105 | 84 | 7 | 19 |
| lsh [12-qubit unsolved register] | 2x2 | m7 | diag | 1 | 2 | 7 | 444 | 2 | 3 | 0 | 12 |
| lsh [12-qubit unsolved register] | 2x2 | m7 | hop, x-links | 2 | 63 | 9 | 590 | 63 | 79 | 0 | 9 |
| lsh [12-qubit unsolved register] | 2x2 | m7 | hop, y-links | 2 | 49 | 9 | 582 | 47–49 | 79 | 0 | 6 |
| lsh [12-qubit unsolved register] | 2x2 | m7 | plaq | 1 | 91 | 13 | 862 | 89 | 86 | 7 | 19 |
| lsh [24-qubit unsolved register] | 2x3 | general | diag | 1 | 168 | 25 | 1740 | 164 | 76 | 0 | 24 |
| lsh [24-qubit unsolved register] | 2x3 | general | hop, x-links | 4 | 314–352 | 128–144 | 8220–9302 | 228–276 | 1437–1630 | 0 | 12–15 |
| lsh [24-qubit unsolved register] | 2x3 | general | hop, y-links | 3 | 82–466 | 24–240 | 1520–15628 | 76–428 | 258–2207 | 0 | 6–12 |
| lsh [24-qubit unsolved register] | 2x3 | general | plaq | 2 | 252 | 8–12 | 736–984 | 238–252 | 268–277 | 13 | 31 |
| lsh [24-qubit unsolved register] | 2x3 | compressed | diag | 1 | 168 | 25 | 1740 | 164 | 76 | 0 | 24 |
| lsh [24-qubit unsolved register] | 2x3 | compressed | hop, x-links | 4 | 314–352 | 128–144 | 8220–9302 | 228–276 | 1437–1630 | 0 | 12–15 |
| lsh [24-qubit unsolved register] | 2x3 | compressed | hop, y-links | 3 | 82–466 | 24–240 | 1520–15628 | 76–428 | 258–2207 | 0 | 6–12 |
| lsh [24-qubit unsolved register] | 2x3 | compressed | plaq | 2 | 229 | 17–21 | 1280–1528 | 213–227 | 253–260 | 7 | 25 |
| lsh [24-qubit unsolved register] | 2x3 | m7 | diag | 1 | 0 | 12 | 776 | 0 | 1 | 0 | 24 |
| lsh [24-qubit unsolved register] | 2x3 | m7 | hop, x-links | 4 | 94–128 | 11–19 | 746–1234 | 94–126 | 92–125 | 0–1 | 12–16 |
| lsh [24-qubit unsolved register] | 2x3 | m7 | hop, y-links | 3 | 49–121 | 9–24 | 586–1540 | 47–121 | 78–130 | 0–1 | 6–13 |
| lsh [24-qubit unsolved register] | 2x3 | m7 | plaq | 2 | 201 | 17–21 | 1236–1484 | 185–199 | 228–235 | 7 | 25 |
| lsh [36-qubit unsolved register] | 2x4 | general | diag | 1 | 264 | 38 | 2612 | 256 | 84 | 0 | 36 |
| lsh [36-qubit unsolved register] | 2x4 | general | hop, x-links | 6 | 314–1620 | 128–1088 | 8252–68722 | 228–1358 | 1437–8469 | 0 | 12–18 |
| lsh [36-qubit unsolved register] | 2x4 | general | hop, y-links | 4 | 82–466 | 24–240 | 1544–15628 | 76–428 | 258–2207 | 0 | 6–12 |
| lsh [36-qubit unsolved register] | 2x4 | general | plaq | 3 | 252–374 | 8–16 | 738–1358 | 238–362 | 268–429 | 13 | 31–37 |
| lsh [36-qubit unsolved register] | 2x4 | compressed | diag | 1 | 264 | 38 | 2612 | 256 | 84 | 0 | 36 |
| lsh [36-qubit unsolved register] | 2x4 | compressed | hop, x-links | 6 | 314–1620 | 128–1088 | 8252–68722 | 228–1358 | 1437–8469 | 0 | 12–18 |
| lsh [36-qubit unsolved register] | 2x4 | compressed | hop, y-links | 4 | 82–466 | 24–240 | 1544–15628 | 76–428 | 258–2207 | 0 | 6–12 |
| lsh [36-qubit unsolved register] | 2x4 | compressed | plaq | 3 | 229–351 | 17–25 | 1290–1910 | 213–337 | 253–414 | 7 | 25–31 |
| lsh [36-qubit unsolved register] | 2x4 | m7 | diag | 1 | 0 | 18 | 1118 | 0 | 1 | 0 | 36 |
| lsh [36-qubit unsolved register] | 2x4 | m7 | hop, x-links | 6 | 94–169 | 11–32 | 750–2060 | 94–165 | 92–134 | 0–2 | 12–20 |
| lsh [36-qubit unsolved register] | 2x4 | m7 | hop, y-links | 4 | 49–121 | 9–24 | 584–1564 | 47–121 | 79–130 | 0–1 | 6–13 |
| lsh [36-qubit unsolved register] | 2x4 | m7 | plaq | 3 | 201–311 | 17–25 | 1246–1854 | 185–297 | 228–389 | 7 | 25–31 |


**Different constructions are being compared.** The hopping circuits of the encodings are not built the same way (from the `construction` and `hop_construction` fields of the counts files):

- twelve: `structured-singlet-frame`: 544–552 CX, 22 rotations, $T(10^{-6})$ 1972 per hop term (2x4)
- twelve: `block-synthesis` (not used in the step): 1158–1166 CX, 936 rotations, $T(10^{-6})$ 59392 per hop term (2x4)
- spinnet: `package CircuitFactory.hop_gates (exact block synthesis, structured_term_gates)`: 48–1492 CX, 24–1088 rotations, $T(10^{-6})$ 1512–68608 per hop term (2x4)
- lsh: `T^dagger C_spinnet T (T: per-site flux-form maps + CX clearing the second copy of each changed link)`: 82–1620 CX, 24–1088 rotations, $T(10^{-6})$ 1544–68722 per hop term (2x4)

`spinnet` and `lsh` (which reuses the spin-network circuits) use the package's generic block synthesis of each hop; the `twelve` step uses its structured construction. Hopping carries most of every step's CX and $T(10^{-6})$ (T4), so cross-encoding differences in the CX and $T$ of the step largely reflect which hop construction was used, not necessarily a property of the encoding; the hop-compression loop of the plan targets exactly this.

### T4. Per step: totals and shares

Costed at the single point and angles stated at the top of T3. A step is the product of all term exponentials once (plan 003 §3). The synthesis error bound is the number of rotations times $\varepsilon$ ($\varepsilon=1\cdot10^{-6}$ per rotation), the worst-case total error of the Clifford+T approximation in operator norm; it differs between encodings because they have different numbers of rotations (audit 003 N5), and $T(10^{-6})$ is therefore *not* at equal total accuracy. Re-synthesising at equal total accuracy was not done.

| encoding | lattice | variant | circuits | CX | T(1e-6) | rotations | T fixed | synthesis error bound (rotations × 1e-6) | CZ all-to-all, mean over seeds | CZ mode | logical depth (whole step) | wires | ancillas |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | general | 6 | 2486 | 9340 | 106 | 2584 | $1.06\cdot10^{-4}$ | 2038 | whole_step | 4200 | 42 | 22 |
| twelve | 2x2 | compressed | 6 | 2303 | 9332 | 109 | 2376 | $1.09\cdot10^{-4}$ | 1859 | whole_step | 4037 | 25 | 5 |
| twelve | 2x2 | m7 | 6 | 431 | 5636 | 85 | 328 | $8.50\cdot10^{-5}$ | 431 | whole_step | 603 | 24 | 4 |
| twelve | 2x3 | general | 10 | 4428 | 16096 | 185 | 4600 | $1.85\cdot10^{-4}$ | 3647 | whole_step | 7344 | 55 | 22 |
| twelve | 2x3 | compressed | 10 | 4062 | 16056 | 191 | 4184 | $1.91\cdot10^{-4}$ | 3289 | whole_step | 7098 | 38 | 5 |
| twelve | 2x3 | m7 | 10 | 786 | 9896 | 149 | 600 | $1.49\cdot10^{-4}$ | 786 | whole_step | 1038 | 37 | 4 |
| twelve | 2x4 | general | 14 | 6370 | 23464 | 264 | 6616 | $2.64\cdot10^{-4}$ | 5256 | whole_step | 10570 | 68 | 22 |
| twelve | 2x4 | compressed | 14 | 5821 | 23410 | 273 | 5992 | $2.73\cdot10^{-4}$ | 4719 | whole_step | 10170 | 51 | 5 |
| twelve | 2x4 | m7 | 14 | 1141 | 14170 | 213 | 872 | $2.13\cdot10^{-4}$ | 1141 | whole_step | 1525 | 50 | 4 |
| spinnet | 2x2 | general | 6 | 298 | 7074 | 112 | 72 | $1.12\cdot10^{-4}$ | 270 | whole_step | 1199 | 21 | 13 |
| spinnet | 2x2 | compressed | 6 | 275 | 7598 | 121 | 32 | $1.21\cdot10^{-4}$ | 245 | whole_step | 1182 | 15 | 7 |
| spinnet | 2x2 | m7 | 6 | 139 | 3862 | 61 | 64 | $6.10\cdot10^{-5}$ | 137 | whole_step | 221 | 15 | 7 |
| spinnet | 2x3 | general | 10 | 1756 | 55408 | 861 | 272 | $8.61\cdot10^{-4}$ | 1376 | whole_step | 8656 | 26 | 13 |
| spinnet | 2x3 | compressed | 10 | 1710 | 56496 | 879 | 192 | $8.79\cdot10^{-4}$ | 1326 | whole_step | 8624 | 20 | 7 |
| spinnet | 2x3 | m7 | 10 | 511 | 11064 | 173 | 376 | $1.73\cdot10^{-4}$ | 495 | whole_step | 833 | 20 | 7 |
| spinnet | 2x4 | general | 14 | 4370 | 158182 | 2474 | 488 | $2.47\cdot10^{-3}$ | 3486 | whole_step | 22279 | 31 | 13 |
| spinnet | 2x4 | compressed | 14 | 4301 | 159838 | 2501 | 368 | $2.50\cdot10^{-3}$ | 3411 | whole_step | 22236 | 25 | 7 |
| spinnet | 2x4 | m7 | 14 | 883 | 18694 | 291 | 680 | $2.91\cdot10^{-4}$ | 857 | whole_step | 1374 | 25 | 7 |
| lsh [12-qubit unsolved register] | 2x2 | general | 8 | 370 | 7138 | 112 | 136 | $1.12\cdot10^{-4}$ | 342 | whole_step | 1235 | 25 | 13 |
| lsh [12-qubit unsolved register] | 2x2 | compressed | 8 | 347 | 7662 | 121 | 96 | $1.21\cdot10^{-4}$ | 317 | whole_step | 1218 | 19 | 7 |
| lsh [12-qubit unsolved register] | 2x2 | m7 | 8 | 189 | 3570 | 56 | 96 | $5.60\cdot10^{-5}$ | 185 | whole_step | 255 | 19 | 7 |
| lsh [24-qubit unsolved register] | 2x3 | general | 12 | 1918 | 55548 | 861 | 412 | $8.61\cdot10^{-4}$ | 1538 | whole_step | 8721 | 37 | 13 |
| lsh [24-qubit unsolved register] | 2x3 | compressed | 12 | 1872 | 56636 | 879 | 332 | $8.79\cdot10^{-4}$ | 1488 | whole_step | 8689 | 31 | 7 |
| lsh [24-qubit unsolved register] | 2x3 | m7 | 12 | 617 | 10320 | 160 | 456 | $1.60\cdot10^{-4}$ | 601 | whole_step | 856 | 31 | 7 |
| lsh [36-qubit unsolved register] | 2x4 | general | 16 | 4622 | 158398 | 2474 | 704 | $2.47\cdot10^{-3}$ | 3738 | whole_step | 22344 | 49 | 13 |
| lsh [36-qubit unsolved register] | 2x4 | compressed | 16 | 4553 | 160054 | 2501 | 584 | $2.50\cdot10^{-3}$ | 3663 | whole_step | 22301 | 43 | 7 |
| lsh [36-qubit unsolved register] | 2x4 | m7 | 16 | 1047 | 17544 | 271 | 808 | $2.71\cdot10^{-4}$ | 1021 | whole_step | 1397 | 43 | 7 |

Shares of the step by term type; CX with the $T(10^{-6})$ of the same row.

| encoding | lattice | variant | CX | T(1e-6) | hop CX | hop CX share | hop T(1e-6) | plaq CX | plaq CX share | plaq T(1e-6) | diag CX | diag CX share | diag T(1e-6) | transcoder CX | transcoder CX share | transcoder T(1e-6) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | general | 2486 | 9340 | 2192 | 88.2 % | 7888 | 294 | 11.8 % | 684 | 0 | 0.0 % | 768 | 0 | 0.0 % | 0 |
| twelve | 2x2 | compressed | 2303 | 9332 | 2192 | 95.2 % | 7888 | 111 | 4.8 % | 676 | 0 | 0.0 % | 768 | 0 | 0.0 % | 0 |
| twelve | 2x2 | m7 | 431 | 5636 | 320 | 74.2 % | 4192 | 111 | 25.8 % | 676 | 0 | 0.0 % | 768 | 0 | 0.0 % | 0 |
| twelve | 2x3 | general | 4428 | 16096 | 3840 | 86.7 % | 13496 | 588 | 13.3 % | 1384 | 0 | 0.0 % | 1216 | 0 | 0.0 % | 0 |
| twelve | 2x3 | compressed | 4062 | 16056 | 3840 | 94.5 % | 13496 | 222 | 5.5 % | 1344 | 0 | 0.0 % | 1216 | 0 | 0.0 % | 0 |
| twelve | 2x3 | m7 | 786 | 9896 | 564 | 71.8 % | 7336 | 222 | 28.2 % | 1344 | 0 | 0.0 % | 1216 | 0 | 0.0 % | 0 |
| twelve | 2x4 | general | 6370 | 23464 | 5488 | 86.2 % | 19720 | 882 | 13.8 % | 2100 | 0 | 0.0 % | 1644 | 0 | 0.0 % | 0 |
| twelve | 2x4 | compressed | 5821 | 23410 | 5488 | 94.3 % | 19720 | 333 | 5.7 % | 2046 | 0 | 0.0 % | 1644 | 0 | 0.0 % | 0 |
| twelve | 2x4 | m7 | 1141 | 14170 | 808 | 70.8 % | 10480 | 333 | 29.2 % | 2046 | 0 | 0.0 % | 1644 | 0 | 0.0 % | 0 |
| spinnet | 2x2 | general | 298 | 7074 | 232 | 77.9 % | 6000 | 58 | 19.5 % | 306 | 8 | 2.7 % | 768 | 0 | 0.0 % | 0 |
| spinnet | 2x2 | compressed | 275 | 7598 | 232 | 84.4 % | 6000 | 35 | 12.7 % | 830 | 8 | 2.9 % | 768 | 0 | 0.0 % | 0 |
| spinnet | 2x2 | m7 | 139 | 3862 | 96 | 69.1 % | 2264 | 35 | 25.2 % | 830 | 8 | 5.8 % | 768 | 0 | 0.0 % | 0 |
| spinnet | 2x3 | general | 1756 | 55408 | 1480 | 84.3 % | 52304 | 256 | 14.6 % | 1504 | 20 | 1.1 % | 1600 | 0 | 0.0 % | 0 |
| spinnet | 2x3 | compressed | 1710 | 56496 | 1480 | 86.5 % | 52304 | 210 | 12.3 % | 2592 | 20 | 1.2 % | 1600 | 0 | 0.0 % | 0 |
| spinnet | 2x3 | m7 | 511 | 11064 | 281 | 55.0 % | 6872 | 210 | 41.1 % | 2592 | 20 | 3.9 % | 1600 | 0 | 0.0 % | 0 |
| spinnet | 2x4 | general | 4370 | 158182 | 3884 | 88.9 % | 153072 | 454 | 10.4 % | 2714 | 32 | 0.7 % | 2396 | 0 | 0.0 % | 0 |
| spinnet | 2x4 | compressed | 4301 | 159838 | 3884 | 90.3 % | 153072 | 385 | 9.0 % | 4370 | 32 | 0.7 % | 2396 | 0 | 0.0 % | 0 |
| spinnet | 2x4 | m7 | 883 | 18694 | 466 | 52.8 % | 11928 | 385 | 43.6 % | 4370 | 32 | 3.6 % | 2396 | 0 | 0.0 % | 0 |
| lsh [12-qubit unsolved register] | 2x2 | general | 370 | 7138 | 232 | 62.7 % | 6000 | 58 | 15.7 % | 306 | 8 | 2.2 % | 768 | 72 | 19.5 % | 64 |
| lsh [12-qubit unsolved register] | 2x2 | compressed | 347 | 7662 | 232 | 66.9 % | 6000 | 35 | 10.1 % | 830 | 8 | 2.3 % | 768 | 72 | 20.7 % | 64 |
| lsh [12-qubit unsolved register] | 2x2 | m7 | 189 | 3570 | 96 | 50.8 % | 2264 | 35 | 18.5 % | 830 | 2 | 1.1 % | 444 | 56 | 29.6 % | 32 |
| lsh [24-qubit unsolved register] | 2x3 | general | 1918 | 55548 | 1480 | 77.2 % | 52304 | 256 | 13.3 % | 1504 | 20 | 1.0 % | 1600 | 162 | 8.4 % | 140 |
| lsh [24-qubit unsolved register] | 2x3 | compressed | 1872 | 56636 | 1480 | 79.1 % | 52304 | 210 | 11.2 % | 2592 | 20 | 1.1 % | 1600 | 162 | 8.7 % | 140 |
| lsh [24-qubit unsolved register] | 2x3 | m7 | 617 | 10320 | 281 | 45.5 % | 6872 | 210 | 34.0 % | 2592 | 0 | 0.0 % | 776 | 126 | 20.4 % | 80 |
| lsh [36-qubit unsolved register] | 2x4 | general | 4622 | 158398 | 3884 | 84.0 % | 153072 | 454 | 9.8 % | 2714 | 32 | 0.7 % | 2396 | 252 | 5.5 % | 216 |
| lsh [36-qubit unsolved register] | 2x4 | compressed | 4553 | 160054 | 3884 | 85.3 % | 153072 | 385 | 8.5 % | 4370 | 32 | 0.7 % | 2396 | 252 | 5.5 % | 216 |
| lsh [36-qubit unsolved register] | 2x4 | m7 | 1047 | 17544 | 466 | 44.5 % | 11928 | 385 | 36.8 % | 4370 | 0 | 0.0 % | 1118 | 196 | 18.7 % | 128 |

[Figure 1](figures/stacked_cx_per_step.pdf): stacked CX per step by term type (`figures/stacked_cx_per_step.pdf`); the number above a bar is the total CX and the $T(10^{-6})$ of the same step; `lsh` = the unsolved 12/24/36-qubit register at 2x2, 2x3, 2x4.

### T5. Spin-network package synthesis baseline

The package's own circuit for the spin network (`CircuitFactory.coarse_step`, one step at the point of T3) is a generic synthesis: continuous-angle rotations and dense one-qubit unitaries. **T5 compares plaquettes only**: the hop and diagonal circuits are shared with the `general` spinnet step. The package step and the `general` spinnet step are built from the same hop and diagonal circuits (the `construction` of every hop and diagonal term of the general spinnet step is the package's `CircuitFactory`), so the whole difference of their CX is the plaquettes (this sharing rests on the identical `construction` strings in the counts files; it was not compared term by term with the package's own per-term counts, which lie outside `results/` and exist only for the smaller lattices). Implied package plaquette CX, summed over the plaquettes of the lattice, by subtraction: the package step CX **with its `cp` gates lowered to 2 CX each** (as every other circuit of this report is counted; `cp` gates of the package step: 2x2: 0, 2x3: 2, 2x4: 4) minus the hop and diagonal CX of the `general` spinnet step (also lowered): 2x2: 14 CX (cheaper than the general plaquettes, 58 CX with $T(10^{-6})=306$; compressed 35 CX with $T(10^{-6})=830$); 2x3: 886 CX (costlier than the general plaquettes, 256 CX with $T(10^{-6})=1504$; compressed 210 CX with $T(10^{-6})=2592$); 2x4: 66322 CX (costlier than the general plaquettes, 454 CX with $T(10^{-6})=2714$; compressed 385 CX with $T(10^{-6})=4370$). At 2x2 the package plaquettes are cheaper in CX than both archive variants, so there the package step is the cheapest spin-network step in CX; no $T(10^{-6})$ is computed for the package circuit.

| lattice | package CX (raw IR count, cp not lowered) | package cp gates | package CX, cp lowered to CX (counting of the other columns) | package continuous-angle gates (ry + unitary1q + p + cp) | package T(1e-6) | general CX | general T(1e-6) | compressed CX | compressed T(1e-6) | package CX (cp lowered) minus general CX | package gate list |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2x2 | 254 | 0 | 254 | 216 | not computed (continuous-angle gates; they could be synthesised like rz, which was not done) | 298 | 7074 | 275 | 7598 | -44 | cx: 254, p: 18, ry: 156, unitary1q: 42, x: 2 |
| 2x3 | 2382 | 2 | 2386 | 2211 | not computed (continuous-angle gates; they could be synthesised like rz, which was not done) | 1756 | 55408 | 1710 | 56496 | 630 | cp: 2, cx: 2382, p: 29, ry: 2036, unitary1q: 144, x: 3 |
| 2x4 | 70230 | 4 | 70238 | 69540 | not computed (continuous-angle gates; they could be synthesised like rz, which was not done) | 4370 | 158182 | 4301 | 159838 | 65868 | cp: 4, cx: 70230, p: 40, ry: 69108, unitary1q: 388, x: 4 |

### T6. Which archive circuits carried over, and why

Plaquette circuits, general against compressed (every plaquette of the lattice; ranges over the plaquettes; CX and $T(10^{-6})$ at the single costed point of T3). The verification error is the largest over both parameter points of the pattern-complete cover of every plaquette (for a plaquette it equals the label cover; the renderer checks this), sectors $2B=0$ and $2$.

| encoding | lattice | plaquettes | archive entry | derived | CX general | T(1e-6) general | CX compressed | T(1e-6) compressed | wires general | wires compressed | max verification error of the compressed plaquettes | CX m7 | T(1e-6) m7 | wires m7 | max verification error of the m7 plaquettes | loop entries in the m7 plaquettes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | 1 | r05-F4-005 | false | 294 | 684 | 111 | 676 | 34 | 16 | $2.61\cdot10^{-14}$ | 111 | 676 | 16 | $2.61\cdot10^{-14}$ | none |
| twelve | 2x3 | 2 | r05-F4-005 | false | 294 | 692 | 111 | 672 | 34 | 16 | $8.86\cdot10^{-14}$ | 111 | 672 | 16 | $8.86\cdot10^{-14}$ | none |
| twelve | 2x4 | 3 | r05-F4-005 | false | 294 | 700 | 111 | 682 | 34 | 16 | $3.83\cdot10^{-13}$ | 111 | 682 | 16 | $3.83\cdot10^{-13}$ | none |
| spinnet | 2x2 | 1 | r02-F1-002 | false | 58 | 306 | 35 | 830 | 17 | 11 | $1.54\cdot10^{-15}$ | 35 | 830 | 11 | $1.54\cdot10^{-15}$ | none |
| spinnet | 2x3 | 2 | r02-F1-002 | false | 128 | 628–876 | 105 | 1172–1420 | 21 | 15 | $8.71\cdot10^{-15}$ | 105 | 1172–1420 | 15 | $8.71\cdot10^{-15}$ | none |
| spinnet | 2x4 | 3 | r02-F1-002 | false | 128–198 | 630–1206 | 105–175 | 1182–1758 | 21–25 | 15–19 | $1.71\cdot10^{-14}$ | 105–175 | 1182–1758 | 15–19 | $1.71\cdot10^{-14}$ | none |
| lsh [12-qubit unsolved register] | 2x2 | 1 | none (derived) | true | 130 | 370 | 107 | 894 | 25 | 19 | $5.79\cdot10^{-15}$ | 91 | 862 | 19 | $1.11\cdot10^{-14}$ | lsh-transcoder/r02-F1-002 |
| lsh [24-qubit unsolved register] | 2x3 | 2 | none (derived) | true | 252 | 736–984 | 229 | 1280–1528 | 31 | 25 | $1.39\cdot10^{-14}$ | 201 | 1236–1484 | 25 | $1.72\cdot10^{-14}$ | lsh-transcoder/r02-F1-002 |
| lsh [36-qubit unsolved register] | 2x4 | 3 | none (derived) | true | 252–374 | 738–1358 | 229–351 | 1290–1910 | 31–37 | 25–31 | $2.38\cdot10^{-14}$ | 201–311 | 1246–1854 | 25–31 | $2.45\cdot10^{-14}$ | lsh-transcoder/r02-F1-002 |

**What was carried over (computed from the counts and verify files; each CX statement has the $T(10^{-6})$ of the same row):**

- `r05-F4-005` (twelve): used on every plaquette. Per plaquette, 2x2: general 294 CX with $T(10^{-6})=684$, compressed 111 CX with $T(10^{-6})=676$ (verification error $2.61\cdot10^{-14}$); 2x3: general 294 CX with $T(10^{-6})=692$, compressed 111 CX with $T(10^{-6})=672$ (verification error $8.86\cdot10^{-14}$); 2x4: general 294 CX with $T(10^{-6})=700$, compressed 111 CX with $T(10^{-6})=682$ (verification error $3.83\cdot10^{-13}$).
- `r02-F1-002` (spinnet): used on every plaquette. Per plaquette, 2x2: general 58 CX with $T(10^{-6})=306$, compressed 35 CX with $T(10^{-6})=830$ (verification error $1.54\cdot10^{-15}$); 2x3: general 128 CX with $T(10^{-6})=628–876$, compressed 105 CX with $T(10^{-6})=1172–1420$ (verification error $8.71\cdot10^{-15}$); 2x4: general 128–198 CX with $T(10^{-6})=630–1206$, compressed 105–175 CX with $T(10^{-6})=1182–1758$ (verification error $1.71\cdot10^{-14}$).
- `lsh`: has no archive entry of its own; its compressed plaquette is **derived** (the transcoder around the compressed spin-network plaquette; `derived = true`, empty `archive_id` in the counts files). Per plaquette, 2x2 [12-qubit register]: general 130 CX ($T(10^{-6})=370$), compressed 107 CX ($T(10^{-6})=894$); 2x3 [24-qubit register]: general 252 CX ($T(10^{-6})=736–984$), compressed 229 CX ($T(10^{-6})=1280–1528$); 2x4 [36-qubit register]: general 252–374 CX ($T(10^{-6})=738–1358$), compressed 229–351 CX ($T(10^{-6})=1290–1910$).

**The archive's best twelve-qubit entry `r05-F2-005`** (table below, from `verify/twelve_r05_F2_005_2x*.json`; the same table is `tables/T6_r05_F2_005.csv`).

| lattice | plaquette rows (plaquettes x points) | as is (outer wires kept) | outer wires kept at zero: smallest error | outer wires kept at zero: CX | rewired to the Gauss-law parity: largest error | rewired: CX | rewired: extra read qubits | rewired: wires | T(1e-6) |
|---|---|---|---|---|---|---|---|---|---|
| 2x2 | 2 | refused: archive program r05-F2-005 has a 'cx' instruction on outer wires [13]; use outer='zero' or 'gauss' | $6.12\cdot10^{-2}$ | 111 | $2.45\cdot10^{-14}$ | 111 | 4 | 19 | not computed (the verdict step counts CX only) |
| 2x3 | 4 | refused: archive program r05-F2-005 has a 'cx' instruction on outer wires [13]; use outer='zero' or 'gauss' | $3.91\cdot10^{-2}$ | 111 | $8.10\cdot10^{-14}$ | 113 | 5 | 20 | not computed (the verdict step counts CX only) |
| 2x4 | 6 | refused: archive program r05-F2-005 has a 'cx' instruction on outer wires [13]; use outer='zero' or 'gauss' | $2.87\cdot10^{-2}$ | 111 | $3.14\cdot10^{-13}$ | 113–115 | 5–6 | 20–21 | not computed (the verdict step counts CX only) |

Used as it is, the program has a gate on its outer wires and the builder refuses it. With the outer wires kept at $|0\rangle$ the circuit is wrong (the table gives the smallest error over plaquettes and points). It is exact only after the outer reads are rewired to the Gauss-law parity of the lattice (largest error in the table), at the cost of the extra CX and read qubits listed. It was not adopted because `r05-F4-005` needs no rewiring. No $T(10^{-6})$ was computed for `r05-F2-005` (the verdict step counts CX only), so none of its CX numbers can be ranked against the others by $T$.

### T7. SKQD error, subspace size and recall against shots

For each cell (lattice, parameter point, sector) and encoding the grid is shots per circuit $\in\{10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000\}$, 5 seeds (20261116–20261120). $E_R$ is the lowest eigenvalue of $H$ in the sampled subspace (the *Ritz value*); the error is $E_R-E_0\ge0$ against the exact ground energy $E_0$. Errors below $1\cdot10^{-12}$ are printed as an upper limit (the CSV has the raw value; negative raw values of order $10^{-15}$ are rounding). **Shots are per circuit; the total is circuits times shots** and is given next to every shots number. The *support* of the ground state is defined below with the package's `support_metrics` (METHODS §11). **The primary support metric is the captured weight $\sum_{b\in B}|\Omega_b|^2$ of the subspace $B$**; *recall* (the fraction of the support found) depends on how states of equal weight at the cut are ordered (audit 004 N1), so it is shown as a secondary, tie-dependent number with its minimum and maximum over seeds. Energies are those of the package Hamiltonian $H$ of METHODS §1, in lattice units ($a=1$: energies in units of $1/a$, $H$ as in METHODS §1); the errors carry that unit. *False positives* are sampled labels whose weight in the exact ground state is below $1\cdot10^{-8}$ each; the *exact support* is the smallest set of labels whose weight in $|\Omega|^2$ is at least $1-1\cdot10^{-3}$ (both constants are those of `skqd.skqd.support_metrics`, read from the package source), and *exact support size* is the number of labels in it. **The SKQD energies here do not depend on whether the `general`, the `compressed` or the `m7` circuits are used**: the sampled states are the exact coarse-step states in the sector basis, and all three variants reproduce them to the verification error (section 3, first bullet), so SKQD does not distinguish the variants; it compares the encodings through their codes and decoders.

**SKQD protocol** (METHODS §11; Yu et al., arXiv:2501.09702, adapted as in the package):

- For each sector, the time step is $\Delta t=\pi/W$ with $W=E_{\max}-E_0$ the width of the spectrum of the sector ($\Delta t$ from 0.115 to 0.559 over the cells; `models/ks_references.json`, field `dt`).
- The sampled states are $S(k\Delta t)|b_r\rangle$: one coarse step at the angle $k\Delta t$ applied to the reference basis state $b_r$, with the Krylov index $k=1..4$ (the largest $k$ in the verification files); the number of references is the number of circuits divided by 4: $B=0$: 5, 8, 11 (by lattice); $B=1$: 2, 3, 4 (by lattice). The states are computed classically and exactly (`fenc.ks.coarse_states`), not by simulating the circuits: this is why the variants `general`, `compressed` and `m7` cannot differ in SKQD.
- Circuit $c$ of a cell uses its own random generator seeded with (seed, shots, $c$), so the three encodings make the same first draw for the same circuit: their samples are paired, and so is the `twelve`-against-unit-codec comparison below.
- The subspace is the set of decoded labels of all measured strings **plus the reference states, which are always in it** (so a cell with very few shots still contains its references); shots rejected by the decoder are counted and not used.
- The Ritz value $E_R$ is the lowest eigenvalue of $H$ projected on the subspace. Routes used: dense diagonalisation in 1540 records (subspace sizes up to 3898), sparse (ARPACK) in 80 records (sizes from 4134); if the two lowest Ritz values coincide the lowest eigenvector is not unique and the package's convention (first eigenvector of `numpy.linalg.eigh`) is used (0 records took such a route).

#### T7a. Shots needed

The smallest grid value for which the **maximum over the 5 seeds** of the error is at or below the threshold. This is a 5-seed maximum, **not a confidence level**. The total number of shots is circuits × shots per circuit.

| lattice | point | sector | gap $E_1-E_0$ | circuits | threshold | twelve: shots per circuit (total shots) | spinnet: shots per circuit (total shots) | lsh [12/24/36-qubit unsolved register by lattice]: shots per circuit (total shots) |
|---|---|---|---|---|---|---|---|---|
| 2x2 | $g^2=4$, $m=0.75$ | $B=0$ | $2.68$ | 20 | $1\cdot10^{-2}$ | 30 (600) | 30 (600) | 30 (600) |
| 2x2 | $g^2=4$, $m=0.75$ | $B=0$ | $2.68$ | 20 | $1\cdot10^{-3}$ | 100 (2000) | 100 (2000) | 100 (2000) |
| 2x2 | $g^2=4$, $m=0.75$ | $B=1$ | $4.18\cdot10^{-2}$ | 8 | $1\cdot10^{-2}$ | 30 (240) | 30 (240) | 30 (240) |
| 2x2 | $g^2=4$, $m=0.75$ | $B=1$ | $4.18\cdot10^{-2}$ | 8 | $1\cdot10^{-3}$ | 100 (800) | 100 (800) | 100 (800) |
| 2x2 | $g^2=2$, $m=0.375$ | $B=0$ | $1.50$ | 20 | $1\cdot10^{-2}$ | 30 (600) | 30 (600) | 30 (600) |
| 2x2 | $g^2=2$, $m=0.375$ | $B=0$ | $1.50$ | 20 | $1\cdot10^{-3}$ | 30 (600) | 30 (600) | 30 (600) |
| 2x2 | $g^2=2$, $m=0.375$ | $B=1$ | $1.44\cdot10^{-1}$ | 8 | $1\cdot10^{-2}$ | 30 (240) | 30 (240) | 30 (240) |
| 2x2 | $g^2=2$, $m=0.375$ | $B=1$ | $1.44\cdot10^{-1}$ | 8 | $1\cdot10^{-3}$ | 30 (240) | 30 (240) | 30 (240) |
| 2x3 | $g^2=4$, $m=0.75$ | $B=0$ | $2.71$ | 32 | $1\cdot10^{-2}$ | 100 (3200) | 100 (3200) | 100 (3200) |
| 2x3 | $g^2=4$, $m=0.75$ | $B=0$ | $2.71$ | 32 | $1\cdot10^{-3}$ | 1000 (32000) | 1000 (32000) | 1000 (32000) |
| 2x3 | $g^2=4$, $m=0.75$ | $B=1$ | $2.44\cdot10^{-2}$ | 12 | $1\cdot10^{-2}$ | 300 (3600) | 300 (3600) | 300 (3600) |
| 2x3 | $g^2=4$, $m=0.75$ | $B=1$ | $2.44\cdot10^{-2}$ | 12 | $1\cdot10^{-3}$ | 3000 (36000) | 3000 (36000) | 3000 (36000) |
| 2x3 | $g^2=2$, $m=0.375$ | $B=0$ | $1.50$ | 32 | $1\cdot10^{-2}$ | 300 (9600) | 300 (9600) | 300 (9600) |
| 2x3 | $g^2=2$, $m=0.375$ | $B=0$ | $1.50$ | 32 | $1\cdot10^{-3}$ | 3000 (96000) | 3000 (96000) | 3000 (96000) |
| 2x3 | $g^2=2$, $m=0.375$ | $B=1$ | $1.14\cdot10^{-1}$ | 12 | $1\cdot10^{-2}$ | 1000 (12000) | 1000 (12000) | 1000 (12000) |
| 2x3 | $g^2=2$, $m=0.375$ | $B=1$ | $1.14\cdot10^{-1}$ | 12 | $1\cdot10^{-3}$ | 3000 (36000) | 3000 (36000) | 3000 (36000) |
| 2x4 | $g^2=4$, $m=0.75$ | $B=0$ | $2.72$ | 44 | $1\cdot10^{-2}$ | 1000 (44000) | 1000 (44000) | 1000 (44000) |
| 2x4 | $g^2=4$, $m=0.75$ | $B=0$ | $2.72$ | 44 | $1\cdot10^{-3}$ | 10000 (440000) | 10000 (440000) | 10000 (440000) |
| 2x4 | $g^2=4$, $m=0.75$ | $B=1$ | $6.03\cdot10^{-3}$ | 16 | $1\cdot10^{-2}$ | 10000 (160000) | 10000 (160000) | 10000 (160000) |
| 2x4 | $g^2=4$, $m=0.75$ | $B=1$ | $6.03\cdot10^{-3}$ | 16 | $1\cdot10^{-3}$ | 100000 (1600000) | 100000 (1600000) | 100000 (1600000) |
| 2x4 | $g^2=2$, $m=0.375$ | $B=0$ | $1.50$ | 44 | $1\cdot10^{-2}$ | 10000 (440000) | 10000 (440000) | 10000 (440000) |
| 2x4 | $g^2=2$, $m=0.375$ | $B=0$ | $1.50$ | 44 | $1\cdot10^{-3}$ | 100000 (4400000) | 100000 (4400000) | 100000 (4400000) |
| 2x4 | $g^2=2$, $m=0.375$ | $B=1$ | $5.41\cdot10^{-2}$ | 16 | $1\cdot10^{-2}$ | 30000 (480000) | 30000 (480000) | 30000 (480000) |
| 2x4 | $g^2=2$, $m=0.375$ | $B=1$ | $5.41\cdot10^{-2}$ | 16 | $1\cdot10^{-3}$ | not reached on the grid | not reached on the grid | not reached on the grid |

The gap column is $E_1-E_0$ of the sector (see 'Spectral gaps' under T7d for what it means for the thresholds); the thresholds are absolute energies.

Computed: on this grid no (encoding, cell, threshold) crosses back above its threshold at a larger shot value: true.

#### T7b. SKQD against shots (shots per circuit 100, 10000, 100000; every grid value is in `tables/T7_skqd_by_shots.csv`)

| lattice | point | sector | encoding | shots per circuit (total shots) | error: mean [min, max] | subspace size: mean [min, max] of dimension | captured weight: mean (min) **primary** | recall: mean [min, max] (tie-dependent) | exact support size; false positives (max) |
|---|---|---|---|---|---|---|---|---|---|
| 2x2 | $g^2=4$, $m=0.75$ | $B=0$ | twelve = spinnet = lsh [12-qubit unsolved register] | 100 (2000) | $2.29\cdot10^{-4}$ [$<10^{-12}$, $5.32\cdot10^{-4}$] | 37.0 [36, 38] of 38 | 0.999965 (0.999919) | 1.000 [1.000, 1.000] | 16; 0 |
| 2x2 | $g^2=4$, $m=0.75$ | $B=0$ | twelve = spinnet = lsh [12-qubit unsolved register] | 10000 (200000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 38.0 [38, 38] of 38 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 16; 0 |
| 2x2 | $g^2=4$, $m=0.75$ | $B=0$ | twelve = spinnet = lsh [12-qubit unsolved register] | 100000 (2000000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 38.0 [38, 38] of 38 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 16; 0 |
| 2x2 | $g^2=4$, $m=0.75$ | $B=1$ | twelve = spinnet = lsh [12-qubit unsolved register] | 100 (800) | $9.60\cdot10^{-6}$ [$<10^{-12}$, $3.65\cdot10^{-5}$] | 19.2 [18, 20] of 20 | 0.999999 (0.999996) | 1.000 [1.000, 1.000] | 13; 0 |
| 2x2 | $g^2=4$, $m=0.75$ | $B=1$ | twelve = spinnet = lsh [12-qubit unsolved register] | 10000 (80000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 20.0 [20, 20] of 20 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 13; 0 |
| 2x2 | $g^2=4$, $m=0.75$ | $B=1$ | twelve = spinnet = lsh [12-qubit unsolved register] | 100000 (800000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 20.0 [20, 20] of 20 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 13; 0 |
| 2x2 | $g^2=2$, $m=0.375$ | $B=0$ | twelve = spinnet = lsh [12-qubit unsolved register] | 100 (2000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 38.0 [38, 38] of 38 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 33; 0 |
| 2x2 | $g^2=2$, $m=0.375$ | $B=0$ | twelve = spinnet = lsh [12-qubit unsolved register] | 10000 (200000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 38.0 [38, 38] of 38 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 33; 0 |
| 2x2 | $g^2=2$, $m=0.375$ | $B=0$ | twelve = spinnet = lsh [12-qubit unsolved register] | 100000 (2000000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 38.0 [38, 38] of 38 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 33; 0 |
| 2x2 | $g^2=2$, $m=0.375$ | $B=1$ | twelve = spinnet = lsh [12-qubit unsolved register] | 100 (800) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 20.0 [20, 20] of 20 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 14; 0 |
| 2x2 | $g^2=2$, $m=0.375$ | $B=1$ | twelve = spinnet = lsh [12-qubit unsolved register] | 10000 (80000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 20.0 [20, 20] of 20 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 14; 0 |
| 2x2 | $g^2=2$, $m=0.375$ | $B=1$ | twelve = spinnet = lsh [12-qubit unsolved register] | 100000 (800000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 20.0 [20, 20] of 20 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 14; 0 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=0$ | twelve | 100 (3200) | $4.06\cdot10^{-3}$ [$3.60\cdot10^{-3}$, $4.80\cdot10^{-3}$] | 155.0 [147, 165] of 677 | 0.999434 (0.999321) | 0.956 [0.930, 0.988] | 86; 13 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=0$ | spinnet = lsh [24-qubit unsolved register] | 100 (3200) | $4.25\cdot10^{-3}$ [$3.86\cdot10^{-3}$, $4.69\cdot10^{-3}$] | 145.8 [139, 149] of 677 | 0.999412 (0.999304) | 0.956 [0.930, 0.988] | 86; 3 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=0$ | twelve | 10000 (320000) | $4.89\cdot10^{-5}$ [$2.92\cdot10^{-5}$, $6.62\cdot10^{-5}$] | 493.8 [484, 499] of 677 | 0.999993 (0.999990) | 1.000 [1.000, 1.000] | 86; 75 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=0$ | spinnet = lsh [24-qubit unsolved register] | 10000 (320000) | $5.16\cdot10^{-5}$ [$3.18\cdot10^{-5}$, $6.72\cdot10^{-5}$] | 463.8 [457, 473] of 677 | 0.999993 (0.999990) | 1.000 [1.000, 1.000] | 86; 55 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=0$ | twelve | 100000 (3200000) | $4.17\cdot10^{-6}$ [$2.81\cdot10^{-6}$, $6.04\cdot10^{-6}$] | 606.8 [603, 611] of 677 | 0.999999 (0.999999) | 1.000 [1.000, 1.000] | 86; 153 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=0$ | spinnet = lsh [24-qubit unsolved register] | 100000 (3200000) | $4.27\cdot10^{-6}$ [$2.88\cdot10^{-6}$, $6.19\cdot10^{-6}$] | 589.8 [587, 592] of 677 | 0.999999 (0.999999) | 1.000 [1.000, 1.000] | 86; 134 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=1$ | twelve | 100 (1200) | $2.78\cdot10^{-2}$ [$2.24\cdot10^{-2}$, $3.26\cdot10^{-2}$] | 93.4 [81, 105] of 426 | 0.993198 (0.991559) | 0.688 [0.684, 0.705] | 95; 4 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=1$ | spinnet = lsh [24-qubit unsolved register] | 100 (1200) | $2.80\cdot10^{-2}$ [$2.24\cdot10^{-2}$, $3.29\cdot10^{-2}$] | 89.2 [80, 98] of 426 | 0.993183 (0.991520) | 0.688 [0.684, 0.705] | 95; 0 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=1$ | twelve | 10000 (120000) | $3.08\cdot10^{-4}$ [$2.06\cdot10^{-4}$, $5.76\cdot10^{-4}$] | 334.0 [331, 343] of 426 | 0.999952 (0.999910) | 0.998 [0.989, 1.000] | 95; 38 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=1$ | spinnet = lsh [24-qubit unsolved register] | 10000 (120000) | $3.20\cdot10^{-4}$ [$2.09\cdot10^{-4}$, $5.87\cdot10^{-4}$] | 313.6 [309, 318] of 426 | 0.999951 (0.999908) | 0.998 [0.989, 1.000] | 95; 23 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=1$ | twelve | 100000 (1200000) | $5.74\cdot10^{-5}$ [$3.98\cdot10^{-5}$, $8.78\cdot10^{-5}$] | 400.2 [392, 408] of 426 | 0.999991 (0.999987) | 1.000 [1.000, 1.000] | 95; 70 |
| 2x3 | $g^2=4$, $m=0.75$ | $B=1$ | spinnet = lsh [24-qubit unsolved register] | 100000 (1200000) | $5.82\cdot10^{-5}$ [$4.20\cdot10^{-5}$, $8.88\cdot10^{-5}$] | 385.2 [379, 390] of 426 | 0.999991 (0.999986) | 1.000 [1.000, 1.000] | 95; 54 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=0$ | twelve | 100 (3200) | $1.51\cdot10^{-2}$ [$1.35\cdot10^{-2}$, $1.70\cdot10^{-2}$] | 387.4 [379, 393] of 677 | 0.996571 (0.996098) | 0.828 [0.822, 0.837] | 326; 4 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=0$ | spinnet = lsh [24-qubit unsolved register] | 100 (3200) | $1.67\cdot10^{-2}$ [$1.48\cdot10^{-2}$, $1.97\cdot10^{-2}$] | 351.2 [347, 355] of 677 | 0.996234 (0.995538) | 0.810 [0.798, 0.819] | 326; 1 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=0$ | twelve | 10000 (320000) | $2.13\cdot10^{-5}$ [$6.32\cdot10^{-6}$, $4.41\cdot10^{-5}$] | 668.4 [667, 671] of 677 | 0.999995 (0.999990) | 1.000 [1.000, 1.000] | 326; 15 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=0$ | spinnet = lsh [24-qubit unsolved register] | 10000 (320000) | $2.30\cdot10^{-5}$ [$9.63\cdot10^{-6}$, $4.51\cdot10^{-5}$] | 662.4 [660, 665] of 677 | 0.999995 (0.999989) | 1.000 [1.000, 1.000] | 326; 13 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=0$ | twelve | 100000 (3200000) | $6.29\cdot10^{-6}$ [$6.29\cdot10^{-6}$, $6.31\cdot10^{-6}$] | 672.8 [672, 673] of 677 | 0.999998 (0.999998) | 1.000 [1.000, 1.000] | 326; 17 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=0$ | spinnet = lsh [24-qubit unsolved register] | 100000 (3200000) | $6.60\cdot10^{-6}$ [$6.29\cdot10^{-6}$, $7.17\cdot10^{-6}$] | 671.8 [671, 673] of 677 | 0.999998 (0.999998) | 1.000 [1.000, 1.000] | 326; 17 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=1$ | twelve | 100 (1200) | $6.51\cdot10^{-2}$ [$5.57\cdot10^{-2}$, $7.33\cdot10^{-2}$] | 244.6 [231, 254] of 426 | 0.979496 (0.973520) | 0.738 [0.704, 0.754] | 240; 7 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=1$ | spinnet = lsh [24-qubit unsolved register] | 100 (1200) | $6.91\cdot10^{-2}$ [$5.97\cdot10^{-2}$, $7.81\cdot10^{-2}$] | 221.2 [215, 226] of 426 | 0.978616 (0.972783) | 0.713 [0.675, 0.729] | 240; 2 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=1$ | twelve | 10000 (120000) | $3.16\cdot10^{-4}$ [$7.81\cdot10^{-6}$, $6.14\cdot10^{-4}$] | 422.2 [420, 425] of 426 | 0.999929 (0.999857) | 0.996 [0.992, 1.000] | 240; 9 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=1$ | spinnet = lsh [24-qubit unsolved register] | 10000 (120000) | $3.23\cdot10^{-4}$ [$7.98\cdot10^{-6}$, $6.21\cdot10^{-4}$] | 418.0 [415, 423] of 426 | 0.999928 (0.999856) | 0.996 [0.992, 1.000] | 240; 8 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=1$ | twelve | 100000 (1200000) | $<10^{-12}$ [$<10^{-12}$, $<10^{-12}$] | 426.0 [426, 426] of 426 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 240; 9 |
| 2x3 | $g^2=2$, $m=0.375$ | $B=1$ | spinnet = lsh [24-qubit unsolved register] | 100000 (1200000) | $1.40\cdot10^{-7}$ [$4.26\cdot10^{-9}$, $1.74\cdot10^{-7}$] | 424.6 [424, 425] of 426 | 1.000000 (1.000000) | 1.000 [1.000, 1.000] | 240; 9 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=0$ | twelve | 100 (4400) | $3.06\cdot10^{-2}$ [$2.55\cdot10^{-2}$, $3.44\cdot10^{-2}$] | 268.0 [254, 281] of 12843 | 0.995635 (0.995229) | 0.687 [0.659, 0.718] | 305; 7 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=0$ | spinnet = lsh [36-qubit unsolved register] | 100 (4400) | $3.07\cdot10^{-2}$ [$2.55\cdot10^{-2}$, $3.44\cdot10^{-2}$] | 260.2 [247, 274] of 12843 | 0.995625 (0.995220) | 0.685 [0.656, 0.718] | 305; 2 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=0$ | twelve | 10000 (440000) | $6.72\cdot10^{-4}$ [$6.61\cdot10^{-4}$, $6.90\cdot10^{-4}$] | 1640.8 [1595, 1706] of 12843 | 0.999927 (0.999925) | 0.997 [0.997, 0.997] | 305; 273 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=0$ | spinnet = lsh [36-qubit unsolved register] | 10000 (440000) | $7.07\cdot10^{-4}$ [$6.86\cdot10^{-4}$, $7.40\cdot10^{-4}$] | 1476.0 [1432, 1517] of 12843 | 0.999924 (0.999920) | 0.997 [0.997, 0.997] | 305; 132 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=0$ | twelve | 100000 (4400000) | $1.15\cdot10^{-4}$ [$9.82\cdot10^{-5}$, $1.22\cdot10^{-4}$] | 3181.0 [3136, 3232] of 12843 | 0.999986 (0.999985) | 0.999 [0.997, 1.000] | 305; 1170 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=0$ | spinnet = lsh [36-qubit unsolved register] | 100000 (4400000) | $1.23\cdot10^{-4}$ [$1.08\cdot10^{-4}$, $1.30\cdot10^{-4}$] | 2818.8 [2789, 2834] of 12843 | 0.999986 (0.999985) | 0.999 [0.997, 1.000] | 305; 787 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=1$ | twelve | 100 (1600) | $1.24\cdot10^{-1}$ [$1.09\cdot10^{-1}$, $1.42\cdot10^{-1}$] | 153.6 [146, 167] of 8934 | 0.968188 (0.965886) | 0.283 [0.268, 0.302] | 470; 8 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=1$ | spinnet = lsh [36-qubit unsolved register] | 100 (1600) | $1.25\cdot10^{-1}$ [$1.09\cdot10^{-1}$, $1.43\cdot10^{-1}$] | 148.4 [143, 160] of 8934 | 0.968178 (0.965878) | 0.282 [0.266, 0.300] | 470; 3 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=1$ | twelve | 10000 (160000) | $4.63\cdot10^{-3}$ [$4.31\cdot10^{-3}$, $5.07\cdot10^{-3}$] | 1123.8 [1089, 1141] of 8934 | 0.999374 (0.999296) | 0.971 [0.964, 0.979] | 470; 108 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=1$ | spinnet = lsh [36-qubit unsolved register] | 10000 (160000) | $4.77\cdot10^{-3}$ [$4.45\cdot10^{-3}$, $5.19\cdot10^{-3}$] | 1023.8 [1003, 1043] of 8934 | 0.999356 (0.999281) | 0.969 [0.962, 0.977] | 470; 52 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=1$ | twelve | 100000 (1600000) | $8.32\cdot10^{-4}$ [$7.70\cdot10^{-4}$, $8.75\cdot10^{-4}$] | 2310.2 [2293, 2340] of 8934 | 0.999888 (0.999881) | 0.999 [0.998, 1.000] | 470; 501 |
| 2x4 | $g^2=4$, $m=0.75$ | $B=1$ | spinnet = lsh [36-qubit unsolved register] | 100000 (1600000) | $9.08\cdot10^{-4}$ [$8.52\cdot10^{-4}$, $9.60\cdot10^{-4}$] | 2051.4 [2021, 2071] of 8934 | 0.999878 (0.999870) | 0.997 [0.996, 0.998] | 470; 291 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=0$ | twelve | 100 (4400) | $1.26\cdot10^{-1}$ [$1.10\cdot10^{-1}$, $1.37\cdot10^{-1}$] | 830.0 [812, 842] of 12843 | 0.967257 (0.963248) | 0.264 [0.262, 0.267] | 2696; 34 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=0$ | spinnet = lsh [36-qubit unsolved register] | 100 (4400) | $1.30\cdot10^{-1}$ [$1.14\cdot10^{-1}$, $1.41\cdot10^{-1}$] | 720.2 [713, 726] of 12843 | 0.966364 (0.962405) | 0.248 [0.244, 0.253] | 2696; 5 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=0$ | twelve | 10000 (440000) | $4.03\cdot10^{-3}$ [$3.79\cdot10^{-3}$, $4.27\cdot10^{-3}$] | 5561.8 [5485, 5607] of 12843 | 0.999265 (0.999210) | 0.940 [0.937, 0.944] | 2696; 613 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=0$ | spinnet = lsh [36-qubit unsolved register] | 10000 (440000) | $4.47\cdot10^{-3}$ [$4.18\cdot10^{-3}$, $4.74\cdot10^{-3}$] | 4715.6 [4677, 4759] of 12843 | 0.999197 (0.999138) | 0.936 [0.931, 0.940] | 2696; 186 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=0$ | twelve | 100000 (4400000) | $4.70\cdot10^{-4}$ [$4.49\cdot10^{-4}$, $4.96\cdot10^{-4}$] | 8917.8 [8895, 8940] of 12843 | 0.999925 (0.999919) | 0.998 [0.997, 0.999] | 2696; 1855 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=0$ | spinnet = lsh [36-qubit unsolved register] | 100000 (4400000) | $5.47\cdot10^{-4}$ [$5.30\cdot10^{-4}$, $5.75\cdot10^{-4}$] | 7907.8 [7874, 7934] of 12843 | 0.999915 (0.999909) | 0.998 [0.997, 0.999] | 2696; 1045 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=1$ | twelve | 100 (1600) | $3.78\cdot10^{-1}$ [$3.68\cdot10^{-1}$, $3.97\cdot10^{-1}$] | 463.6 [438, 495] of 8934 | 0.856796 (0.852322) | 0.145 [0.138, 0.152] | 2900; 12 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=1$ | spinnet = lsh [36-qubit unsolved register] | 100 (1600) | $3.82\cdot10^{-1}$ [$3.70\cdot10^{-1}$, $4.01\cdot10^{-1}$] | 416.2 [399, 443] of 8934 | 0.855958 (0.851584) | 0.136 [0.131, 0.144] | 2900; 4 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=1$ | twelve | 10000 (160000) | $1.70\cdot10^{-2}$ [$1.56\cdot10^{-2}$, $1.88\cdot10^{-2}$] | 4192.6 [4134, 4263] of 8934 | 0.996158 (0.995711) | 0.830 [0.826, 0.835] | 2900; 383 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=1$ | spinnet = lsh [36-qubit unsolved register] | 10000 (160000) | $1.84\cdot10^{-2}$ [$1.69\cdot10^{-2}$, $2.01\cdot10^{-2}$] | 3529.8 [3485, 3567] of 8934 | 0.995884 (0.995452) | 0.812 [0.809, 0.813] | 2900; 129 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=1$ | twelve | 100000 (1600000) | $4.17\cdot10^{-3}$ [$4.00\cdot10^{-3}$, $4.29\cdot10^{-3}$] | 6846.8 [6804, 6877] of 8934 | 0.998962 (0.998937) | 0.955 [0.953, 0.958] | 2900; 1059 |
| 2x4 | $g^2=2$, $m=0.375$ | $B=1$ | spinnet = lsh [36-qubit unsolved register] | 100000 (1600000) | $4.45\cdot10^{-3}$ [$4.32\cdot10^{-3}$, $4.55\cdot10^{-3}$] | 6009.4 [5979, 6046] of 8934 | 0.998900 (0.998881) | 0.952 [0.950, 0.955] | 2900; 552 |

[Figure 2](figures/error_vs_shots.pdf): error $E_R-E_0$ against shots per circuit, one panel per lattice and sector, both parameter points (solid: $g^2=4$, dashed: $g^2=2$), mean over seeds with the min–max band; `spinnet` (thick, pale) and `lsh` (thin) lie on top of each other because their subspaces are identical record by record (`lsh` = the unsolved 12/24/36-qubit register at 2x2, 2x3, 2x4). Values below $1\cdot10^{-13}$ are drawn at that height; the dotted lines are the two thresholds.

[Figure 3](figures/subspace_size_vs_shots.pdf): number of basis states in the sampled subspace against shots per circuit, same layout (`lsh` as in Figure 2); the grey dash-dotted line is the sector dimension.

#### T7c. `twelve` against the unit codecs (spinnet, lsh)

`spinnet` and `lsh` give the same subspace by construction in SKQD (the LSH circuits differ from the spin-network ones by a transcoder only, and the sampler uses the same code words); all three encodings give the same subspaces at 2x2, where every class has a single label; `twelve` differs at 2x3 and 2x4 because of its two-stage sampling (first the class, then a string inside the class), with a decoder that uses an overlap rule. Computed from the records: `spinnet` and `lsh` [12/24/36-qubit unsolved register by lattice] have equal `indices_sha256` in 540 of 540 records; at 2x2 all three are equal in 180 of 180 (cell, shots, seed) triples; zero rejected noiseless shots in 1620 records (rejected total 0); `variational_ok` in 1620 of 1620 records.

| lattice | g2 | sector | shots per circuit | error mean twelve | error mean spinnet (= lsh [12/24/36-qubit unsolved register]) | error ratio twelve / spinnet | size mean twelve | size mean spinnet (= lsh) | size ratio | subspaces equal (all seeds) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2x3 | 4.0 | $B=0$ | 100 | $4.06\cdot10^{-3}$ | $4.25\cdot10^{-3}$ | 0.95 | 155.0 | 145.8 | 1.063 | no |
| 2x3 | 4.0 | $B=0$ | 10000 | $4.89\cdot10^{-5}$ | $5.16\cdot10^{-5}$ | 0.95 | 493.8 | 463.8 | 1.065 | no |
| 2x3 | 4.0 | $B=0$ | 100000 | $4.17\cdot10^{-6}$ | $4.27\cdot10^{-6}$ | 0.98 | 606.8 | 589.8 | 1.029 | no |
| 2x3 | 4.0 | $B=1$ | 100 | $2.78\cdot10^{-2}$ | $2.80\cdot10^{-2}$ | 1.00 | 93.4 | 89.2 | 1.047 | no |
| 2x3 | 4.0 | $B=1$ | 10000 | $3.08\cdot10^{-4}$ | $3.20\cdot10^{-4}$ | 0.96 | 334.0 | 313.6 | 1.065 | no |
| 2x3 | 4.0 | $B=1$ | 100000 | $5.74\cdot10^{-5}$ | $5.82\cdot10^{-5}$ | 0.99 | 400.2 | 385.2 | 1.039 | no |
| 2x3 | 2.0 | $B=0$ | 100 | $1.51\cdot10^{-2}$ | $1.67\cdot10^{-2}$ | 0.91 | 387.4 | 351.2 | 1.103 | no |
| 2x3 | 2.0 | $B=0$ | 10000 | $2.13\cdot10^{-5}$ | $2.30\cdot10^{-5}$ | 0.93 | 668.4 | 662.4 | 1.009 | no |
| 2x3 | 2.0 | $B=0$ | 100000 | $6.29\cdot10^{-6}$ | $6.60\cdot10^{-6}$ | 0.95 | 672.8 | 671.8 | 1.001 | no |
| 2x3 | 2.0 | $B=1$ | 100 | $6.51\cdot10^{-2}$ | $6.91\cdot10^{-2}$ | 0.94 | 244.6 | 221.2 | 1.106 | no |
| 2x3 | 2.0 | $B=1$ | 10000 | $3.16\cdot10^{-4}$ | $3.23\cdot10^{-4}$ | 0.98 | 422.2 | 418.0 | 1.010 | no |
| 2x3 | 2.0 | $B=1$ | 100000 | $<10^{-12}$ | $1.40\cdot10^{-7}$ | n/a | 426.0 | 424.6 | 1.003 | no |
| 2x4 | 4.0 | $B=0$ | 100 | $3.06\cdot10^{-2}$ | $3.07\cdot10^{-2}$ | 1.00 | 268.0 | 260.2 | 1.030 | no |
| 2x4 | 4.0 | $B=0$ | 10000 | $6.72\cdot10^{-4}$ | $7.07\cdot10^{-4}$ | 0.95 | 1640.8 | 1476.0 | 1.112 | no |
| 2x4 | 4.0 | $B=0$ | 100000 | $1.15\cdot10^{-4}$ | $1.23\cdot10^{-4}$ | 0.94 | 3181.0 | 2818.8 | 1.128 | no |
| 2x4 | 4.0 | $B=1$ | 100 | $1.24\cdot10^{-1}$ | $1.25\cdot10^{-1}$ | 1.00 | 153.6 | 148.4 | 1.035 | no |
| 2x4 | 4.0 | $B=1$ | 10000 | $4.63\cdot10^{-3}$ | $4.77\cdot10^{-3}$ | 0.97 | 1123.8 | 1023.8 | 1.098 | no |
| 2x4 | 4.0 | $B=1$ | 100000 | $8.32\cdot10^{-4}$ | $9.08\cdot10^{-4}$ | 0.92 | 2310.2 | 2051.4 | 1.126 | no |
| 2x4 | 2.0 | $B=0$ | 100 | $1.26\cdot10^{-1}$ | $1.30\cdot10^{-1}$ | 0.97 | 830.0 | 720.2 | 1.152 | no |
| 2x4 | 2.0 | $B=0$ | 10000 | $4.03\cdot10^{-3}$ | $4.47\cdot10^{-3}$ | 0.90 | 5561.8 | 4715.6 | 1.179 | no |
| 2x4 | 2.0 | $B=0$ | 100000 | $4.70\cdot10^{-4}$ | $5.47\cdot10^{-4}$ | 0.86 | 8917.8 | 7907.8 | 1.128 | no |
| 2x4 | 2.0 | $B=1$ | 100 | $3.78\cdot10^{-1}$ | $3.82\cdot10^{-1}$ | 0.99 | 463.6 | 416.2 | 1.114 | no |
| 2x4 | 2.0 | $B=1$ | 10000 | $1.70\cdot10^{-2}$ | $1.84\cdot10^{-2}$ | 0.93 | 4192.6 | 3529.8 | 1.188 | no |
| 2x4 | 2.0 | $B=1$ | 100000 | $4.17\cdot10^{-3}$ | $4.45\cdot10^{-3}$ | 0.94 | 6846.8 | 6009.4 | 1.139 | no |

#### T7d. Certificates (what the numbers allow us to claim about $E_0$)

The Ritz value is always an upper bound of $E_0$ (`variational_ok`, Rayleigh–Ritz). The residual $r_H=\|(H-E_R)\psi_R\|$ is computed with the exact $H$; some exact eigenvalue lies within $r_H$ of $E_R$ (Weinstein). Only when $r_H<E_1-E_R$ (`gap_assumption_holds`, which uses the exact first excited energy $E_1$) is that eigenvalue $E_0$, so the interval $[E_R-r_H,E_R]$ (`weinstein`) is a certified bracket of $E_0$; **`weinstein` is quoted only where `gap_assumption_holds` is true.** `kato_temple_exact_E1` is the Kato–Temple bound with the exact $E_1$: **simulator only, it uses the exact $E_1$** (on a quantum device $E_1$ is not known). The second-Ritz-value variant is not a rigorous bound and is not reported (audit 004 N2).

| lattice | g2 | sector | encoding | records | variational_ok | gap_assumption_holds | weinstein contains E0 (among gap holds) | kato_temple_exact_E1 available (simulator only) | kato_temple_exact_E1 contains E0 (simulator only) | largest shots: records with a certified bound | largest shots: largest certified width r_H over those | gap E1-E0 of the sector |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2x2 | 4.0 | $B=0$ | twelve | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $1.76\cdot10^{-15}$ | $2.68$ |
| 2x2 | 4.0 | $B=0$ | spinnet | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $1.76\cdot10^{-15}$ | $2.68$ |
| 2x2 | 4.0 | $B=0$ | lsh [12-qubit unsolved register] | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $1.76\cdot10^{-15}$ | $2.68$ |
| 2x2 | 4.0 | $B=1$ | twelve | 45 | 45 | 39 | 39 | 45 | 45 | 5 of 5 | $1.34\cdot10^{-15}$ | $4.18\cdot10^{-2}$ |
| 2x2 | 4.0 | $B=1$ | spinnet | 45 | 45 | 39 | 39 | 45 | 45 | 5 of 5 | $1.34\cdot10^{-15}$ | $4.18\cdot10^{-2}$ |
| 2x2 | 4.0 | $B=1$ | lsh [12-qubit unsolved register] | 45 | 45 | 39 | 39 | 45 | 45 | 5 of 5 | $1.34\cdot10^{-15}$ | $4.18\cdot10^{-2}$ |
| 2x2 | 2.0 | $B=0$ | twelve | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $9.07\cdot10^{-16}$ | $1.50$ |
| 2x2 | 2.0 | $B=0$ | spinnet | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $9.07\cdot10^{-16}$ | $1.50$ |
| 2x2 | 2.0 | $B=0$ | lsh [12-qubit unsolved register] | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $9.07\cdot10^{-16}$ | $1.50$ |
| 2x2 | 2.0 | $B=1$ | twelve | 45 | 45 | 42 | 42 | 45 | 45 | 5 of 5 | $6.42\cdot10^{-16}$ | $1.44\cdot10^{-1}$ |
| 2x2 | 2.0 | $B=1$ | spinnet | 45 | 45 | 42 | 42 | 45 | 45 | 5 of 5 | $6.42\cdot10^{-16}$ | $1.44\cdot10^{-1}$ |
| 2x2 | 2.0 | $B=1$ | lsh [12-qubit unsolved register] | 45 | 45 | 42 | 42 | 45 | 45 | 5 of 5 | $6.42\cdot10^{-16}$ | $1.44\cdot10^{-1}$ |
| 2x3 | 4.0 | $B=0$ | twelve | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $6.84\cdot10^{-3}$ | $2.71$ |
| 2x3 | 4.0 | $B=0$ | spinnet | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $6.98\cdot10^{-3}$ | $2.71$ |
| 2x3 | 4.0 | $B=0$ | lsh [24-qubit unsolved register] | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $6.98\cdot10^{-3}$ | $2.71$ |
| 2x3 | 4.0 | $B=1$ | twelve | 45 | 45 | 7 | 7 | 31 | 31 | 5 of 5 | $2.41\cdot10^{-2}$ | $2.44\cdot10^{-2}$ |
| 2x3 | 4.0 | $B=1$ | spinnet | 45 | 45 | 7 | 7 | 31 | 31 | 5 of 5 | $2.41\cdot10^{-2}$ | $2.44\cdot10^{-2}$ |
| 2x3 | 4.0 | $B=1$ | lsh [24-qubit unsolved register] | 45 | 45 | 7 | 7 | 31 | 31 | 5 of 5 | $2.41\cdot10^{-2}$ | $2.44\cdot10^{-2}$ |
| 2x3 | 2.0 | $B=0$ | twelve | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $4.45\cdot10^{-3}$ | $1.50$ |
| 2x3 | 2.0 | $B=0$ | spinnet | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $5.07\cdot10^{-3}$ | $1.50$ |
| 2x3 | 2.0 | $B=0$ | lsh [24-qubit unsolved register] | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $5.07\cdot10^{-3}$ | $1.50$ |
| 2x3 | 2.0 | $B=1$ | twelve | 45 | 45 | 22 | 22 | 35 | 35 | 5 of 5 | $3.01\cdot10^{-15}$ | $1.14\cdot10^{-1}$ |
| 2x3 | 2.0 | $B=1$ | spinnet | 45 | 45 | 21 | 21 | 35 | 35 | 5 of 5 | $1.01\cdot10^{-3}$ | $1.14\cdot10^{-1}$ |
| 2x3 | 2.0 | $B=1$ | lsh [24-qubit unsolved register] | 45 | 45 | 21 | 21 | 35 | 35 | 5 of 5 | $1.01\cdot10^{-3}$ | $1.14\cdot10^{-1}$ |
| 2x4 | 4.0 | $B=0$ | twelve | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $3.43\cdot10^{-2}$ | $2.72$ |
| 2x4 | 4.0 | $B=0$ | spinnet | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $3.56\cdot10^{-2}$ | $2.72$ |
| 2x4 | 4.0 | $B=0$ | lsh [36-qubit unsolved register] | 45 | 45 | 45 | 45 | 45 | 45 | 5 of 5 | $3.56\cdot10^{-2}$ | $2.72$ |
| 2x4 | 4.0 | $B=1$ | twelve | 45 | 45 | 0 | 0 | 15 | 15 | 0 of 5 | none | $6.03\cdot10^{-3}$ |
| 2x4 | 4.0 | $B=1$ | spinnet | 45 | 45 | 0 | 0 | 15 | 15 | 0 of 5 | none | $6.03\cdot10^{-3}$ |
| 2x4 | 4.0 | $B=1$ | lsh [36-qubit unsolved register] | 45 | 45 | 0 | 0 | 15 | 15 | 0 of 5 | none | $6.03\cdot10^{-3}$ |
| 2x4 | 2.0 | $B=0$ | twelve | 45 | 45 | 40 | 40 | 45 | 45 | 5 of 5 | $5.77\cdot10^{-2}$ | $1.50$ |
| 2x4 | 2.0 | $B=0$ | spinnet | 45 | 45 | 40 | 40 | 45 | 45 | 5 of 5 | $6.30\cdot10^{-2}$ | $1.50$ |
| 2x4 | 2.0 | $B=0$ | lsh [36-qubit unsolved register] | 45 | 45 | 40 | 40 | 45 | 45 | 5 of 5 | $6.30\cdot10^{-2}$ | $1.50$ |
| 2x4 | 2.0 | $B=1$ | twelve | 45 | 45 | 0 | 0 | 20 | 20 | 0 of 5 | none | $5.41\cdot10^{-2}$ |
| 2x4 | 2.0 | $B=1$ | spinnet | 45 | 45 | 0 | 0 | 20 | 20 | 0 of 5 | none | $5.41\cdot10^{-2}$ |
| 2x4 | 2.0 | $B=1$ | lsh [36-qubit unsolved register] | 45 | 45 | 0 | 0 | 20 | 20 | 0 of 5 | none | $5.41\cdot10^{-2}$ |

**Cells with no certified lower bound on $E_0$ at any shot value in this grid** (`gap_assumption_holds` false in every record of the cell, all encodings, shots and seeds; `weinstein` may not be quoted there): 2x4, $B=1$, $g^2=4$ (all 135 records); 2x4, $B=1$, $g^2=2$ (all 135 records).

**2x4, $B=1$ has no certified lower bound on $E_0$ anywhere in this grid** (both parameter points, every encoding, shots and seed: `gap_assumption_holds` is true in 0 of 270 records). The sampled-subspace energy there is still a valid upper bound (`variational_ok`).

In 237 of 1620 records `kato_temple_exact_E1` is empty: the Ritz value $E_R$ is not below the exact first excited energy $E_1$, so the subspace is not yet good enough for any certificate there.

**Spectral gaps** ($E_1-E_0$ of each sector at each point, from `models/ks_references.json`; lattice units):

| lattice | g2 | m | sector | E0 | E1 | gap E1-E0 |
|---|---|---|---|---|---|---|
| 2x2 | 4.0 | 0.75 | $B=0$ | -3.6408 | -0.9622 | $2.68$ |
| 2x2 | 4.0 | 0.75 | $B=1$ | -1.8616 | -1.8197 | $4.18\cdot10^{-2}$ |
| 2x2 | 2.0 | 0.375 | $B=0$ | -2.6712 | -1.1667 | $1.50$ |
| 2x2 | 2.0 | 0.375 | $B=1$ | -1.4980 | -1.3537 | $1.44\cdot10^{-1}$ |
| 2x3 | 4.0 | 0.75 | $B=0$ | -5.6026 | -2.8886 | $2.71$ |
| 2x3 | 4.0 | 0.75 | $B=1$ | -3.8261 | -3.8017 | $2.44\cdot10^{-2}$ |
| 2x3 | 2.0 | 0.375 | $B=0$ | -4.2216 | -2.7236 | $1.50$ |
| 2x3 | 2.0 | 0.375 | $B=1$ | -3.0866 | -2.9730 | $1.14\cdot10^{-1}$ |
| 2x4 | 4.0 | 0.75 | $B=0$ | -7.5652 | -4.8436 | $2.72$ |
| 2x4 | 4.0 | 0.75 | $B=1$ | -5.7802 | -5.7741 | $6.03\cdot10^{-3}$ |
| 2x4 | 2.0 | 0.375 | $B=0$ | -5.7802 | -4.2774 | $1.50$ |
| 2x4 | 2.0 | 0.375 | $B=1$ | -4.6243 | -4.5701 | $5.41\cdot10^{-2}$ |

Absolute thresholds against the gap: threshold $1\cdot10^{-2}$ exceeds the gap in 2x4 $g^2=4$ $B=1$ ($6.03\cdot10^{-3}$). In those cells an error below the threshold does not show that the ground state is resolved from the first excited state.

Why no certificate there: the Weinstein bracket certifies $E_0$ only if $r_H<E_1-E_R$, so it needs a residual below the gap. In 2x4 $g^2=4$ $B=1$ the gap is $6.03\cdot10^{-3}$ and the smallest $r_H$ of any record is $7.93\cdot10^{-2}$; in 2x4 $g^2=2$ $B=1$ the gap is $5.41\cdot10^{-2}$ and the smallest $r_H$ of any record is $1.32\cdot10^{-1}$. 

The 237 records with an empty `kato_temple_exact_E1` ($E_R\ge E_1$) lie in 4 cells only: 2x3 $g^2=2$ $B=1$ (30 records, gap $1.14\cdot10^{-1}$); 2x3 $g^2=4$ $B=1$ (42 records, gap $2.44\cdot10^{-2}$); 2x4 $g^2=2$ $B=1$ (75 records, gap $5.41\cdot10^{-2}$); 2x4 $g^2=4$ $B=1$ (90 records, gap $6.03\cdot10^{-3}$). All of them are $B=1$ cells; every $B=1$ gap (at most $1.44\cdot10^{-1}$) is smaller than every $B=0$ gap (at least $1.50$). The Kato–Temple bracket needs $E_R<E_1$, and a subspace that is still short of the ground state can have $E_R-E_0$ larger than the gap; so the condition is the gap relative to the subspace error (tracked by $r_H$), not the gap alone: a cell with a smaller gap can have no empty record if its subspace converges quickly enough.


### T8. The compression loop and variant `m7`

A **compression loop** (METHODS §14, after Gu, Kemeny, Yelin, Lukin, arXiv:2610.22367) searched for cheaper circuits for the terms that carry most of the CX: a *proposer* (an agent) writes circuit programs; a deterministic *evaluator* decides whether a program is exact (error $\le10^{-10}$ on the local basis states at three angles, and, in the full mode that fills the archive, on the pattern-complete cover of every lattice term it is embedded in) and scores it by the key (CX, $T(10^{-6})$, depth, wires), lexicographically; every program is archived with its evaluation (`compress/archive/<task>/entries/*.json`, summarised in `results/compress/<task>.json`). The first entry of every task, `r00-seed-000`, is its *seed program*: it re-emits the production circuit (`ctx.baseline()`) unchanged and is the starting point and the positive control of the loop. Four tasks: `twelve-hop` (the 7-qubit hopping core of the 12-qubit encoding, three values of $\eta$), `spinnet-hop` (the 21 spin-network hopping circuits of the three lattices), `lsh-transcoder` (the corner and interior site maps of the LSH transcoder) and `lsh-diag` (the LSH diagonal term without the transcoder). The variant `m7` takes the best valid entry of each task for the circuits it is cheaper for; the plaquette is that of `compressed`.

Per task (rounds, families, stop reasons from `loop.json`; keys are those of the evaluator, summed over the cases of the task for `spinnet-hop`, `lsh-transcoder`, `lsh-diag` and maximised over $\eta$ for `twelve-hop`):

| task | encoding | entries | valid | invalid | rounds | families | stop reason | proposer runs | seed CX | best CX | best key (CX / T(1e-6) / depth / wires) | best entry | adopted by m7 (entry) | adopted key | adopted program sha256 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve-hop | twelve | 18 | 18 | 0 | 5 | F1, F2, F3, F4 | b: round maximum reached | 18 | 544 | 76 | 76 / 1048 / 116 / 8 | r05-F1-005 | r05-F1-005 | 76 / 1048 / 116 / 8 | 60835240dfd255e942f9830ddf038319d5bb0ced1e99c1f9f9f2ab96af5bc04b |
| spinnet-hop | spinnet | 20 | 20 | 0 | 5 | F1, F2, F3, F4 | b: round maximum reached | 21 | 5596 | 843 | 843 / 21344 / 92 / 11 | r05-F4-005 | r05-F4-005 | 843 / 21344 / 92 / 11 | 1cefbee4d56305d219aaf8e1deb2b689f79b61601f961c2002ea6ea85ff47edc |
| lsh-transcoder | lsh | 7 | 7 | 0 | 3 | F1, F2 | b: round maximum reached | 7 | 29 | 22 | 22 / 16 / 22 / 6 | r02-F1-002 | r02-F1-002 | 22 / 16 / 22 / 6 | c712495adae264b6eda7db8572d9d3709b604ca2777604aee2942d92b2b8d5b1 |
| lsh-diag | lsh | 3 | 3 | 0 | 2 | F1 | b: round maximum reached | 3 | 504 | 2 | 2 / 2294 / 3 / 36 | r02-F1-002 | r02-F1-002 | 2 / 2294 / 3 / 36 | 100d50a320de4fe97c456c4d326d44629184fa896353545b668934f341e575c6 |

Best valid key by round (every round of the archive; `tables/T8_loop_rounds.csv`):

| task | round | entries | valid | invalid | families with an entry | families of the task with no entry | best valid key of the round | best valid key so far | best CX so far |
|---|---|---|---|---|---|---|---|---|---|
| twelve-hop | 0 | 1 | 1 | 0 | seed | n/a | 544 / 1932 / 975 / 12 | 544 / 1932 / 975 / 12 | 544 |
| twelve-hop | 1 | 4 | 4 | 0 | F1, F2, F3, F4 | none | 134 / 1128 / 183 / 10 | 134 / 1128 / 183 / 10 | 134 |
| twelve-hop | 2 | 4 | 4 | 0 | F1, F2, F3, F4 | none | 102 / 1112 / 156 / 10 | 102 / 1112 / 156 / 10 | 102 |
| twelve-hop | 3 | 4 | 4 | 0 | F1, F2, F3, F4 | none | 82 / 1054 / 150 / 8 | 82 / 1054 / 150 / 8 | 82 |
| twelve-hop | 4 | 4 | 4 | 0 | F1, F2, F3, F4 | none | 76 / 1052 / 138 / 8 | 76 / 1052 / 138 / 8 | 76 |
| twelve-hop | 5 | 1 | 1 | 0 | F1 | F2, F3, F4 | 76 / 1048 / 116 / 8 | 76 / 1048 / 116 / 8 | 76 |
| spinnet-hop | 0 | 1 | 1 | 0 | seed | n/a | 5596 / 209760 / 8412 / 9 | 5596 / 209760 / 8412 / 9 | 5596 |
| spinnet-hop | 1 | 4 | 4 | 0 | F1, F2, F3, F4 | none | 902 / 21680 / 202 / 11 | 902 / 21680 / 202 / 11 | 902 |
| spinnet-hop | 2 | 4 | 4 | 0 | F1, F2, F3, F4 | none | 872 / 21712 / 164 / 11 | 872 / 21712 / 164 / 11 | 872 |
| spinnet-hop | 3 | 4 | 4 | 0 | F1, F2, F3, F4 | none | 843 / 21716 / 177 / 11 | 843 / 21716 / 177 / 11 | 843 |
| spinnet-hop | 4 | 4 | 4 | 0 | F1, F2, F3, F4 | none | 843 / 21632 / 111 / 11 | 843 / 21632 / 111 / 11 | 843 |
| spinnet-hop | 5 | 3 | 3 | 0 | F1, F3, F4 | F2 | 843 / 21344 / 92 / 11 | 843 / 21344 / 92 / 11 | 843 |
| lsh-transcoder | 0 | 1 | 1 | 0 | seed | n/a | 29 / 27 / 33 / 6 | 29 / 27 / 33 / 6 | 29 |
| lsh-transcoder | 1 | 2 | 2 | 0 | F1, F2 | none | 23 / 16 / 24 / 6 | 23 / 16 / 24 / 6 | 23 |
| lsh-transcoder | 2 | 2 | 2 | 0 | F1, F2 | none | 22 / 16 / 22 / 6 | 22 / 16 / 22 / 6 | 22 |
| lsh-transcoder | 3 | 2 | 2 | 0 | F1, F2 | none | 22 / 16 / 22 / 6 | 22 / 16 / 22 / 6 | 22 |
| lsh-diag | 0 | 1 | 1 | 0 | seed | n/a | 504 / 5220 / 84 / 36 | 504 / 5220 / 84 / 36 | 504 |
| lsh-diag | 1 | 1 | 1 | 0 | F1 | none | 2 / 2310 / 3 / 36 | 2 / 2310 / 3 / 36 | 2 |
| lsh-diag | 2 | 1 | 1 | 0 | F1 | none | 2 / 2294 / 3 / 36 | 2 / 2294 / 3 / 36 | 2 |

**What the improvements consist of.** For each task, the valid entries that lowered the running best key, in order, with the `SUMMARY` line of the program (the full `SUMMARY` and `DISCOVERY` lines of every entry are in `tables/T8_loop_entries.csv`):

- `twelve-hop`: `r00-seed-000` (seed, parent None): 544 / 1932 / 975 / 12; `r01-F1-001` (F1, parent None): 142 / 930 / 257 / 10 (from 544 CX); `r01-F2-001` (F2, parent 000): 134 / 1128 / 183 / 10 (from 142 CX); `r02-F1-002` (F1, parent 001): 128 / 910 / 220 / 10 (from 134 CX); `r02-F2-002` (F2, parent 001): 104 / 1110 / 195 / 9 (from 128 CX); `r02-F4-002` (F4, parent 001): 102 / 1112 / 156 / 10 (from 104 CX); `r03-F1-003` (F1, parent 002): 82 / 1054 / 150 / 8 (from 102 CX); `r04-F1-004` (F1, parent 003): 76 / 1052 / 138 / 8 (from 82 CX); `r05-F1-005` (F1, parent 004): 76 / 1048 / 116 / 8 (from 76 CX).
  - `r01-F1-001`: F1 endframe-givens: Toffoli/CX end frame P (41 CX) + CZ/CCZ landing fixes + ch(j,mp) and flagged H(x0) put all 13 bright/center pairs on one pivot (qj); core = H-conjugated parity-network Rz multiplexer over 2 flag ancillas; eta handled by p(+-arg eta) on x0,x1
  - `r01-F2-001`: spin1-diag: a 9-CX linear tau-frame splits the 80 codes into 8 hop-invariant blocks; a Toffoli frame + CZ/CS sign fix + one CH put all 12 weak 3-chains on one pair (m=m'=0, target qj) -> one 3-control Gray-code Rx(theta); the strong 6-chain gets a CH/rccx frame and one 3-control Rx(2 theta)
  - `r02-F1-002`: F1 endframe-givens, trimmed: the two Toffolis of P sharing controls (x0, qj) become one fanned-out Toffoli + cx, and the three landing sign fixes collapse to one relative-phase CCZ(!x1, y1, qmp) (4 CX) because every j0 code has qmp = 0 after P; same pivot (qj), same flags and Rz multiplexer as 001
  - `r02-F2-002`: spin1-diag with phase-solved rccx frames: same tau-block datapath as 001, but the tau frame takes 7 CX (same linear map), every Toffoli of the weak frame (incl. the old A1 offset flag) is an rccx whose relative phases are cancelled by free S/Z gates placed inside the frame (Z4 linear solve) plus 3 CX of CZ/CS, and the Y1 restore commutes out of the core
  - `r02-F4-002`: F2-style spin1 block frame rebuilt with a 7-CX relay tau and a new all-rccx weak frame (3 CX + 5 rccx + 2 CZ, found by Z8 syndrome search) that lands all 12 weak 3-chains on (qj, target m) with one 3-control Gray-code Rx(theta); strong pair unchanged (rccx flag + 3-control Rx(2 theta)); eta as a p(-+arg eta) frame on x0, x1
  - `r03-F1-003`: F1 endframe-givens with a Z/8-phase-solved rccx end frame: all five Toffolis of P become rccx (first four complex-conjugated) and the 002 landing sign fixes (relative CCZ + CZ, 5 CX) are dropped; their phases and the rccx relative phases are absorbed by S/Z gates inside P (Z/8 linear solve, one free sign per chain taken up by the multiplexer) plus one CS(y1,qmp); core = flag-free 16-term Rz multiplexer on (x0,x1,y0,…
  - `r04-F1-004`: F1 endframe-givens, 003 with a free CS and an exact multiplexer cycle: cx(qmp->y1) of P is commuted behind tof(!qmp&qj->y0) and cx(y0->y1) so it acts on the final (y1, qmp), where two T-type (odd Z/8) phases around it supply the i^(y1 qmp) term and the CS(y1,qmp) of 003 (2 CX per side) is dropped; same 5-rccx P, an flag and two ch; 16-term Rz multiplexer on (x0,x1,y0,qmp,qm,an) toured by an exact Held-Karp cycle (20…
  - `r05-F1-005`: F1 endframe-givens, 004 re-lowered with exact rewrites: the two x0 Toffolis of P swap order (tof(qmp,y1->x0) first) so the Z/8 frame solve can put an Sdg between the last rccx and ch(an,x0), where their H gates and the rccx's last T / the ch's first T cancel (-2 T per side); negated rccx controls folded into T signs (no X gates); free diagonal gates at the multiplexer boundary dropped; Z/8 diagonal runs merged and t…
  - DISCOVERY lines of the adopted entry `r05-F1-005`: (1) A free S/Sdg frame phase between an rccx and a following controlled-H on the same target lets H.H and T.Tdg cancel, so rccx + CH cost 1 T fewer than apart (over all 1-qubit Clifford+T words up to T-count 5 this 1-T merged form is the floor; an odd phase there costs 4 instead); with tof(qmp,y1->x0) before tof(!y0,qj->x0) the frame solve reaches it at no CX cost. (2) The frame phase between the two x0 Toffolis must be S-type (never 0 or Z) in all 1024 rccx/rccx-conjugate orientations, both orders and any chain signs, so those two rccx cannot share their H gates; the 2 odd (T) frame phases per side stay (no weight-1 odd solution in the 004 or the all-rccx orientation). (3) Negating an rccx control costs no gate (X on c2 swaps the signs of the two middle T; X on c1 swaps the last two and adds a Z on the target); 13k random topological reorders of P's ops gave no schedule below 116, and moving cx(qm->y0) before tof(!qmp,qj->y0) (to run tof->y0 and tof->qm in parallel) makes the Z/8 system unsolvable.
- `spinnet-hop`: `r00-seed-000` (seed, parent None): 5596 / 209760 / 8412 / 9; `r01-F1-001` (F1, parent 000): 974 / 23134 / 167 / 11 (from 5596 CX); `r01-F2-001` (F2, parent 000): 902 / 21680 / 202 / 11 (from 974 CX); `r02-F1-002` (F1, parent 001): 890 / 21672 / 163 / 11 (from 902 CX); `r02-F4-002` (F4, parent 001): 872 / 21712 / 164 / 11 (from 890 CX); `r03-F1-003` (F1, parent 002): 845 / 21672 / 164 / 11 (from 872 CX); `r03-F3-003` (F3, parent 002): 843 / 21716 / 177 / 11 (from 845 CX); `r04-F1-004` (F1, parent 003): 843 / 21672 / 161 / 11 (from 843 CX); `r04-F2-004` (F2, parent 003): 843 / 21632 / 199 / 11 (from 843 CX); `r04-F4-004` (F4, parent 003): 843 / 21632 / 111 / 11 (from 843 CX); `r05-F1-005` (F1, parent 004): 843 / 21384 / 118 / 11 (from 843 CX); `r05-F3-005` (F3, parent 004): 843 / 21360 / 104 / 11 (from 843 CX); `r05-F4-005` (F4, parent 004): 843 / 21344 / 92 / 11 (from 843 CX).
  - `r01-F1-001`: vertex frame W (flag-controlled intertwiner Ry, P/M parities by CX, V'=CX.CH, CZ(P0,bx), real Margolus Toffoli(P0,M0->by)) maps every bright pair onto an L-flip; R = H_L . sparse Walsh phase polynomial (OMP/IRLS fit, 2-opt parity walk) . H_L; per-case variant search of sign fixes, Toffoli orientation, CH tail, k=3 flips and clean flag ancillas.
  - `r01-F2-001`: class-mux frame: class bits (L' = L xor q_x, M = q_x xor q_y in place, clean flag f = o1 and o2 at every 3-valent end) steer a theta-free frame W (intertwiner C2Ry(f,L), Bell CX.CH, one class-controlled real Margolus on (not L', not M), CZ + second CH only at 3-valent ends) that makes every bright pair a flip of L; R = H_L . sparse Walsh phase polynomial (IRLS supports chosen by parity-walk cost, greedy CX basis cha…
  - `r02-F1-002`: vertex frame W (clean, literal or dirty-XOR flag Margolus per 3-valent end, flag-controlled intertwiner Ry, one in-place q-parity shared by P = L xor q and M = q_x xor q_y, V = CX.CH, CZ(P,v), real Margolus on (L, M), CH tail) maps every bright pair onto an L-flip; R = H_L . Walsh phase polynomial (sparse fit + support local search, Held-Karp parity walk) . H_L; per-case frame options from an offline search are veri…
  - `r02-F4-002`: walsh-mux with a phase-polynomial vertex sign: per link the class frame (L' = L xor q, M = q_x xor q_y, Bell CX.CH, real Margolus on (not L', not M), CZ + CH tail at 3-valent ends, clean-flag C2Ry intertwiner) aligns every bright pair on L'; at an intertwiner-free 3-valent pivot end the recoupling sign (-1)^(L o1 o2) becomes T/Tdg phases on the four parities that the CX path L -> L' visits anyway (no flag), further …
  - `r03-F1-003`: vertex frame W of 002 (flag Margolus, flag-controlled intertwiner Ry, shared q-parity, CX.CH, CZ, real Margolus, CH tail; at an intertwiner-free 3-valent end no flag and an L-parity path L -> L^o1 -> L^o2 -> L^o1^o2) plus free Z/8 frame phases solved by Howell form over the wire-time functions of W on the frame image: symmetric S/T phase sets re-sign the pivot diagonal (recoupling sign as T phases) and output-side p…
  - `r03-F3-003`: canon-gadget v3: the round-2 class frame (flags, Clebsch C2Ry, statics, Bell CX.CH, real Margolus, CZ.CH tail) widened by L paths through o1, o2, o1^o2 (flagless intertwiner-free ends), M accumulated on the L-end parity wire, JW CZ(j, L) options and free flag polarities; Z/8 phases on every classical wire-time of W and W^dag are solved as ONE mod-8 linear system on the exact circuit matrix, which rephases the genera…
  - `r04-F1-004`: frame W of 003 (flag Margolus, flag-controlled intertwiner Ry, shared q-parity, CX.CH, CZ, real Margolus, CH tail; flagless 4-parity L path at intertwiner-free 3-valent ends; Z/8 symmetric phases re-sign the pivot diagonal) with a doubly open Walsh parity walk: the walk may start at any mask s and stop at any mask e of the absorbable stray space E (4 L (s.y) and 4 L (e.y) in the Z/8 span of the frame's wire-time fun…
  - `r04-F2-004`: class-mux frame of 003 (L' = L xor q, M = q_x xor q_y, now optionally accumulated on the L-end parity wire, flags at intertwiner ends, C2Ry(f,L), Bell CX.CH, real Margolus, CZ + CH tail, path mode at intertwiner-free 3-valent ends) with the parity walk open at both ends (start and end masks from the Z/8-absorbable stray space), the generator re-signed by any reachable per-component sign pattern (Smith form over Z/8 …
  - `r04-F4-004`: walsh-mux of 003 (class frames, Y-frame Ry chains) with the free Z/8 phases of the frame solved as one linear system per frame: every classical wire-time of W is a Z/8 phase generator; its sign-valid part is a sign group of the generator (dim 4-6) that replaces the hand-made pi/4 path phases, Z gauges and free signs, and the masks r with 4 L.r in the module are absorbable walk ends, so R = H_L . open parity walk fro…
  - `r05-F1-005`: the 843-CX plan of 004 (frame W: flag Margolus, flag-controlled intertwiner Ry, shared q-parity, CX.CH, CZ, real Margolus, CH tail; Z/8 symmetric phases; R = H_L . doubly open Walsh parity walk . H_L with start and end in the absorbable stray space E; verified per-case hints, general fallback) emitted through exact CX-neutral rewrites: Clebsch rotations rz(m pi/12), m = +-2, +-4 mod 12, as rz((m-3) pi/12) . T (cheap…
  - `r05-F3-005`: canon-gadget v5: the 843-CX frame + open-walk plans of 004 (roles recipe, sparse exact search, verified hints) followed by an exact, angle-independent post-pass on the lowered gate list: phase folding over path variables in which the theta-free Clebsch Givens rotations rz(+-pi/6) (62 T) are shifted by pi/4 into the odd pi/12 class (58 T) with one T^-1 on the same parity (-3 T on each of the 96 Givens rotations, 2164…
  - `r05-F4-005`: walsh-mux of 004 (same class frames, Z/8 frame phases, Walsh supports, rotation angles, 843 CX) with angle-independent T and depth layers: each Clebsch rz(+-pi/6) is emitted as rz(-+pi/12) . T^(+-1) (pi/12 class, 59 instead of 62 T, -288 T, idea relayed from r05-F3), the real Margolus as S_t . rccx(a,b,t) . Sdg_t with its X-conjugated controls folded into T/Tdg signs, CH lowered as sdg h tdg . CX . t h s, diagonal p…
  - DISCOVERY lines of the adopted entry `r05-F4-005`: (1) the real Margolus (Ry(pi/4) CX Ry(pi/4) CX Ry(-pi/4) CX Ry(-pi/4), -1 on a=1,b=0,t=1) is exactly S_t . rccx(a,b,t) . Sdg_t (rccx differs from it by the phase (pi/2)(t_in - t_out) on a=b=1), and an X-conjugated control is a T/Tdg swap on the H-frame parities that contain it (plus one Z on t for the middle control): 9 instead of 13 + 2 layers per Margolus at equal CX and T, which shortens every class-frame core (2-valent links 51 -> 43, 2x4-hop3 111 -> 88 together with the next line, 92 after the pi/12 T shift). (2) at fixed CX the depth of the walsh-mux is W (up to the last pivot-control use) + open tour (one CX and one rz per Walsh term on the pivot, 34 layers on 2x4-hop3) + W^dag; moving the common Jordan-Wigner parity of the tour (b0 b1, or xo0 b0 b1) onto one wire by CX(s->s0) costs exactly the prefix + suffix CX it replaces and lets them run beside the frame, and equal-CX tours differ by up to 6 layers after commutation-aware scheduling. (3) CX floor arguments (no CX gain found): a between (JW) wire needs >= 2 two-qubit gates (one controlled gate from b would need V = A^dag exp(2i theta h) A, theta-dependent); a relative-phase AND of two pure controls into a clean ancilla needs 3 CX; the 2x4-hop3 residual is [vx = vy] h(xo1, yo1, vx), dense in 4 bits (16 Walsh terms for 6 nonzero patterns), so its tour is 15 + 6 JW = 21 CX; no CX basis change of 1-2 CX before the tour lowers 2|K| + tour on any of the 21 links.
- `lsh-transcoder`: `r00-seed-000` (seed, parent None): 29 / 27 / 33 / 6; `r01-F1-001` (F1, parent None): 23 / 16 / 26 / 6 (from 29 CX); `r01-F2-001` (F2, parent None): 23 / 16 / 24 / 6 (from 23 CX); `r02-F1-002` (F1, parent 001): 22 / 16 / 22 / 6 (from 23 CX).
  - `r01-F1-001`: care-state search with generalized relative-phase Toffoli gadgets (parity controls in the Hadamard frame, polarity by T/Tdg signs) + Z/4 S/Z phase repair: corner 7 CX, interior 16 CX (3 gadgets + 6 CX)
  - `r01-F2-001`: H-frame blocks (H_t, CX walk into t with pi/4 phases fixed only on care patterns, H_t) from a class-path-guided care-set search; corner 7 CX, interior 16 CX; S/Z/T phase repair solved mod 8 from ctx at build time
  - `r02-F1-002`: corner 6 CX (was 7): numerically found CX skeleton (b,c),(a,c),(a,b) x2 with general U(2) layers, snapped to Clifford+T (T = 4) and verified exactly from ctx; interior 16 CX (r01 plan, 3 H-frame blocks + 6 CX) with every T/Tdg pattern and S/Z/Sdg repair solved over Z/4 into idle out-of-frame slots: key (22, 16, 22, 6)
  - DISCOVERY lines of the adopted entry `r02-F1-002`: (1) corner is 6 CX, not 7: k CX on undirected pairs + arbitrary U(2) layers (environment sweeps, 60 restarts per placement) reaches max fidelity 0.8727 at k = 4 and 0.9326 at k = 5, but 1 at k = 6 for (1,2),(0,2),(0,1),(1,2),(0,2),(0,1); angle snapping to pi/4 gives an exact Clifford+T circuit with T = 4 that is not a permutation on the 2 don't-care inputs (outside the H-frame gadget model) (2) interior in the H-frame block model (one target per block, any 4-T walk <= 5 CX, T/Tdg/S on every visited parity so any parity of the walked wires is added for free): complete MITM finds nothing below 16 CX, and no 2-block circuit exists even with arbitrary quadratic flips (T >= 12); the corner result shows this model is not tight, so 16 is not a proven bound (3) interior depth of the 16-CX plans: core 21 + 1 fix layer = 22 at best (26 in r01); placing S/Z/Sdg only in idle out-of-frame slots is what removes the fix layers; the last 3-CX block leaves (-1)^(t_out p_L), which only the final value of its own target repairs
- `lsh-diag`: `r00-seed-000` (seed, parent None): 504 / 5220 / 84 / 36; `r01-F1-001` (F1, parent 000): 2 / 2310 / 3 / 36 (from 504 CX); `r02-F1-002` (F1, parent 001): 2 / 2294 / 3 / 36 (from 2 CX).
  - `r01-F1-001`: LSH diagonal as a phase polynomial on the code words: M (staggered occupation) and E (link Casimir from the site flux bits) built from the layout, each reduced to affine-in-the-bits plus the fewest per-site parity terms valid for both (2x2: one cx-rz-cx, 2x3/2x4: none), one rz per wire of a minimal-support representation of m M + g^2/2 E
  - `r02-F1-002`: r01 phase polynomial (affine in the LSH bits on the code words, plus one n_i XOR n_o parity between a CX pair at 2x2) with the CX orientation fixed from the structure (target column pinned to zero, one skeleton at every coupling incl. m = 0 and g^2 = 0), the rotation support recomputed from ctx (g^2, m) by exact integer Gauss-law relations, and among the minimal-support angle vectors (plus Clifford/T values on zeroe…
  - DISCOVERY lines of the adopted entry `r02-F1-002`: (1) At the evaluator couplings the minimal-support representation is not unique (distinct angle vectors: 2x2 1 with the pinned CX target, 2x3 2, 2x4 32); their true T(1e-6) spans 750-752 at 2x3 and 1108-1126 at 2x4, and choosing by qiskit's gridsynth T count (which matches the evaluator's pygridsynth count for only about half of single angles) picked the true minimum in both, 2310 -> 2294 T. (2) The code-word relations are integer and mostly unimodular on the zeroing sets (2x4: 40256 of 42232 blocks with det 1, 1968 det 2, 8 det 4), so the equivalent angle vectors form a lattice: shifting a zeroed wire to k pi/4 moves the others by multiples of pi/4 (or pi/8 for det 2). Explicit t + rz(phi - pi/4) toggles would save another 14 T at the evaluator point with the exact count, invisible to the qiskit proxy.

**What failed.** Archive entries that are not valid, by reason (an invalid entry is archived like a valid one; it is never adopted):

- `twelve-hop`: no invalid entry among 18.
- `spinnet-hop`: no invalid entry among 20.
- `lsh-transcoder`: no invalid entry among 7.
- `lsh-diag`: no invalid entry among 3.

**Stop reasons.** `twelve-hop`: b (round maximum reached), 18 proposer runs, 5 rounds; `spinnet-hop`: b (round maximum reached), 21 proposer runs, 5 rounds; `lsh-transcoder`: b (round maximum reached), 7 proposer runs, 3 rounds; `lsh-diag`: b (round maximum reached), 3 proposer runs, 2 rounds.

**Which families ran in each round** (an entry in the archive is the evidence that a family ran; the columns "families with an entry" and "families of the task with no entry" of `tables/T8_loop_rounds.csv` give the same for every round). Rounds in which a family of the task has no archive entry: `twelve-hop` (families with entries: F1, F2, F3, F4): round 5: F1 (no entry from F2, F3, F4). `spinnet-hop` (families with entries: F1, F2, F3, F4): round 5: F1, F3, F4 (no entry from F2). `lsh-transcoder` (families with entries: F1, F2): every family that has entries has an entry in every round. `lsh-diag` (families with entries: F1): every family that has entries has an entry in every round. A family without an entry in a round was skipped (a budget decision recorded in `notes/STATUS.md`) or produced nothing archived; the archive cannot tell the two apart.

**At which angle $T$ is counted.** The $T(10^{-6})$ in the key (CX, $T$, depth, wires) of a loop entry is counted by the evaluator at its **first angle only**, $\theta=0.37$ (`fenc.compress.tasks.THETAS[0]`, read from the code when the report is rendered; $\epsilon=10^{-6}$, equal to `eps_T` of the counts files). The other evaluator angles, $-0.91$, $1.7$, test exactness (and the CX skeleton) only. The rows of variant `m7` in T3 and T4 are counted at the production angle $\theta=\Delta t$ of each lattice (the $B=0$ sector at the first coupling), read from `provenance.parameters.theta` of `counts/m7_*.json`: 2x2: $\theta=0.2450$, 2x3: $\theta=0.1564$, 2x4: $\theta=0.1147$. The counts files say: "dt of the B = 0 sector at g2 = 4 (counts do not depend on the angle; T(eps) does)". So the $T$ of a loop key and the $T$ of an `m7` row are counted at different angles and are not to be compared digit for digit; the CX counts do not depend on the angle.

**`lsh-diag` $T$ and the coupling ratio.** The diagonal circuit of the loop is exact at every coupling, but its $T$ count is the cost of the *minimal* set of rotations at the couplings it was scored at. The couplings of this study all lie on the package line $m=\tfrac{3}{16}g^2$ (`skqd.exact.mass_default`; computed here from the points of the data, $m/g^2=0.1875$): $g^2=4$, $m=0.75$ ($m/g^2=0.1875$; the SKQD study points (`skqd/*.json`), the `m7` counts files, the evaluator's `lsh-diag` points); $g^2=2$, $m=0.375$ ($m/g^2=0.1875$; the SKQD study points (`skqd/*.json`), the evaluator's `lsh-diag` points). On that line the electric coefficient of one end flux, $\tfrac{g^2}{2}\cdot\tfrac38=\tfrac{3}{16}g^2$, equals the mass coefficient $m$, so two rotations of the diagonal cancel and the minimal rotation support shrinks. Hence the $T$ of the `lsh-diag` key (and of the `lsh-diag` circuit in the `m7` rows) is the true $T$ count for every coupling used in this study, but it **understates** the cost at a generic coupling (off the line), where the diagonal needs more rotations; the size of that excess was measured in `reports/tests/057` and `reports/tests/060` (the report does not recompute it: no committed result holds it). CX does not depend on the coupling.

**Angle and build-order dependence of the loop's $T$.** *Computed in this report (owner decision of 2026-11-19 on Q10):* T9 counts every step and term at 21 angle points (minimum, mean, maximum of $T$), T11 re-scores all archive entries under the multi-angle key (the sum of $T$ over the points) and says, for each task, which entry is best under each key and whether any entry dominates the adopted one; the counts at each point of an `m7` step are made by a fresh interpreter (a new Python process that has built nothing before), and an `lsh-diag` archive entry is rebuilt with one fresh worker per build, so that the build-order dependence below does not enter them. *Quoted from the tester reports, not recomputed here:* (i) `spinnet-hop`: the $T$ gains of the round-4 entries were tuned to the scoring angle, and their ranking by $T$ was reversed at most of the other angles tested (`reports/tests/055`), so the order of the round-4 entries by $T$ is an artefact of that angle. The adopted round-5 entry `r05-F4-005` has lower $T$ than the round-4 entries at every angle tested (`reports/tests/055` and `reports/tests/056`); it was adopted as the best entry under the key at $\theta=0.37$ ($T$ 21344, against 21384, 21360 for the other round-5 entries, at equal CX); among the round-5 entries it also has the lowest depth (92 against 118 and 104); under the multi-angle key of T11 it ranks 2, behind `r05-F1-005` by 4 $T$ of 445024, without dominance. (ii) `lsh-diag`: at points other than the scoring point ($\theta=0.37$, $g^2=4$, $m=0.75$; the dependence also occurs at the scoring angle with the other coupling point of the study) its $T$ depends on the order in which circuits were built in the same process (`reports/tests/060`, `reports/tests/061`); `scripts/m7_counts.py` builds in a fixed order and the committed counts were identical over several histories, so the committed numbers are reproducible with that script, but they are not a property of the circuit alone. Exactness and CX are not affected in either case. The owner decided on 2026-11-19 that $T$ is counted at several angles (Q10): the answer for this study is T9 and T11.

**Archive integrity and traceability.** `twelve-hop`: 0 integrity problems (program hashes, index), 18 of 18 valid entries have lattice records, all on the pattern cover; `spinnet-hop`: 0 integrity problems (program hashes, index), 20 of 20 valid entries have lattice records, all on the pattern cover; `lsh-transcoder`: 0 integrity problems (program hashes, index), 7 of 7 valid entries have lattice records, all on the pattern cover; `lsh-diag`: 0 integrity problems (program hashes, index), 3 of 3 valid entries have lattice records, all on the pattern cover. Every circuit of the `m7` counts files that comes from the loop names its task, entry and the program's sha256, and the renderer checks that entry against the digest (it stops otherwise).

### T9. $T(10^{-6})$ at several rotation angles

The gridsynth $T$ count of a rotation depends on its angle (Ross–Selinger, arXiv:1403.2975), and the hopping circuits repeat the same angles on every link, so the $T(10^{-6})$ of a step is not one number: it moves with the angle at which the step is built. The $T$ of T3, T4 and T6 is counted at one angle per lattice (the *counting angle*, point `prod:g2=4:2B=0:k=1`: $\theta=\Delta t$ of the $B=0$ sector at the first coupling), and the $T$ in the keys of the compression loop at $\theta=0.37$ (T8). On the decision of the owner of 2026-11-19 (question Q10) every step and every term is counted here at several angles: **all T statements about variants and encodings in this report are made with the mean over the angle points and the number of points at which they hold.** Source: the 27 files `results/angles/<variant>_<encoding>_2x<L>.json`, written by `scripts/m8_angles.py` (counted with `fenc.angles`, `eps` = $1\cdot10^{-6}$ per rotation).

**The angle points** (21 per lattice; `fenc.angles.points`, stored in every file `results/angles/*.json`). *Generic* (5), each with the coupling that `fenc.compress.tasks.diag_point` assigns to it: $\theta\in\{0.37, 1.7, 0.123, -2.9\}$ at ($g^2=4$, $m=0.75$); $\theta\in\{-0.91\}$ at ($g^2=2$, $m=0.375$) (the evaluator proved every archived program exact at 0.37, -0.91, 1.7, `fenc.compress.tasks.THETAS`; all five are the angles of the tester reports `reports/tests/055` and `056`). *Production* (16): $\theta=k\,\Delta t$ with $g^2\in\{4, 2\}$, $2B\in\{0, 2\}$, $k=1,\dots,4$ ($\Delta t=\pi/W$ of the sector; $m=\tfrac3{16}g^2$): the angles of the circuits $S(k\Delta t)$ that the study samples. Range of the production angles: 2x2: 0.2450–2.2360; 2x3: 0.1564–1.2209; 2x4: 0.1147–0.8326. All points lie on the package line $m=\tfrac{3}{16}g^2$ (checked in the closing section, note N1). Protocol (read from the files, per variant): `general`: all points in one process; `compressed`: all points in one process; `m7`: one fresh interpreter per point (PYTHONHASHSEED=0) that builds the step first and then the terms. A *fresh interpreter* is a new Python process that has built nothing before; `PYTHONHASHSEED=0` fixes the seed of Python's string hashing, so that the iteration order of sets, and with it any choice a program makes among equivalent options, is the same in every run. Random angles and a denser grid were not used: the question is whether one angle is representative, and 21 points answer it.

**What the counts show.** CX and the number of rotations of every step, every circuit of a step and every term are the same at every angle point (check `cx_constant_over_points` in 27 of 27 files); only the $T$ changes. Over the 21 points the $T(10^{-6})$ of a step moves, as $(T_{\max}-T_{\min})/\bar T$, by 2.6 % (`spinnet` 2x4, variant `m7`) at least and 17.0 % (`twelve` 2x3, variant `m7`) at most (T9 `T9_angles_steps`; the column 'T at the counting angle' is the value of T4). A $T$ difference between two encodings or variants smaller than this spread therefore says nothing unless it holds at every point; the comparison table says at how many points it does.

Steps (CX, and $T(10^{-6})$ over the angle points; `tables/T9_angles_steps.csv`):

| encoding | lattice | variant | CX | $T_{\min}$ | $\bar T$ | $T_{\max}$ | $\bar T$ (production angles) | $T$ at the counting angle | $(T_{\max}-T_{\min})/\bar T$ |
|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | general | 2486 | 8984 | 9266.9 | 9496 | 9277.0 | 9340 | 5.5 % |
| twelve | 2x2 | compressed | 2303 | 8966 | 9244.5 | 9488 | 9254.8 | 9332 | 5.6 % |
| twelve | 2x2 | m7 | 431 | 5334 | 5667.3 | 5880 | 5659.8 | 5636 | 9.6 % |
| spinnet | 2x2 | general | 298 | 6884 | 7092.5 | 7236 | 7089.0 | 7074 | 5.0 % |
| spinnet | 2x2 | compressed | 275 | 7416 | 7615.7 | 7764 | 7612.4 | 7598 | 4.6 % |
| spinnet | 2x2 | m7 | 139 | 3762 | 3890.4 | 3940 | 3883.9 | 3862 | 4.6 % |
| lsh | 2x2 | general | 370 | 6948 | 7156.5 | 7300 | 7153.0 | 7138 | 4.9 % |
| lsh | 2x2 | compressed | 347 | 7480 | 7679.7 | 7828 | 7676.4 | 7662 | 4.5 % |
| lsh | 2x2 | m7 | 189 | 3496 | 3607.6 | 3656 | 3602.6 | 3570 | 4.4 % |
| twelve | 2x3 | general | 4428 | 15856 | 16231.7 | 16434 | 16239.1 | 16096 | 3.6 % |
| twelve | 2x3 | compressed | 4062 | 15830 | 16185.8 | 16432 | 16193.1 | 16056 | 3.7 % |
| twelve | 2x3 | m7 | 786 | 9316 | 9912.5 | 11004 | 9884.4 | 9896 | 17.0 % |
| spinnet | 2x3 | general | 1756 | 52280 | 54197.0 | 57624 | 54044.4 | 55408 | 9.9 % |
| spinnet | 2x3 | compressed | 1710 | 53264 | 55237.6 | 58740 | 55083.4 | 56496 | 9.9 % |
| spinnet | 2x3 | m7 | 511 | 10696 | 11055.1 | 11412 | 11036.9 | 11064 | 6.5 % |
| lsh | 2x3 | general | 1918 | 52420 | 54337.0 | 57764 | 54184.4 | 55548 | 9.8 % |
| lsh | 2x3 | compressed | 1872 | 53404 | 55377.6 | 58880 | 55223.4 | 56636 | 9.9 % |
| lsh | 2x3 | m7 | 617 | 10018 | 10314.2 | 10638 | 10297.3 | 10320 | 6.0 % |
| twelve | 2x4 | general | 6370 | 22656 | 23227.4 | 23860 | 23241.8 | 23464 | 5.2 % |
| twelve | 2x4 | compressed | 5821 | 22638 | 23167.4 | 23740 | 23184.4 | 23410 | 4.8 % |
| twelve | 2x4 | m7 | 1141 | 13466 | 14234.1 | 14754 | 14209.4 | 14170 | 9.0 % |
| spinnet | 2x4 | general | 4370 | 153218 | 156234.8 | 158182 | 156126.5 | 158182 | 3.2 % |
| spinnet | 2x4 | compressed | 4301 | 154760 | 157808.2 | 159838 | 157701.5 | 159838 | 3.2 % |
| spinnet | 2x4 | m7 | 883 | 18398 | 18669.1 | 18884 | 18662.0 | 18694 | 2.6 % |
| lsh | 2x4 | general | 4622 | 153434 | 156450.8 | 158398 | 156342.5 | 158398 | 3.2 % |
| lsh | 2x4 | compressed | 4553 | 154976 | 158024.2 | 160054 | 157917.5 | 160054 | 3.2 % |
| lsh | 2x4 | m7 | 1047 | 17206 | 17529.0 | 17734 | 17522.9 | 17544 | 3.0 % |

Variant comparison, point by point (`tables/T9_angles_pairs.csv`; 'fewer' = the variant on the right needs fewer $T$ than the one on the left at that angle point):

| encoding | lattice | from | to | $\bar T$ (from) | $\bar T$ (to) | change of $\bar T$ | points with fewer $T$ | points with more $T$ | points with equal $T$ |
|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | general | compressed | 9266.9 | 9244.5 | -0.2 % | 20 | 1 | 0 |
| twelve | 2x2 | compressed | m7 | 9244.5 | 5667.3 | -38.7 % | 21 | 0 | 0 |
| spinnet | 2x2 | general | compressed | 7092.5 | 7615.7 | 7.4 % | 0 | 21 | 0 |
| spinnet | 2x2 | compressed | m7 | 7615.7 | 3890.4 | -48.9 % | 21 | 0 | 0 |
| lsh | 2x2 | general | compressed | 7156.5 | 7679.7 | 7.3 % | 0 | 21 | 0 |
| lsh | 2x2 | compressed | m7 | 7679.7 | 3607.6 | -53.0 % | 21 | 0 | 0 |
| twelve | 2x3 | general | compressed | 16231.7 | 16185.8 | -0.3 % | 19 | 2 | 0 |
| twelve | 2x3 | compressed | m7 | 16185.8 | 9912.5 | -38.8 % | 21 | 0 | 0 |
| spinnet | 2x3 | general | compressed | 54197.0 | 55237.6 | 1.9 % | 0 | 21 | 0 |
| spinnet | 2x3 | compressed | m7 | 55237.6 | 11055.1 | -80.0 % | 21 | 0 | 0 |
| lsh | 2x3 | general | compressed | 54337.0 | 55377.6 | 1.9 % | 0 | 21 | 0 |
| lsh | 2x3 | compressed | m7 | 55377.6 | 10314.2 | -81.4 % | 21 | 0 | 0 |
| twelve | 2x4 | general | compressed | 23227.4 | 23167.4 | -0.3 % | 19 | 2 | 0 |
| twelve | 2x4 | compressed | m7 | 23167.4 | 14234.1 | -38.6 % | 21 | 0 | 0 |
| spinnet | 2x4 | general | compressed | 156234.8 | 157808.2 | 1.0 % | 0 | 21 | 0 |
| spinnet | 2x4 | compressed | m7 | 157808.2 | 18669.1 | -88.2 % | 21 | 0 | 0 |
| lsh | 2x4 | general | compressed | 156450.8 | 158024.2 | 1.0 % | 0 | 21 | 0 |
| lsh | 2x4 | compressed | m7 | 158024.2 | 17529.0 | -88.9 % | 21 | 0 | 0 |

- `general` → `compressed`: the mean $T$ over the points is lower in 3 of 9 (encoding, lattice) rows; the variant on the right needs fewer $T$ at every one of the points in 0 rows, more $T$ at every point in 6 rows, and the order depends on the angle in 3 rows: twelve 2x2 (fewer at 20, equal at 0, more at 1 of 21 points), twelve 2x3 (fewer at 19, equal at 0, more at 2 of 21 points), twelve 2x4 (fewer at 19, equal at 0, more at 2 of 21 points).
- `compressed` → `m7`: the mean $T$ over the points is lower in 9 of 9 (encoding, lattice) rows; the variant on the right needs fewer $T$ at every one of the points in 9 rows, more $T$ at every point in 0 rows, and the order depends on the angle in 0 rows.

Every term at every point is in `tables/T9_angles_terms.csv` (CX, minimum, mean, maximum of $T$) and every step at every point in `tables/T9_angles_points.csv`.

### T10. Where every circuit of a step comes from

Variant `compressed` replaces the plaquette only (plan 003, step 4.5); variant `m7` replaces, in addition, the circuits for which a loop program of T8 has fewer CX. A circuit is labelled **uncompressed** when it equals the circuit of variant `general` gate for gate (same data qubits and wires, same gate names and wires in order, parameters equal to $10^{-12}$); the label is decided by comparing the two circuits, never from a record the circuit carries. Otherwise the circuit is `archive` (the plaquette circuit of the su2qc-encoding archive), `loop` (a program of the compression loop) or `loop+archive`, with the entry named in `parts`. The reason of an uncompressed circuit is one of: `no compressed circuit for this term` (no archive circuit and no loop task covers it), `loop program not cheaper`, `loop program called ctx.baseline()` (a *fallback*: the program returned the production circuit). The labels are the same at every angle point of T9 (checked). Every circuit and every term is listed in `tables/T10_sources.csv`.

| encoding | lattice | variant | circuits | uncompressed circuits | CX | CX in uncompressed circuits | share of CX in uncompressed circuits | fallbacks to ctx.baseline | share of $T$ (counting angle) | share of $T$ (mean over the points) |
|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | compressed | 6 | 5 | 2303 | 2192 | 95.2 % | 0 | 92.8 % | 92.8 % |
| twelve | 2x2 | m7 | 6 | 1 | 431 | 0 | 0.0 % | 0 | 13.6 % | 13.3 % |
| spinnet | 2x2 | compressed | 6 | 5 | 275 | 240 | 87.3 % | 0 | 89.1 % | 89.1 % |
| spinnet | 2x2 | m7 | 6 | 1 | 139 | 8 | 5.8 % | 0 | 19.9 % | 19.4 % |
| lsh | 2x2 | compressed | 8 | 7 | 347 | 312 | 89.9 % | 0 | 89.2 % | 89.2 % |
| lsh | 2x2 | m7 | 8 | 0 | 189 | 0 | 0.0 % | 0 | 0.0 % | 0.0 % |
| twelve | 2x3 | compressed | 10 | 8 | 4062 | 3840 | 94.5 % | 0 | 91.6 % | 91.8 % |
| twelve | 2x3 | m7 | 10 | 1 | 786 | 0 | 0.0 % | 0 | 12.3 % | 12.0 % |
| spinnet | 2x3 | compressed | 10 | 8 | 1710 | 1500 | 87.7 % | 0 | 95.4 % | 95.4 % |
| spinnet | 2x3 | m7 | 10 | 1 | 511 | 20 | 3.9 % | 0 | 14.5 % | 14.2 % |
| lsh | 2x3 | compressed | 12 | 10 | 1872 | 1662 | 88.8 % | 0 | 95.4 % | 95.4 % |
| lsh | 2x3 | m7 | 12 | 0 | 617 | 0 | 0.0 % | 0 | 0.0 % | 0.0 % |
| twelve | 2x4 | compressed | 14 | 11 | 5821 | 5488 | 94.3 % | 0 | 91.3 % | 91.3 % |
| twelve | 2x4 | m7 | 14 | 1 | 1141 | 0 | 0.0 % | 0 | 11.6 % | 11.5 % |
| spinnet | 2x4 | compressed | 14 | 11 | 4301 | 3916 | 91.0 % | 0 | 97.3 % | 97.3 % |
| spinnet | 2x4 | m7 | 14 | 1 | 883 | 32 | 3.6 % | 0 | 12.8 % | 12.9 % |
| lsh | 2x4 | compressed | 16 | 13 | 4553 | 4168 | 91.5 % | 0 | 97.3 % | 97.3 % |
| lsh | 2x4 | m7 | 16 | 0 | 1047 | 0 | 0.0 % | 0 | 0.0 % | 0.0 % |

**Direct answer: which circuits of a step are uncompressed.** Fallbacks to `ctx.baseline()` in the steps: 0 (in all 18 rows). Uncompressed by design (summed over 2x2, 2x3, 2x4): `compressed`: `twelve` the diagonal and every hop circuit, `spinnet` the diagonal and every hop circuit, `lsh` the diagonal, every hop circuit and every transcoder circuit; `m7`: `twelve` the diagonal, `spinnet` the diagonal, `lsh` none.

- **`compressed`** (circuits of the step): `twelve`: uncompressed: diag (3 of 3 circuits), hop (21 of 21 circuits) (reason: no compressed circuit for this term); replaced by an archive or loop circuit: plaq (6 of 6). `spinnet`: uncompressed: diag (3 of 3 circuits), hop (21 of 21 circuits) (reason: no compressed circuit for this term); replaced by an archive or loop circuit: plaq (6 of 6). `lsh`: uncompressed: diag (3 of 3 circuits), hop (21 of 21 circuits), transcoder (6 of 6 circuits) (reason: no compressed circuit for this term); replaced by an archive or loop circuit: plaq (6 of 6).
- **`m7`** (circuits of the step): `twelve`: uncompressed: diag (3 of 3 circuits) (reason: no compressed circuit for this term); replaced by an archive or loop circuit: hop (21 of 21), plaq (6 of 6). `spinnet`: uncompressed: diag (3 of 3 circuits) (reason: no compressed circuit for this term); replaced by an archive or loop circuit: hop (21 of 21), plaq (6 of 6). `lsh`: uncompressed: none; replaced by an archive or loop circuit: diag (3 of 3), hop (21 of 21), plaq (6 of 6), transcoder (6 of 6).

**What this means.** In `compressed` the uncompressed circuits carry 87.3 %–95.2 % of the CX of a step (the diagonal and every hopping circuit are the general ones); in `m7` 0.0 %–5.8 %. Fallbacks to `ctx.baseline()` in the circuits of these steps: 0 (all 18 rows). The same question for the 48 archived loop programs, which were scored by an evaluator that records no trace of a call of `ctx.baseline()`, is answered under T11.

**The uncompressed part of `m7` is small in CX and not small in $T$.** The circuits of `m7` that remain uncompressed are the diagonal of `twelve` and `spinnet` (no loop task covered it). They carry 0.0 %–5.8 % of the CX of a step but 11.5 %–19.4 % of its $T(10^{-6})$ (mean over the angle points; by encoding: `twelve` 11.5 %–13.3 %; `spinnet` 12.9 %–19.4 %; at the counting angle 11.6 %–19.9 %). The CX share alone does not show this cost.

### T11. The loop archive under the multi-angle key, and the baseline record

Source: the 4 files `results/rerank/<task>.json`, written by `scripts/m8_angles.py` (`fenc.compress.rerank`). The compression loop ranked circuit programs by the key (CX, $T(10^{-6})$ at $\theta=0.37$, depth, wires). Here every one of the 48 archive entries is rebuilt at the angle points of T9 (points per case: `twelve-hop` 53, `spinnet-hop` 21, `lsh-transcoder` 5, `lsh-diag` 21; `spinnet-hop` and `lsh-diag` use the points of the lattice of the case, `lsh-transcoder` has no rotation and uses the generic points, `twelve-hop` has one circuit per $\eta$ for all lattices and uses the generic points and the production points of every lattice) in a fresh worker process under the evaluator's audit guard, with every call of `ctx.baseline` counted (METHODS §14). A *worker process* is a new Python interpreter started only to build one program (or, for `lsh-diag`, one build), so that nothing built earlier in the same interpreter can change the circuit; the *audit guard* is the evaluator's check, installed in that process, that forbids a program to write files, start other processes or open network connections. The **multi-angle key** $\text{key}'$ replaces the one-angle $T$ by its sum over the points: $\text{key}'=(\text{CX},\Sigma_T,\text{depth},\text{wires})$, with $\Sigma_T$ aggregated over the cases as the task's key is (sum over the cases; maximum over $\eta$ for `twelve-hop`). CX is the first element and does not depend on the point (checked for every entry). Entry B *dominates* entry A iff CX, depth and wires of B are not larger, $T$ of B is not larger at any point, and at least one is smaller: only a dominance says that B is cheaper at every angle; a smaller $\Sigma_T$ without dominance means that the order depends on the angle. The adopted entries are not changed by the re-ranking (the selection rule was fixed before the loop ran; `M7_PIN` stays empty); a dominating entry would be a case for the owner (stop condition of `prompts/005`).

- **`twelve-hop`** (18 entries, 53 points per case): best entry under the key at 0.37: `r05-F1-005`; best under $\text{key}'$: `r05-F1-005`; adopted by `m7`: `r05-F1-005`, rank 1 under $\text{key}'$ (rank 1 under the key at 0.37); entries that dominate it: none. No further entry changes rank.
- **`spinnet-hop`** (20 entries, 21 points per case): best entry under the key at 0.37: `r05-F4-005`; best under $\text{key}'$: `r05-F1-005`; adopted by `m7`: `r05-F4-005`, rank 2 under $\text{key}'$ (rank 1 under the key at 0.37); entries that dominate it: none. `r05-F1-005` has $\Sigma_T$ 445020 against 445024 for `r05-F4-005` (difference 4, 0.0009 % of the sum; the scatter of one entry's own $T$ over the points is 1.5 %), with CX 843 against 843, depth 118 against 92, fewer $T$ at 11, equal at 1 and more at 9 of 21 points: no dominance. 7 further entries change rank: `r02-F1-002` (rank 13 → 14; against `r05-F4-005` lower $T$ at 0, equal at 0, higher at 21 of 21 points); `r02-F2-002` (rank 14 → 13; against `r05-F4-005` lower $T$ at 0, equal at 0, higher at 21 of 21 points); `r04-F1-004` (rank 7 → 4; against `r05-F4-005` lower $T$ at 0, equal at 0, higher at 21 of 21 points); `r04-F2-004` (rank 5 → 6; against `r05-F4-005` lower $T$ at 0, equal at 0, higher at 21 of 21 points); `r04-F3-004` (rank 6 → 7; against `r05-F4-005` lower $T$ at 0, equal at 0, higher at 21 of 21 points); `r04-F4-004` (rank 4 → 5; against `r05-F4-005` lower $T$ at 0, equal at 0, higher at 21 of 21 points); `r05-F3-005` (rank 2 → 3; against `r05-F4-005` lower $T$ at 5, equal at 9, higher at 7 of 21 points).
- **`lsh-transcoder`** (7 entries, 5 points per case): best entry under the key at 0.37: `r02-F1-002`; best under $\text{key}'$: `r02-F1-002`; adopted by `m7`: `r02-F1-002`, rank 1 under $\text{key}'$ (rank 1 under the key at 0.37); entries that dominate it: none. No further entry changes rank.
- **`lsh-diag`** (3 entries, 21 points per case): best entry under the key at 0.37: `r02-F1-002`; best under $\text{key}'$: `r02-F1-002`; adopted by `m7`: `r02-F1-002`, rank 1 under $\text{key}'$ (rank 1 under the key at 0.37); entries that dominate it: none. No further entry changes rank.

| task | entry | CX | $T(10^{-6})$ at 0.37 | $\Sigma_T$ | $\bar T$ | $T_{\min}$ | $T_{\max}$ | depth | wires | rank (key at 0.37) | rank (multi-angle key) | adopted by m7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve-hop | r00-seed-000 | 544 | 1932 | 103584 | 1954.4 | 1892 | 2016 | 976 | 12 | 18 | 18 | no |
| twelve-hop | r01-F1-001 | 142 | 930 | 47370 | 893.8 | 810 | 1002 | 257 | 10 | 15 | 15 | no |
| twelve-hop | r01-F2-001 | 134 | 1128 | 58744 | 1108.4 | 1048 | 1192 | 183 | 10 | 14 | 14 | no |
| twelve-hop | r01-F3-001 | 144 | 1812 | 95656 | 1804.8 | 1710 | 1944 | 225 | 8 | 16 | 16 | no |
| twelve-hop | r01-F4-001 | 160 | 944 | 48112 | 907.8 | 824 | 1016 | 267 | 12 | 17 | 17 | no |
| twelve-hop | r02-F1-002 | 128 | 910 | 46310 | 873.8 | 790 | 982 | 220 | 10 | 12 | 12 | no |
| twelve-hop | r02-F2-002 | 104 | 1110 | 57790 | 1090.4 | 1030 | 1174 | 195 | 9 | 9 | 9 | no |
| twelve-hop | r02-F3-002 | 130 | 1852 | 97712 | 1843.6 | 1744 | 1992 | 222 | 8 | 13 | 13 | no |
| twelve-hop | r02-F4-002 | 102 | 1112 | 57896 | 1092.4 | 1032 | 1176 | 156 | 10 | 8 | 8 | no |
| twelve-hop | r03-F1-003 | 82 | 1054 | 56342 | 1063.1 | 990 | 1214 | 150 | 8 | 3 | 3 | no |
| twelve-hop | r03-F2-003 | 99 | 1112 | 57896 | 1092.4 | 1032 | 1176 | 176 | 9 | 6 | 6 | no |
| twelve-hop | r03-F3-003 | 122 | 1212 | 64396 | 1215.0 | 1140 | 1368 | 191 | 8 | 11 | 11 | no |
| twelve-hop | r03-F4-003 | 100 | 1104 | 57472 | 1084.4 | 1024 | 1168 | 181 | 10 | 7 | 7 | no |
| twelve-hop | r04-F1-004 | 76 | 1052 | 56236 | 1061.1 | 988 | 1212 | 138 | 8 | 2 | 2 | no |
| twelve-hop | r04-F2-004 | 96 | 1104 | 57472 | 1084.4 | 1024 | 1168 | 181 | 9 | 5 | 5 | no |
| twelve-hop | r04-F3-004 | 107 | 1200 | 63760 | 1203.0 | 1128 | 1356 | 192 | 8 | 10 | 10 | no |
| twelve-hop | r04-F4-004 | 96 | 1102 | 57366 | 1082.4 | 1022 | 1166 | 180 | 8 | 4 | 4 | no |
| twelve-hop | r05-F1-005 | 76 | 1048 | 56024 | 1057.1 | 984 | 1208 | 116 | 8 | 1 | 1 | yes |
| spinnet-hop | r00-seed-000 | 5596 | 209760 | 4373008 | 208238.5 | 206016 | 211376 | 8412 | 9 | 20 | 20 | no |
| spinnet-hop | r01-F1-001 | 974 | 23134 | 480158 | 22864.7 | 22692 | 23134 | 167 | 11 | 17 | 17 | no |
| spinnet-hop | r01-F2-001 | 902 | 21680 | 450992 | 21475.8 | 21300 | 21680 | 202 | 11 | 16 | 16 | no |
| spinnet-hop | r01-F3-001 | 1084 | 21738 | 448994 | 21380.7 | 21082 | 21738 | 157 | 12 | 18 | 18 | no |
| spinnet-hop | r01-F4-001 | 1116 | 22492 | 467672 | 22270.1 | 22060 | 22492 | 219 | 11 | 19 | 19 | no |
| spinnet-hop | r02-F1-002 | 890 | 21672 | 451068 | 21479.4 | 21312 | 21672 | 163 | 11 | 13 | 14 | no |
| spinnet-hop | r02-F2-002 | 890 | 21680 | 450992 | 21475.8 | 21300 | 21680 | 202 | 11 | 14 | 13 | no |
| spinnet-hop | r02-F3-002 | 896 | 21668 | 451024 | 21477.3 | 21308 | 21668 | 173 | 11 | 15 | 15 | no |
| spinnet-hop | r02-F4-002 | 872 | 21712 | 451064 | 21479.2 | 21292 | 21712 | 164 | 11 | 12 | 12 | no |
| spinnet-hop | r03-F1-003 | 845 | 21672 | 451068 | 21479.4 | 21312 | 21672 | 164 | 11 | 9 | 9 | no |
| spinnet-hop | r03-F2-003 | 849 | 21680 | 450992 | 21475.8 | 21300 | 21680 | 196 | 11 | 10 | 10 | no |
| spinnet-hop | r03-F3-003 | 843 | 21716 | 451132 | 21482.5 | 21296 | 21716 | 177 | 11 | 8 | 8 | no |
| spinnet-hop | r03-F4-003 | 872 | 21712 | 451064 | 21479.2 | 21292 | 21712 | 111 | 11 | 11 | 11 | no |
| spinnet-hop | r04-F1-004 | 843 | 21672 | 451068 | 21479.4 | 21312 | 21672 | 161 | 11 | 7 | 4 | no |
| spinnet-hop | r04-F2-004 | 843 | 21632 | 451072 | 21479.6 | 21328 | 21652 | 199 | 11 | 5 | 6 | no |
| spinnet-hop | r04-F3-004 | 843 | 21648 | 451108 | 21481.3 | 21328 | 21652 | 126 | 11 | 6 | 7 | no |
| spinnet-hop | r04-F4-004 | 843 | 21632 | 451072 | 21479.6 | 21328 | 21652 | 111 | 11 | 4 | 5 | no |
| spinnet-hop | r05-F1-005 | 843 | 21384 | 445020 | 21191.4 | 21024 | 21384 | 118 | 11 | 3 | 1 | no |
| spinnet-hop | r05-F3-005 | 843 | 21360 | 445060 | 21193.3 | 21040 | 21364 | 104 | 11 | 2 | 3 | no |
| spinnet-hop | r05-F4-005 | 843 | 21344 | 445024 | 21191.6 | 21040 | 21364 | 92 | 11 | 1 | 2 | yes |
| lsh-transcoder | r00-seed-000 | 29 | 27 | 135 | 27.0 | 27 | 27 | 33 | 6 | 7 | 7 | no |
| lsh-transcoder | r01-F1-001 | 23 | 16 | 80 | 16.0 | 16 | 16 | 26 | 6 | 6 | 6 | no |
| lsh-transcoder | r01-F2-001 | 23 | 16 | 80 | 16.0 | 16 | 16 | 24 | 6 | 5 | 5 | no |
| lsh-transcoder | r02-F1-002 | 22 | 16 | 80 | 16.0 | 16 | 16 | 22 | 6 | 1 | 1 | yes |
| lsh-transcoder | r02-F2-002 | 22 | 16 | 80 | 16.0 | 16 | 16 | 24 | 6 | 4 | 4 | no |
| lsh-transcoder | r03-F1-003 | 22 | 16 | 80 | 16.0 | 16 | 16 | 22 | 6 | 2 | 2 | no |
| lsh-transcoder | r03-F2-003 | 22 | 16 | 80 | 16.0 | 16 | 16 | 22 | 6 | 3 | 3 | no |
| lsh-diag | r00-seed-000 | 504 | 5220 | 108090 | 5147.1 | 5004 | 5220 | 84 | 36 | 3 | 3 | no |
| lsh-diag | r01-F1-001 | 2 | 2310 | 48964 | 2331.6 | 2284 | 2372 | 3 | 36 | 2 | 2 | no |
| lsh-diag | r02-F1-002 | 2 | 2294 | 48791 | 2323.4 | 2278 | 2372 | 3 | 36 | 1 | 1 | yes |

**The baseline record** (does an archived program call `ctx.baseline()`, i.e. does it fall back to the production circuit, and does it deliver that circuit?). A build *called* `ctx.baseline()` if the wrapped function was called in the worker; it *returned the baseline circuit* if the delivered circuit equals the production circuit of the case gate for gate (decided by the parent process by comparing the circuits). `ctx.baseline()` is the production circuit of the case, so a program that returns it is valid and not cheaper. The seed programs re-emit it by design and are the positive control of the record.

- `twelve-hop`: seed `r00-seed-000`: 159 of 159 builds called, 159 returned the baseline circuit; the other 17 entries: 0 with a build that called `ctx.baseline()`, 0 with a build that returned the baseline circuit; the adopted entry `r05-F1-005`: 0 of 159 builds called `ctx.baseline()`.
- `spinnet-hop`: seed `r00-seed-000`: 441 of 441 builds called, 441 returned the baseline circuit; the other 19 entries: 0 with a build that called `ctx.baseline()`, 0 with a build that returned the baseline circuit; the adopted entry `r05-F4-005`: 0 of 441 builds called `ctx.baseline()`.
- `lsh-transcoder`: seed `r00-seed-000`: 10 of 10 builds called, 10 returned the baseline circuit; the other 6 entries: 0 with a build that called `ctx.baseline()`, 0 with a build that returned the baseline circuit; the adopted entry `r02-F1-002`: 0 of 10 builds called `ctx.baseline()`.
- `lsh-diag`: seed `r00-seed-000`: 63 of 63 builds called, 63 returned the baseline circuit; the other 2 entries: 0 with a build that called `ctx.baseline()`, 0 with a build that returned the baseline circuit; the adopted entry `r02-F1-002`: 0 of 63 builds called `ctx.baseline()`.

**Limit of the record.** `baseline_calls` is counted inside the worker process, wrapped around `ctx.baseline`: it is an audit aid, not a security boundary (a program written to hide a call could reach the unwrapped function). `same_as_baseline` is computed by the parent and cannot be forged. The 48 programs were written before this record existed and the frozen evaluator that scored them records nothing of the kind (rule for a future evaluator: METHODS §14). Every entry reproduces, at $\theta=0.37$, the CX, $T$, depth and wires that the frozen evaluator stored in its archive entry (48 of 48 entries; computed from the rerank files).

## 3. What it means

- **Exactness.** 27 of the 27 verification files report status PASS; the largest verification error of any term or step is $1.67\cdot10^{-12}$ (general twelve 2x3), against the tolerance $1\cdot10^{-10}$. The circuits are therefore exact (terms: on every data-qubit pattern of the term circuit that occurs in the sectors $2B=0,2$; steps: on the reference states; see the covers described in section 4), not approximations; the compressed ones differ from the general ones in cost only.
- **Cheapest step at 2x2** (the hop circuits are of different constructions, see T3, so this ranks constructions as much as encodings): general: fewest CX spinnet (298 CX), fewest $T(10^{-6})$ spinnet (mean over the 21 angle points 7092, against twelve 9267, lsh [12-qubit unsolved register] 7156; fewest of the three encodings at 21 of 21 points; at the counting angle 7074, 298 CX); compressed: fewest CX spinnet (275 CX), fewest $T(10^{-6})$ spinnet (mean over the 21 angle points 7616, against twelve 9244, lsh [12-qubit unsolved register] 7680; fewest of the three encodings at 21 of 21 points; at the counting angle 7598, 275 CX); m7: fewest CX spinnet (139 CX), fewest $T(10^{-6})$ lsh [12-qubit unsolved register] (mean over the 21 angle points 3608, against twelve 5667, spinnet 3890; fewest of the three encodings at 21 of 21 points; at the counting angle 3570, 189 CX).
- **Cheapest step at 2x3** (the hop circuits are of different constructions, see T3, so this ranks constructions as much as encodings): general: fewest CX spinnet (1756 CX), fewest $T(10^{-6})$ twelve (mean over the 21 angle points 16232, against spinnet 54197, lsh [24-qubit unsolved register] 54337; fewest of the three encodings at 21 of 21 points; at the counting angle 16096, 4428 CX); compressed: fewest CX spinnet (1710 CX), fewest $T(10^{-6})$ twelve (mean over the 21 angle points 16186, against spinnet 55238, lsh [24-qubit unsolved register] 55378; fewest of the three encodings at 21 of 21 points; at the counting angle 16056, 4062 CX); m7: fewest CX spinnet (511 CX), fewest $T(10^{-6})$ twelve (mean over the 21 angle points 9912, against spinnet 11055, lsh [24-qubit unsolved register] 10314; fewest of the three encodings at 20 of 21 points; at the counting angle 9896, 786 CX).
- **Cheapest step at 2x4** (the hop circuits are of different constructions, see T3, so this ranks constructions as much as encodings): general: fewest CX spinnet (4370 CX), fewest $T(10^{-6})$ twelve (mean over the 21 angle points 23227, against spinnet 156235, lsh [36-qubit unsolved register] 156451; fewest of the three encodings at 21 of 21 points; at the counting angle 23464, 6370 CX); compressed: fewest CX spinnet (4301 CX), fewest $T(10^{-6})$ twelve (mean over the 21 angle points 23167, against spinnet 157808, lsh [36-qubit unsolved register] 158024; fewest of the three encodings at 21 of 21 points; at the counting angle 23410, 5821 CX); m7: fewest CX spinnet (883 CX), fewest $T(10^{-6})$ twelve (mean over the 21 angle points 14234, against spinnet 18669, lsh [36-qubit unsolved register] 17529; fewest of the three encodings at 21 of 21 points; at the counting angle 14170, 1141 CX).
- **What the compressed plaquette buys.** The compressed variant has fewer CX per step than the general one in 9 of 9 (encoding, lattice) rows (largest change: twelve 2x4, 6370 to 5821 CX, -8.6 %, with mean $T(10^{-6})$ over the angle points 23227 to 23167; smallest change: lsh [36-qubit unsolved register] 2x4, 4622 to 4553 CX, -1.5 %, with mean $T(10^{-6})$ over the angle points 156451 to 158024); its mean $T(10^{-6})$ over the angle points is lower in 3 rows and higher in 6 rows (the compressed variant needs fewer $T$ at every one of the angle points in 0 rows, more $T$ at every point in 6 rows and the order depends on the angle in 3 rows: T9) (in 6 of those 6 rows the number of rotations to synthesise is also higher). CX and $T$ therefore do not rank the circuits the same way, which is why every CX number of T3, T4 and T6 is shown with the $T(10^{-6})$ of the same row (T3, T4 and T6 count $T$ at the counting angle only; T9 counts it at every angle point).
- **What variant `m7` buys** (step CX, compressed to `m7`; T4; $T$ from T9): twelve 2x2: 2303 to 431 CX (-81.3 %), mean $T(10^{-6})$ over the 21 angle points 9244 to 5667 (fewer $T$ at 21 of 21 points; at the counting angle 9332 to 5636), 4 of 6 terms from the loop; twelve 2x3: 4062 to 786 CX (-80.6 %), mean $T(10^{-6})$ over the 21 angle points 16186 to 9912 (fewer $T$ at 21 of 21 points; at the counting angle 16056 to 9896), 7 of 10 terms from the loop; twelve 2x4: 5821 to 1141 CX (-80.4 %), mean $T(10^{-6})$ over the 21 angle points 23167 to 14234 (fewer $T$ at 21 of 21 points; at the counting angle 23410 to 14170), 10 of 14 terms from the loop; spinnet 2x2: 275 to 139 CX (-49.5 %), mean $T(10^{-6})$ over the 21 angle points 7616 to 3890 (fewer $T$ at 21 of 21 points; at the counting angle 7598 to 3862), 4 of 6 terms from the loop; spinnet 2x3: 1710 to 511 CX (-70.1 %), mean $T(10^{-6})$ over the 21 angle points 55238 to 11055 (fewer $T$ at 21 of 21 points; at the counting angle 56496 to 11064), 7 of 10 terms from the loop; spinnet 2x4: 4301 to 883 CX (-79.5 %), mean $T(10^{-6})$ over the 21 angle points 157808 to 18669 (fewer $T$ at 21 of 21 points; at the counting angle 159838 to 18694), 10 of 14 terms from the loop; lsh [12-qubit unsolved register] 2x2: 347 to 189 CX (-45.5 %), mean $T(10^{-6})$ over the 21 angle points 7680 to 3608 (fewer $T$ at 21 of 21 points; at the counting angle 7662 to 3570), 6 of 6 terms from the loop; lsh [24-qubit unsolved register] 2x3: 1872 to 617 CX (-67.0 %), mean $T(10^{-6})$ over the 21 angle points 55378 to 10314 (fewer $T$ at 21 of 21 points; at the counting angle 56636 to 10320), 10 of 10 terms from the loop; lsh [36-qubit unsolved register] 2x4: 4553 to 1047 CX (-77.0 %), mean $T(10^{-6})$ over the 21 angle points 158024 to 17529 (fewer $T$ at 21 of 21 points; at the counting angle 160054 to 17544), 14 of 14 terms from the loop. The step is cheaper in 9 of 9 rows; the wires of a step change from 15–51 (`compressed`) to 15–50 (`m7`), the ancillas from 5–7 to 4–7.
- **How `m7` was verified.** 9 of 9 `m7` verification files report PASS; the largest error of any term or step is $7.00\cdot10^{-13}$ (twelve 2x3), against $1\cdot10^{-10}$. Every term (diagonal, hopping, plaquette) is verified, not only the plaquettes: 180 term rows (both parameter points), on the pattern-complete cover (the diagonal on every code word of both sectors), with 6112 columns added to the label covers. The locked tests `tests/acceptance/m7/test_m7_variant.py` and `test_m7_variant_patterns.py` check the same circuits with the helpers of `tests/acceptance/conftest.py`, not with the code that produced these files.
- **Fallbacks.** A loop program that falls back to the production circuit (`ctx.baseline()`) cannot be cheaper and is never adopted; the build detects the fallback and records it. Fallbacks recorded in the `m7` counts files: 0. Which circuits of a step are uncompressed in the first place, and whether any of the 48 archived programs calls `ctx.baseline()`, is in T10 and T11.
- **Where the CX are.** The hopping terms carry 44.5 % (lsh [36-qubit unsolved register], 2x4, m7: 466 of 1047 CX, hop $T(10^{-6})$ at the counting angle 11928 of 17544) to 95.2 % (twelve, 2x2, compressed: 2192 of 2303 CX, hop $T(10^{-6})$ at the counting angle 7888 of 9332) of a step's CX (T4), so the plaquette circuit, which is what the archive circuits replace, is the smaller part of the step.
- **Against the package's own spin-network synthesis** (T5; every $T(10^{-6})$ in this bullet is at the counting angle): 2x2: package 254 CX (cp lowered), general 298 CX ($T(10^{-6})=7074$), compressed 275 CX ($T(10^{-6})=7598$); 2x3: package 2386 CX (cp lowered), general 1756 CX ($T(10^{-6})=55408$), compressed 1710 CX ($T(10^{-6})=56496$); 2x4: package 70238 CX (cp lowered), general 4370 CX ($T(10^{-6})=158182$), compressed 4301 CX ($T(10^{-6})=159838$). Package minus general CX: 2x2: -44; 2x3: +630; 2x4: +65868. The package step and the `general` spinnet step are built from the same hop and diagonal circuits (the `construction` of every hop and diagonal term of the general spinnet step is the package's `CircuitFactory`), so the whole difference of their CX is the plaquettes (this sharing rests on the identical `construction` strings in the counts files; it was not compared term by term with the package's own per-term counts, which lie outside `results/` and exist only for the smaller lattices). Implied package plaquette CX, summed over the plaquettes of the lattice, by subtraction: the package step CX **with its `cp` gates lowered to 2 CX each** (as every other circuit of this report is counted; `cp` gates of the package step: 2x2: 0, 2x3: 2, 2x4: 4) minus the hop and diagonal CX of the `general` spinnet step (also lowered): 2x2: 14 CX (cheaper than the general plaquettes, 58 CX with $T(10^{-6})=306$; compressed 35 CX with $T(10^{-6})=830$); 2x3: 886 CX (costlier than the general plaquettes, 256 CX with $T(10^{-6})=1504$; compressed 210 CX with $T(10^{-6})=2592$); 2x4: 66322 CX (costlier than the general plaquettes, 454 CX with $T(10^{-6})=2714$; compressed 385 CX with $T(10^{-6})=4370$). At 2x2 the package plaquettes are cheaper in CX than both archive variants, so there the package step is the cheapest spin-network step in CX; no $T(10^{-6})$ is computed for the package circuit.
- **Decoder strength** (fraction of single bit flips whose flipped string is rejected; range over lattices and sectors): twelve (20/33/46 data qubits at 2x2, 2x3, 2x4): sector known 1.000–1.000, sector blind 1.000–1.000; spinnet (8/13/18 data qubits at 2x2, 2x3, 2x4): sector known 0.804–1.000, sector blind 0.386–0.600; lsh (12/24/36 data qubits at 2x2, 2x3, 2x4, unsolved register): sector known 1.000–1.000, sector blind 1.000–1.000. A flip is undetected exactly when the flipped string is itself an accepted string of the decoder. In these data the encoding with the fewest qubits (spinnet) also has the weakest sector-known detection (0.804–1.000, against 1.000 for the others). This is an association over three encodings, not a cause: what a decoder can detect depends on the redundant checks the encoding carries (the spin-network flags; the LSH Abelian Gauss-law bits; the 12-qubit code and Gauss checks), and the random acceptance $a$ in T2 shows how small the valid set is compared with all $2^{N_q}$ strings; the qubit count alone is not shown to cause it. Note: `twelve` 2x4 is a sample of strings (the bound is given once, under T2).
- **Shots needed** (per circuit; smallest grid value at which the largest error over 5 seeds is at or below the threshold; range over the 3 encodings and 12 (lattice, point, sector) cells): threshold $1\cdot10^{-2}$: 30–30000 shots per circuit; threshold $1\cdot10^{-3}$: 30–100000 shots per circuit; 3 (encoding, cell, threshold) combinations do not reach their threshold at 100000 shots per circuit (twelve 2x4 $g^2=2$ $B=1$ threshold $1\cdot10^{-3}$, spinnet 2x4 $g^2=2$ $B=1$ threshold $1\cdot10^{-3}$, lsh [36-qubit unsolved register] 2x4 $g^2=2$ $B=1$ threshold $1\cdot10^{-3}$).
- **twelve against the unit codecs.** At the lattices where they differ (2x3, 2x4), record by record (same cell, shots and seed; paired streams): the twelve Ritz value is lower in 335, higher in 2 and equal to rounding (tolerance $10^{-12}\max(1,|E_0|)$) in 23 of 360 records. The ratio of mean errors twelve/spinnet over the 71 (cell, shots) pairs with both errors above $1\cdot10^{-12}$ is 0.80–1.00, and its mean subspace is larger by 0.1–18.8 % (range over cells and shots). The 12-qubit decoder (overlap rule) returns, for every measured string, every label of the target sector whose encoded vector overlaps that string, which adds intertwiner partners within a sampled class; so the larger subspace, and with it the lower error, is consistent with this classical post-processing choice (the subspaces are not shown to be nested, 2 records go the other way, and no control was run). A unit codec could in principle add the class-mates of each sampled label in the same way (not tested here), so the lower error is **not shown to be an advantage of the 12-qubit encoding itself**; a control 'unit codec with class completion' would settle it.
- **Decoder strength plays no part in these SKQD results.** The sampling is noiseless, so the decoder rejected 0 of the 571982400 shots of the 1620 records; the decoder statistics of T2 matter once noise or hardware errors flip bits, which this study does not include.
- **The compressed circuits: a cost answer and, by design, no SKQD answer.** The sampled states are exact coarse-step states (see the protocol under T7), and all three variants reproduce them to the verification error (first bullet), so noiseless SKQD cannot tell `general`, `compressed` and `m7` apart; the comparison of the variants is the cost comparison of T3–T6. A comparison of the variants in SKQD would need a noise model or hardware, which this study excludes.
- **How fast SKQD converges** (shots per circuit needed, range over encodings, points and sectors): 2x2, threshold $1\cdot10^{-2}$: 30 shots per circuit; 2x2, threshold $1\cdot10^{-3}$: 30–100 shots per circuit; 2x3, threshold $1\cdot10^{-2}$: 100–1000 shots per circuit; 2x3, threshold $1\cdot10^{-3}$: 1000–3000 shots per circuit; 2x4, threshold $1\cdot10^{-2}$: 1000–30000 shots per circuit; 2x4, threshold $1\cdot10^{-3}$: 10000–100000 shots per circuit (3 of 12 not reached). At 2x4 the point $g^2=2$, $m=0.375$ needs more shots than the other point. At 2x4 the mean error falls by a factor 4.1–8.6 between 10000 and 100000 shots per circuit (one decade). The totals (circuits times shots) are in T7a.
- **How good the certificates are** (records with `gap_assumption_holds` at 100000 shots per circuit): the Weinstein width $r_H$ is $6.42\cdot10^{-16}$ to $6.30\cdot10^{-2}$; the ratio $r_H/(E_R-E_0)$ of that width to the actual error is, by lattice, 2x3: 271.7–41847.1; 2x4: 109.6–322.1 (a ratio above 1 means the certified bracket $[E_R-r_H,E_R]$ is wider than the real error: the bracket contains $E_0$, T7d, but certifies the energy only to $r_H$). Records at the rounding floor (error below $1\cdot10^{-12}$) are left out of the ratio because it is then undefined: 2x2: 60 of 60; 2x3: 5 of 60; 2x4: 0 of 30 records with the gap condition. Where the gap condition fails (T7d) no bracket is certified at all.

## 4. Problems, assumptions and what this report does not show

- **Recall is tie-dependent.** When basis states of equal weight (related by the reflection symmetry of the ladder) straddle the cut that defines the support, the eigensolver's rounding noise decides which of them is counted, so a recall value can move by up to the number of tie states divided by the support size with no change in physics (audit 004 N1). The tables therefore lead with the captured weight and quote recall only as a secondary, tie-dependent number with its minimum and maximum over seeds; a tie-closed recall range would need the exact ground-state vector, which is not stored in any result file.
- **Certificates.** Only `variational_ok` (always an upper bound), `weinstein` where `gap_assumption_holds` is true, and `kato_temple_exact_E1` labelled simulator-only are quoted; the Kato–Temple interval that uses the second Ritz value is omitted because it is not a rigorous bound (audit 004 N2). 2x4 $B=1$ has no certified lower bound anywhere in the grid (T7d).
- **Shots.** Shots are per circuit; the circuit count differs by cell (T7a) so totals are given. 'Shots needed' is a 5-seed maximum on a coarse grid (consecutive grid values differ by factors of 3.0 or 3.33), not a confidence level and not an interpolated value.
- **Decoder without sector knowledge.** The operational number is the sector-known one (SKQD uses it); the sector-blind denominator depends on the sectors of the basis (same for all encodings); the `twelve` value of the sampled rows (2000 strings per sector) is an estimate, supported by the structural argument and the exhaustive rows at the smaller lattices.
- **T count at equal accuracy.** $T(10^{-6})$ is the T count at accuracy $1\cdot10^{-6}$ *per rotation*, so the total synthesis error bound is the number of rotations times $1\cdot10^{-6}$ (T4, column 'synthesis error bound'). Encodings with fewer rotations (`twelve`) are therefore held to a tighter total accuracy than the others; at equal total accuracy the T count of the encodings with many rotations would be higher than quoted (audit 003 N5). No re-synthesis at equal total accuracy was done.
- **What the verification proves.** The verification columns of every term are a *pattern-complete cover* (`fenc.verify.pattern_cover`; METHODS §8; checked by the locked tests `tests/acceptance/m7/test_verify_patterns.py`): the label cover (one basis state for each distinct local label of the term, in the sectors $2B=0$ and $2$) plus one basis state for every bit pattern of the term circuit's data qubits that occurs in those sectors and that the label cover does not show (for `twelve` hopping terms, every occupation of the sites between the ends). The operator depends on the local label only, but the circuit reads all its data qubits, so a label cover alone proves exactness only on the patterns it shows (audit 003 N1). What is proved: a **term** circuit is exact on every data-qubit pattern of the term circuit that occurs in the sectors $2B=0,2$ (up to the error quoted); a **step** circuit is exact on the reference states (the starting vectors used here). Added to the label covers, from the verification files (term rows with `n_columns` > `n_label_cover` and the added columns): twelve: 48 of 114 term rows, 3712 added columns; spinnet: 12 of 72 term rows, 1272 added columns; lsh: 24 of 72 term rows, 2984 added columns. Plaquette rows have no added columns (the renderer checks this and stops otherwise); it also stops if a verification file is not declared pattern-complete or a term row lacks `n_label_cover`. The errors quoted in this report are the errors on these covers.
- **`spinnet` and `lsh` coincide in SKQD, by construction.** The LSH step is the spin-network step conjugated by a transcoder and the sampler uses the same code words, so the sampled subspaces are identical record by record (T7c); the LSH SKQD results carry no independent information, and LSH differs from the spin network in gate cost and decoder only. All three encodings coincide at 2x2 (every class has one label there); `twelve` differs at the larger lattices because of its two-stage sampling.
- **`twelve` reproducibility.** The `twelve` SKQD records are bit-for-bit reproducible only on the recorded machine and BLAS build with one BLAS thread: string weights that are exactly zero can come out as tiny rounding noise elsewhere and shift the random stream; the sampled distribution is unchanged (audit 004 N3). Rendering this report from the committed JSON is unaffected.
- **$T$ at several angles: limits.** All 21 angle points of a lattice lie on the package line $m=\tfrac3{16}g^2$ (the study has no off-line point; the generic-coupling excess of the `lsh-diag` $T$ is quoted, not recomputed). The 2x4 production angles come from a seeded ARPACK run and are reproducible bit for bit only at one BLAS thread (METHODS §11). The record of calls of `ctx.baseline()` is an audit aid, not a security boundary, and the 48 programs were written before it existed (T11).
- **Not run.** A control 'unit codec with class completion' that would show whether the `twelve` advantage in SKQD is the encoding or its overlap-rule decoder (see section 3).
- **Not in this report.** device noise, hardware runs, static charges; link spin beyond $j_{\max}=\frac12$. The smallest raw error of any record is $-4.00\cdot10^{-15}$ (negative values are rounding), so errors below $1\cdot10^{-12}$ are printed as upper limits.
- **Cross-checks computed by the renderer.** The 'shots needed' values agree with `skqd/summary.json` in 72 of 72 (cell, threshold) entries; the per-step shares in T4 add up to the step totals and agree with `counts/table_variants.json`; the `with_sector` block of every sector-blind decoder file equals the sector-known file (the renderer stops otherwise).

## 5. Owner decisions and open notes

Owner questions Q4–Q10 (`prompts/003`, `prompts/004`, `prompts/005`) and the notes N1–N10 of the audit of milestone 7 (`reports/audits/006-m7-milestone-audit.md`), with what was decided or done and where it shows. Q11 and Q12 are the two items that the planner added in `prompts/005` §10. Numbers in the decision column are computed from the result files.

| # | Question or note | Decision or resolution | Where |
|---|---|---|---|
| Q4 | M7 cost key: CX first, $T(10^{-6})$ alongside | Default kept: key (CX, $T(10^{-6})$, depth, wires), CX first (`prompts/003`). From 2026-11-19 $T$ is also reported at several angles (Q10) and the archive is re-ranked under $\text{key}'$ | T8, T9, T11 |
| Q5 | Shot grid extended by $3\cdot10^4$ and $10^5$ shots per circuit | Default kept: the grid is 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000 shots per circuit | T7, T7a |
| Q6 | Compression loop: at most 52 proposer runs, LSH tasks kept | Default kept: 49 runs recorded in `loop.json` (18/21/7/3 for `twelve-hop`, `spinnet-hop`, `lsh-transcoder`, `lsh-diag`). 48 of them left an archived program (44, counted from the archive digests) or an ideation file (one per task, 4); runs recorded minus archived non-seed programs minus one ideation run, per task: `twelve-hop` 0, `spinnet-hop` 1, `lsh-transcoder` 0, `lsh-diag` 0. The one residual run is the `spinnet-hop` round-5 slot of family F2, counted but not run (cited from `notes/STATUS.md`, not computed) | T8 |
| Q7 | Where the report is written | Default kept: `results/report/five_encodings_report.md` | this file |
| Q8 | Regenerate the 21 verification files on pattern-complete covers and re-render the report | Default kept (plan 004, step 7.0c): the 21 files of that plan (18 general and compressed files and 3 `twelve_r05_F2_005` files) were regenerated; this report reads 27 verification files (18 and 9 of variant `m7`), all on the pattern-complete cover (checked by the renderer, which stops otherwise) | sections 3 and 4 |
| Q9 | Confinement of the proposer | Default kept: the coordinator's confinement check after every proposer run, logged in `notes/STATUS.md` | `notes/STATUS.md` (ledger and log), T8 |
| Q10 | Count $T$ at several rotation angles | Decided by the owner on 2026-11-19: count at several rotation angles. 21 angle points per lattice (16 production angles); every step and term is reported with the minimum, mean and maximum of $T$ over the points; the archive is re-scored under $\text{key}'$ (sum of $T$ over the points). Adopted entries unchanged, `M7_PIN` empty; the adopted entry is the best under $\text{key}'$ in 3 of 4 tasks and is dominated in none (`prompts/005` §3.2) | T9, T11 |
| Q11 | Planner item (`prompts/005` §10): the best `spinnet-hop` entry under $\text{key}'$ against the adopted entry | Best under $\text{key}'$: `r05-F1-005` ($\Sigma_T$ 445020); adopted: `r05-F4-005` ($\Sigma_T$ 445024); adopted entry dominated by: none. Default: keep the adopted entry and report the other in T11; the alternative is a pin with `M7_PIN` (re-runs step 7.6 and the `m7` tests) | T11 |
| Q12 | Planner item (`prompts/005` §10): angle points off the line $m=\tfrac3{16}g^2$ | Default: none added (the study has no off-line point); the excess of the `lsh-diag` $T$ at generic couplings, +14 % to +16 % (testers 057 and 060), stays a quoted number, not recomputed | T8, note N1 |
| N1 | The `lsh-diag` $T$ holds on the line $m=\tfrac3{16}g^2$ | Every angle point is on the line (567 of 567 points of the angles files checked against `skqd.exact.mass_default`); +14 % to +16 % more $T$ at generic couplings is quoted from testers 057 and 060, not recomputed | T8, T9 |
| N2 | Angle-tuned $T$ and build-history dependence | Angle part: answered by Q10 ($T$ at 21 angle points, T9 and T11). Build-history part: not removed. The committed numbers are those of one fresh interpreter per point, a convention (METHODS §9; protocol per variant: `general`: all points in one process; `compressed`: all points in one process; `m7`: one fresh interpreter per point (PYTHONHASHSEED=0) that builds the step first and then the terms; `lsh-diag` archive entries: one fresh worker per build). Quoted, not recomputed: other build orders change the `lsh-diag` $T$ at 3 of 63 builds, all at 2x4, by up to 26 $T$ (planner prototype, `prompts/005` §2, P4), and by up to 72 $T$ in tester 060 (`reports/tests/060`) | T8, T9, T11 |
| N3 | The adopted `spinnet-hop` program contains `return ctx.baseline()` in an exception handler | T11: the adopted entry `r05-F4-005` called `ctx.baseline()` in 0 of 441 builds and returned the baseline circuit in 0 | T11 |
| N4 | Skeleton reorder at special angles | METHODS §14 wording (identical at generic $\theta$; at multiples of $\pi/2$ commuting two-qubit gates may be reordered). The smallest distance of any angle point from a multiple of $\pi/2$ is 0.051$\cdot\pi/2$ (rule: more than 0.01$\cdot\pi/2$); CX identical at every point in 27 of 27 angles files and 4 of 4 rerank files | T9, T11 |
| N5 | Silent fallback to the production circuit at evaluator level | Owner decision of 2026-11-19: say which circuits are uncompressed. T10 (steps: 0 fallbacks to `ctx.baseline()` in the circuits of the steps) and T11 (archive entries: 0 of 44 non-seed entries have a build that called it, 0 delivered it; the 4 of 4 seeds are the positive control); rule for a future evaluator in METHODS §14 | T10, T11 |
| N6 | Provenance flag on archive entries | Every archive entry reproduces its archived cases at $\theta=0.37$ in a clean tree (48 of 48); rule for a future loop (a dirty flag scoped to `src` and `vendor`) in METHODS §14 | T11 |
| N7 | LSH-transcoder corner don't-care map | No change: the two corner inputs occur in no code word of any sector (audit 006, A3) | T8 |
| N8 | `m7` caches and missing-entry behaviour | No code change: no pin is set (none, from the `m7` counts files) and every task has an adopted entry (4 of 4); the limitation is stated | T8 |
| N9 | Unit test asserting a file mode that git cannot store | Fixed by the planner (`prompts/005` §3.4): the test now asserts the sha256 of all 48 archived programs; `python -m fenc.compress.archive --task T --lock` restores the read-only modes after a clone | T11 (archive integrity) |
| N10 | Process deviations | Recorded in `notes/STATUS.md` (ledger and log); none changes a number or a validity verdict; the families run per round are listed in T8 | T8 |

## 6. Provenance

131 source files; git commits of the study at which they were produced: `0046a7c4`, `087e3155`, `17869f75`, `519ba460`, `5eadada3`, `84e1850d`, `88012b39`, `94942b5d`, `a1bd38a4`, `fedebf5a`; package commit(s): `1c95aafe`. All 131 files have `git_dirty_study: false` and an empty `provenance_errors` (the renderer stops otherwise). Files regenerated before the `threads` field existed carry no thread record: their CX, CZ and $T$ counts do not depend on the BLAS thread count (the rotation counts at 2x4 can move by ±1 with the last bits of $\Delta t$, audit 004 N7).

| file | sha256 | git commit | git_dirty_study | git_dirty_package_src | git_dirty_data | package commit | run (UTC) |
|---|---|---|---|---|---|---|---|
| models/ks_references.json | 5fc38d85f01da3065a23c23fe1f02eb62160321f8f2d1e5f848c8e25a2840f28 | a1bd38a4 | False | False | False | 1c95aafe | 2026-11-17T05:13:19Z |
| decoder/lsh_2x2.json | 8243e8a07ea95ddf662723879a925c0093542d6d700ba085a24bdbfa27d51700 | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/lsh_2x2_nosector.json | e9ec6a66a30c29446de5ed91a95c21d392be7b1123018e121a9106a4a3bbdcdb | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| decoder/lsh_2x3.json | 93d5c7d501dbaa48858da17ccd811079c9edd51be1ea8f3eb8b40246e7c8ac27 | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/lsh_2x3_nosector.json | 6d246df1de44feaec46b8c8a63d813e023ec1f6bfc130c974e79e8743ce9167e | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| decoder/lsh_2x4.json | 02d5f0aa222dd238b6ed258bdc7607d8a99d9222806f910bbd3b985e1a39c902 | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/lsh_2x4_nosector.json | 4514c1dc3821b0aa027e8c99d5eaef22be3be22c9dbd2288bf66cc55e6d1df3f | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| decoder/spinnet_2x2.json | 77a68e8a5a395c22a6eeadf005e3e00e3b630dbd2daac2baba69b6c86ded4aa3 | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/spinnet_2x2_nosector.json | c22991f11da5e03789ea27b54644799542b6e361d859c82430f808f2529b7ad0 | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| decoder/spinnet_2x3.json | d08e04129838489f0e31f88659e205537157f4e06b7d892a6d6d50eefe96e7ea | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/spinnet_2x3_nosector.json | a2c925fe40c65112634de7e1b78e89697c3e597c24bbb31b54a7ac558533c161 | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| decoder/spinnet_2x4.json | 996fe787a18772203ce1676a971b97ac9e34d3681a24542ee2af0178723d8734 | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/spinnet_2x4_nosector.json | d011c9da2e0f7e0ec588a435fdefbf596c705fa7c1810a6163b6b35102fc071e | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| decoder/twelve_2x2.json | 88d77100041e22d494af4cf65267d8b8626467b720a2a33d60834b51a76bebc5 | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/twelve_2x2_nosector.json | 00f7b1cbcc7a844d6dcf28018e026fb57b7a924cd08ff56b77086a43e85e4734 | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| decoder/twelve_2x3.json | 3e210e2b4b02ab15a921a16ebf011ea2369f8cedcb3eee5f4f66b6c3dd916cef | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/twelve_2x3_nosector.json | 7ddf4e97f02ff5cbd843d1bf54ed34cbdd2ed0d987fffd23892de1e1325d579c | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| decoder/twelve_2x4.json | 2625ac96b6b53d3d46efeec0df801dc3a3d38856fed773ea0d6d37f7f79428fe | fedebf5a | False | False | False | 1c95aafe | 2026-11-17T05:27:21Z |
| decoder/twelve_2x4_nosector.json | 9f5674f30de83663d71bb664dd74f3f4c1d17db0252740dfec88ac3a3380fd87 | 0046a7c4 | False | False | False | 1c95aafe | 2026-11-17T12:06:14Z |
| counts/compressed_lsh_2x2.json | be6d1b38c2f0c6142e1119b807d666774949a4a55672190c3409716a48868911 | 84e1850d | False | False | False | 1c95aafe | 2026-11-17T12:11:26Z |
| counts/compressed_lsh_2x3.json | f0baa313be8102f498fa0599ee4c0ffb819cee6d9c245f248b8e3de8d78bdf72 | 84e1850d | False | False | False | 1c95aafe | 2026-11-17T12:11:33Z |
| counts/compressed_lsh_2x4.json | 43533043bc38f9054d76cde169d02496309c6f563904cf598934c6cdace9ef36 | 94942b5d | False | False | False | 1c95aafe | 2026-11-17T13:11:16Z |
| counts/compressed_spinnet_2x2.json | 0470d49f37e7e464b993d95e8e6a672259caced9790d5a71f081830c1a6461d6 | 84e1850d | False | False | False | 1c95aafe | 2026-11-17T12:11:27Z |
| counts/compressed_spinnet_2x3.json | 04465496a536d3b5dc639cc4709f8350ecca8375b4f12fa21f00433131fee314 | 84e1850d | False | False | False | 1c95aafe | 2026-11-17T12:11:35Z |
| counts/compressed_spinnet_2x4.json | 9a4066cc8c6e91c750d11c78e906b8eef499038f916fbfa8ec6756b0153792a7 | 94942b5d | False | False | False | 1c95aafe | 2026-11-17T13:11:34Z |
| counts/compressed_twelve_2x2.json | e09d13893467c79b8eec98b73617f248db5d9d326b6007a85fba1ff6e410745b | 84e1850d | False | False | False | 1c95aafe | 2026-11-17T12:11:26Z |
| counts/compressed_twelve_2x3.json | 4ad4bc7340cdc30bd49bf7f880e49712847b42a0583fb08a3af0b97b52e45fd2 | 84e1850d | False | False | False | 1c95aafe | 2026-11-17T12:11:46Z |
| counts/compressed_twelve_2x4.json | b2bf1a918fb46583a5891796e0a77714fe38a4b4122e74e1e17606b52bf6b2ee | 94942b5d | False | False | False | 1c95aafe | 2026-11-17T13:11:31Z |
| counts/general_lsh_2x2.json | 5658d9d0c52cccd6ba90ea9df896e1e6ad05e90043408d79bd9330ae7725090a | 519ba460 | False | False | False | 1c95aafe | 2026-11-17T07:36:44Z |
| counts/general_lsh_2x3.json | 62d9c570786217da4a196b46317eded65874168530ae15a14c78e0419e9e8205 | 519ba460 | False | False | False | 1c95aafe | 2026-11-17T07:36:44Z |
| counts/general_lsh_2x4.json | 88b23d2b2b8a64530357fb799b0a737a5ba61b5b3b09a081e6c28ba4c135572a | 94942b5d | False | False | False | 1c95aafe | 2026-11-17T13:07:53Z |
| counts/general_spinnet_2x2.json | d485b62c48a0b38aaa8aaa7641aa43a9b1ead6f01bb6a1d278b040f4f5bea982 | 519ba460 | False | False | False | 1c95aafe | 2026-11-17T07:36:44Z |
| counts/general_spinnet_2x3.json | 467c96ce7839f6e8421be9122e53cf364b9a6c0dd10dfa98efa21ff4a6ca356f | 519ba460 | False | False | False | 1c95aafe | 2026-11-17T07:36:44Z |
| counts/general_spinnet_2x4.json | 59acbd0b5b51ee58425f42c331aec0a5809423f346e02d3c9a7364f02c472483 | 94942b5d | False | False | False | 1c95aafe | 2026-11-17T13:07:53Z |
| counts/general_twelve_2x2.json | bd120eeb2bcf52d4fc565d913a002ae0ef6e82763bf9169ab1bea18e9cc4eb15 | 519ba460 | False | False | False | 1c95aafe | 2026-11-17T07:36:44Z |
| counts/general_twelve_2x3.json | a610b84208102b6491071bbc3087951f62fd9e1c27fb0e7611c013fac5f59181 | 519ba460 | False | False | False | 1c95aafe | 2026-11-17T07:36:44Z |
| counts/general_twelve_2x4.json | 09c98b1dda9c02fac79cf924b3264d4f640fa7b1a95ab13c7c3ed0f8422e7654 | 94942b5d | False | False | False | 1c95aafe | 2026-11-17T13:07:53Z |
| counts/m7_lsh_2x2.json | 340387477232cfa305a8df7fa9bc7ff01449bbe2c191f69884fd94bf298d6a9a | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:31Z |
| counts/m7_lsh_2x3.json | 7af00d6f8269314031aa36dcb2b0c50cfc6df7bc4c872bdf7a8e3517f45b914c | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:00Z |
| counts/m7_lsh_2x4.json | 8bd5d171200dd66b7e9420ed107d1bcb924b623c21f272400ec8905dc9739bb8 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:45Z |
| counts/m7_spinnet_2x2.json | 1755ca94c3f38c356cb55613dc573e14bdbeaa66ae14ddcad584ab466e922bc5 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:31Z |
| counts/m7_spinnet_2x3.json | 094d8ac33f83043a6cbcd194bd40541e569ff2a6dd98061cb2b5de05fbed7eb5 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:20Z |
| counts/m7_spinnet_2x4.json | 80ce6e5aedb60e3b8e786aa8fddb885df1867347feeda464f942d87ab16c316e | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:15:36Z |
| counts/m7_twelve_2x2.json | 166096406842394f2496ea947777ba3c1515dffdcc0c9db76dbc0323b0a22423 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:31Z |
| counts/m7_twelve_2x3.json | 6b55bcfd948f1f44102742d63f0acf13958965e55aaa8266ff02ab5f73167b83 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:45Z |
| counts/m7_twelve_2x4.json | a5abc2462bf89f36169c33f6a776dc2de7ee5547f012442c4e07d975004a3109 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:17:00Z |
| counts/table_variants.json | 2fe85fa8df6e2108dc9c1e790f034ffefbeb71e27e87b9e3a8f5b04e80738fbf | 94942b5d | False | False | False | 1c95aafe | 2026-11-17T13:16:48Z |
| verify/compressed_lsh_2x2.json | 29cb34b7e1dacc0311f7eb0df826d988a17ce588aef1af3a969f7ae22c11aba1 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:30Z |
| verify/compressed_lsh_2x3.json | c8c4266f42660ba37fb2d8a06652fdbca9f7111fac7b86ef6b79261c8bc4ced1 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:15:13Z |
| verify/compressed_lsh_2x4.json | 61c535818fcec5c6b845f0efac3bf6e02d92846cc05a7a6670a70166006c0e6c | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:12:38Z |
| verify/compressed_spinnet_2x2.json | 33165e77209b70b2d802b42fd9b74c2152c7115278c0a39d1befc5330dd025cc | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:22Z |
| verify/compressed_spinnet_2x3.json | 2663295fb9c19de425960adaffc439b550f10d99ebf07a103fe211fde2d91bb2 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:16:53Z |
| verify/compressed_spinnet_2x4.json | 5b4d4ed68c78e66a2ae7f5a240516febfc442fd9756ff4fd7e450ca7c6948c7d | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:12:38Z |
| verify/compressed_twelve_2x2.json | 23f6c59850a991d69a8c92e1b8bc11f88df6b648345bc55943e0523017ce4d07 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:37Z |
| verify/compressed_twelve_2x3.json | a0902bbaf7e47e58c82bb017225897c4643cea6799069d48557893d12d2f588e | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:18:21Z |
| verify/compressed_twelve_2x4.json | f998113903b327ebe1eb5f17579870dcd733382206a953acdc2784786984e302 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:12:38Z |
| verify/general_lsh_2x2.json | b24e98d93328586432f2ce94716643e315ead96307c646416ec2289c70997944 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:27Z |
| verify/general_lsh_2x3.json | cc2b923a832d4de3dafcb09b6067497a17a642deb9094cc64185c55a3b7e59e2 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:14:52Z |
| verify/general_lsh_2x4.json | 1f23a46c889a6a2211286709d25207c80fe2ab00b46932288305606549a87e35 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:12:38Z |
| verify/general_spinnet_2x2.json | ecabe50d2187c4b266d883da6236d58eacdecd013fe2f5096f8e7f7007d2cc03 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:18Z |
| verify/general_spinnet_2x3.json | ddd2b9c1d858d87493eff26d4b2e5f791b937514636f3ad2fd23267bec47f8d3 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:16:25Z |
| verify/general_spinnet_2x4.json | 0b0e4984eb823dd1b61748bc52e318cb6d5d218eb158fde2a284321835f9cc2d | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:12:39Z |
| verify/general_twelve_2x2.json | 038fec308840a4aa6eaa125bc116e9b9270eb03b31aa56a7f42777f4c2843e5f | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:31Z |
| verify/general_twelve_2x3.json | 163ed47e245c597600288c329623bbbaec19ca33accd473b8a12f05073d02f4e | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:50Z |
| verify/general_twelve_2x4.json | c0b80f656203f5170939a336a3ca7a76b3785e7c099d4c48e03702c82092959f | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:12:38Z |
| verify/m7_lsh_2x2.json | 9315e13f91a7d5e94a7a4588f345e7fa12bdbdb7dbf5f0e9cef6a3c17f249f17 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:45Z |
| verify/m7_lsh_2x3.json | 57a228635c414c501ac436c080b8f641b1c937cacbf778161aa9f9a325c8d89e | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:18Z |
| verify/m7_lsh_2x4.json | d7d92bbfc704c99a922fb0c524994db2099f9229a19be35d89326c3fe9d8fb2f | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:15:13Z |
| verify/m7_spinnet_2x2.json | c335066f4b636d53ee51f2e90548f7a8e3bbab739c55d8edb6d4d67b2361b3e7 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:54Z |
| verify/m7_spinnet_2x3.json | 92f6932d91631df7255d22eeab2ef79263af37a6117cd5962ada38c2c387e9d7 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:49Z |
| verify/m7_spinnet_2x4.json | aeb583b5f61cf36dabd6a39de1685de5018695f183a9bd074f9dd74e217d59d7 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:16:29Z |
| verify/m7_twelve_2x2.json | 67764ee0cf9faee2ff5dbf92a163d0dbbddac7ce0fcb7d02fe2b7eb7bfc99689 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:36Z |
| verify/m7_twelve_2x3.json | ce92be90f28003c7634cb321281ad626f271fd34b7938d3c3a8f131966df6ab8 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:51Z |
| verify/m7_twelve_2x4.json | b585e26f71058b195b92d1dbca77fb82dcdd0dad6fc2b961585d9dcab6c054b1 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:13:31Z |
| verify/twelve_r05_F2_005_2x2.json | edc30c6efb8094ece5e96bff7894e46715ea7567a9a1b4fef0f1877047a62de0 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:45Z |
| verify/twelve_r05_F2_005_2x3.json | c4a988e425cca50420b6bf729de301423471e404df529b6774d1f2a064e58437 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:19:08Z |
| verify/twelve_r05_F2_005_2x4.json | 87d7dc7ccc0b5b0ae1272924f458713d6dd9bfa63dd2c08fafef21674b5b4729 | 5eadada3 | False | False | False | 1c95aafe | 2026-11-17T18:17:16Z |
| skqd/lsh_2x2_g2.json | e315632f2c42cf6eab9b93711dbdb20554324e1b3867eadbe7c688380e1e9e4b | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:57:59Z |
| skqd/lsh_2x2_g4.json | ddb4d09ae3670a97fefd4d7aa9911d6074522e7e3deb69209b49519111a8e1e5 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:57:59Z |
| skqd/lsh_2x3_g2.json | e56d7bed9ef27a3790d165877402963271069bbae5bf21b752f907c568d06240 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:56:09Z |
| skqd/lsh_2x3_g4.json | 12f865f85c60f57e2a6f4c2341f617191d972f28c70bea9e42682facb02a97ff | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:56:06Z |
| skqd/lsh_2x4_g2.json | 0cb7e0a8268dda4c54b1dcd2491ebebdb97e18809211a5bf377a6cbd9932c256 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:54:50Z |
| skqd/lsh_2x4_g4.json | e7f3f95093e1141de8b1399bfc7e1cb733f25845a61239949bfb34473dd63981 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:54:50Z |
| skqd/spinnet_2x2_g2.json | 13f4a86a246679f53e5a6b41fff14e351aac8b83a584053ddf8f856821bba732 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:58:20Z |
| skqd/spinnet_2x2_g4.json | 97413f0731ae048ce8156c0b68155f2069c7667f5feeb6e33c36efdc051afbe3 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:58:19Z |
| skqd/spinnet_2x3_g2.json | 4326e33de8162accfc0393d4d36bd7c1a9f3e044033a1f997251cdbd7ec30e9d | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:56:57Z |
| skqd/spinnet_2x3_g4.json | 6001effb56b66d06e62309c9c7c55c0dcc7aa1ffa365ac58b839e44165bfd70e | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:56:54Z |
| skqd/spinnet_2x4_g2.json | b929b558dd2f67ccb8eec7306952d4a3f052677ef3e3af0d423580c9d6b63cb0 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:54:50Z |
| skqd/spinnet_2x4_g4.json | 69b208bfeded91f64fcd639949cd1f6236e64a1eef61b73cec943e24e9e6b3ec | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:54:50Z |
| skqd/summary.json | a0d221f090fb9e0a5b8e34bb74aa5d962f777abc24498207dde4f4ee815c7115 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:58:20Z |
| skqd/twelve_2x2_g2.json | 6a51d7bca588eacf426843634e319b1672e1559b64dfa562962087ca64d4312b | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:58:01Z |
| skqd/twelve_2x2_g4.json | a7ce9745e3e5ca3cbc791cd65eb8aa71674e3a9d8ea56a2cbba2607c347f413e | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:58:00Z |
| skqd/twelve_2x3_g2.json | fa73643f3a7ea04980be3e59eabd18fcfc3e1cefd640ebb88ddfebd8956cb69c | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:57:54Z |
| skqd/twelve_2x3_g4.json | 0ceeda960a42b8a720fa38045f9beb1c65321e181dd3c4ead80d4f7641356f84 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:57:44Z |
| skqd/twelve_2x4_g2.json | 29faeb8bb841223f2c68a11cf2230dff747b1fe046a7e79548f0a5f8b6538910 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:54:49Z |
| skqd/twelve_2x4_g4.json | 4b4a46d38ceb97374b56b7da491f14e2746e55ef619b45449db8de2e72b6c508 | 88012b39 | False | False | False | 1c95aafe | 2026-11-17T14:54:50Z |
| compress/lsh-diag.json | c770fd2e8b74fe260b2258cb662821d2138b40fb5927cacac60aa4cc507ed1e1 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:18Z |
| compress/lsh-transcoder.json | a4e9f542903306f9105b450e8cd4c9094e1d3dde03b8ade164d26859d40147f2 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:18Z |
| compress/spinnet-hop.json | 237caa1cb8f12f63791dc23a3e97de4759cf47b1c6b24bb68dad487787b00629 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:18Z |
| compress/twelve-hop.json | f722a6cdf32de2b31d3e469d9e346351ad01fb23d641bbbaf0db3c63c1d85080 | 17869f75 | False | False | False | 1c95aafe | 2026-11-18T22:14:18Z |
| angles/compressed_lsh_2x2.json | 377b0afc893769ce88b9b713df121bedbae4a3ed7ac748a56e4564d18ddf7ca6 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:12:21Z |
| angles/compressed_lsh_2x3.json | d0b842b53a2c2c736558b806ba9a19e28d56ffb33dc483d01b76d0b58cca95f7 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:10:45Z |
| angles/compressed_lsh_2x4.json | dc3b896b8ae3c4b98fa7921deca7b2d3f902e0af673e80e5830aefc10eaf12d6 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:06:36Z |
| angles/compressed_spinnet_2x2.json | 19305513a7c15f769c688267de4c164378e0616df5d3aaec2a2f3668930705ae | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:11:43Z |
| angles/compressed_spinnet_2x3.json | 40b3a5cf580a05fd10605e98e2584826b752c51def15468e94808e37be98933e | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:10:05Z |
| angles/compressed_spinnet_2x4.json | 6a4966542b4ecac977381594d3a6b4a4a03013dacbd4fb07a76520584dddf454 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:06:36Z |
| angles/compressed_twelve_2x2.json | e5baaa6fcb6ed560b48de7afdc477a7fdd8e30cdbdd714b87402602a95955879 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:12:51Z |
| angles/compressed_twelve_2x3.json | ca46621f930aff10544e45650b68908b713a7bfbfebaa5c83a08a753747f8b34 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:10:57Z |
| angles/compressed_twelve_2x4.json | 739c75e5f6548de06262a612daa2fb84fef93b81155fc656a3b1a7eea420dd14 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:06:36Z |
| angles/general_lsh_2x2.json | 1c60843eca8420625281808e7e5f35fd7c630ca97c9bc85fa3a886f9373cd00d | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:12:35Z |
| angles/general_lsh_2x3.json | 224bf8191e6915e2cdbd97f5f1468bfa7bc86d614eb1b0e02e1474a93f2ec287 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:10:51Z |
| angles/general_lsh_2x4.json | 28e9b1c8d6c3c6a93134b480c4a05eda05cb21b706d3688e617437d551819fa2 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:06:36Z |
| angles/general_spinnet_2x2.json | 398ead083c299e1d14e6f2e873089fcf2c508e7002297eca759eb52ba50e3137 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:12:00Z |
| angles/general_spinnet_2x3.json | a5a1fcb6f383d6060ee0a8c8a1cad441c6f1f514d9a5f41bc80bf72e32be6073 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:10:06Z |
| angles/general_spinnet_2x4.json | 3ec68b82d56f40a7230bed92cc4564c948d443ce9c6c8cfe2f92489ec8b01614 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:06:36Z |
| angles/general_twelve_2x2.json | 3e85dc506053743d953b9510cab4f4f93a52becbe8bfa09054d35b643aec3af4 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:13:14Z |
| angles/general_twelve_2x3.json | f78a90417a3a8efa4e3628fc7ecc768a13a962ba63120b1cc2ffc709840bb65d | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:11:32Z |
| angles/general_twelve_2x4.json | 3eb090065520eb39c54aacf1203e55e96be8a3106b27c6010c8e3ee9f89d967e | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:07:08Z |
| angles/m7_lsh_2x2.json | 75a1c2191b85c1b07918e7600094a75a1217815a6d6509ccceeffbd5a60d8f55 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:12:13Z |
| angles/m7_lsh_2x3.json | 4018334f9da0d1bdc42f50800e5c5637b3934c7e82066cd2a5e305ee5fe6753d | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:10:35Z |
| angles/m7_lsh_2x4.json | 92919f327e1157d8d715c8eb9dc4895fcf7582fccd253ebcb994536ed414dca4 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:06:36Z |
| angles/m7_spinnet_2x2.json | 787f2e1c729ce6f75384dfc173965949c18f57d0808d8c8b4279ab22a2e984a3 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:11:37Z |
| angles/m7_spinnet_2x3.json | 12341d62b297a2e3192f89d91686493d55273a03252f7e9d14b67f172665ecdb | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:07:45Z |
| angles/m7_spinnet_2x4.json | 9f8f1b7b3a8c887ac480952f93df11fe8b14f5ebf17bdb9124bbb8fccb1b7aba | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:06:36Z |
| angles/m7_twelve_2x2.json | a3ebe946709a50100cf91f98859c1819f9e84131c8045e085336bb831fba3b82 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:12:38Z |
| angles/m7_twelve_2x3.json | 52ac3599d84f320bcfc4d7c4840f7f33c01c548b13e4b2c266bec01c2247269c | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:10:53Z |
| angles/m7_twelve_2x4.json | 9bb97ec1007c2a77005fa0a904ccb3c4d4be27bbab3b3f1a023a75ea937873e5 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:06:36Z |
| rerank/lsh-diag.json | 3d53bb2c4db87fecd6ff782a26da107ad6d4b76983f4168a105db8fcb2441d6f | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:39:12Z |
| rerank/lsh-transcoder.json | b1081117804a1c49f87eaa7eb0830ca151c7de560b2dfe1bbf8d47ab49110078 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:39:11Z |
| rerank/spinnet-hop.json | 3a6dc1090371439ffa57c8a60d748269c5e97dd45c82487b65515b7f6b8235e1 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:39:11Z |
| rerank/twelve-hop.json | 678b6307c585e46d6374c7bb608acd222ece235ae1970778d0bd6d7945d9fe26 | 087e3155 | False | False | False | 1c95aafe | 2026-11-19T19:39:11Z |
