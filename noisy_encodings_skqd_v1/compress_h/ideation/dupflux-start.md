# Ideation -- task `dupflux-start` (duplicated flux, start-exact segments)

Date 2026-12-03 (UTC).  Proposer (Opus 5.5, high), ideation call, no candidate program written.  Git commit b720efca
(HC code untracked).  Inputs read: `notes/PLAN-HC-vqe-compression.md` sections 0-3 and Amendment A1,
`compress_h/specs/dupflux-start.md`, `compress_h/levels/round-00.md`, `results/hc/structure/{check,splits_2x3,splits_2x4,reach_2x3,reach_2x4,union_2x3,union_2x4}.json`,
`compress_h/lean_rules.json`, `2x4_compression_using_ai_v1/MANUAL_lgt_circuit_compression.md` sections 3f, 3h, 3i, 9.

Words used here (my own labels, not standard terms):
- **block contract**: a restricted term is exact on every string of every block (connected component of the term's
  graph) that the reachable set touches -- what `c2x4.reach.restricted_term_gates` / `contract_states` demand.
- **state contract**: a factor is exact only on vectors supported on the reachable set itself (partner strings that
  carry no amplitude yet are free).  This is exactly the hypothesis `hagree` of the Lean rule
  `circuit_exact_on_reachable` (`compress_h/lean_rules.json`), so it needs no new rule.
- **one-hot start**: the B=1 start strings differ on $d$ qubits and each string has exactly one of them set
  (measured below), i.e. a W-type state.

## 0. Probes run for this ideation (scratch, not HC results)

All on one core (`taskset -c 12`, OMP/OPENBLAS/MKL threads 1), about 10 core-minutes in total; scripts, JSON and the
console log are in `scratch/proposer/hc-ideation/` (`LOG.txt` lists command and output of each).  Evaluator runs
used `--no-archive --no-cache`, so nothing was written to the archive or to `results/`.

1. **B=1 start structure** (`p_start.py`).  2x3: references 57, 27, 29 have local strings `100`, `001`, `010` on
   qubits (2, 13, 16), amplitudes $(\cos a/\sqrt2,\ \pm\cos a/\sqrt2,\ \sin a)$.  2x4: references 230, 103, 118, 110,
   strings `1000`, `0001`, `0100`, `0010` on qubits (2, 13, 17, 27), amplitudes
   $(\cos a/\sqrt2,\ \pm\cos a/\sqrt2,\ \sin a/\sqrt2,\ \pm\sin a/\sqrt2)$.  So the start is a one-hot (W-type) state.
   H3 spends 4 / 7 two-qubit gates (`h_circuits.sparse_prep_ir`); the connectivity bounds are 2 / 3
   (`results/hc/structure/splits_2x3.json`, `splits_2x4.json`, `lower_bound_2q_min_over_records`).
2. **Restricted layer 1, evaluated** (`900-probe-reach-restricted.py`, `hc_run_candidate.py --task dupflux-start --trial`):
   start (H3) + every layer-1 hop as `c2x4` proposal `rpkg_lin` and every plaquette as `cfg_t_lin`, both called with the
   sign-independent reachable set (`ctx.reachable()`) as block contract, each taken only where it is cheaper than the H3
   term at the fixed reference angle 0.37; diagonal group unchanged; **no finishing pass**.  Verdict `valid True,
   reason ok` (trial mode: X1 at 2x3 on 1 angle set, X2/X3 on all 18 built sets, X4, X5):

   | case (2x3) | probe key | X1 | current best (round 0, after pp2) |
   |---|---|---|---|
   | B0 HPD | [426, 251, 325] | 3.67e-13 | 859 |
   | B1 HPD | [488, 313, 379] | 4.24e-13 | 863 |
   | B0 HD | [270, 198, 188] | 2.14e-13 | 687 |
   | B1 HD | [332, 260, 242] | 2.72e-13 | 691 |

   $-\ln P_0$ (H2-2 / Helios-1) of the B0 HPD probe 0.5638 / 0.9224 against 1.1372 / 1.8628 at round 0
   (`compress_h/levels/round-00.md`), so guard A5 is not in danger.
3. **Per-term counts at 2x4** (`p_restrict.py`, `p_restrict_2x4.json`; one angle, counts only, **no exactness check**,
   start gates not included): layer 1 HPD 718 (B0) and 804 (B1) against 1558 unfinished.  Per term B0:
   hops 130/52/110/168/130/134/124/130/114/52 -> 14/28/24/24/70/40/32/68/30/52 (hop9 keeps H3), plaq0 88 -> 60,
   plaq1 202 -> 152, plaq2 96 (keeps H3), diag 28.  At 2x3 (`p_restrict_2x3.json`) hop6 and plaq1 gain nothing.
