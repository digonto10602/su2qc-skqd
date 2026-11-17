# Plan 001 — SKQD on 2×2, 2×3, 2×4 ladders in the five encodings of su2qc-encoding

**Date:** 2026-11-16  **Status:** DRAFT for Digonto's review — no work starts before approval.
**Author:** coordinator (main session, Opus 5.5, high).  **Repo / commit at writing:** su2qc-skqd `eda63c1a` (master);
source project read: `~/Projects/su2qc-encoding` at `0eb4b72` (read only, never modified).
**Prompt in force:** this file (starter plan from chat).  **Related:** `reports/encodings_candidate_list_20261007.md`,
`prompts/34_encoding_comparison.md`, `reports/ENC_compare.md`, `~/Projects/su2qc-encoding/results/summary/encodings-gate-counts.md`.

Ground rules from the request: (1) nothing in `~/Projects/su2qc-encoding` is changed; (2) in su2qc-skqd we only **add**
files — no existing file is edited, moved or deleted (so `src/skqd/`, `scripts/`, `tests/`, `validation/`, `CLAUDE.md`,
`notes/`… stay as they are); (3) work starts only after approval of this plan.

---

## 0. What I learned (the inputs)

### 0.1 The five encodings in su2qc-encoding

That project studies **one** SU(2) plaquette (4 inner links b, r, t, l; 8 outer links; four 4-valent corners), pure gauge
(no quarks), $j_{\max}=\tfrac12$, Hamiltonian in Paulo's normalisation
$H=\tfrac{g^2}{2}H_E+\tfrac1{g^2}H_B$, $H_B=-(\mathrm{Tr}\,U_P+\mathrm{Tr}\,U_P^\dagger)$, Trotter angles
$\alpha=g^2dt/2$, $\beta=dt/g^2$. For each encoding it built the one-step circuits $U_E(\alpha)$, $U_B(\beta)$, verified them on
every Gauss-law state, counted CNOT (CX) and T gates, then compressed them with an LLM proposer loop (Gu–Kemeny–Yelin–Lukin
structure, arXiv:2610.22367).

| # | Encoding | Theory | Register (single plaquette) | General circuit (CX / rot. / $T(10^{-6})$) | Compressed ("complementary") circuit | Validity of the compressed circuit |
|---|---|---|---|---|---|---|
| 1 | **12-qubit (Paulo)**: 3 qubits per link holding $(j,m_L,m_R)$, codes `0→000, ++→111, +−→110, −+→101, −−→100` | Kogut–Susskind (KS) | 12 data + outer 2/link | $U_B$ 294 / 6 / 696; step 294 / 10 / 952 | step **r05-F2-005**: 111 CX, 13 rot., $T$ 912, 31 qubits, Lean-certified | **reads 4 outer bits (16 blocks)** — exploits the single-plaquette outer context |
| 2 | **Spin network**: 1 qubit per link ($j=\tfrac12\leftrightarrow1$) + 1 per corner (intertwiner $[J_c=1]$) | KS (route B, 6j / F-symbols) | 8 data + 8 outer | $U_B$ 54 / 4 / 310; step 54 / 8 / 566 (frame + flags + Walsh phase walk) | step **r02-F1-002**: 31 CX, 17 rot., $T_{\rm avg}$ 1092, Lean-certified | outer-blind (1 block), but tied to the 47 inner labels of a 4-valent pure-gauge corner |
| 3 | **Rishon** (quantum link model, QLM): 4 fermion modes per link (2 colours × 2 ends), Jordan–Wigner (JW), 2 rishons per link → 6 states/link | **different theory** (SU(2) QLM, + optional det term $\lambda_D$) | 16 data + 32 outer | step 10 102 CX / 166 rot.; det layer $U_D$ 32 CX | unit $U_BU_E$ **r04-F1-004**: 228 CX, 10 rot., $T$ 846; with det layer 260 CX | outer-blind, exact on all 1296 inner codes |
| 4 | **Loop-string-hadron (LSH)**: point-split trivalent sites, 3 loop-number bits per site, Abelian Gauss law (AGL) | KS (equals route B entry by entry) | 12 data + 12 outer | $U_B$ 94 / 4 / 342 (transcoder + spin-network walk) | **none yet** (M8 Phase 1/2 not run) | — |
| 5 | **Fuzzy** (Alexandru et al., arXiv:2308.05253): link wavefunction is a 4×4 matrix → 16 states, 4 qubits/link | **different theory** (kinetic $\mathcal K_1+r\,\mathcal K_2$) | 16 data + 32 outer | step 1862 CX / 56 rot. (with outer 2150 CX) | $U_B$ **r12-F1-012** 83 CX + link unit **r02-F2-001** 12 CX → composed step 227 CX, 129 rot. | outer-blind; plaquette acts on the 8 row qubits only |

