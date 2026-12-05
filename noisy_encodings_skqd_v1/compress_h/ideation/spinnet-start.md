# Ideation -- task `spinnet-start` (spin network m7, start-exact segments)

Date 2026-12-03 (UTC).  Proposer (Opus 5.5, high), ideation call, no candidate program written.  Git commit b720efca
(HC code untracked).  Inputs read: `notes/PLAN-HC-vqe-compression.md` sections 0-3 and Amendment A1,
`compress_h/specs/spinnet-start.md`, `compress_h/levels/round-00.md`, `results/hc/structure/{check,splits_2x3,splits_2x4,reach_2x3,reach_2x4,union_2x3,union_2x4}.json`,
`compress_h/lean_rules.json`, `2x4_compression_using_ai_v1/MANUAL_lgt_circuit_compression.md` sections 3f, 3h, 3i, 9.
The labels "block contract", "state contract" and "one-hot start" are defined in `compress_h/ideation/dupflux-start.md`
(my own labels, not standard terms); the reachable sets are properties of the sector basis and are the same for both
encodings (plan Amendment A1, finding 5).

## 0. Probes run for this ideation (scratch, not HC results)

One core (`taskset -c 12`, threads 1); scripts and log in `scratch/proposer/hc-ideation/` (`LOG.txt`); evaluator runs
with `--no-archive --no-cache`.

1. **B=1 start structure** (`p_start.py`).  2x3: strings `100`, `001`, `010` on qubits (7, 10, 11) for references 57, 27,
   29, amplitudes $(\cos a/\sqrt2,\ \pm\cos a/\sqrt2,\ \sin a)$; 2x4: strings `1000`, `0001`, `0100`, `0010` on qubits
   (10, 13, 14, 17) for references 230, 103, 118, 110, amplitudes
   $(\cos a/\sqrt2,\ \pm\cos a/\sqrt2,\ \sin a/\sqrt2,\ \pm\sin a/\sqrt2)$: one-hot, as for duplicated flux.  H3 spends
   4 / 7 two-qubit gates; connectivity bounds 2 / 3 (`results/hc/structure/splits_2x3.json`, `splits_2x4.json`).
2. **Global restricted layer 1, evaluated** (`901-probe-spinnet-global-restricted.py`,
   `hc_run_candidate.py --task spinnet-start --trial`): every layer-1 hop and plaquette either as the H3 (continued)
   term or, where cheaper at the fixed reference angle 0.37, as `c2x4.reach.synth_on` under `linsynth.use_linear("lp")`
   over the 13 data qubits, block contract on the reachable set; diagonal group unchanged.  Verdict `valid True,
   reason ok` (trial mode, X2/X3 on all 18 built sets); 147 core-s, almost all building:

   | case (2x3) | probe key | X1 | round 0 |
   |---|---|---|---|
   | B0 HPD | [402, 294, 577] | 6.21e-13 | 511 |
   | B1 HPD | [470, 346, 731] | 7.83e-13 | 515 |
   | B0 HD | [211, 143, 315] | 3.43e-13 | 301 |
   | B1 HD | [271, 187, 465] | 5.04e-13 | 305 |

   $-\ln P_0$ (H2-2 / Helios-1) of B0 HPD: 0.5350 / 0.8766 against 0.6802 / 1.1157 at round 0.
3. **Per term** (`p_global.py`, 2x3, one angle; H3 -> restricted, kept only where smaller): B0 hop0 46 -> 12, hop2
   48 -> 22, hop3 50 -> 20, plaq0 105 -> 86; B1 hop0 46 -> 12, plaq0 105 -> 94.  Every other term is cheaper as H3:
   the m7 hop constructions (23-55 gates) beat a full-register synthesis once more than a handful of blocks are
   touched, and the restricted plaq1 costs about 650.
4. **Minimal one-hot start** (`p_onehot.py`, encoding-independent): best fidelity 0.9584 with 2 gates (3 qubits) and
   0.9578 with 3 gates (4 qubits); indicative only, not a proof.
5. **Relaxed-peephole headroom** (`p_rpo.py`, 2x3, B0, round-0 layer-1 gate list, structural support
   over-approximation): 71 of 511 (HPD) and 69 of 301 (HD) two-qubit gates have a qubit that is constant on the support.

## (a) Expected saving of F6 `startreach`, per sub-idea