4. **Minimal one-hot start, numerical search** (`p_onehot.py`; circuits = one-qubit layer, then $g$ gates each
   `rzz`($t$) + arbitrary one-qubit gates on both wires, every connected pair sequence, BFGS with random restarts, at
   $a$ = 0.3): best fidelity 0.9584 with 2 gates on the 3-qubit start, 0.9578 with 3 gates on the 4-qubit start
   (`p_onehot_4_3.txt`).  Indicative only (local optimiser, few restarts): it suggests that the connectivity bounds 2 and 3
   are not reached; it is not a proof.
5. **Relaxed-peephole headroom** (`p_rpo.py`): tracking a structural over-approximation of the basis-string support
   through the round-0 layer-1 gate list (2x3, B0), 205 of 914 two-qubit gates have a qubit that is constant on the
   support right before the gate (each reduces to a one-qubit gate or to nothing).  Measured on the seed, not on the
   restricted circuit of item 2.

## (a) Expected saving of F6 `startreach`, per sub-idea

| sub-idea | expected saving | basis |
|---|---|---|
| 1. layer 1 exact on the reachable set only | 2x3: 859 -> about 410-426 (HPD B0), 863 -> about 470-488 (B1), 687 -> about 260-270 (HD B0), 691 -> about 320-332 (HD B1).  2x4: 1480 -> about 690-718 (HPD B0), 1487 -> about 780-811 (B1), 1107 -> about 400-410 (HD B0), 1114 -> about 490-503 (HD B1).  **ESTIMATE**: the upper ends are the measured probe numbers of section 0 (2x3 trial-valid; 2x4 counts only, B1 plus the 7 start gates), the lower ends assume the pp2 finishing pass takes a further 2-4 % (it took 6 % of the unrestricted layer, round 0) | items 2 and 3; plan section 0 finding 5 (its estimate 403 / 684 is consistent) |
| 2. start merged into the first hops (state contract) | **ESTIMATE** 20-50 two-qubit gates per B0 case, 10-30 per B1 case, at both lattices | after restriction, hop0-hop3 still cost 90 (B0) and 134 (B1) gates at 2x3 for a state on only 14 / 24 strings (`reach_2x3.json`); a branch-by-branch preparation that follows the hop rotations (angles $h_b\theta$, affine) and is exact only on the occupied strings needs no uncompute of the pair compression when the partner string is empty, roughly halving those terms.  Not tried |
| 3. smaller B=1 preparation | 2x3: 4 -> 3 (saving 1 per B=1 case); 2x4: 7 -> 5 (saving 2), 4 not excluded.  The 3 and the 5 are constructions (below), **not yet evaluated** | items 1 and 4 |

Every saving of a `start+layer` case carries one for one into U3 and into U4 at every $L$ (U4 is assembled as the start
segment plus bulk layers, round-00 "pieces 2"), e.g. U4 2x3 B0 HPD $L=3$ 2577 -> about 2140, U4 2x4 B0 HPD $L=3$ 4440 ->
about 3680 (**ESTIMATE**, sub-idea 1 only, bulk layers unchanged).

Construction for sub-idea 3, 2x3 (3 two-qubit gates; qubits as in item 1; the start angle enters one `ry` only, so the
parameters are affine in $a$): `ry`($2a$) on q13 (amplitude $\sin a$ on q13 = 1); a controlled `ry`($\pm\pi/2$) on q2
with control q13 = 0 (X conjugation on the control), emitted as ONE two-qubit rotation by `cry_as_rzz` (a `rzz` between
one-qubit basis changes; its angle magnitude is $\pi/4$, so it is also cheaper than a `cx` in the device model of plan
finding 9); then q16 := 1 xor q2 xor q13 (`cx` q2->q16, `cx` q13->q16, `x` q16).  Branch q13 = 1: q2 = 0, so q16 = 0;
branch q13 = 0: exactly one of q2, q16 is 1.  The sign pattern is a constant `z` or the sign of the $\pi/2$.
2x4 (5 gates; qubits 2, 13, 17, 27): `ry`($2a$) on q13; controlled `ry`($\pi/2$) on q2 (control q13 = 0) and on q17
(control q13 = 1), one gate each; q27 := 1 xor q2 xor q13 (2 `cx` + `x`); then `cx` q17->q13.

## (b) Families to add (at most 2)