(Numbers: `su2qc-encoding/results/summary/encodings-gate-counts.md`, `results/fuzzy/compressed_step.json`,
`compress/archive/*/entries/*.json` field `outer_bits_read`, read today.)

### 0.2 What this project (su2qc-skqd) has

- Model: SU(2) + **staggered quarks** on open $2\times L_x$ ladders, $j_{\max}=\tfrac12$ (`src/skqd/hamiltonian.py`):
  $$H=-\tfrac12\sum_{\ell=(x\to y)}\big[\eta_\ell\,\psi^\dagger_{x,i}U_{ij}(\ell)\psi_{y,j}+\text{h.c.}\big]+m\sum_x(-1)^{x_1+x_2}n_x+\tfrac{g^2}{2}\sum_\ell E_\ell^2-\tfrac{1}{2g^2}\sum_P\big(W_P+W_P^\dagger\big).$$
  Note the magnetic coefficient is $\tfrac{1}{2g^2}$ (standard KS), half of Paulo's $\tfrac1{g^2}$ — only the angle map changes.
- Geometry: $N_s=2L_x$ sites, $N_\ell=3L_x-2$ links, $N_P=L_x-1$ plaquettes; corners are **2-valent**, interior vertices
  **3-valent**, and every vertex carries quarks ($n_x\in\{0,1,2\}$).
- KS reference numbers (`data/references.json`, manual Table 2): sector dimensions 2×2 38 / 20, 2×3 677 / 426,
  2×4 12 843 / 8 934 for $B=0$ / $B=1$; ground energies e.g. 2×2, $g^2=4$, $m=0.75$, $B=0$: $E_0=-3.6407665507263425$.
- One encoding in production (`codec.py`, vertex-local, link bit stored at both ends: 12 / 20 / 28 qubits) and the
  candidate dedup codec `codec_dedup.py` (one bit per link + one per vertex: 8 / 13 / 18) — the latter **is** the
  spin-network encoding with matter.
- SKQD machinery: `krylov.py`, `skqd.py`, term groups, $dt=\pi/W$, decoders, reference simulator.
- A separate AI-compression study for the ladder itself (`2x{2,3,4}_compression_using_ai_v1/`, current codec only).

### 0.3 The gap this plan has to bridge (stated plainly)

The compressed circuits in su2qc-encoding are for **one pure-gauge plaquette with 4-valent corners and static outer
links**. The ladder differs in three ways: (a) quarks sit at every vertex and enter Gauss's law; (b) vertices are 2- and
3-valent, not 4-valent; (c) there are hopping and mass terms that su2qc-encoding never built. Consequences per encoding:

- **Rishon and fuzzy plaquette circuits** act only on the four links' own qubits and were verified on every inner code
  (outer-blind). They should carry over **unchanged** (only the angle map), but this is re-verified on the ladder, not assumed.
- **12-qubit** plaquette operator also acts only on its 12 link qubits, so the *general* circuit carries over; the
  *compressed* best reads 4 outer bits and was only required to be right on the single-plaquette physical states — it may
  be **wrong** on the ladder. Plan: test it; if it fails, use the best outer-blind archive entry or the general circuit.
- **Spin network and LSH** plaquette matrix elements depend on the vertex labels (6j / 9j recoupling with the quark spin),
  so their compressed circuits do **not** carry over as circuits; the **construction** (CNOT frame + flags + Walsh phase
  walk with angles solved from the coupling table) does, with tables re-derived for each ladder plaquette.
- **Hopping and mass terms** must be built new in every encoding (JW strings, quark modes, link operator in that encoding).
- **Rishon and fuzzy are different theories** from KS: they cannot reproduce the KS energies in `data/references.json`.
  They get their own exact references, and are compared with KS only through shared observables.

