# Ideation: `dupflux-bulk` (proposer, ideation mode, 2026-12-03 UTC)

Inputs read: `notes/PLAN-HC-vqe-compression.md` sections 0, 1, 3 and Amendment A1; `compress_h/specs/dupflux-bulk.md`;
`compress_h/levels/round-00.md`; `compress_h/lean_rules.json` (93 rules, build status PASS);
`2x4_compression_using_ai_v1/MANUAL_lgt_circuit_compression.md` sections 1, 3, 8; the genie-study certificate files
`2x3_compression_using_ai_v1/data/c2x3/cert_L3_it1_operator.json` and `2x4_compression_using_ai_v1/data/cert_it6_operator.json`.
No program was written under `compress_h/programs/`.

**Starting point (round 0, `compress_h/levels/round-00.md`).**  Two-qubit gates per unit after the adopted pass pp2 (the
genie study's peephole + CNOT-run re-synthesis): one HPD layer 859 (2x3) and 1480 (2x4); one HD layer 687 and 1107; two
HPD layers 1718 and 2960; $L=3$, B=0, HPD 2577 and 4440.

Words used below (my own labels are marked "label"):
- **Multiplexed rotation** (also "multiplexor"): a one-qubit rotation on a target wire whose angle depends on the bit
  values of some control wires; built from a walk of CNOTs into the target with one rotation after each CNOT.
- **Walsh support**: the number of control-bit masks with a non-zero coefficient when the angle table is written as a
  sum of parities; the walk needs at least support + 1 CNOTs (manual section 3f).
- **Intertwiner wire** ($\iota$): the fourth qubit of an interior vertex (three links); in the all-flux state it stores
  which of two singlets the vertex is in, defined by coupling the first two link ends.
- **Edge block** (label): a constant (angle-independent) multiplexed $R_y$ on the intertwiner wire, controlled by the
  vertex's three flux bits, that a term applies at its very start and undoes at its very end.
- **Flag**: a helper wire set to the AND of 2-3 control literals by a **relative-phase AND** (a Toffoli-like gate that
  is correct up to signs/phases that cancel later; 3 CNOTs for two inputs, 6 for three).
- **Carry** (label): leaving a vertex in the basis the last term needed, instead of returning it to the stored basis
  after every term.
- Every saving below written "est." is an ESTIMATE from counting, not an evaluator result.

---------------------------------------------------------------------------------------------------------------------

## 0. Structure facts measured for this ideation (read-only probes, NOT HC results)

Scripts and outputs in `scratch/proposer/` (`probe_*.py`, `probe_*.json`, `probe_*.txt`).  Each builds the unfinished H3
term circuits with `h_circuits.get_builder("dupflux", Lx).term_ir(name, 0.37)` (a second build at 0.91 marks the
angle-dependent gates).  Run with `/home/digimonk/miniforge3/envs/coding/bin/python`, `taskset -c 10`,
`OMP/OPENBLAS/MKL_NUM_THREADS=1`; about 10 minutes of CPU in total.  Random inputs: seed 20261203.

- **M1. Where the 2q gates of one unfinished layer are** (hops + plaquettes, 896 at 2x3, 1530 at 2x4):
  - constant multiplexed $R_y$ blocks (basis changes): **256 of 896** at 2x3, **424 of 1530** at 2x4
    (`probe_constmux_3.json`, `probe_constmux_4.json`);
  - flags: **96** at 2x3 (hop0 24, hop4 36, hop5 36) and **204** at 2x4 (`probe_flags_3_4.json`; the same totals as
    `flag_cnots` in the two certificate files);
  - CNOTs into the angle-carrying wires (the walks of the angle-dependent multiplexors plus the folds into those wires):
    316 of 914 at 2x3 (`probe_walk_3.json`).  The certificate files give the walk lengths 464 (2x3) and 750 (2x4)
    against lower bounds 440 and 697.
  So roughly two thirds of a layer is basis change, flags and folds, and one third is the angle-dependent walks.
- **M2. Edge blocks at interior vertices.**  Every term that acts on an interior vertex in a basis other than the
  stored one opens and closes with an 8-CNOT single-label multiplexed $R_y$ on that vertex's intertwiner wire (at 2x3:
  hop0, hop3, plaq0, plaq1 at vertex 2; hop2, hop4, plaq1 at vertex 3).  On its one active label (all three fluxes
  present) every such block is a rotation by $2\pi/3$ (2.094395 rad), and the product of the closing block of one
  term and the opening block of the next term at the same vertex is either the identity or again one $2\pi/3$
  rotation (`probe_recouple_3.txt`: hop3 close then plaq0 open gives 0; plaq1 close then the next layer's hop0 open
  gives 0; hop0 then hop3, plaq0 then plaq1, hop2 then hop4 give 2.094395).
  My reading (an interpretation, not a proved statement): a three-link vertex has three coupling bases; a hop on link
  $c$ needs the basis in which $c$ is the uncoupled link, a plaquette that uses links $a, b$ at that corner needs the
  basis in which the third link is uncoupled; the stored basis leaves one link uncoupled, and the three bases differ by
  $\pm 2\pi/3$.  This matches every merge observed.