| sub-idea | expected saving | basis |
|---|---|---|
| 1. layer 1 exact on the reachable set only | 2x3: 511 -> about 400 (HPD B0), 515 -> about 470 (B1), 301 -> about 210 (HD B0), 305 -> about 270 (HD B1) -- measured, trial mode, section 0 item 2.  2x4: **ESTIMATE** 883 -> 770-800 (HPD B0), 890 -> 830-860 (B1), 498 -> 390-420 (HD B0), 505 -> 450-480 (HD B1) | not probed at 2x4.  Reason for the estimate: the reachable sets before hop0-hop6 have the same sizes at 2x4 as at 2x3 for B0 (1, 3, 6, 14, 31, 62, 135; `reach_2x4.json`), so the early-hop gains (90 at 2x3 B0, 34 at B1) should repeat; plaquettes and late hops gain little |
| 2. start merged into the first hops (state contract) | **ESTIMATE** 10-30 per B0 case, 10-25 per B1 case | the restricted hop0-hop3 still cost 77 (B0) gates and the H3 hop1-hop3 121 (B1) gates for a state on 14 / 24 strings; spin-network hops change only a few qubits per block, so the fan-outs are short and the head-room is smaller than in duplicated flux.  Not tried |
| 3. smaller B=1 preparation | 2x3: 4 -> 3; 2x4: 7 -> 5 (4 not excluded).  Constructions, **not yet evaluated** | items 1 and 4 |

As for duplicated flux, every saving on `start+layer` carries one for one into U3 and U4 at every $L$: U4 2x3 B0 HPD
$L=3$ 1533 -> about 1420 (**ESTIMATE**, sub-idea 1 only).

Construction for sub-idea 3 (same as duplicated flux, other qubits; the start angle enters one `ry` only):
2x3: `ry`($2a$) on q10; controlled `ry`($\pm\pi/2$) on q7 with control q10 = 0, as one two-qubit rotation (`cry_as_rzz`);
q11 := 1 xor q7 xor q10 (2 `cx` + `x`): 3 gates.  2x4: `ry`($2a$) on q13; controlled `ry`($\pi/2$) on q10 (control
q13 = 0) and on q14 (control q13 = 1); q17 := 1 xor q10 xor q13 (2 `cx` + `x`); `cx` q14->q13: 5 gates.

## (b) Families to add (at most 2)

| id | one-line idea | grounding | Lean rules needed |
|---|---|---|---|
| **F7 `reachpass`** (ADD, `KIND = "pass"`; same datapath as in `dupflux-start`, the coordinator may merge) | relaxed peephole on the support: two-qubit gates with a qubit constant on the structurally tracked support become one-qubit gates or vanish; the support is `ctx.reachable()[0]` for start units and the valid codes of both sectors for operator units, so the pass is sound wherever the assembler applies it.  Relaxed peephole optimisation / quantum constant propagation (Liu, Bello, Zhou, CGO 2021, arXiv:2012.07711; Chen and Stade, SAS 2023 -- cited from memory, not checked here) | item 5: 71 of 511 on the seed; on the F6 circuit **ESTIMATE** 0-10 % | `circuit_exact_on_reachable` (one step per gate), `kron_agree_of_support`, `projOn_mulVec_of_support`, `single_supported`, `compose_exact_on_invariant`; no new rule |
| **F8 `startprep`** (ADD; splits sub-ideas 2 and 3 out of F6) | one-hot B=1 start in 3 / 5 gates, then the start and the first hops (`start+run:HPD:1..4`) as one branch-by-branch preparation under the state contract | items 1, 3, 4 | `cry_as_rzz`, `rzz_as_cx_rz_cx`, `cx_xorLinear`, `xorLinear_trans`, `circuit_exact_on_reachable`, `exp_step_maps`, `exp_mulVec_supported`, `exact_on_span` |

F6 keeps sub-idea 1 with two implementations: (i) the full-register `synth_on` of item 2 (works now); (ii) the m7 term
constructions with their multiplexed-rotation tables pruned to the reachable local strings (don't-care slots in the
sparse-Walsh LP), which is what could win on hop1 and hop4-hop6 where (i) loses to H3.  (ii) has to run its synthesis
through `ctx.affine_continuation` (a direct `fenc.terms.build_term` at the case angle is rejected, `skeleton`).  Rules for
F6 as listed in `compress_h/ideation/dupflux-start.md` section (b).

## (c) First moves for round 1

1. **F6** (measured gain, low risk): promote `scratch/proposer/hc-ideation/901-probe-spinnet-global-restricted.py`,
   `SEGMENTS = ["start+layer:*", "start+run:*"]`, with two changes that 2x4 needs:
   - give `synth_on` only the strings of the components that the reachable set touches and the submatrix on them, never
     the dense sector matrix (the 2x4 B0 sector has 12843 states, a dense complex matrix would be 2.6 GB); every other
     string is a don't-care anyway;
   - cache, in a module-level dict per (lattice, sector, prefix length, term), the components, the reference-angle
     choice and anything angle-free: the trial spent 155 s of wall time building (18 sets), and 2x4 B1 has 4 sign patterns.
   Then `--trial` and one `--counts` for the 2x4 keys (cap 0.25 core-hours per call).
2. **F8**: the `start` segment first (3 / 5 gates; check X2 across the sign patterns and that the parameters are affine
   in $a$), then `start+run:HPD:1` and longer prefixes while they beat the F6 prefix.
3. **F6 (ii)**: orient with `graphify explain` on the m7 hop builder in `five_encodings_skqd_v1/src/fenc/terms` to see
   whether the multiplexer tables are reachable from a `TermCircuit`; if not, drop (ii) and leave the mid hops to F7.