---

## 1. Goal and deliverables

For each encoding $E\in\{$12-qubit, spin network, rishon, LSH, fuzzy$\}$ and lattice $L\in\{2\times2,2\times3,2\times4\}$,
uncharged sectors $B=0$ and $B=1$ (charge sectors with static charges: out of scope unless you say otherwise), at the
project's reference point $g^2=4$, $m=0.75$ (and $g^2=2$ as the second point):

1. **Model + exact reference** of the theory the encoding represents (KS for 12-qubit / spin network / LSH; QLM + quarks
   for rishon; fuzzy + quarks for fuzzy): physical basis, sector dimensions (two independent counting routes), $H$,
   lowest energies by exact diagonalisation.
2. **Codec**: bit string ↔ physical state, decoder with rejection reasons, qubit count, random-acceptance probability
   $a=\dim/2^{N_q}$ (when every physical state is one codeword), single-bit-flip detection rate.
3. **Encoded Hamiltonian terms and Trotter step circuits**: mass, electric, one hopping term per link, one plaquette term per
   plaquette (+ rishon det layer, fuzzy $\mathcal K_2$ layer), each **verified exactly** against $e^{-i\,dt\,H_\gamma}$ on the
   encoded physical subspace; general circuit and, where available, the su2qc-encoding compressed circuit; counts
   CX, CZ (all-to-all, Qiskit level 3, seeds 7/8/9 as gate S2), arbitrary rotations, $T(10^{-6})$ (pygridsynth), depth, qubits.
4. **SKQD runs (noiseless)**: Krylov states $U^k|\text{ref}\rangle$, $k=0..K$, with the project's $dt=\pi/W$ and term
   order; shots sampled with fixed seeds through each encoding's measurement and decoder; projected-and-diagonalised
   energies vs exact; convergence vs shots.
5. **One cross-encoding report** (tables generated from JSON, never typed): qubits, gates per Trotter step (general /
   compressed), decoder strength, SKQD energy error at a fixed shot budget, per lattice and sector.

Out of scope unless you add it: QPU runs, noisy-device SKQD campaigns, new compression loops (the plan only **reuses**
the existing compressed circuits; a ladder compression loop is an optional later milestone M7), static-charge sectors.

---

## 2. Where the work lives (add-only)

New folder **`five_encodings_skqd_v1/`** at the repository root (same pattern as `2x4_compression_using_ai_v1/`):

```
five_encodings_skqd_v1/
  README.md                      what this study is; "carries no gate status of the package"
  notes/STATUS.md                physics-loop state for this study only
  prompts/NNN-*.md               plans (this file = 001)
  docs/METHODS.md                every method, equation, convention, source
  src/fenc/                      study code
    models/{ks,rishon,fuzzy}.py        ladder models with quarks (KS wraps skqd read-only)
    codecs/{twelve,spinnet,rishon,lsh,fuzzy}.py
    terms/<enc>.py                     per-term circuits (mass, electric, hop[l], plaq[P], extra layers)
    vendor/su2plaq_<commit>/           copied (not imported) pieces of su2qc-encoding at 0eb4b72, with SOURCE.md
    skqd_run.py                        Krylov, sampling, decoding, projection — calls skqd.krylov / skqd.skqd read-only
  tests/unit/  tests/acceptance/mN/    (acceptance = locked by the planner)
  results/<enc>/<lattice>/*.json        raw numbers with commit, parameters, seeds, machine
  reports/{tests,benchmarks,fixes,audits,research}/NNN-*.md
```

- `src/skqd/` is imported **read-only** (`sys.path`), never edited. su2qc-encoding code is **vendored** (copied at commit
  `0eb4b72` with a SOURCE.md listing file hashes), never imported live — that repository is mid-consolidation
  (`prompts/008` window open) and must not be able to change our results.
- `tests/acceptance` lives **inside** the study folder, so the package's `pytest -q tests` is unaffected.
- Commits: only paths under `five_encodings_skqd_v1/` are staged (`git add five_encodings_skqd_v1`), **never**
  `git add -A` — your working tree has your own uncommitted edits (`CLAUDE.md`, `prompts/README.md`, `prompts/ROUTING.md`,
  `scripts/run_gate.py`, `.claude/agents/planner-fable.md`, the untracked Hamiltonian note) that must not be swept in.
  `acceptance-lock` is run with the study folder as working directory (it stages paths relative to it). No push unless you say so.

