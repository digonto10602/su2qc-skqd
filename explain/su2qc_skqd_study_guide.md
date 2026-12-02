# su2qc-skqd: a self-contained study guide

Written 2026-11-30 from the repository `su2qc-skqd` (branch `master`, last commit at writing time `65f1af05`).
The guide is meant to be read with no access to the repository.

## 0. How to read this guide

- **Where numbers come from.** Every number is copied from a repository file, and the file is named next to the number (short keys are listed in 0.1). No number here was computed for this guide, with one exception: a few simple pieces of arithmetic that show where a quoted number comes from. Those are marked **[own arithmetic]**.
- **My own words.** Any sentence or label that is my explanation, my interpretation, or a name I made up is marked **[own]**. Everything not marked [own] restates a repository file.
- **Math notation.** Math is written in plain text, for example `H = H_E + H_B + H_hop + H_m`. Longer formulas are in code blocks. `^` means "to the power", `Σ` means "sum", `†` means "Hermitian conjugate" (the complex-conjugate transpose of an operator), and `h.c.` means "plus the Hermitian conjugate of what came before".
- **Disagreements.** When two files disagree, both values are given and the newer file is named. Section 10.2 collects all of them.
- **Scope note.** On **2026-11-30** the owner limited the current study to the 2x3 and 2x4 ladders (`noisy_encodings_skqd_v1/notes/PLAN.md`). The 2x2 ladder is out of scope from then on. Its numbers are kept here because the earlier work and the paper use them.

### 0.1 Source keys

| Key | File (path from the repository root) |
|---|---|
| MAN | `proposal/SU2QC_Project2_rev2_SKQD_Implementation_Manual.md` (the project manual, rev. 2, 10 Sept 2026) |
| PAPER | `paper/v5_noiseless/sections/{background,compression,results,conclusions}.tex`, `paper/v5_noiseless/tables/*.tex`, macros in `paper/v5_noiseless/tables/numbers_v5.tex` |
| CLAUDE | `CLAUDE.md` (project operating manual and status summary) |
| RUNBOOK | `RUNBOOK.md` (engine and HPC policy) |
| EXPL | `explain/index.html` and `explain/data/{spectra_vs_g2.json, b1_location.json, b1_states_2x3_g2=4.0.json}` |
| FENC | `five_encodings_skqd_v1/results/report/five_encodings_report.md` (tables T1..T7), plus `five_encodings_skqd_v1/docs/METHODS.md` and `five_encodings_skqd_v1/README.md` |
| NPLAN | `noisy_encodings_skqd_v1/notes/PLAN.md` |
| N000 / N001 / N002 / N003 / N007 | `noisy_encodings_skqd_v1/reports/000-inventory-and-timing.md`, `001-pricing-and-device-specs.md`, `002-...` (in progress), `003-ibm-ionq-costs.md`, `007-...` (tester preregistration) |
| NSHOT | `noisy_encodings_skqd_v1/results/plan/shot_plan.json` |
| NCAMP | `noisy_encodings_skqd_v1/results/campaign/{queue_plan.json, validation_speedups.json, logs/queue.log}` |
| NB1 | `noisy_encodings_skqd_v1/packages/STATUS_b1_paused.md` |
| C24 | `2x4_compression_using_ai_v1/README.md`, `notes/008`, `notes/011`, `reports/004-c4-c3-second-round-and-2x3.md` |
| NZ002 / NZ004 | `2x4_compression_using_ai_v1/noise/reports/002-...md` (noise models), `.../004-noisy-skqd-campaign.md` |
| LAD | `ladder_2x5_2x6_v1/notes/STATUS.md`, `ladder_2x5_2x6_v1/reports/tests/002, 003`, `ladder_2x5_2x6_v1/results/pilot_skqd_2x5_2B=*.json` |
| CNL | `compressed_noiseless_v1/reports/002-noiseless-compressed-2x4-gpu.md` |
| AER | `aer_readback_bug_v1/reports/001-aer-save-amplitudes-blocking.md` |
| GPU | `gpu_env_v1/reports/001-gpu-env-validation.md` |
| R:<name> | `reports/<name>.md` at the repository root, e.g. R:K1_2x3_fpilot |

---

## 1. What the project is

**One sentence.** The project computes the lowest energies of a small model of the strong force (an **SU(2) lattice gauge theory**, defined below) on narrow strips of lattice called **2xLx ladders**. It uses a hybrid quantum-classical method called **SKQD**, and it asks what this would cost on real quantum computers. (Source: MAN; CLAUDE.)

Plain-English unpacking **[own]**:

- **Gauge theory.** A theory in which forces are carried by fields that live between particles. The strong force, which binds quarks into protons, is one. **SU(2)** is the simplest non-commuting version: quarks carry two "colours" instead of the three of real QCD. It is a standard test bed.
- **Lattice.** Space is replaced by a grid. Quarks live on the grid points (**sites**). The force field lives on the connections between them (**links**).
- **2xLx ladder.** A grid that is 2 sites wide and Lx sites long. It looks like a ladder: two rails joined by rungs. The project studies Lx = 2, 3, 4, and, in a sizing study, 5 and 6.
- **Hamiltonian.** The energy operator. Its lowest eigenvalue (the **ground-state energy**, E0) is the target.
- **SKQD (sample-based Krylov quantum diagonalization).** A quantum computer runs short time evolutions and is measured many times. Each measurement gives a bit string, which names one classical basis state. A classical computer collects those states and diagonalizes the Hamiltonian restricted to them. This gives an upper bound E_R on E0, together with certificates of how close E_R is. Section 3 covers the method.
- **"Neural-enhanced"** appears in the project title (CLAUDE). No neural component is part of the results described in this guide **[own observation: I found none in the files read]**.

**Main threads of work** (dates from the files named):

| Thread | Folder / files | State on 2026-11-30 |
|---|---|---|
| Physics core, exact spectra, gates E1-E3, S1 | `src/skqd/`, `validation/`, MAN | done; reproduces the manual's tables |
| Noiseless SKQD paper (v5) | `paper/v5_noiseless/` | written; numbers in `numbers_v5.tex` |
| Circuit compression with AI agents (2x4, then 2x3) | `2x4_compression_using_ai_v1/`, `2x3_compression_using_ai_v1/` | done; compressed 2x4 step 71548 -> 1492 two-qubit gates |
| Noisy simulation campaign on Quantinuum noise models | `2x4_compression_using_ai_v1/noise/` (NZ004) | done 2026-10-30 |
| IBM hardware attempts (H0 on ibm_fez, K1 on ibm_kingston) | `reports/`, `validation/` | NO-GO verdicts |
| Five encodings comparison | `five_encodings_skqd_v1/` | milestone M8 closed; one check (prompts/006) unfinished |
| Ladders 2x5 and 2x6 | `ladder_2x5_2x6_v1/` | M1-M2 done, M3-M6 not started |
| Noisy encodings study (current) | `noisy_encodings_skqd_v1/` | running (Section 9) |

---

## 2. The physics

### 2.1 The ladder and its labels

(Source: CLAUDE rule 2; MAN; `src/skqd/lattice.py` as described in CLAUDE.)

- A site has coordinates (x1, x2). x1 = 0..Lx-1 runs along the ladder, and x2 = 0 or 1 runs across it.
- **Site index:** `s = x1*Ly + x2 = 2*x1 + x2`, because Ly = 2.
- **Links** point in the +x direction (along the rails) or the +y direction (the rungs).
- **Counts** for a 2xLx ladder: `2*Lx` sites, `3*Lx - 2` links, and `Lx - 1` plaquettes. A **plaquette** is one square cell of the ladder.
- **Corner sites** are s = 0, 1, 2Lx-2, 2Lx-1. Each touches 2 links. **Interior sites** touch 3 links.

| ladder | sites | links | plaquettes | corner sites | interior sites |
|---|---|---|---|---|---|
| 2x2 | 4 | 4 | 1 | 4 | 0 |
| 2x3 | 6 | 7 | 2 | 4 | 2 |
| 2x4 | 8 | 10 | 3 | 4 | 4 |
| 2x5 | 10 | 13 | 4 | 4 | 6 |
| 2x6 | 12 | 16 | 5 | 4 | 8 |

[own arithmetic from the formulas above]

Example, 2x3 [own drawing from the index rule]:

```
x2=1:  1 ---- 3 ---- 5
       |      |      |
x2=0:  0 ---- 2 ---- 4
     x1=0   x1=1   x1=2
```

### 2.2 What lives where

(Source: MAN; PAPER background.tex.)

- **Quarks (matter).** Each site holds a **staggered fermion** with two colour components. A staggered fermion is a lattice way of placing quarks in which alternate sites act as "particle" and "antiparticle" sites. The site **occupation** n_x (the number of quarks on the site) is 0, 1 or 2.
- **Gauge field (links).** Each link carries an SU(2) "electric flux" quantum number j_l. In this project j_l is **truncated** at `j_max = 1/2`, so `j_l` is 0 or 1/2.
- **Intertwiner.** At an interior vertex where three flux lines meet and n = 1, the colours can combine into a singlet (a colourless combination) in two different ways. A label `ι = J12`, taking the value 0 or 1, records which one. The basis state is therefore
  ```
  |b> = |{j_l}, {n_x}, {ι_x}>
  ```
- **Physical states per vertex** (MAN vertex table): a corner has **6**, an interior vertex has **13**. The 13th interior state is the second singlet of four spin-1/2 objects, `(1/2)^⊗4`.

### 2.3 Gauss's law

(Source: CLAUDE rule 2; `src/skqd/su2.py` as described there; MAN.)

Gauss's law is the rule that only colour-neutral configurations are physical. At every site x and for each colour direction a = 1, 2, 3:

```
G_a(x) = Σ_{links leaving x} L_a  +  Σ_{links entering x} R_a  +  Q_a(x)  = 0  on physical states
Q_a = ψ† (σ_a / 2) ψ          (matter colour charge; σ_a = Pauli matrices)
L_a = -J_a^T,   R_a = +J_a      (left and right generators on a link)
[L_a, U] = -(T_a U),   [R_a, U] = +(U T_a)
```

- **L_a and R_a** are the colour "rotations" acting on the start and end of a link.
- **U** is the link operator, a 2x2 matrix of operators that moves flux.
- **T_a** are the SU(2) generators.

These sign conventions are fixed in the package. CLAUDE says not to change them without re-running gates E1-E3.

### 2.4 The Hamiltonian

(Source: PAPER background.tex; MAN.)