- **M3. Carry count** (`probe_carry_3_4.json`, `probe_carry_3_4.txt`): edge blocks per layer today, against the number
  of basis changes if the basis is carried from one term at a vertex to the next term at that vertex:

  | lattice, order | edge blocks today | changes when carried | saved per layer | extra saved at a layer boundary (two-layer segment) |
  |---|---|---|---|---|
  | 2x3 HPD | 14 | 11 | 3 blocks = 24 CNOT | 4 blocks = 32 CNOT |
  | 2x3 HD | 8 | 6 | 2 blocks = 16 CNOT | 0 |
  | 2x4 HPD | 28 | 22 | 6 blocks = 48 CNOT | 8 blocks = 64 CNOT |
  | 2x4 HD | 16 | 12 | 4 blocks = 32 CNOT | 0 |

  The CNOT column assumes 8 CNOTs per remaining change block (the cost of today's blocks).  The order cannot be
  improved by exact reordering: hop4 commutes with neither hop3 nor plaq0 (`results/hc/probe/p0_reach_2x3.json`,
  `commuting_pairs_le_1e-12`), so it stays between them at vertex 2.
- **M4. Don't-care slots do not shrink the basis-change blocks** (`probe_constmux_free_3.json`): at the position of
  every constant block, all 8 control labels of every edge block carry amplitude (input: a random superposition of all
  valid states of both sectors), and a minimum-$\ell_1$ angle table with the unoccupied labels left free has the same
  Walsh support as the full table, except hop3's 20-CNOT block (24 -> 20, already built with 20).  **Dead end** for
  "sparsify the basis changes with the unphysical labels".
- **M5. Flag pairs.**  Inside the cb1-type hops the flag wire is uncomputed and immediately recomputed between two
  angle-dependent multiplexors: 5 such pairs (60 CNOT) at 2x3 and 11 (132 CNOT) at 2x4 (`probe_flags_3_4.json`).
  Simply dropping a pair is **not** exact: $\lVert S\psi - M\psi\rVert$ = 0.90 to 1.22 for these pairs
  (`probe_flagpair_3_4.txt`; $S$ = the pair with what lies between, $M$ = what lies between alone), because the two
  flags are different functions.  For the 3 pairs at 2x3 whose middle is only CNOT and X, the change of the flag bit is
  a 3-literal function on 4 wires, not a single AND (`probe_flagxor_3.txt`).
- **M6. The diagonal group** (`probe_dump.py 3 diag`): at a corner vertex one `cx p cx` on the two flux bits (2 CNOT);
  at an interior vertex a 2-CNOT parity fold, a `cp` between the parity wire and the intertwiner wire, and the 2-CNOT
  unfold (5 two-qubit gates).  This gives 4 x 2 + 2 x 5 = 18 (2x3) and 4 x 2 + 4 x 5 = 28 (2x4), the seed's counts.
  The electric part is one-qubit only.

---------------------------------------------------------------------------------------------------------------------

## 1. (a) Ranking of the live families by expected two-qubit saving

All numbers are ESTIMATES per unit, counted against the round-0 keys above.  "Layer" = one HPD layer unless stated.

| rank | family | est. saving per layer, 2x3 / 2x4 | est. extra per layer boundary (two-layer segment) | est. $L=3$, B=0, HPD | confidence | reason |
|---|---|---|---|---|---|---|
| 1 | **F3 frameshare** | 24 / 48 (HD: 16 / 32); up to about 50 / 100 with corner-fold and plaquette-frame sharing | 32 / 64 (HD: 0) | 2577 -> about 2473 (-4 %), 4440 -> about 4232 (-5 %) | medium-high for the first 24 / 48 | M2-M3: the edge blocks (112 of the 256 constant basis-change CNOTs at 2x3, 224 of 424 at 2x4) are partly redundant between terms at the same vertex; the carry needs no new synthesis, only moving constant blocks and merging them |
| 2 | **F5 termresynth** | 0-15 / 10-40 | 0 | 0-45 / 30-120 | low-medium | 2x4 plaq1 costs 201 against 88 and 96 for the end plaquettes; manual section 8.8 puts an OR'd dark flag at "$\le 22$" CNOT (a heuristic there); the certificate gap of plaq1 is support 85 against lower bound 74, and the walk gaps of the whole layer are 24 (2x3) and 53 (2x4) CNOT (certificate files) -- that is the ceiling inside the existing construction class |
| 3 | **F2 diagfold** | 4-10 / 6-14 (HD: 6-14 / 10-20) | 0-4 | 12-30 / 18-42 | medium | the diagonal costs 18 / 28 per layer (M6), and pp2 already removes 8 at the plaquette | diagonal boundary (plan finding 2, 2x3); the remaining parities can be applied where a neighbouring frame already holds them, and a corner's `cx p cx` is one `rzz` |
| 4 | **F1 finish** | 5-20 / 10-35 | 0-8 | 15-60 / 30-110 | low-medium | accidental cancellations are used up (plan finding 2); new pass rules: fuse `cx`-rotation-`cx` on one pair (bounded by 20 runs at 2x3, plan finding 7, `results/hc/probe/p0_blocks_2x3.json`) and phase-polynomial re-synthesis of CNOT-plus-phase regions (the flag pairs of M5 with a classical middle hold 36 CNOT at 2x3 and 72 at 2x4) |
| 5 | **F4 native2q** | at most 20 / not measured (est. at most 35) | 0 | at most 60 / at most 105 | medium (as an upper bound) | for this encoding the only pattern is the run of two CNOTs on one pair (finding 7: 20 runs of two, no longer runs, at 2x3); inside the walks a parametrised gate does not beat one CNOT per mask |

Why F3 first: it is the only family with a measured pool (112 CNOT of edge blocks at 2x3, 224 at 2x4) whose
redundancy is shown by an operator product, not assumed.  It also attacks the layer boundary, where plan finding 2
measured zero gain for pp2.

Guard A5 (the $-\ln P_0$ guard of plan section 1): F3, F2 and F5 remove CNOTs and add none of a new kind, so the guard
cannot fail through them.  F4 and the fusion rule of F1 replace two CNOTs (cost $2p_2$ by finding 9) by one
parametrised gate whose modelled cost $p_2(1.518\,|\theta|/\pi + 0.241)$ is at most $1.759\,p_2$ for $|\theta| \le \pi$
(est., `data/device_specs_2026-11-28.json`, `rzz_angle_scaling`); it should pass, provided the evaluator reduces the
angle to $|\theta| \le \pi$.

---------------------------------------------------------------------------------------------------------------------

## 2. (b) Proposed family changes (2)

### Change 1 -- ADD `F7 flagflow`

- **Idea (one line):** inside the cb1-type hops (2x3: hop0, hop4, hop5; 2x4: hop0, hop3, hop4, hop5, hop7, hop8) replace
  each "uncompute flag $f_1$ / recompute flag $f_2$" pair on one flag wire by a direct **flag transition** $f_1 \to f_2$
  (a relative-phase gate whose classical part is $w \mathrel{\oplus}= f_1 \oplus (f_2 \circ M)$), or choose the flag
  literals of the three multiplexors of a hop jointly so that consecutive flags differ by at most one literal.
- **Grounding:** M1 (flags = 96 of 896 at 2x3, 204 of 1530 at 2x4; same totals in the certificate files' `flag_cnots`)
  and M5 (5 / 11 adjacent pairs holding 60 / 132 CNOT; dropping them is not exact, so a transition is needed).
- **Expected saving (est.):** a pair costs 12 CNOT today; if a transition costs 4-8, then 12-24 per layer at 2x3
  (3 classical-middle pairs; the 2 pairs whose middle contains a constant block are uncertain) and 24-48 at 2x4.
- **Lean rules:** existing `relphase_cancel`, `ucr_comm_ctrl_phase` (the relative phases must stay diagonal in the
  multiplexor's controls), `perm_conj_diagonal`, `ht_diag_ht`, `comm_on_invariant`, `compose_exact_on_invariant`.
  **New (proposed, a short bit-level lemma):** `relphase_flag_transition` -- two relative-phase ANDs on one target with
  a reversible linear middle $M$ that does not touch the target compose to $M$ followed by one gate whose permutation
  part is $w \mathrel{\oplus}= f_1 \oplus (f_2\circ M)$ times a diagonal phase.
- **Why not inside F5:** F5 rebuilds angle tables and walks; this changes only the flag wire between multiplexors and
  leaves every multiplexor table untouched.  The coordinator may still merge it into F5 if it prefers.

### Change 2 -- REPLACE `F4 native2q` by a rule inside `F1 finish` (for this task only)

- **Idea:** F4's only rewrite in duplicated flux -- `cx(c,t)` R `cx(c,t)` with R an $R_y$, $R_z$ or phase rotation on
  $t$ becomes one parametrised two-qubit gate ($Z_c Y_t$ or $Z_c Z_t$ rotation, i.e. `rzz` with constant `h`/`s`
  dressing on $t$) -- is a pass over assembled circuits, the same datapath as F1.  Keeping it as a family spends a
  proposer slot per round on a bounded pattern (at most 20 per 2x3 layer, plan finding 7).  The slot goes to F7.
- **Grounding:** plan finding 7 and `results/hc/probe/p0_blocks_2x3.json` (dupflux: 20 runs of two, saving at most 20);
  M6 (the 4 corner `cx p cx` of the diagonal are such runs).
- **Lean rules:** existing `rzz_as_cx_rz_cx`, `cry_as_rzz`, `exp_conj_cx_yt`, `cx_conj_yt`; nothing new.
- For `spinnet-bulk` F4 is not touched by this note (finding 7 gives 35 of 511 there).

No other family is added: the carry of M2-M3 is the main idea of F3 and is given to F3 below.

---------------------------------------------------------------------------------------------------------------------

## 3. (c) Concrete first moves for round 1

### F3 frameshare -- `frameshare/001-basis-carry.py` (KIND "segment")
- **Segments:** `layer:*`, `layer2:*`, `group:plaqs`, `pair:*` (every declared case must build; cases with nothing to
  carry are emitted as the plain concatenation and simply not adopted).  Gains are expected on the layers, the two-layer
  units, `plaq0>plaq1` (and `plaq1>plaq2` at 2x4) and `plaq*>diag|hop*` style boundaries inside `layer2`.
- **Rewrite:** for each factor take `ctx.term_ir(name, theta)`; at every interior vertex (2x3: wires (6,7,8 | 9) and
  (10,11,12 | 13); 2x4 adds (14,15,16 | 17) and (18,19,20 | 21)) detect the term's first and last edge block
  structurally (`unitary t`, constant `ry t` and `cx c->t` only, controls = the vertex's flux bits), strip both, and
  compute their $2\times2$ operator on the one active label in raw coordinates (undo the fold CNOTs that sit just
  outside the block).  Keep a current basis per vertex; before a term, emit one 8-CNOT single-label block for the
  change "current -> needed" only if the two differ (product not proportional to the identity); at the end of the
  segment return every vertex to the stored basis.  All block angles are constants, so X2 / X3 hold by construction.
- **Why exact (WHY line):** the edge block acts only inside the three-flux sector of its vertex and keeps the fermion
  number and every flux, so it commutes on the valid states with every term that does not act on that vertex and with
  the diagonal group; moving it past them and multiplying two blocks with the same controls label by label is the same
  operator.
- **Expected key (est., from M3):** 2x3 HPD layer 859 -> about 835, HD 687 -> about 671, two HPD layers 1718 -> about
  1638; 2x4 HPD layer 1480 -> about 1432, HD 1107 -> about 1075, two HPD layers 2960 -> about 2800.  Program-level
  `--counts` will show the real numbers; pp2 is applied afterwards by the assembler.
- **Lean rules:** existing `comm_on_invariant`, `exp_comm_indep_angles`, `compose_exact_on_invariant`, `conj_merge`,
  `conj_merge_through`, `exp_conj_frame`, `perm_conj_diagonal` (moving a multiplexor through the fold CNOTs relabels
  its controls).  **New (small):** `ucr_mul_same_controls` -- two multiplexed rotations with the same controls and
  target multiply label by label (a corollary of Mathlib's `Matrix.blockDiagonal_mul`).
- **Second move (round 2):** share the corner-vertex parity folds of consecutive hops at a corner (hop0|hop1,
  hop1|hop2, hop5|hop6 at 2x3) and the plaquette corner frames on the shared rung of `plaq0>plaq1`.
- **Note for the coordinator:** a segment is at most two layers long (plan section 2), so in $L=3$ one of the two layer
  boundaries falls between segments and returns to the stored basis; the $L=3$ estimate in section 1 counts only one
  boundary.

### F5 termresynth -- `termresynth/001-plaq1-orflag.py` (KIND "segment")
- **Segments:** `term:plaq1` (both lattices build; the gain is expected only at 2x4, where plaq1 is the middle
  plaquette with four interior corners and a 7-control multiplexor).
- **Rewrite:** the c2x4 `cfg_lin` construction of plaq1 with the four per-corner dark flags replaced by one OR'd dark
  flag (manual section 8.8, evaluated there but never built), then the angle table solved with `sparsemux`/`linsynth`
  in MILP mode to close the support gap (85 used against lower bound 74, `cert_it6_operator.json`, `gap_support`).
- **Expected (est.):** 2x4 plaq1 201 -> 170-190.  Risk: the 4-input relative-phase AND cost $c_4$ is unknown; the
  manual's net is $-34 + 2c_4$.
- **Lean rules:** existing `relphase_cancel`, `ucr_comm_ctrl_phase`, `ccz_phase`, `ccz_circuit`, `cx_conj_yt`,
  `exp_conj_cx_yt`, `exp_sum_commuting`, `walk_factors_comm`, `exp_conj_frame`, `exp_xt_diag`.

### F2 diagfold -- `diagfold/001-diag-in-neighbour-frames.py` (KIND "segment")
- **Segments:** `pair:plaq1,diag` (2x3) / `pair:plaq2,diag` (2x4), `pair:hop6,diag` / `pair:hop9,diag` (HD),
  `layer:*`, `layer2:*`.
- **Rewrite:** split the diagonal into per-vertex mass phases and per-link electric phases (all diagonal, so they
  commute).  Interior vertex: apply the phase on the parity wire and the `cp` with the intertwiner wire inside the
  preceding term's frame, before its unfold, where that parity is already on a wire.  Corner vertex: slide the phase
  back to the last hop at that corner (mass commutes with plaquettes and with hops that do not end at that vertex) and
  put it on the parity wire of that hop's fold, or, where no fold holds it, emit one `rzz` on the two flux bits.
- **Expected (est.):** 4-10 per HPD layer at 2x3, 6-14 at 2x4; more in HD (6-14 / 10-20), where the `hop|diag` boundary
  gains nothing today.
- **Lean rules:** existing `exp_sum_commuting`, `exp_comm_indep_angles`, `zz_on_parity_wire`, `perm_conj_diagonal`,
  `exp_conj_frame`, `rzz_as_cx_rz_cx`, `comm_on_invariant`.

### F1 finish -- `finish/001-zy-fuse.py` (KIND "pass", applied after pp2)
- **Segments:** all (`term:*`, `pair:*`, `group:*`, `layer:*`, `layer2:*`).
- **Rewrite:** (i) every run `cx(c,t)` R `cx(c,t)` with only a one-qubit $R_y$ / $R_z$ / `p` on $t$ in between becomes one
  $Z_cY_t$ or $Z_cZ_t$ rotation (`rzz` with constant `h`/`s`/`sdg` on $t$), parameter = the rotation's (affine, so X3
  holds); (ii) in a second program, phase-polynomial re-synthesis of maximal CNOT-plus-diagonal regions (track the
  parity attached to each phase, re-synthesise with a Gray-code order), which covers the flag pairs of M5 whose middle
  is classical.
- **Expected (est.):** (i) at most 20 per 2x3 layer (finding 7); (ii) 0-18 at 2x3, 0-36 at 2x4.
- **Lean rules:** existing `rzz_as_cx_rz_cx`, `exp_conj_cx_yt`, `cx_conj_yt`, `perm_conj_diagonal`, `perm_eq_of_fun_eq`,
  `cx_xorLinear`, `zd_mul_diag`, `diag_cx_invariant`, `ht_diag_ht`.

### F4 native2q -- only if Change 2 is not taken
- Same as F1 move (i) as its own pass `native2q/001-zy-fuse.py`; nothing else in duplicated flux qualifies.

### F7 flagflow (proposed) -- `flagflow/001-flag-transition.py` (KIND "segment")
- **Segments:** `term:hop0`, `term:hop4`, `term:hop5` at 2x3 and their 2x4 counterparts (`term:hop0`, `hop3`, `hop4`,
  `hop5`, `hop7`, `hop8`); every other `term:*` falls back to the plain term.
- **Rewrite:** rebuild the cb1 hop with `ctx.c2x4.proposals` / `linsynth` and, for each adjacent uncompute/recompute
  pair on the flag wire, emit the transition gate of Change 1 (classical part found by evaluating both flag functions
  on the control literals; relative phases chosen diagonal in the next multiplexor's controls).
- **Expected (est.):** 12-24 per layer at 2x3, 24-48 at 2x4.

---------------------------------------------------------------------------------------------------------------------

## 4. What I tried that failed, and what is not established

- Sparsifying the constant basis-change multiplexors with the unoccupied (don't-care) labels: no gain (M4).
- Dropping adjacent flag uncompute/recompute pairs: not exact, error 0.90-1.22 (M5).
- Reordering commuting terms to put the three users of one coupling basis at vertex 2 next to each other: blocked,
  hop4 commutes with neither hop3 nor plaq0 (M3).
- Not established: that the edge blocks can be stripped cleanly in every term at 2x4 (the count in M3 assumes the
  same 8-CNOT blocks, detected structurally); that pp2 still finds its 55 / 78 CNOT after the F3 rewrite; the cost of a
  flag transition; every number marked est.  None of the probes ran the evaluator.