---

## 3. Qubit counts (planner arithmetic, to be confirmed by code in M2)

Data qubits, no ancillas. Quarks: 2 colour modes per site (JW), except where the encoding absorbs them into vertex labels.

| Encoding | Formula | 2×2 | 2×3 | 2×4 | Codeword per physical state? |
|---|---|---|---|---|---|
| (baseline) current skqd codec | $2N_\ell+N_s$ | 12 | 20 | 28 | yes |
| 1. 12-qubit, $(j,m_L,m_R)$/link + 2 quark modes/site | $3N_\ell+2N_s$ | 20 | 33 | 46 | **no** — physical states are superpositions over $m$'s and quark colours |
| 2. Spin network (= skqd dedup E2) | $N_\ell+N_s$ | 8 | 13 | 18 | yes |
| 3. Rishon, 4 modes/link + 2 quark modes/site | $4N_\ell+2N_s$ | 24 | 40 | 56 | **no** |
| 4. LSH (unary loop numbers; E6 of the candidate list) | $12+5(2L_x-4)$ | 12 | 22 | 32 | yes (to be confirmed with quarks) |
| 5. Fuzzy, 4 qubits/link + 2 quark modes/site | $4N_\ell+2N_s$ | 24 | 40 | 56 | **no** |

---

## 4. Milestones and steps

Each milestone ends with the gate of `~/.claude/CLAUDE.md`: tester `full` → auditor → tester `benchmark` → commit + tag
`fenc-milestone-N` → short report to you. Each step lists its done-check; the planner turns these into locked acceptance ids.

