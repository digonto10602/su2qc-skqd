# Ideation: `twelve-hop` (proposer, ideation mode, 2026-11-17)

Seed `r00-seed-000`: key (544 CX, $T(10^{-6})=1932$, depth 975, 12 wires); 22 rotations + 568 fixed T, so one
arbitrary-angle rotation costs about $(1932-568)/22 = 62$ T at $\varepsilon=10^{-6}$.

## Structure facts used below (checked numerically, not by the evaluator)

Scripts: `scratch/proposer/probe_twelve.py`, `probe_eta.py`, `probe_split.py` (`ctx` built through
`fenc.compress.tasks.get('twelve-hop').cases('full')[k].context(0.37)`; one thread, core 15).

1. **Codes.** The 80 valid codes are 16 fermion patterns $(x_0,x_1,y_0,y_1)$ times 5 link states: $q_j=0$ with
   $q_m=q_{mp}=0$ ($j=0$), or $q_j=1$ with $(q_m,q_{mp})=(m,m')$ ($j=\tfrac12$). The 48 don't-care codes are exactly
   $q_j=0$ with $(q_m,q_{mp})\neq(0,0)$. A hop $y_b\to x_a$ creates the link state $(m,m')=(a,b)$ from $j=0$, or
   takes some $j=\tfrac12$ state back to $j=0$.
2. **Components.** 38 states are isolated (no coupling). There are 12 three-state components and one six-state
   component. The total quark number $n=n_x+n_y$ is conserved: $n=0,4$ are inert; $n=1$ and $n=3$ each hold 4
   three-state components; $n=2$ holds 4 three-state components and the six-state one.
3. **Every component is a spin-1 $J_y$ chain.** Each three-state component is a chain $L_1 - C - L_2$ with
   $|h_{C L_i}| = \tfrac{1}{2\sqrt2}$, which is $\tfrac12 J_y$ of a spin 1 (eigenvalues $0,\pm\tfrac12$). The six-state
   component is $A - w - B$ with $w$ the normalised $(\pm1,\pm1,\pm1,\pm1)/2$ combination of its 4 middle states and
   couplings $\tfrac1{\sqrt2}$, which is $J_y$ of a spin 1 (eigenvalues $0,\pm1$). The other 3 middle combinations
   are dark (they have eigenvalue 0). So there are 12 "weak" chains and 1 "strong" chain, and the strong one has twice the angle.
4. **$\eta$ is a frame phase.** $h(\eta)=D\,h(+1)\,D^\dagger$ with $D=e^{i\varphi n_x}$, $\varphi=\arg\eta$, $n_x=x_0+x_1$
   (max error $4.3\times10^{-17}$ for all three cases). So the program builds one core for $\eta=+1$ and wraps it
   in `p(arg eta)` on wires 0 and 1 before and `p(-arg eta)` after. That adds 0 CX and no T for $\eta\in\{i,\pm1\}$ (they are $S$/$Z$ gates).
5. **Half-link factorisation.** Split $q_j$ into a left copy (with $x_0,x_1,q_m$) and a right copy (with
   $y_0,y_1,q_{mp}$). On valid$\to$valid entries the operator-Schmidt rank of $h$ across that cut is 4, with all four
   Schmidt values equal to $\sqrt2$. The four terms are $A_xA_y$, $B_xB_y$ and their adjoints ($A$ takes $j$ from 0 to
   $\tfrac12$, $B$ from $\tfrac12$ to 0). On physical states the cross terms $A_xB_y$ vanish (they would need
   $n_L\neq n_R$), so with the don't-care freedom $h=c\,(K_xK_y+\mathrm{h.c.})$ with $K=A+B$. Each end factor has
   singular values in the ratio $\sqrt2:1$ (0.8409, 0.5946, 0.5946).

Because $D$ takes care of $\eta$, all families below need only **one** core. Every frame is independent of $\theta$, and the
only gates that depend on the angle are one-qubit rotations, so the skeleton rule holds by construction.

---

## F1 `endframe-givens`: local Clebsch–Gordan frames at each link end, plus one pivot Givens rotation

**Idea.** By fact 5, $h$ is built from operators that each act on one link end: $(x_0,x_1,q_m,q_j)$ or
$(y_0,y_1,q_{mp},q_j)$. The bright partner of each chain centre is a Bell-type state of (quark colour, rishon colour) at one end, for example
$\sum_a |x_a, m=a\rangle/\sqrt2$, and the dark leaf state is the orthogonal combination. ("Rishon" means one of the two half-link
colour variables; here that is $q_m$ on the left and $q_{mp}$ on the right.) A Clifford frame on 3–4 qubits at each end
(CX + H, with `ch` used only where a sector has to be selected) makes these bright and dark states classical. A short classical relabel (CX, X, `rccx`
into one clean ancilla) then gives:

- a pivot bit $p$ whose flip is the hop;
- a flag $f$ that is 1 exactly on the 26 bright-pair states;
- a flag $g$ that marks the strong pair.

The core is a uniformly controlled $R_y$ on $p$ over $(f,g)$ with angles $\{0,\theta,2\theta\}$. Using the empty
slot $(f,g)=(0,1)$ as a don't-care, it needs 3–4 CX and 3–4 rotations. The frame is undone afterwards.
Copying $q_j$ to an ancilla and back costs 2 CX and keeps the two ends independent.

**Why it saves CX.** The seed spends most of its CX on indicator ladders (138 `rccx` according to report 002 §c.4; not
re-counted here). Here only one indicator survives, and the frames are local 4-qubit Clifford blocks. My estimate (not verified):
2 × (2 + 2 × ~8–12 end frames + ~6 relabel) + 4 ≈ **50–90 CX**.
**T cost.** 3–4 rotations (≈ 190–250 T) plus the fixed T of a few `ch`/`rccx` (2 and 4 T each). This is below the
seed's 1932 on both counts.
**Risk.** The $n=2$ chains pass through $n_x=0\to1\to2$, so an end frame needs two pivot levels there. If that costs
too much, use the F2 core on the $n=2$ sector only.

## F2 `spin1-diag`: spin-1 Clifford frame, so the core is four uncontrolled $R_z(\theta/2)$

**Idea.** Use fact 3 literally. A spin 1 made of two qubits $(a,b)$ has $J_y=\tfrac12(Y_a+Y_b)$ on the triplet, and
$e^{-i\theta J_y/2}=R_y(\theta/2)^{\otimes2}$. A $\theta$-independent unitary $W=Q\,M\,P$ consists of:

- a classical relabel $P$ that sends $L_1\to|r,00\rangle$, $C\to|r,01\rangle$, $L_2\to|r,11\rangle$ for each chain, with sign fixes by `z`/`cz`
  (the chains are trees, so signs can always be fixed this way);
- a uniform two-qubit Clifford $M$ that takes $|01\rangle$ to the triplet $T_0$;
- $Q=(SH)^{\otimes2}$, which turns $Y$ into $Z$.

$W$ diagonalises every chain, so $e^{-i\theta h}=W^\dagger e^{-i\theta\Lambda}W$ with $\Lambda=\tfrac14(Z_a+Z_b)$ on weak
chains. For the strong chain, $P$ also sets two more qubits $(c,d)$ equal to $(a,b)$, while every other state gets $c\neq d$; then
$\Lambda=\tfrac14(Z_a+Z_b+Z_c+Z_d)$. **The core has 0 CX and four $R_z(\theta/2)$.** Non-chain states must sit in a slot that
the core leaves fixed, which is one slot per label. A label count gives $13+28=41>32$, so one clean ancilla is needed (8–9 wires).
The 4-to-1 mixing of the six-state middles is a controlled $H\otimes H$ (2 `ch`, 2 CX) inside $W$.

**Why it saves CX.** All the CX sit in $P$ and $P^\dagger$. That is a reversible classical map on about 8 bits that only has to be right on the
80 codes, a don't-care-rich problem that suits a SAT or meet-in-the-middle search over `x/cx/ccx/rccx`, as was
done for the LSH transcoder. My estimate (not verified): 2 × (25–45) + ~10 ≈ **60–100 CX**.
**T cost.** Four rotations (≈ 250 T) plus the Toffoli T inside $P$.
**How it differs from F1.** There is no controlled rotation and no angle multiplexer; the price is a global classical relabel and one ancilla.

## F3 `fold-route`: conditional routing by symmetry folding onto canonical stars

**Idea.** Apply the principle "conditional routing" with physical symmetries instead of a search:

- Compute a sector flag ($n\ge3$ and/or $n=2$) into ancillas with `rccx`.
- Use it to control a particle–hole fold (X on $x_0,x_1,y_0,y_1$ with the matching link relabel and JW sign `cz`) that maps the
  $n=3$ components onto the $n=1$ ones.
- Apply controlled colour flips (the discrete $i\sigma_y$ of the two gauge SU(2)s: X on a colour bit and on $q_m$ or $q_{mp}$
  when $q_j=1$, which is a CX) to map the 4 stars of a sector onto 1 canonical star.

The core then holds only about 2–3 distinct small Givens blocks (canonical $n=1$ star, canonical $n=2$ star, strong
chain), each on fixed bits with 1–2 controls. All folds are undone at the end.

**Why it saves CX.** The fold layers are made of CX and `cz`, at most a few `rccx` each, and they replace 12 separately controlled
rotations by about 3. My estimate (not verified): **80–150 CX**.
**T cost.** About 3–6 rotations plus the `rccx` T.
**Note.** This is the fallback if no search finds F1's or F2's relabel cheaply. Each fold is a checkable
symmetry: I checked that $\eta$ enters as a conjugation (fact 4); the colour-flip and particle–hole maps still have to be checked with `--trial`.

## F4 `shared-indicators`: the seed's datapath with cached indicators (low risk)

**Idea.** Keep the seed's structure (per-component controlled rotations) but change three things:

- Compute each component indicator once into a clean ancilla register, with `rccx`, and order the components in a Gray code so that consecutive
  indicators differ in one control.
- Merge all 12 weak chains into one rotation through an OR-flag, since they share the same coupling (fact 3).
- Use the $\eta$-frame of fact 4 instead of any $\eta$-dependent logic.

**Why it saves CX.** It removes the repeated indicator ladders while leaving the core datapath unchanged. My estimate (not verified):
**200–320 CX**. **T cost.** It drops with the rotation count, from 22 rotations to about 4–8.
**Use.** A quick baseline that should be valid on the first attempt and gives a reference for F1–F3.

---

### Merged and rejected

- A Davoudi–Shaw–Stryker style SVD/eigenbasis with diagonal phases is the same datapath as F2 (its eigenframe is Clifford here), so it is merged into F2.
- The LSH-transcoder frame is one way to build F1's end frames, so it is merged into F1.
- A product formula over the A-type and B-type terms is rejected: the two terms do not commute on the $n=2$ chains, so a fixed-depth product would not be exact.
