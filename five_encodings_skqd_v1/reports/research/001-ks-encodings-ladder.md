# Research 001 — the three Kogut–Susskind encodings on the 2×2, 2×3, 2×4 ladders with staggered quarks

**Date:** 2026-11-16  **Git commit:** `f96408f0` (su2qc-skqd, master)  **Prompt in force when written:** `prompts/001-five-encodings-ladder-skqd-plan.md` (approved with the scope cut to the three Kogut–Susskind encodings); this report is the basis of `prompts/002-ks-encodings-ladder-detailed-plan.md`.
**Author:** planner.  **Related:** `notes/STATUS.md`, `docs/METHODS.md` (written with this report), `vendor/su2qc-encoding-0eb4b72/docs/METHODS{,-spinnet,-lsh}.md`, `../reports/encodings_candidate_list_20261007.md`, `../reports/ENC_compare.md`, `../data/references.json`.

All numbers below were produced on 2026-11-16 by the prototype scripts in `scratch/planner/` (conda env `coding`: python 3.12.16, numpy 2.5.4, scipy 1.18.1, qiskit 2.5.2, pygridsynth present; `taskset -c 9-17`, one thread). Each number names its script; the scripts write a `.json` next to themselves. Prototype numbers are **not** results of the study — milestones M1–M5 re-measure them with production code.

Jargon, once. *Ladder* = open lattice of $2\times L_x$ sites. *Link* = lattice edge carrying an SU(2) matrix $U$; *flux* of a link = its spin $j\in\{0,\tfrac12\}$ (truncation $j_{\max}=\tfrac12$). *Vertex* = lattice site; *2-valent / 3-valent* = two / three links meet there (the four corners of the ladder / the other sites). *Gauss's law* = the links at a vertex and the quarks on it combine to zero colour charge (an SU(2) singlet). *Physical state* = a state obeying Gauss's law everywhere. *Label* = the package's name of a physical basis state, $b=(\{j_\ell\},\{n_x\},\{\iota_x\})$: flux per link, quark number $n_x\in\{0,1,2\}$ per site, intertwiner index $\iota_x$ per site (`skqd.basis`). *Intertwiner* = which singlet is meant when a vertex has more than one (here: a 3-valent vertex with three flux links and one quark has two; $\iota\in\{0,1\}$ is the spin $J_{12}\in\{0,1\}$ of its first two link ends). *Sector* = fixed baryon number $B=\tfrac12\sum_x(n_x-n_x^{\rm vac})$; the code stores $2B$. *Codec* = map between labels and qubit bit strings. *Unit codec* (my label) = every physical basis state is one bit string. *Jordan–Wigner (JW)* = the standard map from fermion modes to qubits with a sign string. *Term* = one piece $H_\gamma$ of the Hamiltonian (mass+electric, one hopping term per link, one plaquette term per plaquette). *Coarse step* = $\prod_\gamma e^{-i\theta H_\gamma}$ with one angle $\theta=k\,\Delta t$ (manual Step 4.3 b). *CX* = CNOT gate; *rccx* = relative-phase Toffoli (3 CX). *SKQD* = sample-based Krylov quantum diagonalization: sample bit strings from time-evolved states, decode them into basis states, diagonalise $H$ in the span of the sampled basis states. *Ritz value* $E_R$ = lowest eigenvalue of $H$ in that span.

---

## 0. Summary of decisions (each justified in the section named)