### M0 — Kickoff (planner + coordinator)
| Step | Work | Done-check |
|---|---|---|
| 0.1 | Coordinator: create the study folder, README, `notes/STATUS.md`, vendor su2qc-encoding pieces at `0eb4b72` with hashes | `SOURCE.md` hashes match the source tree at `0eb4b72` |
| 0.2 | **Planner research** (`reports/research/001-…`): (a) Gauss law with staggered quarks for the **rishon** QLM and for **fuzzy** links (charge $Q^a_x=\psi^\dagger_x\tfrac{\sigma^a}{2}\psi_x$ added to the vertex generator); (b) the hopping term $\psi^\dagger U\psi$ in rishon variables ($U_{ij}=c_{L,i}c^\dagger_{R,j}$: a 4-fermion term — global JW ordering of quark and rishon modes) and in fuzzy variables ($\mathcal U_{ab}$ on the row qubits); (c) **LSH with quarks in 2D** (Raychowdhury–Stryker arXiv:1912.06133; Kadam–Raychowdhury–Stryker for matter) — site quantum numbers on 2- and 3-valent ladder vertices; (d) spin-network plaquette and hopping matrix elements at quark-carrying vertices (recoupling with the quark spin); (e) angle map from Paulo's normalisation to the package's ($\beta_{\rm pkg}=dt/(2g^2)$ in Paulo's $U_B$ form); (f) sampling rule for encodings without one codeword per state (§5); (g) feasibility counts for rishon/fuzzy sector dimensions on 2×4 | every formula cited (arXiv id / DOI) and re-derived numerically in a prototype |
| 0.3 | Planner: `prompts/002-…` (the detailed plan), `docs/METHODS.md`, locked `tests/acceptance/m1..m3`; coordinator runs `acceptance-lock` | lock tag created; `pytest --collect-only` clean |

### M1 — Models and exact references (physics layer)
| Step | Work | Done-check |
|---|---|---|
| 1.1 | **KS** on the ladder: wrap `skqd.basis/hamiltonian/exact` read-only | reproduces `data/references.json` dims and $E_0$ for all 6 (lattice, sector) cells to $10^{-10}$ |
| 1.2 | **Rishon QLM + quarks**: link algebra, Gauss kernel with quark charge, physical basis by two routes (types × fusion; explicit kernels), $H$ (with $\lambda_D=0$ and the chosen $\lambda_D$), U(1) superselection labels | commutators exact; two counts agree; $H$ Hermitian, commutes with Gauss generators ($\le10^{-12}$) |
| 1.3 | **Fuzzy + quarks**: same as 1.2 with $\mathcal K_1+r\mathcal K_2$, $r\in\{0,1\}$ | same checks; flavour $F$ sector structure stated |
| 1.4 | Exact references for rishon and fuzzy at 2×2, 2×3, 2×4 (sparse Lanczos; 30-minute rule — anything longer is moved to the desktop or reported infeasible) | energies + dims in `results/models/*.json`; shared-observable table vs KS (electric energy per link, $\langle W_P\rangle$, $\langle n\rangle$, gap) |
| 1.5 | Trotter step in the physical basis per model (term order of `krylov.term_groups`, $dt=\pi/W$ per model) | KS step equals the package's own step to $10^{-12}$ |

### M2 — Codecs (encoding layer), 5 encodings × 3 lattices
| Step | Work | Done-check |
|---|---|---|
| 2.1 | 12-qubit codec on the ladder: $(j,m_L,m_R)$ per link (Paulo Eq. 31 codes, vendored $V_P$ adapter) + quark modes; physical vectors as sparse superpositions | round trip on all physical states; Gauss residual $\le10^{-10}$; Gram $=\mathbb 1$ |
| 2.2 | Spin network: adopt `skqd.codec_dedup.DedupCodec` read-only (it already is this encoding); add nothing unless 2.2 finds a gap | identical decode to the package's codec on every state |
| 2.3 | Rishon codec (link codes $A,B,Q$ from METHODS-rishon R2 + quark modes) | as 2.1 |
| 2.4 | LSH codec with quarks (from 0.2c) | bijection to KS labels; AGL checks = Gauss law |
| 2.5 | Fuzzy codec (matrix-unit codes + quark modes) | as 2.1 |
| 2.6 | Decoder statistics per (encoding, lattice, sector): $N_q$, random acceptance, exhaustive single-flip detection (2×2, 2×3), sampled at 2×4 | JSON per cell |

### M3 — General circuits per term
| Step | Work | Done-check |
|---|---|---|
| 3.1 | Diagonal layers (mass, electric; fuzzy $\mathcal K_1$, $\mathcal K_2$ link units; rishon det) in all encodings | exact on the encoded physical subspace, $\le10^{-10}$ |
| 3.2 | Plaquette term per plaquette: 12-qubit / rishon / fuzzy = su2qc-encoding general $U_B$ re-angled; spin network / LSH = frame + flags + Walsh walk with tables solved from the ladder's coupling table | per-term error $\le10^{-10}$, ancillas clean, leak $\le10^{-12}$ |
| 3.3 | Hopping term per link in every encoding (new) | same bars |
| 3.4 | Trotter step assembly + verification: full statevector at 2×2 (≤ ~30 qubits incl. ancillas), sparse simulation on the physical support at 2×3 / 2×4 | step error $\le10^{-10}$ vs M1.5 |
| 3.5 | Counts: CX, CZ all-to-all (level 3, seeds 7/8/9), rotations, $T(10^{-4..10})$, depth, qubits per term and per step | JSON + table; spin-network row cross-checked against `data/enc_compare/` dedup counts |

### M4 — Compressed circuits from su2qc-encoding on the ladder
| Step | Work | Done-check |
|---|---|---|
| 4.1 | 12-qubit r05-F2-005 (reads 4 outer bits): evaluate on the ladder plaquettes; if invalid, take the best **outer-blind** archive entry | verdict recorded (valid / invalid with reason) |
| 4.2 | Rishon r04-F1-004 (+ det layer) and fuzzy r12-F1-012 + r02-F2-001: plug in, re-angle, verify | per-term and step error bars as M3 |
| 4.3 | Spin network r02-F1-002 / LSH (no compressed best): re-solve the walk angles for each ladder plaquette's coupling table; keep the compressed skeleton only if it still realises the table | Walsh-table residual $\le10^{-9}$ and exact verification |
| 4.4 | Counts table general vs compressed per encoding and lattice | JSON + table |

### M5 — SKQD runs (noiseless)
| Step | Work | Done-check |
|---|---|---|
| 5.1 | Krylov states from the verified step (physical-basis evolution, cross-checked by the encoded circuits at 2×2 and per term at 2×3/2×4); references per model as in the package | Krylov states equal circuit outputs to $10^{-10}$ (where simulable) |
| 5.2 | Sampling with fixed seeds in each encoding's computational basis → decoder → subspace (rule of §5) → projected $H$ → lowest energies | KS encodings with one codeword per state give **identical** subspaces at identical seeds (consistency check) |
| 5.3 | Shot scans (e.g. $10^2..10^5$ per Krylov state) for every (encoding, lattice, sector); energy error vs exact | JSON per cell; energies never below exact (variational check) |
| 5.4 | Shared-observable comparison rishon / fuzzy vs KS | table |

### M6 — Cross-encoding report
Tables and figures from JSON only: qubits; gates per Trotter step (general / compressed); decoder strength; SKQD error at a
fixed shot budget; which compressed circuits survived the move to the ladder and why. Written in the report order you
require (asked / done / meaning / problems).

### M7 (optional, only on your approval later) — ladder compression loop for hopping terms with the `proposer` agent.

---

## 5. Physics decisions that need care (with my default)

1. **Different theories.** Rishon (QLM) and fuzzy are not KS; their SKQD energies are compared with **their own** exact
   energies, and with KS only through shared observables. *Default: yes.*
2. **Rishon det term** $\lambda_D(\det U+\text{h.c.})$: su2qc-encoding added it as a third Trotter layer. *Default: run
   $\lambda_D=0$ and su2qc-encoding's nominal value; the planner sets the value in ladder units.*
3. **Fuzzy kinetic ratio** $r=\kappa_2/\kappa_1$. *Default: $r=1$ and $r=0$, as in su2qc-encoding.*
4. **Normalisation.** The package's $H$ (manual) is in force; every su2qc-encoding circuit is re-angled ($\beta\to dt/(2g^2)$).
5. **Sampling when a physical state is not one bit string** (12-qubit, rishon, fuzzy): a measured string carries the
   gauge-invariant labels only partly (e.g. $m$'s are not gauge invariant). *Default (planner to confirm or replace): decode the
   gauge-invariant labels from the string, and add to the subspace every physical basis state with non-zero overlap with
   that string; strings with no overlap are rejected.* This makes the SKQD subspace encoding-dependent, which is one of
   the things the study measures.
6. **Sectors.** *Default: $B=0$ and $B=1$, no static charges.*
7. **Compute.** Rishon/fuzzy sector dimensions on 2×4 are unknown today; if exact diagonalisation exceeds the 30-minute rule
   on the laptop, it moves to the RTX 3070 desktop, or that cell is reported as "not computed here". The Perlmutter CI is not
   used (its token allowlist lives in files we may not edit).

---

## 6. Agents for this session (from `~/.claude/CLAUDE.md`, physics loop)

| Role | Agent | Model / effort | In this study |
|---|---|---|---|
| coordinator | main session | Opus 5.5, high | picks steps, briefs agents, keeps `five_encodings_skqd_v1/notes/STATUS.md`, commits (study paths only), runs `acceptance-lock` |
| builder | `builder` | Sonnet 5.5, high | codecs, terms, circuits, unit tests |
| tester | `tester` | Sonnet 5.5, high | independent verification per step, `full` at gates, benchmarks |
| fixer | `fixer` | Opus 5.5, high | root-cause debugging on the escalation triggers |
| auditor | `auditor` | Opus 5.5, high | physics/numerics review at each milestone gate |
| planner | `planner` | Fable 5.2, high | M0 research (rishon/fuzzy/LSH with quarks), plan 002, METHODS, locked acceptance tests |
| proposer | `proposer` | Opus 5.5, high | **not used** unless M7 is approved |

The project also has its own routing (`planner-fable`, `executor-opus`, `runner-sonnet`, `reviewer-opus`, `scribe-haiku`;
`prompts/ROUTING.md`). This plan uses the global roster above; say so if you want the project roster instead.

---

## 7. Stop-and-ask points (beyond `~/.claude/CLAUDE.md`)
- Any KS number of `data/references.json` not reproduced (rule 3 of the project CLAUDE.md).
- A compressed circuit that is invalid on the ladder and has no valid fallback.
- A rishon/fuzzy cell infeasible on the laptop and the desktop.
- Any need to edit an existing file of this repository or anything in su2qc-encoding.
