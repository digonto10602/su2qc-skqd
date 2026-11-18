# Ideation: `lsh-transcoder` (encoding `lsh`)

Proposer, ideation mode, 2026-11-18.  Baseline (seed `r00-seed-000`): key (CX, T(1e-6), depth, wires) =
(29, 27, 33, 6): corner (8, 8, 20, 3), interior (21, 19, 33, 6).

## What the task is, in bit terms (read from `ctx` by a scratch program that raises its data)

The circuit has no angle. Each case is a reversible permutation that only has to be right on its care states.
A "care state" is an input code listed in `ctx.codes`; every other input pattern is a don't-care.
Bit w of a code is wire w.

- **Corner** (3 wires, 6 care inputs, don't-cares 3 and 5):
  0->0, 4->1, 2->2, 6->4, 1->3, 7->7.  The map is not affine (no CX-only circuit exists).
- **Interior** (6 wires, 13 care inputs).  Name the wires a=q0, b=q1, c=q2, d=q3, e=q4, f=q5.  On the care
  set the target is
  $a'=0,\ f'=0,\ b'=b\oplus a,\ c'=c\oplus a,\ d'=d\oplus(e\wedge\neg f),\ e'=f\wedge(e\vee d)$.
  Two output wires (q0, q5) are always 0, so the circuit must squeeze 6 bits of input into 4.
  Over GF(2) (arithmetic mod 2), $[1;X]$ has rank 7 and $[1;Y]$ has rank 5.  "Sector" structure: when
  $b=c=0$ the (f,e,d) part is linear (`d^=e; d^=f; e^=d; f^=e`); when exactly one of b, c is 1 the output
  is $d'=d$, $e'=f\wedge d$, so f must be erased.

## Facts established by scratch experiments

All in `scratch/proposer/ideation-lsh-transcoder/`, run with `taskset -c 15`, one thread, `ulimit -v 3000000`.

1. **Lower bounds in the "classical gate model".**  In this model X is free, CX costs 1, and a Toffoli with
   any control polarity costs 3, standing in for a 3-CX relative-phase Toffoli (`rccx`).
   - Corner: at least 7 (exhaustive Dijkstra, `search.py`).  One Toffoli is enough (`onetof.py`).
   - Interior, by Toffoli count: one Toffoli is impossible.  The linear part would have to be invertible,
     but the unique solution of $Y = MX\oplus uq\oplus c$ has a singular $M$ for all 32 candidate products
     (`onetof_check.py`).  Two Toffolis are impossible: an exhaustive meet-in-the-middle over generalised
     Toffoli steps, compared up to affine equivalence, found 3055 forward and 141 backward classes and no
     meet.  Three Toffolis are enough (`tofcount.py`, `tofcount3.py`).
   - Interior, by cost: no circuit of cost 11 or less exists (meet-in-the-middle, forward depth 6 and
     backward depth 7, complete up to 6+7-2 = 11; `mitm2.py`, `mitm_67.out`).  So the bound is 12 or more.
   - Together the bound is 7 + 12 = **19 CX** for any circuit built from X, CX and relative-phase Toffolis.
     The seed spends 29.
2. **Relative phases are free here.**  The phases that `rccx` leaves on care states can be cancelled exactly
   with S, Z and Sdg placed on wires between the macros.  These cost 0 CX and 0 T.  The solve is linear algebra
   mod 4 (`fix4.py`).  It worked for every circuit tried.
3. **A valid scratch circuit**: `scratch/proposer/ideation-lsh-transcoder/int17.py` (FAMILY `scratch`, not
   under `compress/programs/`).
   - Corner: 1 `rccx` + 4 CX + S fixes.
   - Interior: 3 `rccx` + 8 CX + S/Z fixes.  It was found by a Dijkstra search restricted to the 3-Toffoli
     key path, with at most 2 CX per inner linear block and a closing CX ball of depth 5 (`path3g.py`).
     It is not optimal.
   - `run_candidate --trial`: **valid, error 8.8e-16, key (24, 16, 33, 6)**.  Corner (7, 4, 15, 3),
     interior (17, 12, 33, 6).  Baseline is (29, 27, 33, 6).
4. **Arbitrary single-qubit gates with 3 CX cannot build the corner.**  BFGS instantiation found no solution
   in 150 skeletons with 4 random restarts each (`inst.py`).  This is evidence, not proof.  4 to 6 CX were not
   tested.

## Families (ranked)

### F1: exact care-set search, relative-phase Toffolis, Clifford phase repair  (rank 1, keep)
- **Idea.**  Search reversible circuits over the tuple of care-state values: X free, CX 1, polarity Toffoli
  3, compared up to X flips.  Fix the Toffoli count first (corner 1, interior 3, both proved minimal), then
  minimise the CX in the linear blocks between the Toffolis.  Make each Toffoli an `rccx` and cancel its
  relative phase with S, Z, Sdg (the mod-4 solve).  Only fix-ups that cost no T are accepted.
- **Datapath.**
  - Corner: `CX(0,1) CX(2,0) [X1 rccx(0,1->2) X1] CX(2,1) CX(2,0)` + 3 S/Sdg.
  - Interior: `L1 rccx L2 rccx L3 rccx L4`, with each linear block L at most a few CX.
- **Why it saves CX.**  The seed spends 4 Toffoli-class blocks plus a CS-type phase correction on the
  interior.  Three Toffolis are enough, and the phase repair is free.  Already measured: 29 -> 24 CX.  The
  model floor is 19, so 5 more CX may be available.  To close the gap: widen the inner-block budget to 3-4 CX,
  search from both ends, or keep a beam of the cheapest level-1 and level-2 states.
- **T.**  4 per `rccx`: 4 + 12 = 16 (seed 27).  No rotations, so T(eps) equals the fixed T count.
- **Risk.**  Low.  The full-mode lattice run was not done; it is the coordinator's job.

### F2: Hadamard-frame phase-polynomial fusion of neighbouring nonlinear steps  (rank 2, keep)
- **Idea.**  Write each Toffoli as $H_t\,e^{i\phi(x)}\,H_t$.  Here $\phi$ is a phase polynomial: a sum of
  multiples of $\pi/4$ on parities (XORs of wires).  Then re-synthesise each H-free region as one CX parity
  network, CX-optimal by exhaustive search.  Three savings:
  - A CX into the Toffoli's target, next to the Toffoli, becomes CZ in the H frame.  CZ is Clifford phases on
    $c$, $t$ and $c\oplus t$, which the `rccx` network already visits, so the CX is absorbed.
  - Two steps on the same target share one H pair.  Their common $t$-only terms combine, $T\cdot T=S$, which
    saves T as well.
  - Parity terms whose phase lands only on don't-care inputs are dropped.
- **Datapath.**  Take the F1 circuit as parent, find target-sharing and adjacent CX/Toffoli pairs, and
  re-synthesise each H-free region with an exhaustive parity-network search on at most 6 wires.  Check with
  `run_candidate`.
- **Why it saves CX.**  It is the only family here that can go **below the 19-CX classical floor**, because
  in the H frame a Toffoli no longer costs an indivisible 3.
- **T.**  At most F1's 16; each shared $t$ term turns two T into an S.
- **Risk.**  Medium.  Whether F1's circuits have the adjacency this needs is not yet checked.

### F3: numerical CX-skeleton instantiation on the care isometry, then angle snapping  (rank 3)
- **Idea.**  Fix a CX skeleton and put a general single-qubit gate (u3) in every slot.  Maximise
  $|\sum_k\langle out_k|U|in_k\rangle|/N$.  This gives one global phase on the care states, and the
  don't-cares are free.  Then snap the angles to multiples of $\pi/4$.
- **Datapath.**  Corner: enumerate 4- to 6-CX skeletons; a hit at 4-6 CX beats F1's 7.  Interior: start from
  the F1/F2 skeleton, delete one CX at a time, and re-instantiate.
- **Why it saves CX.**  It is not limited to permutation gadgets; for example `ch` costs 1 CX.
- **T.**  Only small if the angles snap; generic angles cost tens of T each at eps = 1e-6.  The CX-first key
  would still accept that trade.
- **Risk.**  High cost and uncertain return.  It is slow in pure numpy: about 3 s per skeleton.

### F4: ancilla-held sector flag (conditional routing)  (rank 4)
- **Idea.**  Compute the sector flag $p=b\vee c$ into a clean ancilla.  Use the unconditional linear map that
  is exact for $p=0$ (4 CX), and apply a p-controlled fix for the $p=1$ sector.  Uncompute $p$ from the
  outputs; the branch history is in $(c',b')$ and $(e',d')$.
- **Why it might save CX.**  Each predicate used more than once is computed only once.
- **T.**  Compute and uncompute cost 8 T, plus the fixes.
- **Risk.**  A hand estimate gives no gain over F1's 17 for the interior.  It costs +1 wire (wires is the
  last key).  Listed for completeness.

## Recommendation (keep two)
Keep **F1** and **F2**.
- F1 has a measured valid gain (29 -> 24 CX, 27 -> 16 T) and a proved Toffoli-count floor.  Its search can
  still reach the 19-CX model floor.
- F2 is the natural follow-on and uses F1's best circuit as parent.  It is the only route below 19 CX.
- F3 is a diagnostic (is 7 CX optimal for the corner?) rather than a datapath.  F4 is unlikely to beat F1.
