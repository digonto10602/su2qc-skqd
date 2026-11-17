# Ideation: `spinnet-hop` (proposer, 2026-11-17)

Task: $e^{-i\theta h_l}$ for each of the 21 links (2x2, 2x3, 2x4); cost key (CX, $T(10^{-6})$, depth, wires),
CX and T summed over the cases. Seed `r00-seed-000`: (5596, 209760, 8412, 9). About 64 T per rotation
($1536/24$ for the 5-wire cases), so the T key is roughly $64\times$ (number of non-Clifford rotations).

## Structure measured from `ctx` (scratch probes, not candidates)

Probe programs `scratch/proposer/spinnet-ideation/probe*.py` read `ctx.h`, `ctx.states`, `ctx.roles` and raise
the analysis as a `build_error` (outputs `p_*.out` beside them). Wire numbers below are local wires.
Cases checked: 2x2-hop0/1, 2x3-hop0/2/3/4/5 (trial), 2x4-hop3/5 (full).

1. **Spectrum**: $h$ has zero diagonal and $\mathrm{spec}(h)\subseteq\{0,\pm\tfrac12,\pm1\}$ in every checked case.
   Components: 2 states with eigenvalues $\pm\tfrac12$; 3 states with $\{-1,0,1\}$ or $\{-\tfrac12,0,\tfrac12\}$;
   4 states with $\{-1,0,0,1\}$; only 2x4-hop3 has 6-state components ($\{-1,0,0,0,0,1\}$, four of them).
   Every component therefore has exactly **one bright pair** with singular value $\sigma\in\{\tfrac12,1\}$, and all
   other states in it are dark (eigenvalue 0).
2. **The link wire is a universal pivot**: every nonzero element of $h$ flips the link wire `roles['link']`.
   The only other wires that can change are the two vertex wires; the XOR patterns of coupled codes are exactly
   link $\oplus\{0,\,v_x,\,v_y,\,v_x v_y\}$. Every other wire (the other links of both ends and the `between`
   links) is a read-only control.
3. **Few classes**: write $h=\sum_c |c\rangle\langle c|\otimes h_c$ with $c$ the configuration of the control wires and
   $h_c$ acting on the three target wires (link, $v_x$, $v_y$), each with 4 to 8 code words per $c$. The number of distinct
   $|h_c|$ blocks is 4 (2x2 cases), 6 (2x3-hop0, hop2, hop4, hop5), 9 (2x4-hop3, 64 control configurations).
   This fits a product of vertex-local classes ($2\times2$, $2\times3$, $3\times3$). That is a guess; I have not proved it.
4. **Factorization**: with $A$ = the block of $h$ from link=0 to link=1 on the remaining wires, the singular values
   of $A$ are only $\tfrac12$ and $1$, and the operator Schmidt rank of $A$ across (x-vertex group | rest) is
   **2** in every checked case (one product term per hopping direction of the quark, presumably $T$ and $T^\dagger$).
5. Phases: $\pm i$ on x-links ($\eta=i$), $\pm1$ on y-links. Signs depend on the configuration.

Consequence: in a $\theta$-independent frame the whole term is one $X$ rotation on the link wire. Its angle takes
only two values, $\theta$ and $2\theta$, plus "off". The seed uses 24 to 1088 $\theta$-dependent rotations; about 2 to 4 are
needed. CX goes into the frame, and that cost must be kept down.

General tools for every family: the JW/recoupling sign $(-1)^{f(\text{controls})}$ on $h$ equals conjugation by $Z$
on the link wire, because $h$ anticommutes with $Z_{\text{link}}$. A sign that is linear in control bits therefore costs
2 CZ per bit (a CZ sandwich between the bit and the link wire). The $\pm i$ against $\pm1$ phase is an `s`/`sdg` on the link wire.

---

## F1 `vertex-frame`: vertex-factorized SVD frame and one link-pivot rotation (in place, no ancilla)