| id | one-line idea | grounding | Lean rules needed |
|---|---|---|---|
| **F7 `reachpass`** (ADD, `KIND = "pass"`) | relaxed peephole on the support: track a structural over-approximation of the basis strings that can carry amplitude before every gate (start: `ctx.reachable()[0]`; operator units: the valid codes of both sectors, so the pass is sound wherever the assembler applies it), and replace every two-qubit gate with a qubit constant on that support by its one-qubit reduct (`cx` with control constantly 0 -> delete, 1 -> `x`; `cz`/`cp`/`rzz` with a constant qubit -> `rz`/`p`); then merge the freed one-qubit rotations and rerun pp2.  This is relaxed peephole optimisation / quantum constant propagation (Liu, Bello, Zhou, CGO 2021, arXiv:2012.07711; Chen and Stade, "Quantum constant propagation", SAS 2023 -- both cited from memory, not checked here) | probe item 5: 205 of 914 seed layer-1 gates qualify (2x3 B0); on restricted circuits the headroom is unknown, **ESTIMATE** 0-10 % | `circuit_exact_on_reachable` with one step per gate (its `hagree` is the state contract), `kron_agree_of_support` (a controlled gate and its reduct agree on the columns whose control has the constant value), `projOn_mulVec_of_support`, `single_supported`, `compose_exact_on_invariant`; no new rule |
| **F8 `startprep`** (ADD; splits sub-ideas 2 and 3 out of F6, so that F6 keeps the term-wise restricted synthesis) | prepare the start and the first $k$ hops of layer 1 (segments `start`, `start+run:HPD:1..4`) as one branch-by-branch preparation under the state contract: one-hot B=1 start as above, then every hop rotation $e^{-i\theta h_b}$ between an occupied string and its partner as a fan-out from one pivot qubit, sharing fan-outs between consecutive hops | probe items 1, 2, 4; plan findings 5 and 6 | `cry_as_rzz`, `rzz_as_cx_rz_cx`, `cx_xorLinear`, `xorLinear_trans` (the `cx` networks compute affine maps over GF(2)), `circuit_exact_on_reachable`, `exp_step_maps`, `exp_mulVec_supported`, `exact_on_span` (B=1 superposition of references) |

F6 keeps sub-idea 1 (term-wise restricted synthesis, block contract) with the rules `agree_on_reachable_n`,
`circuit_exact_on_reachable`, `exp_step_maps`, `exp_mulVec_supported`, `kron_agree_of_support`, `reindex_kron_agree`,
`single_supported`, `compose_exact_on_invariant` and, for the multiplexed rotations, `cx_conj_yt`, `exp_conj_cx_yt`,
`exp_sum_commuting`, `walk_factors_comm`.

Out of scope, for the coordinator only: at 2x4 the reachable set is not yet the whole sector during most of layer 2
(B0: 10493 of 12843 before layer-2 hop0, complete before layer-2 diag, plan finding 5).  Start segments end with
layer 1 (plan section 2), so using that would need a planner ruling; **ESTIMATE** under 5 % of a layer, since layer-2
hop0 already touches 3479 of 4133 blocks (`reach_2x4.json`).

## (c) First moves for round 1

1. **F6** (biggest, lowest risk): promote `scratch/proposer/hc-ideation/900-probe-reach-restricted.py` to a program with
   `SEGMENTS = ["start+layer:*", "start+run:*"]` (prefixes let the assembler cut anywhere).  Per term, choose among
   `rpkg_lin`, `framed_lin`, `bframed_lin`, `cb0p`, `cb1p` (hops), `cfg_lin`, `cfg_t_lin`, `cf2_lin` (plaquettes) and
   the H3 term at the fixed reference angle only (the choice must not depend on the case's angles: X2), and cache the
   choice per (lattice, sector, prefix length, term) in a module-level dict -- 18 builds x 4 sign patterns at 2x4
   otherwise repeat every trial synthesis.  Run `--trial`, then `--counts` once for the 2x4 keys (budget: the
   per-term probe took 49 core-s for all labels at 2x4).  Known non-gainers to attack later with F8 / F7: hop6 (2x3),
   hop9 (2x4), plaq1 (2x3), plaq2 (2x4), the diagonal group.
2. **F8**: first the `start` segment alone (3 and 5 gates as constructed above; check X2 over the sign patterns and
   that the parameters are affine in $a$), then `start+run:HPD:1` (start + hop0: 4 or 3 references, 3 touched blocks,
   so at most a few rotations), then extend to hop1-hop3 while the count stays below the F6 prefix.  A quick numerical
   test of 4 gates for the 4-qubit one-hot start (as `p_onehot.py 4 4`) decides whether 5 is worth attacking.
3. **F7**: implement the support tracker as a pass and run it first on the F6 output of move 1 and on the seed (the
   assembler applies it everywhere; on operator units it must be a no-op or a valid simplification, check with
   `dupflux-bulk --trial` too before submitting).
