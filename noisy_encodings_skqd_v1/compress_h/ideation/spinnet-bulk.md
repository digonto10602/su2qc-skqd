# Ideation: `spinnet-bulk` (proposer, 2026-12-03)

Task: operator-exact segments of the spin-network (m7) HPD / HD layers; cost key ($n_{2q}$, 2q depth, $n_{1q}$).
Baseline per HPD layer (spec table, seed `r00-seed-000`): 2x3 = 281 hops + 210 plaquettes + 20 diagonal = 511;
2x4 = 466 + 385 + 32 = 883.  Wire limit 20 / 25 = 13 / 18 data wires + **7 ancillas** at both lattices.

Every number marked **ESTIMATE** is the proposer's arithmetic, not a result.  Measured numbers carry their file.
Probe scripts and their outputs (read-only, one core, `taskset -c 11`, single-threaded BLAS, no seeds drawn):
`scratch/proposer/ideation-spinnet-bulk/probe_plaq.py` (-> `probe_plaq_3.json`), `probe_wrap.py`,
`probe_diag_plaq.py` (-> `probe_diag_plaq_3.json`, `probe_diag_plaq_4.json`), `probe_plaqstruct.py`,
`probe_hopsplit.py`, `probe_frames_clifford.py` (stdout saved beside them as `<script>_<Lx>.out`; the
python is `~/miniforge3/envs/coding/bin/python`).

## 0. What the probes show (facts the families rest on)