| # | Question | Decision | Section |
|---|---|---|---|
| D1 | 12-qubit register with quarks | 3 qubits per link (Paulo Eq. 31 codes, vendored order $q_{m'},q_m,q_j$) + 2 mode qubits per site, JW order = (site, colour); $N_q=3N_\ell+2N_s=20/33/46$ | a |
| D2 | Sampling rule when a state is not one bit string | **Confirmed: overlap rule** — a measured string adds every basis state with non-zero overlap; strings with zero overlap with the physical space are rejected | a.5 |
| D3 | Spin network on the ladder | **= `skqd.codec_dedup.DedupCodec`**, bit for bit ($8/13/18$ qubits); basis = the package's labels, no change of intertwiner convention | b |
| D4 | LSH register with quarks | Raychowdhury–Stryker sites: 2-valent vertex = one matter site $\vert n_l,n_i,n_o\rangle$ (3 qubits); 3-valent vertex = gluonic site $\vert \ell_{12},\ell_{2v},\ell_{v1}\rangle$ + matter site (6 qubits); **$N_q=12/24/36$**, Abelian Gauss law on physical *and* virtual links kept as decoder checks. The $12/22/32$ count of the candidate list is this register with the virtual-link law solved; not built (owner question Q2) | c |
| D5 | Angle map | group angle $\theta$ ⇒ $\alpha=\tfrac{g^2}{2}\theta$, $\beta=\tfrac{\theta}{2g^2}$; 12-qubit: `build_UB(+β)`; spin network / LSH in the package's basis: `build_UB(−β)` inside a sign gauge | d |
| D6 | Compressed circuits | 12-qubit: outer-blind **r05-F4-005** (111 CX) is exact on all 625 link codes ⇒ valid on every ladder plaquette; the archive best r05-F2-005 is valid only after rewiring its two parity reads. Spin network: **r02-F1-002 runs verbatim** inside a wrapper (recoupling, corner bit, sign gauge). LSH: none in the archive | e |
| D7 | Hopping circuits | not in su2qc-encoding; general construction = exact synthesis of the local block (package routine), with a structured 12-qubit circuit as a second step | a.6, b.4 |
| D8 | Verification | term circuits simulated on their local register by the vendored sparse simulator, glued to a sparse state of the data register; no full state vector anywhere | f |
| D9 | SKQD protocol | the package's multi-reference coarse family ($k=1..4$), noiseless sampling in each encoding's computational basis, 7 shot values × 5 seeds | g |
| D10 | Second coupling point | $(g^2,m)=(2,\,0.375)$, the package's parameter line $m=3g^2/16$ — the only $g^2=2$ point with stored references (owner question Q1: the brief says $m=0.75$) | g.1 |

---

## a. The 12-qubit encoding with quarks

### a.1 Register and conventions

Source of the link code: Paulo's notes Eq. 31 as implemented in `vendor/.../src/su2plaq/encodings/twelve.py` (`LINK_CODE`) and `su2/algebra.py` (`paulo_adapter`, `paulo_U`); source of the fermion conventions: `../src/skqd/fermions.py`, `fullspace.py`.

- Link $\ell$ (index of `Ladder.links`) owns qubits $(3\ell,\,3\ell+1,\,3\ell+2)=(q_{m'},q_m,q_j)$. Codes (bits written $q_jq_mq_{m'}$): $|0\rangle\to000$, $|{+}{+}\rangle\to111$, $|{+}{-}\rangle\to110$, $|{-}{+}\rangle\to101$, $|{-}{-}\rangle\to100$; $001,010,011$ are invalid. The label $|m\,m'\rangle$ is Paulo's: $m$ belongs to the start site of the link (left index), $m'$ to its end site.
- Paulo's basis versus the package's electric basis $|j,m_L,m_R\rangle$ (`su2.py`): $|m\,m'\rangle_P=s(m)s(m')\,|\tfrac12,-m,-m'\rangle$, $s(\pm)=\pm1$ (vendored METHODS §3.1). Per index: a package index $m_{L/R}=-\tfrac12$ is stored as bit 1 with sign $+1$, $m_{L/R}=+\tfrac12$ as bit 0 with sign $-1$.
- Site $x$ owns two mode qubits $3N_\ell+2x+i$, $i=0,1$; bit = occupation of colour $i$ ($i=0$ is the colour with $Q^z=+\tfrac12$). **The package's Fock index is $c=2n_0+n_1$** — fixed by the matrices `fermions.PSI` ($\psi_0=a\otimes1$, $\psi_1=P\otimes a$); the docstring of `fermions.py` writes $c=n_1+2n_2$, which does not match its own matrices. The matrices are the convention (rule 2 of the project manual); nothing is changed.
- JW order = mode index $\mu=2x+i$ ascending = order of the mode qubits: $a_\mu=\big(\prod_{\nu<\mu}Z_\nu\big)\sigma^-_\mu$. This is exactly `fullspace.FullSpace.psi` ($\psi_{x,i}=\prod_{z<x}P_z\,\psi^{\rm loc}_i$).
- $N_q=3N_\ell+2N_s$: **20 / 33 / 46** for 2×2 / 2×3 / 2×4.

### a.2 Physical vectors

The package's dressed state of label $b$ is the product of one singlet tensor per vertex (`vertex.vertex_tensors`, contracted as in `fullspace.embed_dressed`). Each vertex tensor carries the $m$ index of its own link ends and its own Fock index, so in the 12-qubit register
$$|{\rm enc}(b)\rangle=\Big(\bigotimes_{\ell:\,j_\ell=\frac12}|1\rangle_{q_j(\ell)}\Big)\otimes\bigotimes_x|T_x^{(\iota_x)}\rangle ,$$
a **product over vertices** of small entangled vectors: vertex $x$ lives on $q_m(\ell)$ of its outgoing links, $q_{m'}(\ell)$ of its incoming links and its two mode qubits. It is stored factor by factor and never needs a state vector.

Measured (`proto_twelve_codec.py` → `.json`):

| lattice | $N_q$ | components per physical vector, max / mean ($B=0$) | total components, $B=0$ / $B=1$ |
|---|---|---|---|
| 2×2 | 20 | 16 / 9.4 | 358 / 180 |
| 2×3 | 33 | 576 / 72.4 | 49 020 / 28 911 |
| 2×4 | 46 | 20 736 / 571 | 7 338 342 / 4 651 056 |

Feasible: the whole $B=0$ sector at 2×4 is $7.3\cdot10^6$ amplitudes (about 0.24 GB as key + column + amplitude), and no step needs it at once.

### a.3 The convention check (the important one)

`proto_twelve_codec.py` applies **qubit-level** operators written directly from the definitions — Paulo's link operator (notes Eq. 28: $\tilde U_{ab}|0\rangle=\tfrac1{\sqrt2}s(a)s(b)|\bar a\bar b\rangle$, $\tilde U_{ab}|ab\rangle=\tfrac1{\sqrt2}|0\rangle$) and JW fermion operators — to the encoded vectors and compares with the package's term matrices:
$$\Big\|\,O^{\rm qubit}_\gamma\,|{\rm enc}(b)\rangle-\sum_{b'}(O_\gamma)_{b'b}\,|{\rm enc}(b')\rangle\Big\|_2\le1.8\cdot10^{-15}$$
for every hopping and plaquette term, all 82 states at 2×2 and 60 random states (seed 20261116) at 2×3, plus a stride sample of 247 states × 7 links; vectors normalised to $7\cdot10^{-16}$, Gram matrix $=\mathbb 1$ to $7\cdot10^{-16}$ (2×2). Negative control: dropping the JW sign gives error $1.0$. So the register, the $V_P$ signs, the colour order and the JW order above reproduce the package's hopping sign $s_{\rm JW}=\prod_{x<z<y}(-1)^{n_z}$ and plaquette exactly. This test is locked as `tests/acceptance/m2/test_codecs.py::test_M2_T1_twelve_vectors_carry_the_hamiltonian`.

### a.4 Decoder and its strength

A measured string fixes $j_\ell$ (the $q_j$ bits) and $n_x$ (the mode bits) — both gauge invariant — and a pattern of $m$ and colour bits, which is not. Decoder: (i) any link code $001/010/011$ → reject `code`; (ii) wrong $2B$ → `sector`; (iii) per vertex, look the local pattern up in the vertex tensors of $(\text{flux},n_x)$: no tensor has it → `gauss` (this includes "no singlet exists" and "$G^z_x\neq0$"); (iv) accept, with the list of labels of non-zero overlap (a.5). Cost per shot: $O(N_s)$ table look-ups.

Measured, exhaustive over every accepted string × every qubit (`proto_twelve_decoder.py`; random acceptance $a$ = accepted strings$/2^{N_q}$; 2×4 from `proto_skqd.py`):

| lattice, sector | accepted strings | random acceptance $a$ | single-flip detection | spin network $a$ / detection (gate ENC_compare) | LSH $a$ / detection (`proto_lsh_codec.py`) |
|---|---|---|---|---|---|
| 2×2, $B=0$ | 358 | $3.4\cdot10^{-4}$ | 1.000 | 0.148 / 0.895 | $9.3\cdot10^{-3}$ / 1.000 |
| 2×2, $B=1$ | 180 | $1.7\cdot10^{-4}$ | 1.000 | 0.078 / 1.000 | $4.9\cdot10^{-3}$ / 1.000 |
| 2×3, $B=0$ | 30 460 | $3.5\cdot10^{-6}$ | 1.000 | 0.083 / 0.830 | $4.0\cdot10^{-5}$ / 1.000 |
| 2×3, $B=1$ | 18 351 | $2.1\cdot10^{-6}$ | 1.000 | 0.052 / 0.908 | $2.5\cdot10^{-5}$ / 1.000 |
| 2×4, $B=0$ | 2 704 486 | $3.8\cdot10^{-8}$ | (sampled in M2) | 0.049 / — | $1.9\cdot10^{-7}$ / 1.000 (2000 states sampled) |
| 2×4, $B=1$ | 1 795 632 | $2.6\cdot10^{-8}$ | (sampled in M2) | 0.034 / — | $1.3\cdot10^{-7}$ / 1.000 (sampled) |

Why the 12-qubit code detects every single flip: a flipped $m$ bit changes $G^z_x$ by $\pm1$ (or makes an invalid code), a flipped $q_j$ bit makes an invalid code or leaves one vertex without a singlet, a flipped mode bit changes $2B$ by $\pm1$... all three are checked.

### a.5 The sampling / decoding rule for SKQD — decision D2

Facts. Group the labels into *classes* $C=(\{j_\ell\},\{n_x\})$ (all $\iota$); the strings of different classes are disjoint, so for a state $|\psi\rangle=\sum_b\psi_b|{\rm enc}(b)\rangle$
$$\sum_{s\in C}|\langle s|\psi\rangle|^2=\sum_{b\in C}|\psi_b|^2 .$$
A shot therefore samples the class with exactly the probability the unit codecs sample one of its members, and then an $m$-pattern inside the class. Inside a class the vectors of different $\iota$ overlap on the same strings (at a vertex with three flux links and one quark, 4 of the 6 patterns with $G^z=0$ belong to both intertwiners, 2 to $\iota=1$ only).

Candidates for the subspace built from a measured string $s$:

1. **Overlap rule** (plan 001 default): add every label $b$ with $\langle s|{\rm enc}(b)\rangle\neq0$.
2. **Class rule**: add every label of the class of $s$.
3. **Projected-string rule**: use the vectors $P_{\rm phys}|s\rangle=\sum_b\langle{\rm enc}(b)|s\rangle\,|{\rm enc}(b)\rangle$ themselves as a (non-orthogonal) basis and solve a generalised eigenproblem.
4. **Raw rule**: diagonalise the un-gauge-fixed 12-qubit Hamiltonian in the span of the measured strings.

Reasoning. Rule 4 is the wrong problem: the un-gauge-fixed Hamiltonian has states outside the physical space, its Ritz vector is not gauge invariant, and one physical state needs all of its up to 20 736 strings. Rule 3 is the smallest gauge-invariant subspace, but its span is contained in the span of rule 1 (each $P_{\rm phys}|s\rangle$ is a combination of the labels rule 1 adds), so rule 1 is variationally at least as good, needs no generalised eigenproblem, and keeps the package's machinery (`skqd.skqd.ritz`, `certify`, `support_metrics`) unchanged. Rule 2 adds at most the intertwiner partners that rule 1 misses on 2 of 6 local patterns. **Rule 1 is confirmed**: the SKQD subspace of the 12-qubit encoding is *the smallest span of labels that contains the gauge projection of every measured string*. It is a superset-per-shot of the unit-codec subspace's class content, so at equal shots the 12-qubit subspace is slightly larger and the energy at least comparable — which is what the study measures.

Measured (`proto_skqd.py`, $g^2=4$, $m=0.75$, the family of section g, mean over 3 seeds; error $=E_R-E_0$; $|B|$ = subspace size):

| cell | shots per circuit | unit: error / $\vert B\vert $ | overlap: error / $\vert B\vert $ | class: error / $\vert B\vert $ |
|---|---|---|---|---|
| 2×3 $B=0$ (32 circuits) | 100 | $3.6\cdot10^{-3}$ / 153 | $3.4\cdot10^{-3}$ / 158 | $3.4\cdot10^{-3}$ / 159 |
| | 10 000 | $6.3\cdot10^{-5}$ / 458 | $5.7\cdot10^{-5}$ / 490 | $5.7\cdot10^{-5}$ / 497 |
| 2×3 $B=1$ (12 circuits) | 1 000 | $2.0\cdot10^{-3}$ / 196 | $2.4\cdot10^{-3}$ / 203 | $2.4\cdot10^{-3}$ / 205 |
| 2×4 $B=0$ (44 circuits) | 1 000 | $4.9\cdot10^{-3}$ / 668 | $4.8\cdot10^{-3}$ / 704 | $4.7\cdot10^{-3}$ / 727 |
| | 10 000 | $6.7\cdot10^{-4}$ / 1476 | $6.8\cdot10^{-4}$ / 1632 | $6.7\cdot10^{-4}$ / 1719 |
| 2×4 $B=1$ (16 circuits) | 10 000 | $4.5\cdot10^{-3}$ / 1032 | $4.3\cdot10^{-3}$ / 1148 | $4.3\cdot10^{-3}$ / 1188 |

(2×2: all rules reach the full sector, error 0, from 300 shots per circuit.) The three rules agree within the seed scatter; the 12-qubit subspace is 3–11 % larger. The exact $E_0$ printed by the script equals `data/references.json` in all six cells.

Exact sampling of 12-qubit strings without a state vector (used above and specified for M5): draw the class from $w_C=\sum_{b\in C}|\psi_b|^2$, then the string inside the class from $|A(s)|^2$, $A(s)=\sum_{\iota}\psi_{(C,\iota)}\prod_xT_x^{(\iota_x)}(s_x)$ (a class has at most $\prod_x6$ strings).

### a.6 Terms in the 12-qubit register

With $\theta$ the group angle (section d):

- **Mass + electric (diagonal).** $e^{-i\theta[m\sum_x(-1)^{x_1+x_2}n_x+\frac{g^2}{2}\sum_\ell j_\ell(j_\ell+1)]}$ = `p(-θ m (-1)^{x_1+x_2})` on both mode qubits of site $x$ and `p(-3 g² θ/8)` on $q_j(\ell)$. No two-qubit gate.
- **Plaquette.** $W_P=\sum U_{ij}(b)U_{jk}(r)U_{lk}(t)^\dagger U_{il}(l)^\dagger$ acts on the 12 link qubits of the plaquette only and is the same operator as the single plaquette of su2qc-encoding (same link roles $b,r,t,l$ and orientation, `lattice.Ladder.plaquettes` = vendored METHODS §1). The vendored general circuit `su2plaq.circuits.twelve.build_UB(β)` is **exact on all 625 codes of the four links**, not only on the single-plaquette physical states: operator-norm error $1.3\cdot10^{-14}$, leak 0, at $\beta=0.61$ and $\beta=0.0153$ (`proto_twelve_plaq.py`; 294 CX, 6 rotations, 312 fixed T, 22 ancillas). An operator that is exact on the whole code space of its qubits is exact on every state of the ladder, whatever the vertices look like. So the general plaquette circuit carries over **unchanged**, with $\beta=\theta/(2g^2)$.
- **Hopping** (new). $H_{{\rm hop},\ell}=-\tfrac{\eta_\ell}{2}\sum_{ab}\psi^\dagger_{x,a}\tilde U_{ab}(\ell)\psi_{y,b}+{\rm h.c.}=P_{\rm between}\otimes K_\ell$: $P_{\rm between}=\prod Z$ over the mode qubits of the sites strictly between $x$ and $y$ (none for a $y$-link, two for an $x$-link), and $K_\ell$ acts on 7 qubits (4 modes, 3 link qubits) — **the same $K$ for every link of every lattice** up to $\eta_\ell\in\{i,\pm1\}$. Because $(-1)^{n_x}K(-1)^{n_x}=-K$, the sign string is two layers of CZ: $e^{-i\theta PK}=C\,e^{-i\theta K}\,C$, $C=\prod_{q\in{\rm between}}{\rm CZ}(q,x_0)\,{\rm CZ}(q,x_1)$.
  Structure of $K$ on the $16\times5=80$ valid local codes (`proto_twelve_hop_components.py`, `proto_twelve_hop_split.py`): spectrum $\{0,\pm\tfrac12,\pm1\}$; only 64 non-zero entries, all of modulus $\tfrac1{2\sqrt2}$; 38 isolated codes, 12 three-state components ("centre" with link $|0\rangle$ coupled to two "leaves" with the same amplitude; eigenvalues $0,\pm\tfrac12$) and one six-state component (two centres $|n_x{=}0,n_y{=}2\rangle$, $|n_x{=}2,n_y{=}0\rangle$ coupled to the same combination of four leaves; eigenvalues $\pm1$). In each component the leaves enter only through the *singlet* combination of (link index, quark colour) at the vertex where the quark sits. The naive splittings $K=\sum_aK_a$ (by colour) do **not** commute in the truncated space ($\|[K_+,K_-]\|_{\max}=0.12$), so they cannot be used.
  Circuits: (i) *block synthesis* (the package's exact routine `skqd.circuits_ir.structured_term_gates`, fed with the 80 codes): exact ($2.1\cdot10^{-14}$ on all 80 codes), but **1158 CX and 1000 rotations per link** (`proto_hop_cost.py`) — a guaranteed but poor circuit; (ii) *structured* (my proposal, not prototyped at gate level): rotate the pair (link index, quark colour) at each end into its singlet/triplet basis (a 45° two-level rotation controlled on $q_j$ and on single occupancy), after which $K$ is 12 pairs of coupling $\tfrac12$ and one three-state chain; then pair rotations. Planner estimate 150–250 CX; to be built and measured in M3 step 3.6. The hopping term dominates the 12-qubit step either way; this is stated in the plan's risks.
- **Reference preparation.** Dirac sea and diquark references are single strings; a one-meson reference is two two-component singlets (one at each end of its link): X gates, one $R_y$ and CX per singlet.

---

## b. Spin network on the ladder

### b.1 The codec is the package's `DedupCodec` — confirmed (D3)

su2qc-encoding's spin-network encoding stores one bit per link ($j=\tfrac12$) and one bit per corner (the intertwiner); `skqd.codec_dedup.DedupCodec` stores one bit per link and one bit per vertex: at a 2-valent vertex the bit is $n/2$ (equal fluxes) or 0 (unequal fluxes, $n=1$; 1 is a flag); at a 3-valent vertex $n/2$ (even number of flux links), 0 (one flux link) or $\iota$ (three flux links). With quarks the vertex bit must also carry $n\in\{0,2\}$, which is the only difference from the pure-gauge corner bit. The study uses `DedupCodec` unchanged: $N_q=N_\ell+N_s=$ **8 / 13 / 18**, basis = the package's labels, decoder reasons `flag`, `sector`, `unknown`.

### b.2 What changes on the ladder: the intertwiner pairing

In su2qc-encoding the corner bit is $[J_c=1]$ with $J_c$ the spin of the two **plaquette** links at the corner; the plaquette conserves $J_c$, which is why it is a *matching* (every state has one partner: all four link bits flipped) with couplings $-2,+1,-\tfrac12$ (vendored METHODS-spinnet §2). On the ladder a 3-valent vertex belongs to two plaquettes, and the package's $\iota$ is the spin of the first two link ends in link-index order: at a bottom-row vertex these are the two $x$-links (the pair of neither plaquette), at a top-row vertex the left $x$-link and the rung (the pair of the left plaquette). Consequence, measured (`proto_spinnet_structure.py`): in the package's basis the plaquette is a matching only at 2×2; at 2×3 the states have up to 2 (plaquette 0) and 4 (plaquette 1) partners, at 2×4 up to 8 (middle plaquette), with matrix elements $\tfrac{\sqrt3}{2},\tfrac34,\tfrac{3\sqrt3}{4},\dots$ — the recoupling coefficients of four spins $\tfrac12$.

### b.3 The construction that makes the su2qc circuits apply (measured, not assumed)

For plaquette $P$ and each of its 3-valent corners $s$ with link bits $(a,b)$ on the plaquette and $c$ off it:

1. **Recoupling** (my label for the basis change). On the two states with $a=b=c=1$ ($n=1$) apply the $2\times2$ real orthogonal matrix $r_s^{\mathsf T}$ to the vertex bit, where the columns of $r_s$ are the $J_{ab}=0$ and $J_{ab}=1$ states in the package's $\iota$ basis, computed from the vertex tensors as the eigenvectors of $\big(\vec G_a+\vec G_b\big)^2$. Measured: $r_s=\big(\begin{smallmatrix}1/2&\mp\sqrt3/2\\ \pm\sqrt3/2&1/2\end{smallmatrix}\big)$ (a rotation by $\pm60°$) where the plaquette pair differs from the package's pair, and $\mathbb 1$ where it is the same (top-row vertex, left plaquette). After it, the plaquette is a matching on every lattice (partner = the four link bits flipped; `proto_recoupling.py`: maximum degree 1 for all six plaquettes), with $|k|=2^{1-n_w/2}\in\{2,1,\tfrac12\}$, $n_w$ = number of corners whose two plaquette links have different flux — the same magnitudes as su2qc-encoding. States with $J_{ab}=1$ are dark (annihilated).
2. **Corner bit.** The su2qc circuits read a corner qubit $[J_c=1]$; here it is $a\wedge b\wedge c\wedge v$ (vertex bit $v$ after step 1), computed into an ancilla; a 2-valent corner has no dark state, its corner qubit is a fresh $|0\rangle$.
3. **Sign gauge.** The signs of the couplings depend on the package's phase convention of the vertex tensors. Measured (`proto_signs.py`, `proto_signs2.py`): with the sign of the $J_{ab}=0$ column of each $r_s$ chosen suitably (one choice of $2^{\#3\text{-valent corners}}$ works; at the vertex where $r=\mathbb 1$ this choice is $r=\mathrm{diag}(-1,1)$), the ladder table is
$$k_{\rm ladder}(y)=(-1)^{\lambda(y)}\,k_{\rm su2qc}(y),\qquad \lambda(y)=\bigoplus_{q\in\Lambda_P}y_q ,$$
an **affine** function of a few link bits ($\Lambda_P$ = links $l,t$ of the plaquette at 2×2 and for the left plaquettes; links $l,t$ and one off-plaquette link for the others). Since $\lambda$ is unchanged by the plaquette flip, $D=Z_b^{\,c_0}\prod_{q\in\Lambda_P}{\rm CZ}(b,q)$ ($b$ = bottom link bit, $q=b$ meaning $Z_b$) satisfies $W_P+W_P^\dagger=D\,K_{\rm su2qc}\,D$. All of this is *solved* from the ladder's own coupling table by Gaussian elimination over $\mathbb F_2$; nothing is typed in.

The plaquette term is then
$$e^{-i\theta\left(-\frac{1}{2g^2}\right)(W_P+W_P^\dagger)}=V_P^\dagger\;U_B^{\rm su2qc}(-\beta)\;V_P,\qquad \beta=\frac{\theta}{2g^2},\quad V_P=D\cdot(\text{corner bits})\cdot\prod_s(\text{recoupling at }s),$$
with $U_B^{\rm su2qc}(\beta)=e^{-i\beta K_{\rm su2qc}}$ any vendored spin-network circuit on (4 link qubits, 4 corner qubits). The sign of $\beta$ is the basis-sign convention of vendored METHODS-spinnet §2 (centre symmetry), not a physics choice.

**Verified** (`proto_spinnet_wrap.py`; target = $e^{-i\theta H_\gamma}$ from the package's term matrices, $\theta=\Delta t$, $g^2=4$; every basis state at 2×2 (82) and 2×3 (1727), 1500 random basis states (seed 20261116) at 2×4; vendored sparse simulator):

| plaquette | 3-valent corners | general (`build_UB`, 54 CX inside): max entry error / CX / rotations / qubits | compressed (r02-F1-002, 31 CX inside): error / CX / rotations / qubits | package block synthesis, CX (`proto_hop_cost.py`) |
|---|---|---|---|---|
| 2×2 P0 | 0 | $2.8\cdot10^{-15}$ / 58 / 4 / 21 | $8.9\cdot10^{-16}$ / 35 / 13 / 15 | 14 |
| 2×3 P0 | 2 | $6.7\cdot10^{-15}$ / 128 / 8 / 26 | $4.4\cdot10^{-15}$ / 105 / 17 / 20 | 212 |
| 2×3 P1 | 2 | $7.0\cdot10^{-15}$ / 128 / 12 / 26 | $4.9\cdot10^{-15}$ / 105 / 21 / 20 | 674 |
| 2×4 P0 | 2 | $6.6\cdot10^{-15}$ / 128 / 8 / 31 | $5.2\cdot10^{-15}$ / 105 / 17 / 25 | — |
| 2×4 P1 | 4 | $1.1\cdot10^{-14}$ / 198 / 16 / 31 | $1.0\cdot10^{-14}$ / 175 / 25 / 25 | — |
| 2×4 P2 | 2 | $7.1\cdot10^{-15}$ / 128 / 12 / 31 | $5.8\cdot10^{-15}$ / 105 / 21 / 25 | — |

Leak amplitude 0 and ancillas clean in all rows. Reading: the su2qc circuits run **verbatim**; the wrapper costs 4–6 CX for the gauge and about 35 CX per 3-valent corner (prototype wrapper: 5 rccx + one controlled rotation, forward and back; not optimised). At 2×2 the package's own synthesis (14 CX) is far cheaper than any su2qc circuit, because a 2-valent corner has no dark state and the su2qc circuits spend their gates on dark-state flags; from 2×3 on the wrapped su2qc circuits are 2–6 times cheaper than the package's synthesis.

### b.4 Hopping at quark-carrying vertices

The hopping term changes one link bit and the quark numbers at its two ends; in the package's basis its local blocks are chains of up to 3 (2×2), 4 (2×3) and 6 (2×4) states with elements $\tfrac1{2\sqrt2},\tfrac12,\tfrac1{\sqrt2}$ times recoupling factors (`proto_spinnet_structure.py`). It is not a matching in any pairing (a site can be hopped into twice: $n=0\to1\to2$), so the su2qc "frame + walk" construction does not apply. General circuit = the package's exact block synthesis (`CircuitFactory(model, g2, m, codec=DedupCodec).hop_gates`, verified by gate ENC_compare to $2.8\cdot10^{-15}$). CX per link (IR count, `proto_hop_cost.py`): 2×2: 68, 48, 68, 48 (sum 232); 2×3: 268, 48, 248, 250, 380, 238, 48 (sum 1480); 2×4: 268, 48, 248, **1492**, 380, 532, 250, 380, 238, 48 (sum 3884). The 2×4 number is dominated by one $x$-link between two 3-valent vertices (9-qubit support, 340 local states). A recoupling of the two end vertices into the pairing (hopping link, quark | rest) shortens the chains to 3 states; it is an optional improvement (plan, M7).

---

## c. Loop–string–hadron (LSH) with staggered quarks on the ladder

### c.1 Sources read

- I. Raychowdhury, J. R. Stryker, *Loop, string, and hadron dynamics in SU(2) Hamiltonian lattice gauge theories*, arXiv:1912.06133, Phys. Rev. D 101, 114502 (2020) [RS20] — read from the PDF: Sec. IV, Eqs. (45a–d) (matter-site basis $|n_l,n_i,n_o\rangle$ built from $\mathcal L^{++},\mathcal S^{++}_{\rm in},\mathcal S^{++}_{\rm out},\mathcal H^{++}$), Eq. (46) ($n_i,n_o\in\{0,1\}$, $n_l\in\mathbb N$), Eqs. (48a–c) ($N_\psi=n_i+n_o$, $N_L=n_l+n_o(1-n_i)$, $N_R=n_l+n_i(1-n_o)$), Eq. (53) (Abelian Gauss law of the link between $x$ and $x+1$: $[n_l+n_o(1-n_i)]_x=[n_l+n_i(1-n_o)]_{x+1}$, i.e. $N_L(x)=N_R(x+1)$ — in RS20 $N_L(x)$ is the flux at the left end of the link that leaves $x$ and $N_R(x)$ the flux at the right end of the link that arrives at $x$); Sec. V "Loop-string-hadron formulation: multiple dimensions", subsection A "Virtual point splitting: two dimensions": a site is split into gluonic three-point vertices with loop states $|\ell_{12},\ell_{23},\ell_{31}\rangle$ and a *matter site* "situated between two virtual links … locally identical to a 1D lattice site", and "The 2D lattice Hilbert space structure": gluonic sites carry only loop states, matter sites $|n_l,n_i,n_o\rangle$, fermion order $f(q,x_1,x_2)=q+2(x_1+L_xx_2)$. The same paper states that the Abelian Gauss law can be kept or solved ("Qubit costs without solving the Abelian Gauss law").
- Z.-X. Yang, H. Matsuda, X.-G. Huang, K. Kashiwa, *Quantum simulation of QC2D on a 2-dimensional small lattice*, arXiv:2503.20828 — the only published LSH treatment of SU(2) + staggered fermions in 2+1 D that I found (search of 2026-11-16): a single 2×2 plaquette, $j_{\max}=\tfrac12$, local states $|s,r_1,r_2,v\rangle$ (loop, two strings, hadron), **6 local states per site, 82 global states, 38 with zero net fermion number** — the package's numbers for the 2×2 ladder (`data/references.json`, gate E1). All its vertices are 2-valent. **I found no publication with matter at 3-valent (or 4-valent) vertices beyond the general scheme of RS20 Sec. V**, and no gate-level circuit for it; the vendored METHODS-lsh L1 reports the same for the pure-gauge plaquette.
- Vendored `docs/METHODS-lsh.md` L2–L4 (pure-gauge trivalent site: valid codes, loop-number/flux relations, ladder factors) — reused for the gluonic site.

### c.2 Site quantum numbers and register (decision D4)

Applying RS20 Sec. V to the ladder's vertices (a 2-valent vertex needs no gluonic site; a 3-valent vertex needs one):

- **2-valent vertex** with link ends $e_1<e_2$ (link-index order): one matter site $|n_l,n_i,n_o\rangle$, 3 qubits. $N_L=n_l+n_o(1-n_i)=2j_{e_1}$, $N_R=n_l+n_i(1-n_o)=2j_{e_2}$, $n=n_i+n_o$. Flux cap $N_L,N_R\le1$ leaves 6 of 8 codes — the 6 singlets of a corner.
- **3-valent vertex** with link ends $e_1<e_2<e_3$: a gluonic site with legs $(e_1,e_2,v)$, $|\ell_{12},\ell_{2v},\ell_{v1}\rangle$, $N_1=\ell_{v1}+\ell_{12}$, $N_2=\ell_{12}+\ell_{2v}$, $N_v=\ell_{2v}+\ell_{v1}$ (vendored L2), joined by the virtual link $v$ to a matter site between $v$ and $e_3$: $N_L=N_v$, $N_R=2j_{e_3}$. 6 qubits. Site rules: $N_1,N_2\le1$ (5 gluonic codes), $N_R\le1$ (7 matter codes; $N_L=2$ is allowed and is the state $(n_l,n_i,n_o)=(1,0,1)$). Virtual Abelian Gauss law $N_v=N_L$ leaves $2\cdot3+2\cdot3+1\cdot1=13$ of the 35 site-valid pairs — the 13 singlets of an interior vertex.
- Orientation convention (ours; RS20 fixes it only for a chain): a matter site is read as the 1D site of a path that *arrives* through its second leg and *leaves* through its first leg, so RS20's $N_L$ (Eq. 48b) is the flux of the first leg ($e_1$ at a corner, the virtual link at an interior vertex) and $N_R$ (Eq. 48c) the flux of the second leg ($e_2$, resp. $e_3$). The opposite orientation is the same register with $n_i\leftrightarrow n_o$; state counts and checks do not depend on it.
- Pairing: the gluonic site holds the **first two link ends**, so $J_v=N_v/2$ is the package's $J_{12}$ and $\iota=[N_v=2]$: the LSH states are the package's labels one to one, in another bit code (the same statement as vendored METHODS-lsh L12 for the pure-gauge plaquette).
- Register: sites in site-index order; corner $(n_l,n_i,n_o)$; interior $(\ell_{12},\ell_{2v},\ell_{v1},n_l,n_i,n_o)$. $N_q=3\cdot4+6\,(N_s-4)=$ **12 / 24 / 36**.
- Decoder: `site` (flux cap), `agl_virtual` ($N_v\ne N_L$), `agl_link` (the two ends of a physical link disagree), `sector`, `unknown`.

Measured (`proto_lsh_codec.py`): the codes accepted by these rules are exactly the images of the labels — 82 of $2^{12}$ at 2×2 and 1727 of $2^{24}$ at 2×3 by exhaustive enumeration; all 37 165 labels round-trip at 2×4; single-flip detection 1.000 (exhaustive at 2×2, 2×3; 2000 sampled states per sector at 2×4); random acceptance in the table of a.4.

Why not $12/22/32$: that count keeps $(\ell_{12},\ell_{2v},\ell_{v1},n_i,n_o)$ and drops $n_l$ of the interior matter site, i.e. it solves the virtual-link law ($n_l=N_v-n_o(1-n_i)$). It is a legitimate variant with one check fewer per 3-valent vertex. I chose the unsolved register because it is the construction RS20 writes down and the one su2qc-encoding built for the pure-gauge plaquette (both sites of a corner kept, virtual law checked). The three encodings then form a clean sequence: 12-qubit (nothing solved) → LSH (non-Abelian law solved, Abelian law kept as checks) → spin network (everything solved).

### c.3 Operators

Because the LSH basis states are the package's labels, the LSH Hamiltonian **is** the package's term matrices in the LSH bit code; this is how the study defines it, and equality of the spectra with `data/references.json` is then exact by construction (it is still tested through the circuits). In LSH variables: mass $=\sum_x(-1)^{x_1+x_2}(n_i+n_o)_x$; electric $=\sum_\ell\tfrac{N_\ell}{2}(\tfrac{N_\ell}{2}+1)$ read at either end; hopping = RS20's string operators $\mathcal S^{\pm\pm}_{\rm out}(x)\,\mathcal S^{\pm\pm}_{\rm in}(y)$ with diagonal factors (RS20 Eq. (44) and the factorisation of Sec. IV); plaquette = product of loop operators at the gluonic sites and, where a plaquette link is the third end of a vertex, string/loop operators through its matter site (RS20: "hosting matter divides each virtual link into two, the plaquette operators end up involving eight sites"). **I did not re-derive RS20's operator formulas for the 3-valent case**, and the production code does not use them; a statement "the RS20 operators equal the package's matrix elements" is therefore *not* made by this study beyond the state-count agreement above and the pure-gauge check of the vendored project (METHODS-lsh L4, M7-K1).

### c.4 Circuits

As in vendored METHODS-lsh L7–L8: a reversible **transcoder** $T$ rewrites the LSH bits of a site into the spin-network bits (flux of each end, vertex bit) and clears the redundant bits; then every spin-network circuit $C$ gives the LSH circuit $T^\dagger CT$. No CX-only transcoder exists (the corner map is not $\mathbb F_2$-linear: $011=001\oplus010$ but the fluxes do not add); it needs Toffoli-type gates, about 8 CX per corner site and (estimate) 15–20 CX per interior site, plus one CX per link to clear the second copy of its flux. In a step the transcoder is applied **once** at the start and undone at the end. $T$ must be phase-free on the valid codes (rccx phases must cancel), which the plan tests. su2qc-encoding has **no compressed LSH circuit** (its M8 loop did not run); the study reports "LSH = spin network + transcoder" and labels the wrapped compressed row as derived.

---

## d. Angle map (decision D5)

Package (`hamiltonian.Terms.groups`): $H=\underbrace{m\,M+\tfrac{g^2}{2}E}_{\rm diag}+\sum_\ell H_{{\rm hop},\ell}-\tfrac{1}{2g^2}\sum_P(W_P+W_P^\dagger)$, each group exponentiated with the same angle $\theta$ ($=k\,\Delta t$, $\Delta t=\pi/W$). su2qc-encoding (vendored METHODS §2): $U_E(\alpha)=e^{-i\alpha\sum j(j+1)}$, $U_B(\beta)=e^{+i\beta({\rm Tr}U_P+{\rm Tr}U_P^\dagger)}$ with $\alpha=\tfrac{g^2}{2}dt$, $\beta=\tfrac{dt}{g^2}$ for its $H=\tfrac{g^2}{2}H_E+\tfrac{1}{g^2}H_B$. Exact substitution:
$$\alpha=\frac{g^2}{2}\,\theta\ \ (\text{unchanged}),\qquad \beta=\frac{\theta}{2g^2}\ \ (\text{half of Paulo's } \theta/g^2),$$
so that $e^{-i\theta(-\frac{1}{2g^2})(W+W^\dagger)}=e^{+i\beta(W+W^\dagger)}=U_B^{\rm su2qc}(\beta)$ in the 12-qubit encoding (same link basis). In the spin-network and LSH encodings the basis is the package's, whose phase convention gives $\langle1111|W+W^\dagger|0000\rangle=-2$ against $+2$ for su2qc's route B, hence $U_B^{\rm su2qc}(-\beta)$ inside the gauge $D$ of b.3. The vendored *step* programs of the compression archive are called with $\alpha=0$ (the electric phase belongs to the package's diagonal group, which acts before the hopping terms and cannot be moved past them); their four electric rotations then vanish.

Example: 2×2, $g^2=4$, $B=0$: $\Delta t=0.24501194722475933$ (`data/references.json`) ⇒ $\beta=\Delta t/8=0.0306264934$, $\alpha=2\Delta t$.

---

## e. Compressed circuits on the ladder (decision D6)

**12-qubit** (`proto_twelve_plaq.py`; vendored archive `compress/archive/twelve/entries/*.json`, programs `compress/programs/twelve/`): the archive's key is (CX, $T_{10^{-6}}$, depth, qubits).

| entry | CX / rotations at $\alpha=0$ / fixed T / ancillas | reads outer bits | error on all 625 link codes ($\beta=0.61$; $0.0153$) | verdict for the ladder |
|---|---|---|---|---|
| general `build_UB` | 294 / 6 / 312 / 22 | 0 | $1.3\cdot10^{-14}$; $1.2\cdot10^{-14}$ | valid as is |
| **r05-F4-005** (`F4/005-sched-heads-under-electric.py`) | 111 / 9 / 104 / 4 | 0 | $1.3\cdot10^{-14}$; $1.2\cdot10^{-14}$ | **valid as is — the compressed circuit of the study** |
| r04-F4-004 | 111 / 9 / 104 / 4 | 0 | $1.2\cdot10^{-14}$ | valid as is (same CX and T, deeper) |
| r05-F2-005 (archive best) | 111 / 9 / 104 / 3 | 4 | $1.1\cdot10^{-14}$ **only if** the outer bits carry $t_0=j_l\oplus j_b$ and $t_2=j_r\oplus j_t$; error $1.55$ with a wrong $t_0$, $1.15$ with the outer bits at 0 | valid after rewiring |

r05-F2-005 reads the four outer bits only as `cx(outer j bit, target)`, in two pairs: $t_0=j(o_0)\oplus j(o_1)$ and $t_2=j(o_4)\oplus j(o_5)$, the Gauss-law parities of corners $c_{00}$ and $c_{11}$. On the ladder the same parity is $j_{\rm third\ link}\oplus n_{x,0}\oplus n_{x,1}$ at that vertex: at a 2-valent corner the two reads map to the two mode qubits (no gate added: 111 CX), at a 3-valent corner one extra CX per read (112–114 CX). The outer-blind r05-F4-005 has the same CX and T count on every plaquette and needs no rewiring; it costs one more ancilla. **Fallback question answered: r05-F4-005** (and it is not a fallback in cost). The 12-qubit compressed plaquette is therefore 111 CX, 9 rotations, $T(10^{-6})\approx104+9\cdot64\approx680$ per plaquette on every lattice (to be measured in M4).

**Spin network**: r02-F1-002 (`F1/002-dimer-linear-corner-walk.py`, 31 CX, 17 rotations at the nominal pair, 13 at $\alpha=0$, 1 ancilla, outer-blind) runs verbatim inside the wrapper of b.3 — table of b.3. What survives: the whole circuit. What had to be re-solved: nothing inside it; the ladder-specific part (recoupling matrices, sign choices, gauge links $\Lambda_P$) is solved outside it from the ladder's coupling table. The other outer-blind entries (e.g. r04-F3-004, 32 CX, lower T) can be wrapped the same way.

**LSH**: no archive entry. Derived row only: transcoder ∘ wrapped spin-network circuit.

---

## f. Verification strategy that fits the machine (decision D8)

Limits: cores 9–17, 24 GB shared, 30 minutes per job; the vendored sparse simulator `su2plaq.evaluate.sparse_sim.run_batch` handles at most 62 qubits; the 12-qubit general plaquette needs $46+22=68$ at 2×4.

1. **Per term, on the local register.** A term circuit is delivered on its own wires: its data qubits (a subset of the codec register) and its ancillas. A sparse state of the data register is split into (local bits, spectator bits); `run_batch` simulates the local circuit once for every distinct local input (at most a few thousand; 34 wires for the 12-qubit plaquette); the outputs are glued back. Any amplitude with a dirty ancilla is removed and its norm is added to the error, as is the simulator's certified pruning bound. This is exact and needs megabytes. Implemented and used for all tests in `tests/acceptance/conftest.py::apply_term_circuit` (independent of the production code).
2. **Columns.** The error of a term is measured on a *local cover* (my label): one basis state for every distinct local label of the term (flux, $n$, $\iota$ at the touched vertices, JW parity of the sites in between). A term acts on its local label only, so exactness on a cover is exactness on the sector. Cover sizes: ≤ 82 (2×2), ≤ 383 (2×3), ≤ 1831 (2×4 middle plaquette; a seeded subset of 400 is used in the locked test, the full cover in the M3 results script).
3. **Step.** The term circuits are applied in order to the encoded references and compared with the encoding of `skqd.krylov.apply_groups` — all references at 2×2 and 2×3, the first reference of each sector at 2×4.
4. **Full state vector**: never needed. (2×2 spin network is 8 qubits and may be cross-checked with `skqd.circuits_ir.run_ir`.)

Error measure: $\max_b\big\|U_{\rm circ}|{\rm enc}(b)\rangle-e^{i\varphi}\sum_{b'}V_{b'b}|{\rm enc}(b')\rangle\big\|_2$ + removed norm, one phase $\varphi$ per circuit, tolerance $10^{-10}$ (justification in the plan §7). Measured prototype errors are $10^{-15}$–$10^{-14}$.

---

## g. SKQD protocol (decision D9)

Reused read-only: `skqd.exact.Model` (basis, terms, exact sector references), `skqd.krylov.term_groups / apply_groups / coarse_states / references`, `skqd.skqd.ritz / certify / support_metrics`.

1. **Parameters.** Lattices 2×2, 2×3, 2×4; sectors $2B=0,2$; $(g^2,m)=(4,0.75)$ and $(2,0.375)$ (g.1); $\Delta t=\pi/W$ of the sector from the exact reference.
2. **States.** The package's production family (gate S1, manual Step 4.3 b): every reference of `krylov.references` (Dirac sea + one meson per link for $B=0$; one diquark per even site for $B=1$) × coarse steps $k=1,2,3,4$: 20 / 8 circuits at 2×2, 32 / 12 at 2×3, 44 / 16 at 2×4 ($B=0$ / $B=1$). "Krylov dimension" in the package's sense is $k_{\max}=4$ per reference. The states are computed in the label basis; M3 proves that the circuits of each encoding produce exactly these states, so M5 samples from them.
3. **Sampling.** Noiseless, in each encoding's computational basis, through the codec: unit codecs — multinomial over labels, encode, decode; 12-qubit — the two-stage exact string sampling of a.5 and the overlap rule. Spin network and LSH share the label basis, so with the same random stream they must produce **identical** subspaces (locked consistency check of M5); the comparison of energies is in effect *12-qubit versus unit codecs*. The three encodings differ in what a noisy device would do to them (decoder strength, gate counts), which is why those are reported next to the noiseless energies.
4. **Grid.** Shots per circuit $S\in\{10,30,100,300,1000,3000,10^4\}$; seeds $20261116+i$, $i=0..4$; subspace $B=$ decoded labels ∪ references; outputs per (encoding, lattice, sector, point, $S$, seed): $E_R-E_0$, $|B|$, recall of the 99.9 % support, residual $r_H$, Weinstein interval, and whether $E_R\ge E_0$ (variational check).
5. **Cost** (measured, `proto_skqd.py`): 2×4, both sectors, 3 shot values × 3 rules × 3 seeds in 60 s on one core, below 1 GB.

### g.1 The second coupling point

`data/references.json` stores $g^2=2$ only on the package's parameter line $m=3g^2/16=0.375$ (2×3 sectors; the 2×2 value $E_0=-2.671209476440164$ under `truncation_2x2`; the 2×4 baryon mass $1.1559761447530006$ under `derived`). All of them are reproduced to $\le5\cdot10^{-14}$ (`proto_m1_refs.json`: e.g. 2×4, $g^2=2$: $E_0=-5.780242440154908$ ($B=0$), $-4.624266295401903$ ($B=1$), difference $1.155976144753005$). The brief says "$g^2=4$ and 2, $m=0.75$"; at $(2,0.75)$ there is nothing stored to compare with. Decision: $(2,0.375)$; adding $(2,0.75)$ is one line in `fenc.params` if the owner wants it (Q1).

---

## h. Things that turned out differently from plan 001

1. LSH is 12 / 24 / 36 qubits, not 12 / 22 / 32 (c.2).
2. The 12-qubit compressed plaquette needs no fallback: an outer-blind entry with the same cost exists (e).
3. The spin-network compressed circuit **does** carry over as a circuit (verbatim, inside a wrapper), contrary to plan 001 §0.3 ("do not carry over as circuits").
4. Hopping, not the plaquette, sets the gate count of a step in every encoding: prototype sums per step (CX, lowered, not acceptance numbers) — spin network 2×3: hopping 1480, plaquettes 256 (general) / 210 (compressed); 2×4: 3884 / 454 / 385; 12-qubit with block-synthesised hopping: 1158 per link. The plaquette compression of su2qc-encoding changes the step total by 1–3 % unless the hopping circuits are improved.
5. `~/.claude/bin/acceptance-lock` and `acceptance-check` work on `tests/acceptance` at the top of the git repository; this study's tests live in `five_encodings_skqd_v1/tests/acceptance`, so the two tools cannot be used as they are (plan §9).

## i. Sources

- I. Raychowdhury, J. R. Stryker, arXiv:1912.06133, Phys. Rev. D 101, 114502 (2020), DOI 10.1103/PhysRevD.101.114502 — Eqs. (45)–(48), (53), Sec. V.
- I. Raychowdhury, J. R. Stryker, arXiv:1812.07554, Phys. Rev. Research 2, 033039 (2020) — qubits per loop number (through vendored METHODS-lsh).
- Z.-X. Yang, H. Matsuda, X.-G. Huang, K. Kashiwa, arXiv:2503.20828 — 2×2 lattice, 6 local states, 82 / 38 states.
- Z. Davoudi, A. F. Shaw, J. R. Stryker, arXiv:2212.14030, Quantum 7, 1213 (2023) — LSH circuits in 1+1 D (context only).
- T. V. Zache, D. González-Cuadra, P. Zoller, arXiv:2304.02527, PRL 131, 171902 (2023) — spin-network plaquette (through vendored METHODS §5).
- J. Welch, D. Greenbaum, S. Mostame, A. Aspuru-Guzik, arXiv:1306.3991 — Walsh series of diagonal unitaries (vendored walk).
- D. Maslov, arXiv:1508.03273 — relative-phase Toffoli.
- N. J. Ross, P. Selinger, arXiv:1403.2975 — $R_z$ synthesis (T counts).
- A. Gu, M. Kemeny, S. F. Yelin, M. D. Lukin, arXiv:2610.22367 — compression loop of su2qc-encoding (as cited in plan 001; not re-read here).
- Paulo's notes Eqs. 22–31, 35, 37 — through `vendor/.../docs/METHODS.md` §2–§3 and `refs/paulo`.
- SU2QC Project 2 manual rev. 2, Steps 2.1–2.5, 4.2–4.4, 5 — `../proposal/SU2QC_Project2_rev2_SKQD_Implementation_Manual.md`.
- Package: `../src/skqd/{su2,lattice,fermions,vertex,basis,hamiltonian,fullspace,krylov,skqd,codec_dedup,circuits_ir,reference_sim}.py`; `../data/references.json`; `../data/enc_compare/detect.json`.

## j. Prototype index (`scratch/planner/`)

`common.py` (paths, cached models) · `twelve_proto_lib.py` (12-qubit codec and qubit operators) · `proto_twelve_codec.py` (a.2, a.3) · `proto_twelve_decoder.py` (a.4) · `proto_twelve_plaq.py` (a.6, e) · `proto_twelve_hop_components.py`, `proto_twelve_hop_split.py`, `proto_hop_cost.py` (a.6, b.4) · `proto_spinnet_structure.py` (b.2) · `proto_recoupling.py`, `proto_signs.py`, `proto_signs2.py` (b.3) · `proto_spinnet_wrap.py` (b.3, e) · `proto_lsh_codec.py` (c.2) · `proto_skqd.py` (a.5, g) · `proto_m1_refs.json` (g.1) · `fenc_proto/` (a throw-away implementation of the plan's interface, used once to check that the locked tests can pass; not production code).