```
H = H_hop + H_m + H_E + H_B

H_hop = -1/2 Σ_{l = (x -> y)} [ η_l ψ†_{x,i} U_ij(l) ψ_{y,j}  +  h.c. ]
H_m   =  m Σ_x (-1)^(x1+x2) n_x
H_E   =  (g²/2) Σ_l j_l (j_l + 1)
H_B   = -(1/(2 g²)) Σ_P ( W_P + W_P† )

η_l = i                     on x-links
η_l = (-1)^(x1+x2) of the start site   on y-links
W_P = Σ U_ij(l_b) U_jk(l_r) U†_lk(l_t) U†_il(l_l)
      (counter-clockwise from the lower-left corner: bottom, right, top, left link)
```

The terms, in words **[own]**:

| term | name | what it does |
|---|---|---|
| H_hop | hopping | Moves a quark across a link and changes that link's flux at the same time, so Gauss's law stays satisfied. η_l is the staggered-fermion phase. |
| H_m | staggered mass | Costs energy m per quark on "even" sites ((-1)^(x1+x2) = +1) and gains m on "odd" sites. |
| H_E | electric | Costs `(g²/2) j(j+1)` per link. For j = 1/2 this is `(g²/2)*(3/4) = 3g²/8` per excited link [own arithmetic]. |
| H_B | magnetic / plaquette | Changes the flux around a plaquette all at once. It dominates when g² is small. |

**g²** is the gauge coupling squared and **m** is the quark mass. Both are in lattice units, so energies are dimensionless.

### 2.5 Parameter points

| point | g² | m | used by |
|---|---|---|---|
| main | 4 | 0.75 (= 3g²/16) | paper v5, compression, noise campaigns, current study (NPLAN) |
| second | 2 | 0.375 (= 3g²/16) | five-encodings study (FENC) |
| manual tables | various | m = 3g²/16 | MAN Table 1 |
| explainer scan | 1..4 | 0.75 fixed | EXPL `spectra_vs_g2.json` |

### 2.6 Baryon number and sectors

(Source: MAN; ladder M1 report in LAD.)

```
B = 1/2 Σ_x ( n_x - n_vac(x) )
n_vac(x) = 0 if (-1)^(x1+x2) = +1 ("even" site), 2 if "odd"
```

- Example at 2x3: `n_vac = [0, 2, 2, 0, 0, 2]` for sites 0..5.
- In SU(2) a **baryon** (a colourless bound state of quarks) is made of **two** quarks, so it is a "diquark" **[own: standard SU(2) fact, consistent with B=1 meaning two extra quarks]**.
- The Hamiltonian conserves B, so each B value is a separate block called a **sector**. The project uses B = 0 (vacuum-like) and B = 1 (one baryon).

**Sector dimensions** (number of physical basis states; source MAN Table 2 for 2x2-2x4, LAD M1 for 2x5-2x6):

| ladder | qubits (duplicated-flux code) | all physical states | B=0 | B=1 |
|---|---|---|---|---|
| 2x2 | 12 | 82 | 38 | 20 |
| 2x3 | 20 | 1727 | 677 | 426 |
| 2x4 | 28 | 37165 | 12843 | 8934 |
| 2x5 | 36 | not found | 250210 | 185696 |
| 2x6 | 44 | not found | 4958027 | 3849850 |

- Other 2x3 sectors: B = ±2 has 95 states and B = ±3 has 4 (MAN).
- Labels versus states (FENC): 1460 labels for 1727 states at 2x3, and 26248 labels for 37165 states at 2x4. A "label" is a classical configuration that some encodings store. The intertwiner adds states beyond the labels **[own reading]**.

### 2.7 Exact spectra

**Manual Table 1** (m = 3g²/16; MAN). "support" means the number of basis states in S99 / S99.9 (Section 3.4).

| case | E0 | next level(s) | support S99/S99.9 | π/W |
|---|---|---|---|---|
| 2x2 B=0, g²=4 | -3.6408 | — | 9/16 | 0.245 |
| 2x2 B=1, g²=4 | -1.8616 | -1.8197 | — | — |
| 2x3 B=0, g²=4 | -5.6026 | -2.8886 | 31/86 | — |
| 2x3 B=1, g²=4 | -3.8261 | -3.8017, -3.6687 | 42/95 | — |
| 2x3 B=0, g²=2 | -4.2216 | — | — | — |
| 2x3 B=±1, g²=2 | -3.0866 | — | — | — |
| 2x4 B=0, g²=4 | -7.5652 | — | — | — |
| 2x4 B=1, g²=4 | -5.7802 | -5.7741 | — | — |

Derived quantities (MAN):

| case | Δ0 (B=0 gap) | MB (baryon mass) | other |
|---|---|---|---|
| 2x3 g²=4 | 2.7140 | 1.7765 | V(1) = 1.3872, V(2) = 2.5898 |
| 2x3 g²=2 | 1.4980 | 1.1350 | — |
| 2x4 g²=4 | 2.7216 | 1.7851 | — |

- **MB** = E0(B=1) - E0(B=0). For example, at 2x3 g²=4: `-3.8261 - (-5.6026) = 1.7765` [own arithmetic, matches MAN].
- **V(r)** is a static potential at separation r. Its exact definition is in MAN and not restated here.
- **B=1 cluster splittings** (MAN): 0.042 (2x2), 0.024 / 0.13 (2x3), 0.006 / 0.12 (2x4). The first number is the gap to the second level and the second number the gap to the third.

**Five-encodings spectral gaps** (FENC T7d; gap = E1 - E0 in the sector):

| ladder | g² | B=0 gap | B=1 gap |
|---|---|---|---|
| 2x2 | 4 | 2.68 | 4.18e-2 |
| 2x2 | 2 | 1.50 | 1.44e-1 |
| 2x3 | 4 | 2.71 | 2.44e-2 |
| 2x3 | 2 | 1.50 | 1.14e-1 |
| 2x4 | 4 | 2.72 | 6.03e-3 |
| 2x4 | 2 | 1.50 | 5.41e-2 |

FENC ground energies at g²=2, m=0.375: 2x2 B=0 -2.6712, B=1 -1.4980; 2x4 B=0 -5.7802, B=1 -4.6243.

**Larger ladders at g²=4, m=0.75** (EXPL `spectra_vs_g2.json`; LAD M1):

| ladder | E0 B=0 | E0 B=1 | B=0 gap | B=1 gap |
|---|---|---|---|---|
| 2x2 | (see above) | | ~2.72 | 0.0418 |
| 2x3 | | | ~2.72 | 0.0244 |
| 2x4 | | | ~2.72 | 0.00603 |
| 2x5 | -9.5278 (LAD: -9.527780) | -7.7413 (LAD: -7.741259) | 2.724 (LAD) | 0.00265 (LAD: 2.645e-3) |
| 2x6 | -11.4903 (LAD: -11.490348) | -9.7029 (LAD: -9.702946) | — | 0.000829 (LAD: 8.289e-4) |

The two files agree to the digits shown. The B=0 gap stays near 2.72 at every length, while **the B=1 gap shrinks fast with length**.

- One exception to the trend (EXPL): at g²=1 the 2x2 B=1 gap is 0.036, smaller than the 0.057 at 2x3. So "longer ladder, smaller B=1 gap" is not universal.
- **Truncation check** (EXPL; MAN E3 table). Raising j_max from 1/2 to 1 shifts the 2x2 B=0 E0 as follows:
  - at m = 0.75: -0.22 at g²=1 and -0.0019 at g²=4;
  - in the E3 table, which uses m = 3g²/16: -0.34 at g²=1.
  - The two g²=1 numbers use different masses, so this is not a conflict.
  - In words: at g²=4 the truncation is a small error, and at g²=1 it is not **[own reading]**.

### 2.8 The baryon tunnels between the two ends (B=1)

(Source: EXPL `b1_location.json`, `b1_states_2x3_g2=4.0.json`, `explain/index.html`.)

**Baryon profile per rung.** A rung is the pair of sites with the same x1. The profile is the expected baryon number on each rung, at g²=4.

| ladder | level | rung profile (x1 = 0, 1, ...) |
|---|---|---|
| 2x3 | E0 | [0.478, 0.045, 0.478] |
| 2x3 | E1 | [0.486, 0.028, 0.486] |
| 2x3 | third level | [0.04, 0.92, 0.04] |
| 2x4 | lowest two | about 0.46-0.48 on each end rung |
| 2x5 | lowest two | end rungs 0.464 / 0.478 |

**The two lowest 2x3 B=1 states** (g²=4):

| level | energy | residual | main components (occupations n for sites 0..5) |
|---|---|---|---|
| 0 | -3.826084 | 8.8e-15 | n=[0,2,2,0,2,2] (diquark on site 4) amplitude +0.6098, weight 0.3719; n=[2,2,2,0,0,2] (diquark on site 0) amplitude +0.6098, weight 0.3719. Next: meson-like components of weight 0.0222 and 0.0200, with imaginary amplitudes ±0.149 / ±0.141. |
| 1 | -3.801728 | — | the same two states, amplitudes +0.6254 and -0.6254, weight 0.3912 each |

Reading (EXPL calls it the standard reading):

- The baryon sits at one end or the other. The ground state is the **symmetric** combination ("left + right") and the first excited state is the **antisymmetric** one ("left - right").
- Their energy difference, `-3.801728 - (-3.826084) = 0.024356` [own arithmetic], is the **tunnelling splitting**. It matches the B=1 gap 2.44e-2.
- As the ladder gets longer, the baryon must tunnel farther, so the splitting shrinks: 0.0418, 0.0244, 0.00603, 0.00265, 0.000829 for 2x2..2x6.
- EXPL itself labels **why** the ends are cheaper as "my reading, not checked".

Why this matters for SKQD **[own summary of PAPER logic]**:

- A tiny B=1 gap means the ground state and the first excited state are almost degenerate.
- The Kato-Temple certificate needs the gap E1 - E_R, so at B=1 the paper uses the Weinstein certificate instead (Section 3.5).
- The near-degeneracy also explains the "schedule sensitivity" seen at 2x4 B=1 (Section 6.1).

---

## 3. The SKQD method

### 3.1 Krylov idea in words

**[own explanation]** A **Krylov space** is the set of states you reach by applying the Hamiltonian, or here the time evolution, to a starting state again and again. A ground state usually has a large overlap with such a space. In SKQD you do **not** compute overlaps on the quantum computer. You only **sample** the time-evolved states in the computational basis and keep the basis states that show up. The Hamiltonian restricted to those states is diagonalized on a classical computer. Because the result is an exact eigenvalue of a sub-block of H, it is always **≥ E0** (a variational upper bound).

### 3.2 Krylov states, coarse step, time step

(Source: PAPER background.tex; MAN.)