**Idea.** $U(\theta)=W^\dagger\,R(\theta)\,W$ with a $\theta$-independent frame $W=W_y W_x\,P\,C_{\rm sign}$:
(i) $C_{\rm sign}$ is the CZ sandwich for the signs. (ii) $P$ is a small reversible relabel (CX/CCX from the link
wire into $v_x,v_y$) that turns the XOR patterns link$\oplus\{v_x,v_y,\dots\}$ into a pure link flip. (iii) $W_x$
($W_y$) is a vertex-local Givens network on that vertex's wire, controlled by its other link wires (or their Hamming
weight). It rotates the leaves of each component into bright and dark states. Fact 4 says the frame factorizes
per vertex inside each quark direction, and the two directions sit on disjoint occupation subspaces. After $W$,
$h=X_{\rm link}\otimes D$ with $D\in\{0,\tfrac12,1\}$. $R(\theta)$ is then `crx`$(\theta)$ controlled by "bright"
followed by `crx`$(\theta)$ controlled by "$\sigma=1$". Choose $W$ so that both flags are single wires, or
don't-care-minimized two-wire conditions using `rccx`.
Variant (same datapath): use `h` on the link so that the $\theta$ part becomes ZZ phases; with flag wires it costs 2 `rz`.

**Why it saves CX.** The seed is a generic multiplexor over the whole support (up to 1492 CX). Here every block acts
on at most 3 or 4 wires: one vertex, its 1 or 2 other links, and the link. Rough estimate, not measured: $W_x$ and $W_y$
cost about 6 to 16 CX each, used twice; $R$ costs 4 to 10 CX; signs cost at most 6. That gives about 40 to 80 CX for
the 3,3 links (seed 380, 532, 1492) and about 15 to 30 for the 5-wire links (seed 48).
Ranked first: it rests directly on facts 2 to 4.

**T.** 2 to 4 $\theta$ rotations per case, plus the fixed Givens angles of $W$ and $W^\dagger$. Ratios such as
$1:\sqrt3$ and $1:\sqrt2$ come from the moduli $\tfrac14,\tfrac{\sqrt3}4,\tfrac{1}{2\sqrt2},\tfrac12$, and they are not
Clifford+T. Expect about 8 to 20 rotations, or about 500 to 1300 $T(10^{-6})$, per case, against 1536 to 68368.
Fixed T from `rccx` and `ccx` is small.

**Risk.** In 2x4-hop3 the 6-state components need a two-Givens bright vector on one side. Each vertex-local frame
must be one unitary that is consistent across both quark directions. Check the factorization per case numerically at
emission time (from `ctx.h`) before compiling.

## F2 `class-mux`: class index into clean ancillas, then a 3-wire block multiplexed over the class (conditional routing)

**Idea.** Facts 2 and 3: the hop is $\sum_c|c\rangle\langle c|\otimes U_c(\theta)$ on the 3 target wires
(link, $v_x$, $v_y$), and there are only 4 to 9 distinct $|U_c|$. Compute the class of $c$ from the control wires
into 2 to 4 clean ancillas (one-hot or binary). Use `rccx` indicator ladders whose Boolean functions are minimized
over the non-code patterns, which are don't-care. Signs are taken out first with CZ sandwiches. Apply one shared
implementation of each class block under ancilla control: inside a block, a fixed 2-wire Givens plus one link
rotation. Then **uncompute the flags from the same control wires**. The control wires are never written by the hop,
so history recovery is exact for free.

**Why it saves CX.** The cost scales with the number of classes (at most 9), not with the 64 control configurations
or 340 states. Per class, about 2 to 4 controlled small gates, each controlled by one ancilla wire. Rough estimate:
indicators about 10 to 30 CX (compute and uncompute), blocks about 8 to 12 CX per class. That gives about 80 to 150 CX
for 2x4-hop3 and about 25 to 40 for the 2-valent links.
This family wins over F1 if the vertex factorization of F1 turns out to be inconsistent between the two quark
directions. It needs no factorization.

**T.** One $\theta$ rotation per ($\sigma$ value, class) and one fixed Givens per class that has dark states.
That is about 10 to 25 rotations per large case. Each `rccx` adds 4 fixed T; wires go up by 2 to 4, but at most 13
wires is far below 62.