P1. **A plaquette is 70 % wrapper.**  The m7 plaquette is $V_P^\dagger\,U^{\rm su2qc}(\beta)\,V_P$
(`fenc/terms/spinnet_wrap.py`, archive inner circuit `r02-F1-002`).  2x3 plaq0 / plaq1 (`probe_plaq_3.json`):
forward wrapper 37 two-qubit gates (10 `rccx` = 30 CX, 2 `cry` = 4 CX, 3 `cz`), inner 31 (19 `cx` + 4 `rccx`),
backward wrapper 37.  So 148 of the 210 plaquette gates of a 2x3 layer are the wrapper.  2x4 plaq1 (4 interior
corners): 2 x 72 + 31 = 175 (`probe_wrap.py 4`).
P2. **Per interior corner the wrapper spends 17 per side**: a 3-AND flag $t_2 = a\wedge b\wedge c$ of the three
links at the corner (compute 2 `rccx` + uncompute 2 `rccx` = 12 CX), one `cry` on the vertex bit (2 CX), one `rccx`
for the corner bit $cb = t_2 \wedge v'$ (3 CX).
P3. **Shared corners.**  The interior corners of plaq0 and plaq1 at 2x3 are the same two vertices (sites 2, 3); at
2x4 plaq0|plaq1 share sites 2, 3 and plaq1|plaq2 share sites 4, 5 (`probe_wrap.py`).  The 3-AND $t_2$ of a vertex
is the same Boolean function for both plaquettes (only the rccx order differs); the recoupling rotation differs.
P4. **Trivial corners.**  The recoupling matrix is $r = \mathrm{diag}(-1, 1)$ at site 3 of 2x3 plaq0, and at sites 3
(plaq0) and 5 (plaq1) of 2x4; the wrapper still emits `cz` + `cry(2π)` there (`probe_wrap.py`).  $R_y(2\pi) = -I$, so
`cry(2π)` = $Z$ on the control: 2 CX for a one-qubit gate.
P5. **Constant corner bits.**  At a 2-valent corner the inner circuit's corner bit is a fresh $|0\rangle$.  Inner
circuit of 2x3 plaq0 (`probe_plaq_3.json`, `inner_ops`): the Gray-code multiplexor on the pivot (13 CX, 13
θ-rotations) uses wire 11 (= constant-0 corner bit) as a control twice, and wire 14 is filled by
`rccx(¬cb0, ¬cb2)` = a copy of ¬cb2 (cb0 constant 0): 6 CX spent on a copy.
P6. **Plaquettes do not commute** with each other at 2x3 (largest commutator element 0.0469 on the valid states,
`probe_diag_plaq_3.json`), so no reordering or joint diagonalisation; merges must keep the order.
P7. **Plaquette generator** (`probe_plaqstruct.py`): 2x3 plaq0 flips links {0, 1, 2, 4} always and vertex bit 9
in some transitions (2 XOR patterns, components of size 2 and 3); plaq1: 4 XOR patterns, flips 2 vertex bits;
2x4 plaq1: 8 XOR patterns, 3 vertex bits.  Eigenvalues of the 2x3 plaquettes $\{0, \pm1/16, \pm1/8, \pm1/4\}$.
In the pivot frame the inner multiplexor angles are $\beta\cdot\{1, \tfrac12, \tfrac14, \tfrac34\}$, $\beta=-\theta/(2g^2)$.
P8. **Hops are frame-dominated** (`probe_hopsplit.py 3`): 2x3 hop prefix / θ-core / suffix two-qubit gates
sum to 100 / 82 / 99 of 281.  Frames are CX/CZ/H plus π/4-multiples and 2-4 rotations by ±π/12 per hop
(`probe_frames_clifford.py`).  Consecutive hops in HPD order share one flipped vertex bit except hop2|hop3
(hop0 [0,7,9], hop1 [1,7,8], hop2 [2,8,10], hop3 [3,9,11], hop4 [4,9,10], hop5 [5,10,12], hop6 [6,11,12];
`probe_diag_plaq_3.json`).  2x4 (`probe_hopsplit.py 4`, `probe_diag_plaq_4.json`): prefix / core / suffix
167 / 133 / 166 of 466; 7 of the 9 HPD hop seams share a vertex bit (not hop2|hop3, hop5|hop6); plaq0 and plaq2
commute (0.0), plaq0|plaq1 and plaq1|plaq2 do not (0.0469).
P9. **The diagonal is already at its sparsest phase polynomial.**  L1-minimal Walsh expansion of the 2x3 diagonal on
all 1103 valid codes of both sectors, invalid codes as don't-cares, parities of weight $\le 3$: 25 terms (13 one-body,
4 two-body, 8 three-body), residual 3.9e-12 (`probe_diag_plaq_3.json`) -- the H3 circuit already uses 25 phase
gates with 20 CX.  2x4: 38 terms (18 / 8 / 12) on 21777 valid codes, residual 7.5e-11 (`probe_diag_plaq_4.json`),
against 38 phase gates and 32 CX in the H3 circuit.
P10. **Same-pair runs**: 35 is the upper bound for "every run of 2q gates on one pair becomes one gate" on the 2x3
layer (`results/hc/probe/p0_blocks_2x3.json`: 31 runs of two, 2 of three).  My per-term count of same-pair
follow-ups: diag 6, plaq0 11, plaq1 6, hops 1-2 each (`probe_hopsplit.py 3`); most are `cx·(rz or ry)·cx` and the
two halves of decomposed `cry` gates.

## (a) Ranking of the live families by expected two-qubit-gate saving per HPD layer

Savings are per layer (2x3 / 2x4), against 511 / 883.  F3, F5 and F4 compete for the same plaquette gates; the
numbers are **not additive**.