```
|ψ_k> = exp(-i k H Δt) |b0>        k = 1..4  (k = 5 only for the Krylov-order check)
Δt = π / W_B                        W_B = spectral width of sector B (MAN Table 1 column "π/W")
coarse step:  exp(-i H θ) ≈ Π_γ exp(-i H_γ θ),   θ = k Δt
group order γ:  diagonal terms, then hops by link index, then plaquettes
```

- **Coarse step [term used in the repo].** The whole evolution to time θ is approximated by **one** product of exponentials of the term groups H_γ. It is not broken into many small Trotter steps.
- So the circuit is one "Trotter step" with a large angle **[own wording]**. This keeps circuits short. The price is that the state is not exactly e^{-iHθ}|b0>. That is fine for SKQD, because only the sampled support matters, and the final energy is computed classically and exactly in the sampled subspace.
- The rigorous theorem of Yu et al. (arXiv:2501.09702) assumes exact Krylov states. The paper notes that it **does not apply** to coarse steps (PAPER).

**Δt values** (PAPER `numbers_v5.tex`):

| ladder | Δt B=0 | Δt B=1 | E_tol B=0 | E_tol B=1 | |S99.9| B=0 | |S99.9| B=1 |
|---|---|---|---|---|---|---|
| 2x2 | 0.24501 | 0.33194 | 0.0232 | 0.0121 | 16 | 13 |
| 2x3 | 0.15644 | 0.18697 | 0.0142 | 0.0110 | 86 | 95 |
| 2x4 | 0.11470 | 0.13031 | 0.0145 | 0.0125 | 305 | 470 |
| 2x5 | 0.0905746 | 0.1000553 | — | — | 1377 (S99: 307) | — |
| 2x6 | 0.0748205 | — | — | — | 4170 | 7636 |

(2x5 and 2x6 rows: LAD M1.) **E_tol** is the energy tolerance used by the convergence checks. Its defining formula is in PAPER and not restated here.

### 3.3 References and circuits

(Source: PAPER.)

- A **reference** is a starting basis state |b0>. Each reference is evolved for k = 1..4, giving one circuit per (reference, k).
- B=0 references: the vacuum plus one "one-meson" state per link. A meson is a quark-antiquark pair; here it means one hop applied to the vacuum on that link **[own reading]**. Counts: 5 / 8 / 11 for 2x2 / 2x3 / 2x4, which is `1 + links`.
- B=1 references: one state per even site with n = 2, i.e. the diquark placed on that site. Counts: 2 / 3 / 4.

| ladder | B=0 circuits (k≤4 + k=5) | B=1 circuits |
|---|---|---|
| 2x2 | 20 + 5 | 8 + 2 |
| 2x3 | 32 + 8 | 12 + 3 |
| 2x4 | 44 + 11 | 16 + 4 |
| 2x5 pilot | 56 (14 references) | 20 |

### 3.4 Sampling, decoding, building the subspace

(Source: PAPER; MAN.)

1. Run each circuit N_c times (N_c = **shots** for circuit c). Each shot returns a bit string.
2. **Decode.** The bit string is translated back to a physical basis state, or **rejected** if it is not a valid codeword, breaks Gauss's law, or lies in the wrong B sector. A **codeword** is a bit string that encodes an allowed state. Rejection is free error detection on hardware.
3. **B_all** **[repo symbol]**: the union of all references and all accepted states, over all circuits of the sector.
4. Build H_B, the Hamiltonian restricted to the subspace B, and diagonalize it classically. The lowest eigenvalue is **E_R**, with `E_R ≥ E0`.
5. **Captured weight** W = the weight of the exact ground state that lies inside B. This needs the exact solution and is used only in simulation.
6. **S99 / S99.9** = the smallest set of basis states that holds 99% / 99.9% of the exact ground-state weight.
7. **Recall** `= |B ∩ S99.9| / |S99.9|`, the fraction of the important states that were found.

A rigorous link between missing weight and energy error is MAN eq. 6:

```
0 ≤ E_R - E0 ≤ ε_B (E_max - E0) / (1 - ε_B)        ε_B = missing ground-state weight
```

### 3.5 Certificates (error bars that need no exact answer)

(Source: PAPER.)

```
residual            r_H = || (H - E_R) ψ_R ||            ψ_R = SKQD eigenvector, H = full Hamiltonian
Weinstein bound     E0 ∈ [ E_R - r_H , E_R ]              valid if the eigenvalue nearest E_R is the ground state
Kato-Temple bound   E0 ≥ E_R - r_H² / (E1 - E_R)          needs a lower bound on E1; here exact E1 (simulator only)
```

- The paper uses **Kato-Temple at B=0**, where the gap is about 2.7 and the bound is tight. It uses **Weinstein at B=1**, where the gap is tiny and Kato-Temple would blow up.
- **Width** = the length of the certified interval.
- Note: computing r_H needs H applied to ψ_R in the full space. That is classical work, so it is cheap at these sizes **[own]**.

### 3.6 Convergence checks

Six checks are defined in PAPER:

| PAPER check | gate name (NZ004, `scripts/gate_CV.py`) | pass rule |
|---|---|---|
| consistency | CV0 | cache / consistency of the sampled data |
| shot | CV1 | E_R from half the shots and from all shots agree within E_tol |
| width | CV2 | certified width ≤ 0.1 (B=0, Kato-Temple) or ≤ 0.15 (B=1, Weinstein), and the interval contains E0 |
| Krylov order | CV3 | adding the k=5 circuits lowers E_R by ≤ E_tol |
| random subspace | CV4 | E_R beats the 2.5th percentile of 200 random subspaces of the same size by at least E_tol |
| weight | CV5 | W ≥ 0.99 |

The random-subspace check (CV4) asks whether sampling did better than chance **[own]**. At 2x2 the sampled subspace is the whole sector, so random subspaces of the same size are equally good and CV4 fails by **saturation**. That is not a method failure (PAPER).

### 3.7 The shot rule

(Source: PAPER; MAN eq. 5.)

**Step 1, linear program (LP).** p_c(x) is the probability that circuit c outputs state x. It is known in simulation from the exact circuit state.

```
minimize    Σ_c N_c
subject to  λ(x) = Σ_c N_c p_c(x) ≥ λ* = 6.30   for every x in S99
            N_c ≥ N_min = 267
round each N_c up to a multiple of 100
```

- λ(x) is the expected number of times state x is seen. With Poisson statistics, `P_seen(x) = 1 - exp(-λ)`.
- At λ* = 6.30, `exp(-6.30) ≈ 0.0018`, so each S99 state is seen with probability ≈ 0.998 [own arithmetic].
- The H0 hardware plan used the unrounded `λ* = 6.2958` (CLAUDE).

**Step 2, top-up ΔN.** Add shots to the k=4 circuits until 90% of S99.9 is seen with probability ≥ 0.95.

**Step 3, safety factor s.** Pick s from the list 1, 1.5, 2, 3, 4, ... as the smallest value for which the checks pass over 3 seeds. A **seed** is a fixed starting value of the random-number generator. The plan is then rescaled by s.

| case | LP total | ΔN | base | s | final shots | N_c range |
|---|---|---|---|---|---|---|
| 2x2 B=0 | 5340 | 0 | 5340 | 1 | 5340 | — |
| 2x2 B=1 | 2136 | 0 | 2136 | 1 | 2136 | — |
| 2x3 B=0 | 8544 | 0 | 8544 | 1 | 8544 | 267 each (32 x 267) |
| 2x3 B=1 | 4603 | 0 | 4603 | 2 | 9800 | 600-2000 |
| 2x4 B=0 | 13447 | 100 | 14547 | 1 | 14547 | 267-1300 |
| 2x4 B=1 | 14004 | 2600 | 24404 | 12 | 294000 | 3300-76800 |

- Worked 2x4 B=1 example (PAPER): 12 circuits sit at the 267 floor and one k=4 circuit needs 1800 from the LP. The top-up raises it to 4400, and s = 12 gives 52800. The floor circuits become 3300 each.
- The large s at 2x4 B=1 comes from the near-degeneracy of Section 2.8 **[own reading]**.
- **Older rule** (MAN eq. 5): `S ≥ 6.3 / (0.82 f p) ≈ 7.7 / (f p)`. Here f is the clean fraction (Section 7.2), p the probability of the rarest needed state, and 0.82 a yield factor from the manual.

### 3.8 The Epperly-Lin-Nakatsukasa bound: what the repo actually says

