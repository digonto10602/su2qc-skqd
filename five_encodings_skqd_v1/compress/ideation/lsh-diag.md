# Ideation: `lsh-diag` (proposer, ideation mode, 2026-11-18)

Task: $e^{-i\theta(mM + \tfrac{g^2}{2}E)}$ on every code word of the LSH sectors $2B=0,2$; seed key
(504, 5220, 84, 36).  Only the spec, the seed program, its evaluation and research 002 §c.2/§c.4 were read.

## What I measured first (scratch only, `scratch/proposer/ideation-lsh-diag/`)

- `dump.py` / `dump3.py` simulate `ctx.baseline(theta=1e-4)` on every code word (sparse basis-state
  simulation) and print the unwrapped diagonal $H(s)$ (the seed's lowered circuit at small $\theta$, so
  $-\arg/\theta$ has no $2\pi$ ambiguity).  Outputs `dump.out` (2x2, 58 words), `dump3.out` (2x3, 1103 words).
- `an2.py`, `an3.py`, `an4.py` fit $H$ on the code words with multilinear polynomials in the data bits
  (least squares, residual tolerance $10^{-8}$) and minimise the number of nonzero terms over the null space
  of the fit (exact L0 search: the null space has dimension 3 at 2x3).
- The angle triples have the same ratio $g^2/m = 16/3$ at all three angles, so $H$ at angle 2 is exactly
  $H$ at angle 1 divided by 2: one fixed set of terms works for all angles; only the `rz` angles change.

Results (max residual $<10^{-13}$ in every "exact" case):

| case | $H$ linear in the bits on the code words? | smallest exact form | rotations |
|---|---|---|---|
| 2x2 | no (residual 1.64) | linear + **one** term $n_i n_o$ of any one site (each of the 4 sites works) | 8 |
| 2x3 | **yes** | $H = \text{const} + \sum_i c_i b_i$, $c_i\in 1.5\,\mathbb{Z}$ | 12 (of 24 wires) |
| 2x4 | not measured (trial mode has no 2x4; `--full` not run, per brief) | — | — |

So the whole diagonal is, on the code words, a sum of one-qubit $Z$ phases (2x3), plus one $Z_aZ_b$ term
(2x2).  A one-CX circuit cannot be diagonal and nontrivial on the code words, so 2 CX is the minimum at 2x2
when the linear fit fails; 0 CX is reached at 2x3.

**Feasibility check** `f1_proto.py` (scratch, `--trial`, exit 0):
`valid True reason ok error 4.296e-12 key (2, 1188, 4, 24)`; 2x2: 2 CX, $T(10^{-6})$ 436, depth 4;
2x3: 0 CX, $T$ 752, depth 1.  The trial-mode seed is (240, 2572, 76, 24).

## Families (ranked)

### F1 `codeword-linear` -- linear phase on the code words plus the fewest parity terms  (RECOMMENDED)

Idea: do not transcode at all.  On the physical patterns the diagonal is affine in the bits (2x3) or affine
plus one $n_i n_o$ product (2x2), using the don't-care freedom on non-code-words and the free global phase.
Datapath: one `rz(-theta*c_i)` per wire with $c_i \ne 0$; for each needed product $ab$ write
$ab = \tfrac12(a + b - a\oplus b)$ and emit `cx(a,b) rz(.) cx(a,b)` (2 CX each, the target's own linear
rotation placed so depth stays $\le 4$).  Coefficients are computed in `build` from `ctx`:
(1) unwrap $H$ by simulating `ctx.baseline(theta=1e-4)` on a rank-revealing subset of about $n+1$ code
words (not all 21777 at 2x4: the full simulation could approach the 75 s build timeout), then snap each
value with `ctx.amps` ($H(s) = -(\arg a_s + 2\pi k_s)/\theta$, $k_s$ the integer nearest to the estimate),
which removes the $10^{-12}$ error of the prototype; (2) least-squares fit with linear columns; if the
residual exceeds $10^{-8}$, add parity columns, trying the per-site $(n_i,n_o)$ pairs first, then all
pairs, greedily, until exact; (3) the exact L0 search over the null space to drop rotations;
(4) verify against `ctx.amps` on every code word before returning.  The term set depends only on $H/\theta$
and $g^2/m$, which is the same at all angles, so the skeleton is angle independent.
CX saving: 504 to about 2 (2x2: 2, 2x3: 0, 2x4: 0 if linear, else 2 per product).  T: one arbitrary
rotation per term, 8 + 12 + (about 16-20) rotations, i.e. projected $T \approx 2.2$-$2.4\times10^3$ against
5220; depth 4; wires 36 (no ancillas).
Risk: 2x4 is unmeasured.  If it needs products, the greedy parity search still gives a valid circuit at
2 CX per product.  Round 2: choose the CX pair (any of the 4 sites at 2x2) and its orientation to minimise
rotation count and depth; minimise rotations jointly over linear + parity columns.

### F2 `formula-polynomial` -- physics phase polynomial without the code-word fit

Idea: write $E=\sum_\ell j_\ell(j_\ell+1)$ with each link flux expressed in the site bits (loop bits plus
$n_o(1-n_i)$ / $n_i(1-n_o)$ type quark terms) and $M$ from $n_i,n_o$, expand into a $Z$-parity
polynomial of degree $\le 3$ per link and synthesise it with a parity (Gray-code) network on the data wires.
No transcoder, no ancillas.  It saves most of the seed's CX (each weight-$w$ parity costs about
$2(w-1)$ CX, shared along the network), but it ignores the don't-care reduction that makes F1 linear, so it
should land at tens of CX.  Same datapath as F1's fallback; keep only if F1 fails at 2x4 in a way the
greedy parity search does not fix.

### F3 `ancilla-indicator` -- compute link-flux indicators into clean ancillas

Idea: for each link whose energy is nonlinear in the bits (flux 2), compute the indicator into a clean
ancilla with `rccx` (3 CX), rotate the ancilla, uncompute (3 CX): 6 CX per indicator.  Only better than F1
if 2x4 needed products of weight $\ge 3$ that the parity form cannot express cheaply.  Dominated on the
measured cases.

### F4 `better-transcoder` -- keep the transcoder route, shrink the site maps

Idea: the seed is transcoder, spin-network diagonal (8/20/32 CX), transcoder back; research 002 §c.4
notes the site maps came from a meet-in-the-middle search and may not be optimal.  Even a much better
transcoder stays at hundreds of CX.  Dominated by F1 by two orders of magnitude; listed only as rejected.

## Recommendation

Keep **F1**.  It is already valid in trial mode at (2, 1188, 4, 24) against the seed's (240, 2572, 76, 24)
on the same cases, it is provably CX-minimal at 2x2 (2) and 2x3 (0), and its only open question (is the
2x4 diagonal also linear on the code words?) is handled inside the same datapath by the parity fallback.
F2-F4 are either F1's fallback (F2) or dominated (F3, F4).