| rank | family | expected saving 2x3 / 2x4 (ESTIMATE) | ceiling (ESTIMATE) | confidence | reason |
|---|---|---|---|---|---|
| 1 | F3 `frameshare` | 28-76 / 56-128 | + hop seams (see F8) | high for the low end | P2, P3: at each shared corner of two consecutive plaquettes, $V_{P}^\dagger V_{P'}$ recomputes the same 3-AND and rotates the same vertex bit twice: merged = compute $t_2$ once (6), uncompute $cb_P$ (3), ONE `cry` (2), compute $cb_{P'}$ (3), uncompute $t_2$ (6) = 20 instead of 34, so -14 per shared corner (2 corners at 2x3, 4 at 2x4).  Keeping $t_2$ alive through the inner circuits (2x3: fits in 7 ancillas; 2x4: sliding window) removes a further 48 / 72 |
| 2 | F5 `termresynth` | 40-60 / 80-100 (risk-weighted) | 85-140 / 150-255 | low-medium | P1, P7: replace the su2qc wrapper by a direct pivot frame solved from `ctx.term_matrix`: fan-out CX from the pivot link (3 per side), one vertex-local rotation per flipped vertex bit under a 3-AND flag, multiplexed pivot rotation on the Walsh support of the amplitude.  The five-encodings hop loop did exactly this for hops (4 XOR patterns, 23-71 CX); plaq0 has 2 XOR patterns.  ESTIMATE plaq0 about 40-55, plaq1 50-70, 2x4 plaq1 70-110 |
| 3 | F4 `native2q` | 20-34 / 35-60 | 35 at 2x3 (P10) | high | P10; Lean `rzz_as_cx_rz_cx`, `cry_as_rzz` are in the registry.  A `cx·rz·cx` or `cx·ry·cx` on one pair is one ZZ- or ZY-rotation.  Overlaps F3/F7 (merged `cry` gates disappear), so after them expect 15-25 / 25-45.  Guard A5 is safe: one rotation costs at most $p_2(1.518+0.241)=1.76\,p_2 < 2p_2$ (finding 9) |
| 4 | F1 `finish` | 0-15 / 0-25 | -- | low | pp2 removed 0 of 511 (finding 2, `p0_finish_2x3.json`).  The only boundary gains left are macro-level (rccx compute/uncompute pairs, gauge `cz` pairs) and those are F3/F7 by construction.  Useful as the carrier of F4 and of a phase-folding step at the end |
| 5 | F2 `diagfold` | 0-8 / 0-12 | 20 / 32 | low | P9: no sparser phase polynomial exists (weight $\le 3$), so the only lever is to borrow parities from neighbouring CNOT networks.  The diagonal follows plaq1 (HPD, whose wrapper tail holds no data parity) or hop6 (HD) and precedes hop0 (prefix 17 2q gates on wires {0,1,2,3,4,7,9,13}); the diagonal's parities [0,3], [0,3,4], [0,3,9], [4,9], [0,1,7] live on hop0's wires, so a fold at `diag|hop0` is the one place to try |

## (b) Families to add or replace (at most two)

| id | action | one-line idea | grounding | Lean rules needed |
|---|---|---|---|---|
| F7 `wrapedit` | **ADD** (spinnet-bulk only) | keep the su2qc wrapper datapath but apply exact local edits per plaquette: `cry(2π)` -> `z` at trivial corners (P4: -4 per plaquette with a trivial corner); drop the Gray-code steps on the constant-0 corner bits and use the live corner bit instead of its `rccx` copy (P5: -8 per plaquette with two 2-valent corners); absorb the sign-gauge `cz` gates (2-3 per side) into the pivot multiplexor's Walsh support. ESTIMATE -20 to -32 (2x3), -24 to -42 (2x4) per layer | P1, P4, P5 (`probe_plaq_3.json`, `probe_wrap.py`) | existing: `ry_add_two_pi`, `cz_conj_ucr`, `ucr_comm_ctrl_phase`, `exp_agree_on_invariant`, `compose_exact_on_invariant`, `relphase_cancel`; **new**: `cry_two_pi` ($C\text{-}R_y(2\pi) = Z\otimes I$), `drop_ctrl_on_zero_wire` (a gate controlled by a wire that is $|0\rangle$ on the invariant subspace acts as identity there; possibly an instance of `exp_agree_on_invariant` / `kron_agree_of_support`, the prover decides) |
| F8 `hopseam` | **REPLACE F2 `diagfold`** for spinnet-bulk (F2 stays for dupflux-bulk) | merge the frame suffix of hop $i$ with the prefix of hop $i+1$ at the vertex bit both flip (re-synthesise the fixed Clifford+T+π/12 seam unitary on the valid image), and reorder commuting hops (finding 4) so that the seams that share a vertex become adjacent (hop2\|hop3 is the only HPD seam without one). ESTIMATE -20 to -40 (2x3), -30 to -60 (2x4) | P8 (`probe_hopsplit.py`, `probe_frames_clifford.py`); hops are 281 / 466 of the layer (spec table), frames 199 of 281; P9 caps F2 | existing: `conj_merge`, `conj_merge_through`, `exp_conj_frame`, `perm_conj_diagonal`, `compose_exact_on_invariant`, `exp_comm_indep_angles`, `comm_on_invariant` (reorder) |