- The repository cites **Epperly, Lin, Nakatsukasa 2022** (SIAM J. Matrix Anal. Appl. 43(3), 1263-1290) **only** for one point: in ordinary Krylov methods the overlap matrix is ill-conditioned, meaning close to singular so that small errors get amplified. SKQD avoids this because its basis states are orthonormal classical basis states (PAPER).
- **No convergence-bound formula from that paper appears anywhere in the repo files.** The coordinator added the bound below from the paper itself (arXiv:2110.07492, read and checked on 2026-11-24 in the owner's session), not from a repo file:

```
Theorem 3.1, noiseless case, eq. (3.3)  (proof via Lemma 3.3 = Chebyshev / trigonometric minimax, and Prop. 3.4):

  E_R - E0  <=  8 * dE_(N-1) * (1 - |g0|^2) / |g0|^2 * (1 + pi * dE_1 / dE_(N-1))^(-2k)

  E_R       Ritz (subspace) energy from a Krylov space built by real-time evolution, k steps
  E0        exact ground-state energy
  dE_1      spectral gap  E1 - E0
  dE_(N-1)  spectral width  E_max - E0
  |g0|^2    overlap of the starting (reference) state with the ground state
```

  - In words: the excited-state part of the start state is suppressed exponentially in the number of Krylov steps k, at a rate set by gap / width; the ground-state part is kept.
  - Caveats: it assumes exact time evolution (no Trotter or coarse-step error), exact (not sampled) Krylov states, and a sizeable overlap |g0|^2 (roughly 0.1 or more). SKQD samples bit strings from the states instead of using them exactly, so the theorem explains why the Krylov states concentrate on the important basis states, but it is not by itself a bound on sampled SKQD.
  - The Gutknecht note on Krylov methods (biksm.pdf in the owner's Downloads) does not prove this claim; it only has the conjugate-gradient theorems.
- The nearest rigorous statements in the repo are MAN eq. 6 (Section 3.4 above) and the Yu et al. theorem. Caveats:
  - Yu et al. needs exact Krylov states, so it does not cover the coarse step.
  - MAN eq. 6 needs the missing weight ε_B, which is unknown on hardware.

---

## 4. Encodings: how a physical state becomes qubits

An **encoding** maps each physical basis state to one or more bit strings. The choice sets the qubit count, the circuit cost, and how many hardware errors the decoder can catch. (Sources: FENC T1, T2, T4; `five_encodings_skqd_v1/docs/METHODS.md` §4-6; N000.)

The four encodings were compared in one framework. Two others (rishon and fuzzy) were dropped because they describe different theories; the owner approved this on 2026-11-16 (five_encodings README).

### 4.1 Duplicated flux ("dupflux", the package encoding)

- **Qubits:** 3 per corner site and 4 per interior site. Each link's j is stored **twice**, once at each end, plus **one vertex bit** per site. The vertex bit holds n/2, a flag, or ι, depending on the vertex state (FENC; `src/skqd/codec.py`).
- **Counts:** 12 / 20 / 28 / 36 / 44 qubits for 2x2..2x6.
- **Valid patterns:** 6 of 8 corner bit patterns and 13 of 16 interior bit patterns.
- **Decoder:** rejects invalid vertex blocks, a mismatch between the two copies of a link, and the wrong sector.
- **Random acceptance** (the chance that a uniformly random bit string is accepted) at 2x3 is 0.15% (FENC). For comparison, `1727 / 2^20 = 0.16%` [own arithmetic], i.e. all physical states over all 20-bit strings.
- **Example bit string:** the exact bit order is in `src/skqd/codec.py`. I did not verify a full string, so none is given.
- **Pros [own summary of sources]:** the duplicated link copies give clean ancilla-like structure that the compressed circuits exploit (Section 5.4). Each vertex is a small local block.
- **Cons:** the most qubits of the "local" codes after LSH. Random acceptance is higher than LSH or twelve.

### 4.2 Spin network ("spinnet")

- **Qubits:** one bit per link (qubit ℓ holds that link's j) and one vertex bit per site (qubit N_ℓ + s, where N_ℓ is the number of links).
- **Counts:** 8 / 13 / 18 data qubits for 2x2 / 2x3 / 2x4. The compressed circuits use extra work qubits ("wires"): 15 / 20 / 25.
- **Decoder strength:** the share of single bit flips detected, with the sector known:

  | ladder | B=0 | B=1 |
  |---|---|---|
  | 2x2 | 0.895 | 1.0 |
  | 2x3 | 0.830 | 0.908 |
  | 2x4 | 0.804 | 0.862 |

- **Random acceptance a:** 8.26e-2 (2x3 B=0), 4.90e-2 (2x4 B=0).
- **Example [own]:** in the vacuum every link has j = 0, so the link bits are 0. The meaning of the vertex bit is in METHODS §4 and is not reproduced here.
- **Pros:** fewest qubits, and the cheapest circuits after m7 compression at 2x3 (Section 5.6).
- **Cons:** the weakest error detection. Some single flips land on other valid states and are not caught.

### 4.3 LSH (loop-string-hadron)

- **Qubits:** 3 per corner and 6 per interior site. Interior sites use an "unsolved" register with a check bit.
- **Counts:** 12 / 24 / 36.
- **Detection of single flips:** 1.000. Random acceptance a = 4.04e-5 (2x3 B=0), 1.87e-7 (2x4 B=0).
- **Implementation:** a **transcoder** T converts LSH bits to spinnet bits and back, so the circuit is `T† C_spinnet T` (FENC; METHODS).
- **Pros:** strong error detection at moderate qubit cost.
- **Cons:** 36 qubits at 2x4, which is too large to simulate noisily on the desktop (N000) and the limit of IonQ Forte (Section 7).

### 4.4 Twelve-qubit-per-plaquette style ("twelve", after Paulo)

- **Qubits:** 3 per link, named `(q_m', q_m, q_j)`, plus 2 "mode" qubits per site. Counts: 20 / 33 / 46.
- **Link code** (FENC):

  | link state | bits |
  |---|---|
  | j = 0 | 000 |
  | ++ | 111 |
  | +- | 110 |
  | -+ | 101 |
  | -- | 100 |
  | invalid | 001, 010, 011 |

- **Example [own]:** a vacuum link reads 000.
- One physical state can have **several** bit strings. The decoder uses an "overlap rule".
- **Detection:** 1.000. Random acceptance a = 3.55e-6 (2x3 B=0), 3.84e-8 (2x4 B=0).
- **Pros:** the strongest error detection.
- **Cons:** the most qubits. 2x3 and 2x4 are infeasible to simulate noisily on the desktop (N000), and both exceed the 36 qubits of IonQ Forte (N003).

### 4.5 Comparison

| | dupflux | spinnet | LSH | twelve |
|---|---|---|---|---|
| qubits 2x2 / 2x3 / 2x4 | 12 / 20 / 28 | 8 / 13 / 18 (wires 15 / 20 / 25) | 12 / 24 / 36 | 20 / 33 / 46 |
| single-flip detection | not tabulated in FENC (rejects invalid blocks and link mismatch) | 0.80-1.0 | 1.000 | 1.000 |
| random acceptance a, 2x3 B=0 | ≈ 1.5e-3 (all sectors) | 8.26e-2 | 4.04e-5 | 3.55e-6 |
| random acceptance a, 2x4 B=0 | not found | 4.90e-2 | 1.87e-7 | 3.84e-8 |
| step 2q gates (best variant), 2x3 | 871 (class A) | 511 (m7) | 617 (m7) | 794 (m7; FENC T4 lists 786) |
| step 2q gates (best variant), 2x4 | 1492 (class A v2) | 883 (m7) | 1047 (m7) | 1149 (m7; FENC T4 lists 1141) |

- The m7 counts for twelve differ by 8 between N000 (794 / 1149) and FENC T4 (786 / 1141). N000 is newer, and its counts are taken after transpilation **[own reading of a small difference; the reason is not stated]**.
- **Same shots for all encodings.** FENC T7a finds that SKQD needs the same number of shots in every encoding. Noiselessly, every encoding produces the same physical states.
- Twelve's mean error ratio versus spinnet is 0.80-1.00. FENC attributes this to the decoder's "class completion" (filling in all strings of a state), **not** to an advantage of the encoding.

---

## 5. Quantum circuits

### 5.1 Term types and gate vocabulary

- One coarse step = **diag** (mass + electric, diagonal in the basis) + **one hop per link** (hop0..hop(N_ℓ-1)) + **one plaquette term per plaquette** (plaq0..). At 2x4 that is hop0-hop9 and plaq0-plaq2.
- **CX (CNOT)** and **CZ** are two-qubit gates. They are interchangeable up to one-qubit Hadamard gates, so "2q count" treats them alike **[own: standard]**.
- **ZZ / RZZ** is the native two-qubit gate on Quantinuum and IonQ.
- **c-phase (CP)** is a controlled phase gate.
- IBM hardware runs CZ (N001).
- **T count.** In a future error-corrected computer, the expensive gate is the T gate. Rotations by arbitrary angles must be approximated by sequences of T gates. `T(1e-6)` = the number of T gates to reach precision 1e-6, and it depends on the rotation angle (FENC).

### 5.2 Circuit families (variants)

| family | meaning | source |
|---|---|---|
| general / generic | straightforward synthesis from the Pauli or multiplexor form of each term | PAPER, FENC |
| compressed | the hand and AI-assisted structured synthesis (Section 5.4) | PAPER, C24 |
| m7 | the output of milestone 7 of the five-encodings study, a compression loop with a "proposer" agent | FENC |
| frozen | the 2x3 circuit family frozen for the Quantinuum/IBM submissions (pytket export) | R:Q0P_2x3, NZ004 |
| class A | **operator-exact**: correct on every codeword, so usable from any reference | C24 |
| class B | exact **only on its own reference input**, for one coarse step. Cheaper. | C24 |
| v1 / v2 | v1 = compression iteration "it5", v2 = "it6" (round C4) | C24 |

### 5.3 Gate counts per coarse step

**Paper table** (generic -> compressed, 2q gates; PAPER):

| ladder | generic | compressed | ratio |
|---|---|---|---|
| 2x2 | 294 | 245 | 1.2 |
| 2x3 | 2590 | 871 | 3.0 |
| 2x4 | 71548 | 1492 | 48 |

- Composition of the compressed circuits: 2x4 = 1454 CX + 18 CZ + 20 c-phase; 2x3 = 855 CX + 6 CZ + 10 CP.
- The 2x2 drawn terms: plaquette 34 CX, hop 52 CX, diag 8. Sum 274 -> 245 (PAPER).

**2x4 per term, generic -> compressed** (C24):

| term | generic | compressed | term | generic | compressed |
|---|---|---|---|---|---|
| hop0 | 278 | 130 | hop7 | 390 | 130 |
| hop1 | 54 | 52 | hop8 | 244 | 114 |
| hop2 | 258 | 110 | hop9 | 54 | 52 |
| hop3 | 1548 | 168 | plaq0 | 228 | 88 |
| hop4 | 390 | 130 | plaq1 | 66468 | 202 |
| hop5 | 542 | 134 | plaq2 | 806 | 96 |
| hop6 | 260 | 124 | **sum** | **71520** | **1530** |

- After compression the hops (1144) cost more than the plaquettes (386).
- The per-term sum (1530) is larger than the full-step 1492. The difference comes from clean-up across term boundaries **[own reading; C24 gives both numbers]**.

**Class families** (C24, 2x4 unless stated; "depth" = two-qubit depth, the number of sequential layers of two-qubit gates):

| family | 2q gates | 2q depth |
|---|---|---|
| 2x4 class A v1 | 1736-1740 | 1275-1280 |
| 2x4 class A v2 | 1492 | 948 |
| 2x4 class B v1 | 582-800 (mean 683.5) | — |
| 2x4 class B v2 | 580-763 (mean 675) | — |
| 2x3 frozen (Quantinuum) | 2158 ZZ | — |
| 2x3 class A | 871 | — |
| 2x3 class B | 309-465 (mean 387.6) | — |
| 2x2 frozen | 252 ZZ | — |
| 2x2 class A | 245 | — |
| 2x2 class B | 55-162 | — |

**Clean fraction on H2-2** (gate-only model, 2x3; C24): frozen 0.150, class A 0.445, class B 0.692.

**Earlier history** (CLAUDE; R:K0_2x3_ibm_heron_nogo):
- Gate L3: 35606 CZ per coarse step at 2x3 all-to-all, 55459 after routing, against a budget of 250.
- Gate S2: 256 / 618 CZ at 2x2 and 2164 / 5477 at 2x3 (all-to-all / routed). A fixed-angle 2x3 variant needs 1626 / 3736.

**Five encodings, CX per step** (FENC T4; general / compressed / m7):

| encoding | 2x2 | 2x3 | 2x4 |
|---|---|---|---|
| twelve | 2486 / 2303 / 431 | 4428 / 4062 / 786 | 6370 / 5821 / 1141 |
| spinnet | 298 / 275 / 139 | 1756 / 1710 / 511 | 4370 / 4301 / 883 |
| lsh | 370 / 347 / 189 | 1918 / 1872 / 617 | 4622 / 4553 / 1047 |

- Spinnet built with the package synthesis needs 254 / 2386 / 70238 CX (FENC). This is close to the dupflux generic numbers.
- m7 cuts: twelve -80%, spinnet -50 to -80%, lsh -45 to -77%.
- Hops carry 44.5-95.2% of the step CX (FENC).
- **T counts** T(1e-6) at the counting angle, m7, 2x4: twelve 14170, spinnet 18694, lsh 17544. Spinnet "compressed" (not m7) at 2x4: 159838. The T count varies by 2.6-17.0% over 21 angle points.

**Per-step qubits and 2q gates by device** (N000; FakeFez = an IBM simulator model of ibm_fez with its connectivity; IonQ = after IonQ-native compile):

| cell | logical 2q | FakeFez CZ | IonQ ZZ |
|---|---|---|---|
| dupflux class A 2x3 (20 q) | 871 | 2614 | 863 |
| dupflux class A v2 2x4 (28 q) | 1492 | 4770 | — |
| spinnet m7 2x3 | 511 | 1674 | 483 |
| spinnet m7 2x4 | 883 | 3154 | — |
| lsh m7 2x3 (24 q) | 617 | — | — |
| lsh m7 2x4 (36 q) | 1047 | — | — |
| twelve m7 2x3 (33 q) | 794 | — | — |
| twelve m7 2x4 (46 q) | 1149 | — | — |

Routing on IBM's heavy-hex layout roughly triples the count, from the "all-to-all" (logical) value to the "routed" one. Heavy-hex is IBM's sparse connectivity, where each qubit has at most 3 neighbours. Another example: the frozen 2x3 family goes from 2158 to 8573 CZ on heavy-hex (NZ002).

### 5.4 Where the compression came from

(Source: PAPER compression.tex; C24.)

The biggest single item was **plaq1 at 2x4**, the middle plaquette: 66468 two-qubit gates, 92.9% of the generic total. Generic synthesis writes it as 82 **multiplexors** with 7-11 control qubits. A multiplexor is a rotation whose angle depends on the state of several control qubits. The compression went in steps:

| step | plaq1 2q gates | idea |
|---|---|---|
| generic | 66468 | multiplexor per pattern |
| frames + CNOT ladder + one rotation | 2110 | Change to a local basis ("frame") at each corner. A CNOT ladder collects the parity, and one **pivot rotation** does the work. |
| clean ancillas and flags | 238 | Use the second copy of each duplicated link as a free helper qubit (ancilla). Use relative-phase Toffoli gates as flags. |
| sparse Walsh LP | 220 | Write the remaining multiplexors in the Walsh (parity) basis and choose a sparse set with a linear program |
| MILP | 202 | The same with a mixed-integer linear program, which proves minimality |

The technique list in PAPER and C24 **[own grouping]**:

1. **Corner factorization.** The plaquette operator factors as `h_P = A ⊗ A ⊗ A ⊗ A` (one factor per corner).
2. **Bright/dark intertwiner rotation.** A change of basis in the intertwiner space, so that only one combination ("bright") couples.
3. **Diagonal real gauge D.** A diagonal phase choice that makes the matrix elements real.
4. Corner frames + CNOT ladder + pivot rotation.
5. Clean ancillas from the duplicated flux.
6. Relative-phase Toffoli flags.
7. Sparse Walsh multiplexors (LP / MILP).
8. Angle-independent layout. The gate structure does not change with θ, only the angles do, so one template serves every k.
9. A final clean-up pass.

Proof status: 64 of 65 multiplexors are **certified minimal**, and **66 statements are proved in Lean** (a computer proof assistant) (PAPER).

The m7 loop (FENC; modelled on Gu et al., arXiv:2610.22367) used a "proposer" agent that writes candidate circuit programs, which are then checked automatically. Best CX per task:

| task | before | after |
|---|---|---|
| twelve-hop | 544 | 76 |
| spinnet-hop | 5596 | 843 |
| lsh-transcoder | 29 | 22 |
| lsh-diag | 504 | 2 |

The loop made 49 proposer runs in total.

**Correctness of compressed circuits** (PAPER):
- All 165 circuits pass the state check (max deviation 5.39e-14, leakage 1.15e-13). **Leakage** is the amplitude that ends up outside valid codewords.
- At 2x2 and 2x3 the compressed and generic circuits give **identical shots**.
- At 2x4, class A v2 and class B v2 give identical samples (CNL).

---

## 6. Results

### 6.1 Noiseless SKQD (paper v5)

(Source: PAPER Table skqd, `numbers_v5.tex`.)

| case | total shots N | |B| | E_R - E0 | certificate width, interval | recall S99.9 | checks |
|---|---|---|---|---|---|---|
| 2x2 B=0 | 5340 | 38 (whole sector) | 0 | — | — | CV4 fails (saturation) |
| 2x2 B=1 | 2136 | 20 (whole sector) | 0 | — | — | CV4 fails (saturation) |
| 2x3 B=0 | 8544 | 212 | 1.17e-3 | Kato-Temple 3.70e-3, [-5.60512, -5.60143] | 1.000 | all pass |
| 2x3 B=1 | 9800 | 208 | 1.52e-3 | Weinstein 1.04e-1 | 0.989 | all pass |
| 2x4 B=0 | 14547 | 505 | 7.70e-3 (= 0.531 E_tol) | Kato-Temple 2.51e-2, [-7.58259, -7.55751] | 0.931 | all pass |
| 2x4 B=1 | 294000 | 1782 | 1.35e-3 | Weinstein 1.05e-1, [-5.88397, -5.77882] | 0.996 | all pass |

- Missing weight `1 - W` at 2x4: 9.5e-4 (B=0) and 1.8e-4 (B=1).
- A larger 2x3 run, with 34909 (B=0) and 99000 (B=1) shots, gives errors 1.80e-4 and 1.16e-4, with |B| = 333 and 345.
- Energies are in the Hamiltonian's dimensionless units, and the errors are relative to the exact E0 of Section 2.7 **[own note on units]**.

**Comparison with classical selected-CI** (PAPER; **CIPSI** = a classical method that grows the basis greedily, adding the states with the largest perturbative contribution; **oracle** = the best possible basis of the same size, taken from the exact ground state; **random** = a random basis of the same size):

| case | SKQD error | CIPSI error | oracle | random | n_CIPSI (ratio to |B|) |
|---|---|---|---|---|---|
| 2x3 B=0 | 1.17e-3 | 4.37e-4 | 4.46e-4 | 1.50e-1 | 162 (0.76) |
| 2x3 B=1 | 1.52e-3 | 3.30e-4 | — | — | 168 (0.81) |
| 2x4 B=0 | 7.70e-3 | 4.46e-3 | — | — | 344 (0.68) |
| 2x4 B=1 | 1.35e-3 | 2.43e-3 (main CIPSI); 2.91e-4 (batch CIPSI) | 2.94e-4 | — | 1887 (1.06) |

- At 2x4 B=1, SKQD beats the main CIPSI. PAPER explains this as **schedule sensitivity** of CIPSI in a near-degenerate sector: the order in which states are added matters a lot when two levels nearly cross. Batch CIPSI does better than both.
- **The paper claims no quantum advantage.**

**Frozen 2x4 GPU run** (`validation/SKQD_2x4.json`, PASS; R:SKQD_2x4):

| | recall | error | |B| |
|---|---|---|---|
| B=0 | 0.931 | 0.008103 | 496 |
| B=1 | 0.998 | 0.001276 | 1768 |

At a uniform 2e5 shots per circuit: errors 0.00129 (B=0) and 0.00422 (B=1).

- This differs from the paper row (7.70e-3, |B| 505 at B=0). The frozen run used a different circuit family and shot plan **[own reading; both files are valid for their own runs]**.
- The paper's 2x4 numbers were reproduced with the compressed circuits on the GPU (CNL, 2026-11). 10 class-A readbacks hit the Aer bug (Section 8) and were re-read with CUDA-Q.

### 6.2 Larger ladders (2x5, 2x6)

(Source: LAD.)

**Exact references** (M1):

| | E0 | gap | Δt | S99 / S99.9 |
|---|---|---|---|---|
| 2x5 B=0 | -9.527780 | 2.724 | 0.0905746 | 307 / 1377 |
| 2x5 B=1 | -7.741259 | 2.645e-3 | 0.1000553 | — |
| 2x6 B=0 | -11.490348 | — | 0.0748205 | — / 4170 |
| 2x6 B=1 | -9.702946 | 8.289e-4 | — | — / 7636 |

**Compressed circuits** (M2):

| | class A 2q gates | class B 2q gates |
|---|---|---|
| 2x5 | 2113 (sum of terms 2164; diag 38) | mean 956.5 (range 850-1036) |
| 2x6 | 2734 | mean 1233.4 |

All 95 + 115 circuits pass the exactness test (max certified deviation 1.03e-11).

**2x5 pilot** (`pilot_skqd_2x5_2B=*.json`; one seed, noiseless; **for sizing only, not a result**):

| shots per circuit | 1e3 | 1e4 | 1e5 | 1e6 |
|---|---|---|---|---|
| B=0 error | 0.0196 | 0.00462 | 0.0012 | 0.000258 |
| B=0 |B| | 1046 | 2753 | 6294 | 12697 |
| B=0 recall S99.9 | 0.574 | 0.959 | 0.998 | 0.999 |
| B=1 error | 0.0998 | 0.0322 | 0.00867 | 0.00212 |

- At B=1 the gap assumption of the certificate holds at **no** shot value. Recall reaches 0.981 at 1e6.
- Milestones M3-M6 are not started, and an audit is owed (LAD STATUS).

### 6.3 Noisy simulation on Quantinuum models (campaign 004)

(Source: NZ004, dated 2026-10-30, 175.4 thread-hours. A **thread-hour** is one CPU thread busy for one hour.)

- 30 rows: lattices × sectors × circuit families × device models.
- **E0 lies inside the certified interval in 30 of 30 rows.**

| check | noisy passes | ideal passes |
|---|---|---|
| CV1 shot | 30 | 30 |
| CV2 width | 26 | 26 |
| CV3 Krylov order | 30 | 30 |
| CV4 random | 17 | 18 |
| CV5 weight | 30 | 30 |

The single verdict changed by noise is frozen 2x3 B=1, CV4.

**Plan-point errors E_R - E0, noisy (ideal)**, on the H2-2 model:

| cell | B=0 | B=1 | notes |
|---|---|---|---|
| 2x3 class A | 2.95e-4 (3.80e-4) | 4.26e-4 | B=0 acceptance 0.505, f_hit 0.461 |
| 2x3 class B | 6.72e-4 | 9.58e-4 | |
| 2x4 class A v2 | 1.86e-3 | 2.00e-3 | acceptance 0.31; recall 0.990 / 0.996 |
| 2x4 class B v2 | 3.57e-3 | 3.87e-3 | |

- **Acceptance** = the fraction of shots the decoder keeps.
- **f_hit** = a quantity defined in NZ004. My reading is "the fraction of shots that land on a correct target state" **[own reading; check NZ004 for the exact definition]**.
- 2x4 B=1 CV2 (width) fails on **both** noisy and ideal samples, because the plan was cut to 1x (s = 1 instead of 12). Noise is not the cause.
- The **frozen 2x3** rows have f = 0.032. To match the compressed circuits they need 9.5× (vs class A) and 17.5× (vs class B) more shots, and cost 51× and 197× more (NZ004).
- NZ004 also reports a noisy-to-clean ratio r_nc: 0.996-1.133 for compressed families and up to 1.359 for frozen ones. A value of 1 means noise did no harm **[own gloss; exact definition in NZ004]**.

### 6.4 Hardware attempts

**IBM ibm_fez, campaign H0 (2x2)** (CLAUDE; R:H0P_ibm_fez_escalation_20260921):

| date | event | result |
|---|---|---|
| 2026-09-21 | preflight gate H0P on live calibration | FAIL 15/16 (B=1 support 19 of 20) |
| 2026-09-21/22 | new shot rule D3' | H0P PASS 18/18, twice |
| 2026-09-22 | **canary** job `dapbusac505c73chv0og`, 3 circuits × 267 shots, 2.0 s QPU | 8 accepted of 267 against ≥10 preregistered and 71 simulated; measured f 0.0255 vs predicted 0.2195. **NO-GO** |
| 2026-09-22 | diagnostic H0_diag, 15.0 s QPU | Cause: **idle-time relaxation**, which the models lacked. True clean fraction f_clean = 6.7e-4, so the yield inversion overstated it 15×. |

- Total IBM QPU spent: **17.0 s**.
- Consequence: the S2D gate's 2x2 PASS was withdrawn as a hardware statement (idle-aware f 6.71e-3 against 0.1).
- A **canary** is a small test job sent before a big one **[own: common usage]**.

**IBM, 2x3**:
- K0 (R:K0_2x3_ibm_heron_nogo): model NO-GO on ibm_kingston. Routed 5659 CZ; gate-only f 6.1e-6; idle-aware f 1e-16.
- K1 pilot (R:K1_2x3_fpilot): ibm_kingston, 188 s of usage, job `db2avbe8v0ts73c2i8b0`. 2 × 100000 shots gave 58 and 45 accepted and **0 reference hits**, so NO-GO. The gate itself PASSED, because the gate was the measurement **[own reading of "a PASS gate with a NO-GO answer"]**.
- CLAUDE: "2x3 on any superconducting device is dead."

**Quantinuum** (R:quantinuum_sc_20261028_all_lattices; R:Q0P_2x3; R:QH_2x3):
- The H2-2SC syntax checker accepted every family. Q0P_2x3 PASS (frozen 2158 ZZ; f H2-2 0.1502, Helios 0.1642). QH_2x3 offline Selene PASS.
- **HQC** is Quantinuum's billing unit (H-series Quantum Credit). HQC per shot:

  | family | HQC per shot |
  |---|---|
  | frozen 2x3 | 4.97 |
  | 2x3 class A | 2.27 |
  | 2x3 class B | 1.02 |
  | 2x4 class A v2 | 3.87 |
  | 2x4 class B v2 | 1.77 |

- The frozen 2x4 upload was rejected (HTTP 500).
- **No Quantinuum hardware job has been run** in the files read.
- QPU survey 2026-10-02 (R:qpu_survey_2x3_20261002): only Quantinuum H2-2 and Helios meet the bar. A 2x3 campaign would cost about 0.5M HQC, about 6-8M USD (frozen circuits; compressed circuits are cheaper, Section 7).
- C33 campaign report (R:C33_campaign_report): status FAIL, partly pending. I did not read its details.

**IonQ**: see Section 7.5. No job has been run, and nothing has been submitted (NB1).

---

## 7. Devices, noise models and costs

### 7.1 Device specifications

(Source: N001 §2, dated 2026-11-28, values as published by vendors. "—" = not published.)

| device | qubits / connectivity | 1q error | 2q error | readout / SPAM | T1 | T2 | memory error |
|---|---|---|---|---|---|---|---|
| IBM Heron r2 ibm_fez | 156, heavy-hex | 2.83e-4 | 2.51e-3 (snapshot) | 1.123e-2 median | 145 µs | 104 µs | from T1/T2 |
| IBM Heron r2 ibm_kingston | 156, heavy-hex | 3.18e-4 | 2.18e-3 | 9.5e-3 | 246 µs | 142 µs | from T1/T2 |
| IBM Heron r3 ibm_boston | 156, heavy-hex | 1.84e-4 | 1.73e-3 median | 5.8e-3 | 261 µs | 310 µs | from T1/T2 |
| IBM Nighthawk r2 ibm_phoenix | 120, square lattice | ~2.5e-4 | ~1.9e-3 | ~8e-3 | ~200 µs | — | — |
| IonQ Forte / Forte Enterprise | 36, all-to-all | 2e-4 | 4e-3 | 5e-3 | 10-100 s | ~1 s | — |
| IonQ Tempo (targets) | 100, "many-to-many" | 1e-4 target | 1e-3 target | — | — | — | — |
| Quantinuum H2-2 | 56, all-to-all | 3.9e-5 | 8.3e-4 | 6.7e-4 (|0>), 1.9e-3 (|1>) | — | — | 1.8e-4 per depth-1 layer |
| Quantinuum H2-1 | 56 | 4.7e-5 | 1.2e-3 | 6.5e-4 / 3.2e-3 | — | — | 3.1e-4 |
| Quantinuum Helios-1 | 98, all-to-all | 3.0e-5 | 7.9e-4 | 8e-4 / 1.6e-4 | — | "~seconds" | 5.7e-4 per depth-1 layer |

Glossary for this table:
- **T1** = energy-relaxation time. **T2** = dephasing time.
- **SPAM** = state preparation and measurement error.
- **Memory error** = error per layer while a qubit waits.

Gate durations (N001): IBM CZ 68 ns, 1q 32 ns, readout 1.56 µs. IonQ 1q 110 µs, ZZ 900 µs.

### 7.2 Noise models and the clean fraction f

(Source: NZ002; N000.)

- All error channels are **Pauli channels**, i.e. random X, Y or Z flips with given probabilities.
- Fault probability per operation: `p_fault = r (d+1)/d`. Here r is the published error rate and d the dimension, 2 for one qubit and 4 for two **[d's meaning is my reading of the formula]**.
- **Quantinuum RZZ angle dependence:** `p(θ) = (1.518 θ̃/π + 0.241) r`, where θ̃ is the rotation angle folded into the native range. Small-angle ZZ gates are cheaper.
- **Quantinuum memory error:** charged with an equivalent depth `D_eq = N2q / floor(n/2)`, the two-qubit count divided by the number of gate pairs that fit in parallel. NZ002 marks this as **its author's own estimate**.
- **IBM and IonQ idle errors:** a Pauli-twirl approximation built from T1 and T2. Readout errors are included. Pauli twirling is a technique that turns any error into a Pauli channel.
- Model parameters (NZ002): H2-2 r2 8.3e-4, memory 1.2e-4; Helios-1 r2 7.9e-4, memory 5.7e-4; Forte r2 4e-3, T2 1 s, ZZ 0.9 ms; Tempo r2 1e-3; Fez r2 2.51e-3, T1 145 µs, T2 104 µs; Boston r2 1.17e-3.

**Clean fraction**:

```
f = Π_over_all_operations (1 - p_op)
```

f is the probability that a shot has no fault at all **[own gloss]**. In the simplest picture, only clean shots carry the right distribution, so the shots needed scale as **1/f**. The noisy shot plan of the current study (NPLAN) is

```
N_noisy(c) = ceil_to_100( N_noiseless(c) / f(c) )
```

Faulty shots are not useless. The decoder rejects many of them, and some still land on useful states (NZ004 shows noisy errors close to ideal). The 1/f rule is a conservative planning rule **[own reading]**.

**f per cell and device** (N000; gate-and-idle model):

| cell | H2-2 | Helios-1 | Forte | Tempo | Fez | Boston |
|---|---|---|---|---|---|---|
| dupflux class A 2x3 | 0.31 | 0.149 | 7.4e-6 | 1.96e-4 | 1.6e-14 | 1.4e-6 |
| dupflux class A v2 2x4 | 0.136 | 0.0389 | — | — | — | — |
| spinnet m7 2x3 | 0.51 | 0.335 | 0.00118 | 0.00775 | — | — |
| spinnet m7 2x4 | 0.314 | 0.148 | — | — | — | — |
| lsh m7 2x3 | 0.435 | 0.259 | — | — | — | — |
| lsh m7 2x4 | 0.246 | 0.102 | — | — | — | — |
| twelve m7 2x3 | 0.336 | 0.17 | — | — | — | — |
| twelve m7 2x4 | 0.21 | 0.082 | — | — | — | — |

Worked example [own arithmetic]: spinnet m7 2x3 on H2-2 has f = 0.51, so 1/f ≈ 2.0 and the noiseless plan roughly doubles. On ibm_fez, dupflux 2x3 has f = 1.6e-14, so 1/f ≈ 6e13. No budget covers that.

### 7.3 Cost formulas

(Source: N001 §3-4.)

| provider | formula / price |
|---|---|
| IBM | QPU seconds ≈ `2 + 0.00035 × (circuits × shots)`. PAYG (pay as you go) 1.60 USD/s, Flex 1.20 USD/s, Premium 0.80 USD/s. Open Plan: 10 free QPU-minutes per 28 days. |
| IonQ via Amazon Braket | `0.30 USD per task + 0.08 USD per shot`. Error mitigation needs ≥ 2500 shots per task. |
| IonQ via Azure Quantum | `0.0001645 USD × N1q × shots + 0.001121 USD × N2q × shots`. Minimum per program 168.195 USD with debiasing (default), 25.79 USD without. |
| Quantinuum | `HQC = 5 + C × (N1q + 10 N2q + 5 Nm) / 5000`, where C = shots and Nm = number of measurements. The USD per HQC, 10.29-12.50, is derived from Azure subscription prices (125000 USD/month for 10k HQC + 100k eHQC; 175000 for 17k HQC). |

Worked example from N001 §4 (one circuit, 1000 two-qubit gates, 30 qubits, 1000 shots; N1q = 1000 and Nm = 30 are the assumptions that reproduce the figures):

```
IBM PAYG:        2 + 0.00035 × 1000 = 2.35 s (3 s if rounded up)  × 1.60 USD/s  = 3.76 – 4.80 USD
IonQ Braket:     0.30 + 1000 × 0.08                                             = 80.30 USD
IonQ Azure:      0.0001645 × 1000 × 1000 + 0.001121 × 1000 × 1000 = 164.50 + 1121.00 = 1285.50 USD
Quantinuum:      5 + 1000 × (1000 + 10×1000 + 5×30)/5000 = 5 + 2230 = 2235 HQC
                 ≈ 23,000 (at 10.29 USD/HQC) to 27,900 USD (at 12.50)
```

Lesson **[own]**:
- IBM is priced by time, so a shot costs almost nothing. But on IBM, f is tiny for these circuits.
- Quantinuum is priced per gate-shot and is about 5000× more expensive per circuit-shot than IBM, but it has the only usable f.
- IonQ via Braket is per shot, and via Azure per gate-shot.

### 7.4 Campaign cost tables

**Quantinuum HQC per shot** (R:quantinuum_sc_20261028_all_lattices): see Section 6.4.

**Noisy shot totals** (NSHOT, `N_noisy` summed over circuits):

| cell | H2-2 B=0 | Helios-1 B=0 | H2-2 B=1 | Helios-1 B=1 |
|---|---|---|---|---|
| spinnet m7 2x3 | 24000 | 32800 | 25000 | 37500 |
| dupflux class A v2 2x4 | 141300 | 489100 | 226900 | 793000 |

The other cells are in NSHOT. I could not reproduce the totals with one division by a single f, because the file works per circuit and f differs between circuits **[own observation]**.

**IBM and IonQ costs** (N003, 2026-11-30, compressed and m7 circuits):
- **IBM:** at the noiseless shot plan, 8.22-24.87 USD per sector. At the device plan, `N/f` with f from the IBM models, **no cell is usable**.
- **IonQ Forte:**
  - The noiseless plan costs 693-1957 USD per sector on Braket.
  - The device plan is usable **only for spinnet m7 2x3**, at 1/f = 850. That costs about 1.25M USD on Braket or 1.14e7 USD on Azure.
  - twelve 2x3 / 2x4 and lsh 2x4 exceed 36 qubits and do not fit Forte.
- The older IonQ analysis (R:ionq_devices_2x3_2x4_planner_analysis_20261002, frozen circuits) said 2x3 and 2x4 were infeasible on every IonQ device, with 2x3 Forte gate-only f 8.6e-5. **N003 is newer** and uses the compressed circuits. Both are right for their own circuits.

### 7.5 Which device suits which encoding and lattice

**[own synthesis of N000, N003, NZ004, CLAUDE; not a table found in the repo]**

| device | 2x3 | 2x4 | reason |
|---|---|---|---|
| Quantinuum H2-2 (56 q) | all four encodings (f 0.31-0.51) | all four (f 0.136-0.314) | best f; all-to-all; the twelve 2x4 cell (46 q) fits in 56 |
| Quantinuum Helios-1 (98 q) | all (f 0.149-0.335) | all (f 0.039-0.148) | more qubits, but a higher memory error lowers f |
| IonQ Forte (36 q) | spinnet m7 only, at 1/f = 850 | none usable | 2q error 4e-3; the qubit limit excludes twelve and lsh 2x4 |
| IonQ Tempo (100 q, targets) | spinnet 2x3 f 7.75e-3 on the model | — | not purchasable on any public route (N001) |
| IBM Heron / Nighthawk | none (f ≤ 1.4e-6 even on Boston) | none | routing triples 2q gates; idle relaxation (measured in H0) |

---

## 8. Software and machines

(Sources: CLAUDE; RUNBOOK; GPU; AER; memory notes as summarized in CLAUDE.)

| item | detail |
|---|---|
| package `src/skqd/` | physics core (`su2, fermions, lattice, vertex, basis, hamiltonian, fullspace, codec, exact`); SKQD workflow (`krylov, noise, skqd, controls, ml`); circuit layer (`reference_sim, circuits_ir, circuits_qiskit, circuits_cudaq`); `report` |
| gate scripts | `scripts/run_gate.py <GATE>` writes `validation/<GATE>.json` and `reports/<GATE>_*.md`. Rule: a gate passes only when its JSON says `"status": "PASS"`. |
| qubit order | qubit k = bit k, little-endian (`reference_sim.py`) |
| env `coding` | qiskit 2.5.2, qiskit-aer 0.17.2, CUDA-Q 0.15.1 (laptop/desktop default) |
| env `skqd-gpu` | qiskit 1.4.3, qiskit-aer-gpu 0.15.1, CUDA-Q 0.16.0; matches Perlmutter |
| env `qpu-ionq` | qiskit 2.6.2, aer 0.18.4, qiskit-ionq 1.1.1, Braket SDK 1.128.2 (created, then unused after the costs-only decision; NB1) |
| laptop | i7-8750H, 6 cores / 12 threads, 62 GiB RAM, GTX 1060 Max-Q (no usable GPU). 30-minute rule: re-parametrize any run longer than 30 min. |
| desktop "omnicommander" | i7-12700KF, 31 GiB RAM, RTX 3070 8 GB (about 4 GB free). Cores 0-17 for this project, 18-19 kept free for the owner. |
| Perlmutter CI (NERSC) | pulls the repo hourly at :07 UTC; 1 job at a time; max 6 per UTC day; 15-60 min walltime; 1 A100 GPU on shared QOS. Tokens: smoke, E1-E3, S1, L1-L5. |
| measured GPU speed | L4 19.8× faster than the laptop (job 58741899); S3 0.0199 s/shot at 20 qubits, 161× the laptop's 3.198 s/shot (job 58771538), so a 2e5-shot sector takes 1.1 h instead of 178 h |
| 28-qubit double precision on the desktop GPU (GPU) | 53 s with Aer host blocking; 94 s with CUDA-Q; single precision 4.6 s |
| engine policy (RUNBOOK) | exact numpy/scipy for E1-E3 and S1; Aer-GPU for hardware-matching gates (code must run on qiskit 1.4.3); CUDA-Q for gate-level validation; parallelise only along k, sector, g², lattice, shot batch, seed or resample; more GPUs only with a measured parallel efficiency E(p) ≥ 0.7 |

**The Aer read-back bug** (AER):
- In qiskit-aer, `save_amplitudes` under **cache blocking** (a memory layout used for large states) returns the state with its qubits permuted by σ², where σ is the blocking permutation. The result is wrong whenever that permutation contains a cycle of length ≥ 3.
- Versions 0.15.1 and 0.17.2 are both affected. 10 of 75 class-A v2 circuits at 2x4 were hit.
- **Sampled shots are not affected**, only read-back of amplitudes. The workaround is a CUDA-Q re-read, and RUNBOOK now has a rule for it (commit 65f1af05).

---

## 9. The current study: `noisy_encodings_skqd_v1`

(Source: NPLAN, owner instruction 2026-11-30; N000; N002; N003; N007; NSHOT; NCAMP; NB1.)

**Question [own paraphrase of NPLAN]:** with realistic device noise, how do the four encodings compare for SKQD at 2x3 and 2x4, and what would hardware runs cost?

**Scope:**
- Ladders 2x3 and 2x4; g² = 4, m = 0.75; sectors B=0 and B=1.
- Circuits: dupflux class A (2x3) and class A v2 (2x4); spinnet, lsh and twelve use their m7 circuits.

**Workstreams:**

| id | content | state |
|---|---|---|
| A | noisy SKQD statistics on the H2-2 and Helios-1 models | campaign running |
| B1 | IBM and IonQ packages | **paused 2026-11-30**, then reduced to **costs only** (N003 done). The IBM build of 442 circuits is complete; the IonQ build is partial. Nothing submitted, no credentials (NB1). |
| B2 | Quantinuum submission packages (`packages/quantinuum/`: submit, retrieve, decode, Helios HUGR export) | built; not submitted |

**Shot plan:** `N_noisy = ceil_to_100(N / f)` per circuit (NSHOT; example totals in Section 7.4).

**Speed-up validation** (NCAMP `validation_speedups.json`): tests T1, T2 and T3 all PASS. The measured speed-up is 1.09×.

**Campaign queue** (NCAMP `queue_plan.json`): 7 cells, about 250 thread-hours, about 21 h of wall time at 12 workers.

**Progress** (NCAMP `logs/queue.log`, entries around 14:06 on 2026-11-30):
- 205 tasks DONE.
- Finished: spinnet 2x3 on H2-2 and Helios-1; lsh 2x3 on H2-2.
- In progress: lsh 2x3 on Helios-1, B=1 cells.
- P0 is about 0.507 (spinnet, H2-2) and 0.254 (lsh, Helios-1). P0 = the fraction of fault-free shots in the sampled runs **[own reading; compare f = 0.51 and 0.259 in N000]**.

**Infeasible cells:** twelve 2x3 (33 q), twelve 2x4 (46 q) and lsh 2x4 (36 q) are too large for noisy simulation on the desktop (N000).

**Reports:**

| report | state |
|---|---|
| 000 | inventory and timing (done) |
| 001 | pricing and device specs (done, 2026-11-28) |
| 002 | **in progress**: preregistration only, no results yet |
| 003 | IBM and IonQ costs (done) |
| 004-006 | do not exist yet |
| 007 | tester preregistration |

---

## 10. Open questions and loose ends

### 10.1 Open items named in the files

1. **Noisy encodings campaign.** Remaining cells: lsh 2x3 Helios-1, the B=1 cells, and the 2x4 cells that fit. Report 002 is still to be written from the results (NCAMP; N002).
2. **Twelve 2x3/2x4 and lsh 2x4** cannot be simulated noisily on the desktop (N000). How to cover them is open: a GPU, Perlmutter, or a reduced model.
3. **Five encodings, prompts/006.** The diagonal-compression check is unfinished. Untested drafts exist; see `five_encodings_skqd_v1/notes/HANDOFF-2026-11-22.md` (commit 9a33dddb).
4. **Ladders 2x5/2x6.** M3-M6 are not started, and an audit is owed (LAD). The 2x5 B=1 pilot never met the certificate's gap assumption.
5. **IBM H0 amendment** (CLAUDE). Open items: 4 (the 2x3 device, which now also needs vendor gate durations and T1/T2) and 5 (the shot quota, which scales as 1/f); the owner's nine named changes in `prompts/20`; whether H0 fits the remaining IBM time.
6. **Quantinuum.** No hardware job has run yet. The frozen 2x4 upload failed with HTTP 500. The C33 campaign report is FAIL / partly pending.
7. **IonQ and IBM packages** are paused. The owner decides whether to resume (NB1).
8. **2x4 B=1 at a reduced shot plan** fails the width check even without noise (NZ004). A hardware run would need the full s = 12 plan, which is the most expensive cell.
9. **Twelve's decoder advantage** (error ratio 0.80-1.00 vs spinnet) has not been shown to be an encoding effect (FENC).
10. **Epperly-Lin-Nakatsukasa:** the repo states no convergence bound from that paper; Section 3.8 now gives eq. (3.3) taken from the paper itself (arXiv:2110.07492).
11. **Truncation** j_max = 1/2 is a large error at small g² (-0.22 at g²=1). All results are at g² = 4 or 2.
12. **"Neural-enhanced"** is in the title, but no neural component appears in the results read.

### 10.2 Where sources disagree (newer file named)

| topic | older value (file) | newer value (file) | comment |
|---|---|---|---|
| IonQ feasibility at 2x3 | infeasible on every device, Forte gate-only f 8.6e-5 (R:ionq_devices_..._20261002, frozen circuits) | spinnet m7 2x3 usable on Forte at 1/f = 850 (N003, 2026-11-30, compressed circuits) | different circuits; both right for their input |
| Quantinuum H2-2 memory error | 1.2e-4 (NZ002, October spec) | 1.8e-4 (N001, 2026-11-28) | N001 also lists 1q 2.8e-5 -> 3.9e-5 and SPAM(1) 1.2e-3 -> 1.9e-3 |
| IBM Boston 2q error | 1.17e-3 (NZ002 model, one May snapshot) | 1.73e-3 median (N001) | N001 marks it "changed" |
| 2x3 "frozen" size | 2158 ZZ (Quantinuum pytket export; R:Q0P_2x3) | 2590 2q gates (PAPER, generic IR) | different representations, not a conflict |
| twelve m7 step CX | 786 (2x3), 1141 (2x4) (FENC T4) | 794, 1149 (N000) | difference 8 gates; reason not stated |
| 2x4 noiseless SKQD | B=0 error 0.008103, |B| 496 (`validation/SKQD_2x4.json`, frozen GPU run) | 7.70e-3, |B| 505 (PAPER) | different runs and plans; both valid for their run |
| truncation shift at g²=1 | -0.34 (MAN E3, m = 3g²/16) | -0.22 (EXPL, m = 0.75) | different masses; consistent |

### 10.3 Things I could not find a source for

- (Resolved) The Epperly-Lin-Nakatsukasa bound is now in Section 3.8, taken from the paper, not the repo.
- A verified full example bit string for dupflux, spinnet and LSH (only the twelve link code is tabulated).
- Single-flip detection and the 2x4 random acceptance for dupflux.
- The exact definitions of f_hit and r_nc. They are in NZ004; I give only a reading.
- The total physical-state counts at 2x5 and 2x6 (only the B=0 and B=1 dimensions).

---

## 11. Glossary

| term | meaning |
|---|---|
| acceptance | fraction of shots the decoder keeps as valid states of the target sector |
| ancilla | a helper qubit used during a circuit and returned to its start state |
| B (baryon number) | `1/2 Σ (n_x - n_vac)`; B=1 means one baryon (two extra quarks) |
| B_all / B | the set of basis states SKQD keeps: references plus accepted samples |
| baryon | colourless bound state of quarks; in SU(2), two quarks (a diquark) |
| basis state | one classical configuration `|{j_l},{n_x},{ι_x}>` |
| canary | a small test job run before a large one |
| certificate | a guaranteed interval for E0 computed without the exact answer (Weinstein, Kato-Temple) |
| CIPSI | classical selected configuration interaction; grows a basis greedily |
| class A / class B | operator-exact circuits / circuits exact only on their own reference input |
| clean fraction f | probability that a shot suffers no fault: `f = Π (1 - p)` |
| coarse step | the whole evolution `e^{-iHθ}` approximated by one product over term groups |
| codeword | a bit string that encodes a physical state |
| CV0-CV5 | the convergence checks of Section 3.6 |
| CX, CZ, ZZ, RZZ | two-qubit gates (controlled-NOT, controlled-Z, the ion-trap native Ising gate, and its rotation form) |
| decoder | software that maps a measured bit string to a physical state or rejects it |
| diag term | the diagonal part (mass + electric) of one coarse step |
| dupflux | duplicated-flux encoding, the package's default (Section 4.1) |
| E0, E1 | lowest and second-lowest exact energies in a sector |
| E_R | SKQD energy: the lowest eigenvalue of H in the sampled subspace; `E_R ≥ E0` |
| E_tol | the energy tolerance used by the checks (PAPER) |
| encoding | a map from physical states to qubit bit strings |
| frozen | the circuit family fixed for the 2x3 hardware submissions |
| gate (project sense) | a named validation step (E1, S1, L4, H0P, ...) with a script and a PASS/FAIL JSON |
| Gauss's law | the constraint `G_a(x) = 0` that selects colour-neutral (physical) states |
| g² | gauge coupling squared |
| heavy-hex | IBM's qubit connectivity, where each qubit has at most 3 neighbours |
| hop term | the part of H that moves a quark across one link |
| HQC | H-series Quantum Credit, Quantinuum's billing unit |
| intertwiner ι | label for which of two singlets is formed at an interior vertex with n = 1 |
| Kato-Temple bound | `E0 ≥ E_R - r_H²/(E1 - E_R)` |
| Krylov space | the states reached by repeatedly applying H or the time evolution to a start state |
| leakage | amplitude that leaves the set of valid codewords |
| link | the connection between two neighbouring sites; carries the gauge field |
| LP / MILP | linear program / mixed-integer linear program (optimization methods) |
| LSH | loop-string-hadron encoding |
| m | quark mass |
| m7 | circuits from milestone 7 of the five-encodings study (AI-proposed compressions) |
| meson | a quark-antiquark pair |
| multiplexor | a rotation whose angle depends on the values of several control qubits |
| n_x | number of quarks on site x (0, 1 or 2) |
| plaquette | one square cell of the lattice; its term is `W_P + W_P†` |
| QPU | quantum processing unit, i.e. the quantum computer |
| recall | `|B ∩ S99.9| / |S99.9|` |
| reference | a starting basis state of a Krylov evolution |
| residual r_H | `|| (H - E_R) ψ_R ||` |
| rung | the two sites at the same x1, and the y-link between them |
| S99, S99.9 | smallest sets of basis states holding 99% / 99.9% of the exact ground-state weight |
| s (factor) | the safety multiplier on the shot plan |
| sector | the block of states with one value of B |
| seed | the starting value of a random-number generator; fixed for reproducibility |
| shot | one run of a circuit followed by one measurement |
| SKQD | sample-based Krylov quantum diagonalization |
| spinnet | spin-network encoding (one bit per link, one per vertex) |
| SPAM | state preparation and measurement error |
| staggered fermion | lattice quark that alternates particle and antiparticle roles between sites |
| SU(2) | the group of 2x2 unitary matrices with determinant 1; here the colour symmetry with two colours |
| T count | number of T gates in a fault-tolerant compilation; `T(1e-6)` at precision 1e-6 |
| T1, T2 | relaxation and dephasing times of a qubit |
| thread-hour | one CPU thread busy for one hour |
| transcoder | a circuit that converts one encoding into another (LSH ↔ spinnet) |
| truncation j_max | largest flux kept on a link (1/2 here) |
| twelve | the 3-qubits-per-link + 2-per-site encoding (Section 4.4) |
| W (captured weight) | the share of the exact ground state inside the sampled subspace |
| W_B | spectral width of sector B; `Δt = π/W_B` |
| Weinstein bound | `E0 ∈ [E_R - r_H, E_R]` |

---

## 12. File map

| what | where |
|---|---|
| project manual (tables 1-4, eq. 5, eq. 6) | `proposal/SU2QC_Project2_rev2_SKQD_Implementation_Manual.md` |
| operating rules, status summary | `CLAUDE.md`, `reports/PROJECT_STATUS.md` |
| engine and HPC policy, Aer rule | `RUNBOOK.md` |
| physics conventions | `src/skqd/su2.py`, `src/skqd/lattice.py`, `src/skqd/codec.py`, `src/skqd/reference_sim.py` |
| gate results (machine-readable) | `validation/*.json`, gate table `validation/gates.md` |
| gate reports | `reports/<GATE>_*.md` |
| noiseless paper | `paper/v5_noiseless/sections/*.tex`, `paper/v5_noiseless/tables/numbers_v5.tex` |
| explainer page and data | `explain/index.html`, `explain/data/*.json` |
| 2x4 compression (and noise campaign) | `2x4_compression_using_ai_v1/` (README, notes/008, notes/011, reports/004; noise/reports/002, 004) |
| 2x3 compression | `2x3_compression_using_ai_v1/` |
| five encodings study | `five_encodings_skqd_v1/` (README, docs/METHODS.md, results/report/five_encodings_report.md, notes/HANDOFF-2026-11-22.md) |
| noisy encodings study (current) | `noisy_encodings_skqd_v1/` (notes/PLAN.md, reports/000-003, 007, results/plan/shot_plan.json, results/campaign/, packages/) |
| ladders 2x5 / 2x6 | `ladder_2x5_2x6_v1/` (notes/STATUS.md, reports/tests/002-003, results/pilot_skqd_2x5_2B=*.json) |
| noiseless compressed 2x4 on GPU | `compressed_noiseless_v1/reports/002-noiseless-compressed-2x4-gpu.md` |
| Aer read-back bug | `aer_readback_bug_v1/reports/001-aer-save-amplitudes-blocking.md` |
| GPU environment check | `gpu_env_v1/reports/001-gpu-env-validation.md` |
| IBM hardware | `reports/H0P_ibm_fez_escalation_20260921.md`, `reports/K0_2x3_ibm_heron_nogo.md`, `reports/K1_2x3_fpilot.md`, `validation/BLOCKED.md` |
| IonQ (older analysis) | `reports/ionq_devices_2x3_2x4_planner_analysis_20261002.md` |
| Quantinuum | `reports/Q0P_2x3.md`, `reports/QH_2x3.md`, `reports/quantinuum_sc_20261028_all_lattices.md`, `reports/quantinuum_sc_20261028_frozen_2x3_2x4.md` |
| QPU survey | `reports/qpu_survey_2x3_20261002.md` |
| campaign C33 | `reports/C33_campaign_report.md` |
| frozen 2x4 GPU SKQD | `reports/SKQD_2x4.md`, `validation/SKQD_2x4.json` |
| plans and prompts | `prompts/` (numbered; `prompts/LOG.md`, `prompts/ROUTING.md`) |
| Perlmutter CI | `scripts/ci_request.sh`, `scripts/ci_check.sh`, `ci/` (written by CI only) |