## F3 `canon-gadget`: transcoder to one canonical register and a single gadget shared by all 21 links

**Idea.** Apply a pure classical reversible permutation $T_l$ (`x`/`cx`/`ccx`/`rccx`, found per link by a small
search over don't-care completions and wire orders). It maps the local code to a canonical layout: link wire, two
occupation-change wires, and class wires (vertex-local Hamming weight of the other links, $k_x,k_y\in\{0,1,2\}$, plus
the intertwiner bit where one exists). In that layout the hop is the same hand-optimized gadget $G(\theta)$ for every
link: a block on at most 4 wires that is multiplexed over at most 2+2 class bits. Then apply $T_l^{-1}$.
The 21 cases contain only 8 link types, and the moduli set is the same, so $G$ is designed once.

**Why it saves CX.** All non-Clifford and $\theta$-dependent work sits in one small optimized gadget, which costs the
same in every case. The per-link cost is a permutation, and don't-cares make it cheap: the transcoder site maps of the
LSH study cost 8 to 21 CX. Rough estimate: $G$ about 20 to 35 CX, $T_l$ plus $T_l^{-1}$ about 10 to 40 CX.
**T:** one fixed set of rotations in $G$ for every link (about 6 to 12 rotations), plus 4 to 7 fixed T per
Toffoli-type gate in $T_l$.
**Risk.** The canonical layout must expose the class bits on wires the gadget can use as controls. For 2-valent
ends $k\le1$ and the class bit is unused; it only costs nothing if $G$'s controls are don't-care there.

## F4 `walsh-mux`: Walsh-sparsified uniformly-controlled synthesis on the 3-wire target (synthesis upgrade of the seed, no ancilla)

**Idea.** Keep a multiplexor architecture (quantum Shannon decomposition of $\sum_c|c\rangle\langle c|\otimes U_c$),
but (a) shrink the target to the 3 wires of fact 2, where the seed synthesizes over the whole support, and
(b) use every freedom to make the angle vectors of the uniformly-controlled rotations sparse in the Walsh (Z-string)
basis. The freedoms are: completion of the non-code entries of each $U_c$ (each $c$ has 4 to 6 codes out of 8
patterns), the free per-$c$ phases that remain consistent with one global phase, and moving the sign structure into
CZ sandwiches. A Gray-code multiplexor needs CX only on the control wires that occur in the Walsh support of its angle
vector, and angles are solved at emission time from `ctx.h`. With 4 to 9 classes that are products of vertex-local
data, most Walsh coefficients should vanish, though that is unverified.

**Why it saves CX.** The seed pays the full $2^{k}$ Gray-code cost over up to 8 control wires (1088 rotations for
2x4-hop3). Restricting to the Walsh support (likely the 2 to 4 vertex-local link bits) cuts both CX and rotations by
roughly the factor $2^{k}/2^{k_{\rm eff}}$. This is the low-risk fallback: no new physics, no ancilla, a generic code
path for all 21 cases. It is probably worse than F1 and F2 at the large cases. **T:** the rotation count equals the
Walsh support size, which is likely 20 to 60 per large case.

## (Merged, not separate)

- "Recouple the end vertices into (link, quark | rest) before the rotation" (research 002 §c.4) is the physical form of
  F1's $W_x,W_y$, with F-move angles. It belongs to F1.
- "Full diagonalization with $\theta$ only in uncontrolled `rz` on eigenvalue flag wires" is F1's rotation stage
  (variant line) or F2 with flags. It is not a separate datapath.
- "$\theta$-dependent Givens/QR network without fixed frames" was dropped. A $3\times3$ $e^{-i\theta h}$ block needs at
  least as many rotations as frame plus pivot (3), plus phases, so it gives no CX or T gain.

## Suggested order

F1 first (largest expected gain, fully general from `ctx.h`/`ctx.roles`), F2 as the robust alternative if the
vertex frames do not factorize consistently, F4 as the fallback with no physics assumptions, and F3 once F1 or F2 has
shown the canonical gadget.