Why F8 is not F3: F3's datapath for spin networks is the su2qc corner machinery of the plaquettes (AND flags,
recoupling `cry`, corner bits); F8 works on the five-encodings hop frames (vertex Givens networks of different
archived programs), a different construction with a different failure mode.  If the coordinator merges them anyway,
F3 should get two proposer calls per round (plaquette and hop seams).  Why replace F2: P9 shows its main lever does
not exist for this encoding; its one remaining lever (the `diag|hop0` fold) is a seam move and fits F8.

## (c) First moves for round 1

**F3 `frameshare`** -- `F3/001-plaq-corner-merge.py`, `KIND="segment"`, SEGMENTS `pair:plaq0,plaq1` (2x3, 2x4),
`pair:plaq1,plaq2`, `group:plaqs`.  Rebuild each plaquette from `ctx.fenc_terms.spinnet_wrap.solve(Lx, P)` (corners,
`r`, gauge links) and the inner circuit from `ctx.term_ir` (continued, sliced at the wrapper/inner boundaries,
θ-independent prefix 46 / suffix 46 at 2x3); emit $V_0$, $M_0$, then per shared corner the merged block (one 3-AND,
uncompute $cb_0$, one `cry` with the product rotation $r_{P'}^T r_P$, compute $cb_1$, uncompute), $M_1$, $V_1^\dagger$.
The merged blocks at the two corners commute (disjoint written wires, shared wires only controls; the scratch
returns to 0), so the reversed corner order of $V_0^\dagger$ is no obstacle.  Expected: 2x3 pair 210 -> about 182,
2x4 group 385 -> about 329 (ESTIMATE).  Second move `F3/002-plaq-flag-persist.py`: keep $t_2$ of the shared corners
alive through the inner circuits (2x3: flags of sites 2, 3 in two of the 7 ancillas; 2x4: sliding window
sites {2,3} over plaq0-plaq1 and {4,5} over plaq1-plaq2, with a scratch-free relative-phase 3-AND so the peak stays at
7); ESTIMATE 2x3 about 134, 2x4 about 260.  Check with `--trial` that every ancilla returns to 0 (the persistent
flags must be uncomputed inside the segment).

**F5 `termresynth`** -- `F5/001-plaq-pivot.py`, SEGMENTS `term:plaq0` first (2x3 and 2x4; the simplest: 2 XOR
patterns, one flipped vertex bit, P7).  Construction from `ctx.term_matrix(plaq0, 0|2)` and `ctx.valid_codes`:
pivot = link 0 (flipped by every pattern); CX fan-out 0->1, 0->2, 0->4; recoupling of vertex bit 9 by one `cry`
under the 3-AND of site 2's links (expressed in the fanned-out basis); the zero-amplitude condition at site 3
($(2,4,5)=111$ with $v_{10}=1$) enters as a multiplexor control; multiplexed $R_x$ on the pivot with angles
$\theta\lambda_c$ on the L1-minimal Walsh support (don't-cares = invalid codes, `ctx.c2x4.sparsemux` or
`scipy.optimize.linprog`).  The angles are affine in θ by construction, so no `affine_continuation` is needed.
Template: five-encodings `compress/programs/spinnet-hop/F1/001-vertex-frame.py` and `F2/001-class-mux.py`
(read-only).  Success = plaq0 below 105 at both lattices; then plaq1 / plaq2, then 2x4 plaq1 (175).

**F4 `native2q`** -- `F4/001-zz-zy-runs.py`, `KIND="pass"`: scan for `cx(c,t) · D · cx(c,t)` with $D$ a product of
one-qubit diagonal gates on $t$ (-> `rzz` + `rz`), and `cx(c,t) · ry(φ) · cx(c,t)` / decomposed `cry` (-> one ZY
rotation = `rzz` conjugated by `s`/`h` on $t$); also `cz`+`cry` on one pair.  Check every replaced 4x4 block
numerically at build time (two angle values, so the θ-dependent parameter is affine).  Expected -20 to -34 on the
2x3 layer (P10).  Run it on the seed now; it stays useful after F3/F5/F7 are adopted because the assembler applies
passes to every unit.

**F7 `wrapedit`** (if added) -- `F7/001-trivial-corner-and-const-cb.py`, SEGMENTS `term:plaq*`: (i) replace
`cry(2π)` (2 CX + 2 `ry`) by `z` on the control at trivial corners; (ii) at plaquettes with two 2-valent corners,
delete the multiplexor's `cx` gates controlled by the constant-0 corner bit (merge the angle pairs), delete the
`rccx` pair that copies ¬cb into the inner ancilla and re-point those controls to the live corner bit (sign flip of
the affected angles), retarget the `¬l1∧¬l2` rccx onto a constant-0 corner wire.  Expected 2x3 plaq0 105 -> about
93, plaq1 105 -> about 97; 2x4 plaq0 / plaq2 about 93-97, plaq1 175 -> about 171 (ESTIMATE).  Second move: gauge-`cz`
absorption into the multiplexor.

**F1 `finish`** -- `F1/001-macro-peephole.py`, `KIND="pass"`: recognise `rccx` compute/uncompute pairs and gauge
`cz` pairs across term boundaries (commute through gates that only read the shared wires), cancel them; then the
pp2 CX peephole.  Low priority; the expected win is small (P1-P3 put most such pairs inside F3's scope).

**F2 `diagfold`** (if kept) -- `F2/001-diag-hop0-fold.py`, SEGMENTS `pair:diag,hop0` (the boundary pair): push the
diagonal's parity phases [0,3], [0,3,4], [0,3,9], [4,9], [0,1,7] into hop0's prefix CNOT network where a wire
already carries that parity (`zz_on_parity_wire`), else keep them.  Retire after round 1 if the pair is not below
66 (2x3) / 78 (2x4) by more than what F4 gives.

**F8 `hopseam`** (if added) -- `F8/001-hop-seam-v7.py`, SEGMENT `pair:hop0,hop1` (shared vertex bit 7; 69 at
both lattices): numerically synthesise the θ-independent seam $S = P_{1}\,S_{0}$ (suffix of hop0 then prefix of
hop1, 17 + 8 two-qubit gates at 2x3) restricted to the image of the valid states, using the vertex-local structure
(one Givens network on bit 7 controlled by the links of site 0); keep both θ-cores unchanged.  Expected 69 -> about
60 (ESTIMATE).  Then hop4\|hop5 (shared bit 10), hop5\|hop6 (bit 12).

## Notes

- Ancilla budget: 7 at both lattices (`probe_plaq_3.json`: `n_anc` 7; 2x4 25 - 18).  F3's persistent flags need at
  most 2 (2x3) and, with a scratch-free 3-AND, at most 7 in total at 2x4 at the peak (2 flags + 4 corner bits +
  1 inner ancilla during 2x4 plaq1).  This is the proposer's count from the wrapper layout, not a run.
- Heavy queue: all first moves are term, pair or group segments, i.e. light cases (A1.3 item 5); the passes (F1, F4)
  touch the 2x4 layer units, which go through the heavy queue.
- CPU used by the probes: about 8 core-minutes on core 11 (the 2x4 diagonal LP 153 s of it), within the 15-minute cap.
- P9 is a statement about parities of weight at most 3 and about the L1 relaxation (the LP minimises the sum of
  coefficient magnitudes, a standard stand-in for the number of terms); it is not a proof that no 24-term expansion
  with heavier parities exists.
