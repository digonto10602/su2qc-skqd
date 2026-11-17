# METHODS — five_encodings_skqd_v1 (three Kogut–Susskind encodings on the ladder)

Every numerical method and convention of this study, with equations and sources. Written by the planner on 2026-11-16 with `prompts/002-ks-encodings-ladder-detailed-plan.md`; derivations and prototype numbers are in `reports/research/001-ks-encodings-ladder.md` (cited as R001 §x). The package's conventions (`../src/skqd/su2.py`, `lattice.py`, `fermions.py`, `vertex.py`, `codec.py`, `codec_dedup.py`, `reference_sim.py`) and the vendored su2qc-encoding methods (`vendor/su2qc-encoding-0eb4b72/docs/METHODS*.md`, cited as V-METHODS, V-METHODS-spinnet, V-METHODS-lsh) apply unchanged; this file states only what the study adds or fixes. Numbers quoted as "prototype" are the planner's (R001); production numbers replace them as milestones close.

Jargon, once: *ladder* = open $2\times L_x$ lattice; *link* = edge carrying an SU(2) matrix; *flux* = link spin $j\in\{0,\tfrac12\}$; *vertex* = site; *2-/3-valent* = with two / three links; *label* = the package's name $b=(\{j_\ell\},\{n_x\},\{\iota_x\})$ of a physical basis state; *intertwiner* $\iota_x$ = which singlet at a vertex that has two; *sector* = fixed $2B=\sum_x(n_x-n^{\rm vac}_x)$; *codec* = map labels ↔ bit strings; *unit codec* (our label) = one bit string per label; *term* = one group $H_\gamma$ of the Hamiltonian; *coarse step* = $\prod_\gamma e^{-i\theta H_\gamma}$ with one angle; *local cover* (our label) = a set of basis states showing every local label of a term; *recoupling* (our label) = change of intertwiner basis at one vertex; *corner bit* = su2qc-encoding's qubit $[J_c=1]$; *sign gauge* = a diagonal $\pm1$ change of basis; *transcoder* = reversible circuit rewriting one bit code into another; *wrapper* (our label) = the gates around a vendored circuit that adapt it to the ladder; *CX* = CNOT; *rccx* = relative-phase Toffoli; *Ritz value* = lowest eigenvalue of $H$ in the sampled subspace.

## 1. Model, lattice, labels (package, unchanged)

Hamiltonian (`hamiltonian.py`; manual Step 3):
$$H=-\tfrac12\sum_{\ell=(x\to y)}\big[\eta_\ell\,\psi^\dagger_{x,i}U_{ij}(\ell)\psi_{y,j}+{\rm h.c.}\big]+m\sum_x(-1)^{x_1+x_2}n_x+\tfrac{g^2}{2}\sum_\ell j_\ell(j_\ell+1)-\tfrac{1}{2g^2}\sum_P\big(W_P+W_P^\dagger\big),$$
$W_P=\sum_{ijkl}U_{ij}(b)U_{jk}(r)U_{lk}(t)^\dagger U_{il}(l)^\dagger$, $j_{\max}=\tfrac12$. Geometry (`lattice.py`): sites $x=(x_1,x_2)$, index $2x_1+x_2$; links oriented $+x$, $+y$, listed by start site ($x$-link before $y$-link); $N_s=2L_x$, $N_\ell=3L_x-2$, $N_P=L_x-1$; $\eta=i$ on $x$-links, $(-1)^{x_1+x_2}$ of the start site on $y$-links; vertex ends in link-index order, role `out` (link starts here, index $m_L$) or `in` (ends here, $m_R$). Labels and sectors: `basis.enumerate_basis`; dimensions $38/20$, $677/426$, $12843/8934$ for $B=0/1$ at 2×2, 2×3, 2×4 (`data/references.json`).

**Term groups and order** (`krylov.term_groups`): $\gamma\in[{\rm diag},{\rm hop}_0,\dots,{\rm hop}_{N_\ell-1},{\rm plaq}_0,\dots]$ with $H_{\rm diag}=m\,M+\tfrac{g^2}{2}E$, $H_{{\rm hop}_\ell}$ the hopping term of link $\ell$, $H_{{\rm plaq}_P}=-\tfrac{1}{2g^2}(W_P+W_P^\dagger)$. Coarse step $S(\theta)=e^{-i\theta H_{\rm plaq_{last}}}\cdots e^{-i\theta H_{\rm hop_0}}e^{-i\theta H_{\rm diag}}$ (diag acts first) = `krylov.apply_groups`. Krylov time step $\Delta t=\pi/W$, $W=E_{\max}-E_0$ of the sector (`exact.SectorReference`). References (`krylov.references`): $B=0$: Dirac sea and one meson per link; $B=1$: one diquark per even site.

**Parameter points** (`fenc.params`): $(g^2,m)\in\{(4,0.75),(2,0.375)\}$ — the package's line $m=3g^2/16$ (`exact.mass_default`), the only one with stored references (R001 §g.1).

## 2. KS reference layer (`fenc.ks`) — M1

Wraps `skqd.exact.Model` read-only. Exact energies: dense `eigh` for sector dimension $\le4000$, ARPACK `eigsh` (`tol=1e-10`, lowest 6; `tol=1e-8` for $E_{\max}$) above — the package's routine. Second route at 2×2 (`skqd.fullspace.FullSpace`, gate E1): kernel of $\sum_{x,a}G_a(x)^2$ on the $5^4\cdot4^4$-dimensional un-gauge-fixed space has dimension 82 (sectors $2/20/38/20/2$), and the dressed states reproduce the term matrices. All three encodings represent **the same basis states** (the labels), so their exact energies are those of this layer by construction; what is tested per encoding is that codec and circuits realise these operators.

## 3. Qubit, simulator and circuit conventions

Qubit $k$ = bit $k$ of the basis integer (little-endian; `reference_sim`, Qiskit). Gates: Qiskit 2.5.2 definitions, `p(λ)=diag(1,e^{iλ})`, `rz(θ)=diag(e^{-iθ/2},e^{iθ/2})`, `ry(θ)=e^{-iθY/2}`; allowed in production circuits: the vendored logical basis and macros (V-METHODS §7: `cx,h,s,sdg,t,tdg,x,z,rz` and `p,ry,cz,cp,cry,crz,crx,ch,ccx,rccx,ccz,swap`), no `unitary` instruction, no native `mcx` with ≥3 controls, no measurement or reset. A **term circuit** is a `TermCircuit(circuit, qubits, n_anc, meta)`: `circuit` acts on $k+n_{\rm anc}$ wires; wire $i<k$ is the data qubit `qubits[i]` of the codec register; the remaining wires are ancillas, $|0\rangle$ before and after. Sparse multi-column state = `(keys int64, cols int64, amps complex128)`.

## 4. The 12-qubit (Paulo) encoding with quarks — `fenc.codecs` name `twelve`

Sources: Paulo's notes Eqs. 22–31 through V-METHODS §3.1–3.2 and `su2plaq/encodings/twelve.py`, `su2/algebra.py`; fermions `skqd/fermions.py`, `fullspace.py`; R001 §a.

- Register: link $\ell$ → $(3\ell,3\ell+1,3\ell+2)=(q_{m'},q_m,q_j)$; site $x$ → modes $3N_\ell+2x+i$, $i=0,1$. $N_q=3N_\ell+2N_s=20/33/46$.
- Link code (bits $q_jq_mq_{m'}$): $|0\rangle\,000$, $|{+}{+}\rangle\,111$, $|{+}{-}\rangle\,110$, $|{-}{+}\rangle\,101$, $|{-}{-}\rangle\,100$ in Paulo's labels $|m\,m'\rangle$ ($m$: start site, $m'$: end site); $001,010,011$ invalid.
- Basis relation: $|m\,m'\rangle_P=s(m)s(m')\,|\tfrac12,-m,-m'\rangle_{\rm package}$, $s(\pm)=\pm1$. Per index: package $m_{L/R}=-\tfrac12$ ↦ bit 1, sign $+1$; $m_{L/R}=+\tfrac12$ ↦ bit 0, sign $-1$.
- Fermions: bit of mode $(x,i)$ = occupation of colour $i$ ($i=0$: $Q^z=+\tfrac12$); package Fock index $c=2n_0+n_1$ (from the matrices `fermions.PSI`); JW order $\mu=2x+i$: $a_\mu=\prod_{\nu<\mu}Z_\nu\,\sigma^-_\mu$.
- Physical vector of label $b$: $|{\rm enc}(b)\rangle=\bigotimes_{\ell:j_\ell=\frac12}|1\rangle_{q_j(\ell)}\otimes\bigotimes_x|T^{(\iota_x)}_x\rangle$, $|T_x\rangle$ = the vertex tensor of `vertex.vertex_tensors` written on $q_m$ of the vertex's outgoing links, $q_{m'}$ of its incoming links and its two mode qubits with the signs above. Stored factor by factor (`encode` returns the expanded sparse vector).
- Qubit-level operators (reference for tests, `tests/acceptance/qubit_ops.py`): $\tilde U_{ab}|0\rangle=\tfrac{1}{\sqrt2}s(a)s(b)|\bar a\bar b\rangle$, $\tilde U_{ab}|ab\rangle=\tfrac1{\sqrt2}|0\rangle$ (Paulo Eq. 28); $H_{{\rm hop},\ell}=-\tfrac{\eta_\ell}{2}\sum_{ab}a^\dagger_{(x,a)}\tilde U_{ab}(\ell)a_{(y,b)}+{\rm h.c.}$; $G^z_x=\sum_{\rm out}(\text{bit }q_m-\tfrac12)j-\sum_{\rm in}(\text{bit }q_{m'}-\tfrac12)j+\tfrac12(n_0-n_1)$.
- Decoder: reject `code` (invalid link code), `sector`, `gauss` (the local pattern of some vertex is carried by no singlet tensor of its $(\text{flux},n)$); otherwise return **all labels with non-zero overlap** and the overlaps $\langle s|{\rm enc}(b)\rangle=\prod_xT_x^{(\iota_x)}(s_x)$ — the *overlap rule* (R001 §a.5): the SKQD subspace is the smallest span of labels containing the gauge projection of every measured string. Accepted strings of a sector: $\sum_{(j,n)}\prod_x\#\{\text{patterns of vertex }x\}$.
- Terms ($\theta$ = group angle): diag = `p(-θ m (-1)^{x_1+x_2})` on both mode qubits of $x$, `p(-3 g² θ/8)` on $q_j(\ell)$; plaquette = vendored `su2plaq.circuits.twelve.build_UB(β)`, $\beta=\theta/(2g^2)$, on the 12 link qubits (links $b,r,t,l$ → vendored links 0–3), exact on all 625 link codes (prototype $1.3\cdot10^{-14}$; 294 CX, 6 rotations, 312 fixed T, 22 ancillas); hopping $=P_{\rm between}\otimes K_\ell$ with $e^{-i\theta PK}=C\,e^{-i\theta K}\,C$, $C=\prod_{q\in\rm between}{\rm CZ}(q,x_0){\rm CZ}(q,x_1)$ (valid because $(-1)^{n_x}K(-1)^{n_x}=-K$), and $e^{-i\theta K}$ on the 7 local qubits exact on the 80 valid local codes — construction (i) block synthesis (`skqd.circuits_ir.structured_term_gates` on the 80 codes; prototype 1158 CX) or (ii) singlet-frame pair rotations (R001 §a.6; plan step 3.6). $K$ has spectrum $\{0,\pm\tfrac12,\pm1\}$, 12 three-state and one six-state component.
- Reference preparation: X gates; per two-component vertex singlet one $R_y$ and CX.
- Compressed plaquette (M4): archive entry `r05-F4-005` (`compress/programs/twelve/F4/005-sched-heads-under-electric.py`), called with $(\alpha,\beta)=(0,\theta/2g^2)$: outer-blind, exact on all 625 codes, 111 CX, 9 rotations, 104 fixed T, 4 ancillas (prototype). `r05-F2-005` reads $t_0=j(o_0)\oplus j(o_1)$, $t_2=j(o_4)\oplus j(o_5)$; on the ladder these are $j_{\rm third}\oplus n_{x,0}\oplus n_{x,1}$ at corners $c_{00}$, $c_{11}$ (Gauss-law parity) — valid only with this rewiring.

## 5. The spin-network encoding — name `spinnet`

Sources: V-METHODS §5, V-METHODS-spinnet §1–§4; `skqd/codec_dedup.py`; R001 §b.

- Codec = `skqd.codec_dedup.DedupCodec` unchanged: link bit $\ell$ at qubit $\ell$, vertex bit of site $s$ at $N_\ell+s$ ($n/2$; 0 or flag; $\iota$). $N_q=N_\ell+N_s=8/13/18$. Basis = labels.
- Diagonal and hopping terms: the package's circuits for this codec (`CircuitFactory(model, g2, m, codec=DedupCodec)`: `_diag_gates_dedup`, `hop_gates` = exact block synthesis; one-qubit `unitary` IR gates rewritten as $R_zR_yR_z$).
- Plaquette (general and compressed): the vendored circuit $U_B^{\rm su2qc}(\beta')=e^{-i\beta'K_{\rm su2qc}}$ on (link bits $b,r,t,l$; corner qubits $c_{00},c_{10},c_{11},c_{01}$), wrapped:
$$e^{-i\theta H_{{\rm plaq}_P}}=V_P^\dagger\,U_B^{\rm su2qc}\!\big(-\tfrac{\theta}{2g^2}\big)\,V_P,\qquad V_P=D_P\cdot B_P\cdot\prod_{s\in P,\ 3\text{-valent}}R_s .$$
  1. $R_s$ (recoupling): on the vertex bit of $s$, controlled on its three link bits being 1, the matrix $r_s^{\mathsf T}$; columns of $r_s$ = eigenvectors ($J_{ab}=0$, $J_{ab}=1$) of $(\vec G_a+\vec G_b)^2$ on the span of the two vertex tensors, $a,b$ = the plaquette's link ends at $s$; $r_s=\mathbb 1$ (up to the sign below) when $a,b$ are the first two ends. Prototype: $\pm60°$ rotations.
  2. $B_P$ (corner bits): ancilla $\leftarrow a\wedge b\wedge c\wedge v$ at each 3-valent corner (after $R_s$); a fresh $|0\rangle$ at each 2-valent corner.
  3. $D_P$ (sign gauge): choose the signs of the $J_{ab}=0$ columns ($2^{\#}$ candidates) such that $\operatorname{sign}k_{\rm ladder}(y)\cdot\operatorname{sign}k_{\rm su2qc}(y)=(-1)^{c_0\oplus\bigoplus_{q\in\Lambda}y_q}$ is affine (Gaussian elimination over $\mathbb F_2$ on the bright states; $k_{\rm su2qc}=-2,+1,-\tfrac12$ for $n_w=0,2,4$ corners of unequal flux); then $D_P=Z_b^{c_0}\prod_{q\in\Lambda}{\rm CZ}(b,q)$ ($q=b$: $Z_b$). The solver must fail loudly if no choice is affine or if $|k|\ne2^{1-n_w/2}$.
  Prototype (R001 §b.3): exact to $1.1\cdot10^{-14}$ on all states; CX 58 / 128 / 198 (general) and 35 / 105 / 175 (compressed `r02-F1-002`, called with $\alpha=0$) for 0 / 2 / 4 three-valent corners.
- In the package's basis without $R_s$ the plaquette is **not** a matching beyond 2×2 (up to 8 partners at 2×4).

## 6. The loop–string–hadron encoding with quarks — name `lsh`

Sources: Raychowdhury–Stryker arXiv:1912.06133 Eqs. (45)–(48), (53), Sec. V; V-METHODS-lsh L2–L8; R001 §c.

- 2-valent vertex (ends $e_1<e_2$): matter site $(n_l,n_i,n_o)$, 3 qubits; $N_L=n_l+n_o(1-n_i)=2j_{e_1}$, $N_R=n_l+n_i(1-n_o)=2j_{e_2}$, $n=n_i+n_o$.
- 3-valent vertex (ends $e_1<e_2<e_3$): gluonic site $(\ell_{12},\ell_{2v},\ell_{v1})$ with $N_1=\ell_{v1}+\ell_{12}=2j_{e_1}$, $N_2=\ell_{12}+\ell_{2v}=2j_{e_2}$, $N_v=\ell_{2v}+\ell_{v1}$; matter site $(n_l,n_i,n_o)$ with $N_L=N_v$, $N_R=2j_{e_3}$; 6 qubits; $\iota=[N_v=2]$.
- Orientation convention: a matter site is the 1D site of a path arriving through its second leg and leaving through its first leg; RS20's $N_L$ (Eq. 48b) is therefore the flux of the first leg ($e_1$; the virtual link at a 3-valent vertex) and $N_R$ (Eq. 48c) that of the second leg ($e_2$; $e_3$). (The opposite orientation is $n_i\leftrightarrow n_o$.)
- Register: sites in index order, bits in the orders above. $N_q=12+6(N_s-4)=12/24/36$.
- Validity = `site` ($N_L,N_R\le1$ at corners; $N_1,N_2,N_R\le1$ at interior sites) + `agl_virtual` ($N_v=N_L$) + `agl_link` (both ends of each physical link agree) + `sector` + `unknown`. The valid codes are exactly the labels (prototype: exhaustive at 2×2, 2×3).
- Hamiltonian = the package's term matrices in this bit code (the LSH states are the labels). RS20's operator formulas are not used and not re-derived for the 3-valent case.
- Circuits: $T^\dagger\,C_{\rm spinnet}\,T$ with a phase-free reversible transcoder $T$: valid LSH code ↦ (spin-network code on $N_\ell+N_s$ wires, 0 on the others); in a step $T$ is applied once at each end. No compressed LSH circuit exists in su2qc-encoding.

## 7. Angle map (R001 §d)

Group angle $\theta$ ↦ $\alpha=\tfrac{g^2}{2}\theta$ (electric; here part of the diagonal group), $\beta=\tfrac{\theta}{2g^2}$ (magnetic; Paulo's normalisation would give $\theta/g^2$). `twelve`: $U_B(+\beta)$. `spinnet`, `lsh`: $U_B(-\beta)$ inside $D_P$ (the sign is the basis-sign convention of V-METHODS-spinnet §2). Archive *step* programs are called with $\alpha=0$.

## 8. Verification (R001 §f)

- Engine: vendored `su2plaq.evaluate.sparse_sim.run_batch` (batched sparse simulation, ≤62 wires, certified pruning bound `dropped_l2`) applied to the **local** circuit for every distinct local input; spectator bits untouched; outputs with a dirty ancilla removed and their norm added to the error together with the pruning bound (`tests/acceptance/conftest.py::apply_term_circuit`; production twin `fenc.sim`).
- Columns: local cover of the term (one basis state per distinct local label: flux, $n$, $\iota$ of the touched vertices, JW parity of the sites between), in the sectors $2B=0,2$.
- Error of a term: $\varepsilon=\max_b\big(\|U_{\rm circ}|{\rm enc}(b)\rangle-e^{i\varphi}\sum_{b'}[e^{-i\theta H_\gamma}]_{b'b}|{\rm enc}(b')\rangle\|_2+\text{removed norm}\big)$, one $\varphi$ per circuit; reference columns by `scipy.sparse.linalg.expm_multiply`. Step: the same with the term list applied in order and `krylov.apply_groups` as reference.
- Tolerances: $10^{-10}$ for every exact-angle circuit and every exact reference comparison (plan §7); synthesised (Clifford+T) circuits, if any are verified: $N_{\rm rot}\varepsilon_{\rm synth}+10^{-9}$ (V-METHODS §6).

## 9. Gate counts

- Logical counts: vendored level-0 lowering `su2plaq.metrics.logical.logical_metrics` (CX, depth, $N_{\rm rot}$ = `rz` not a multiple of $\pi/4$, $T_{\rm fixed}$); macro gates are counted lowered (rccx 3 CX / 4 T, ccx 6 / 7, cry 2 CX / 2 rotations, cz 1 CX), never from raw `count_ops`.
- $T(\varepsilon)=T_{\rm fixed}+\sum_rT_r(\varepsilon)$ with pygridsynth per rotation (`su2plaq.metrics.cliffordt.t_table`; Ross–Selinger arXiv:1403.2975), $\varepsilon=10^{-6}$ quoted.
- CZ all-to-all as gate S2: `transpile(basis_gates=["rz","sx","x","cz"], optimization_level=3, seed_transpiler∈{7,8,9})`, no coupling map; mean and spread over the seeds; depth and two-qubit depth of the same output.
- Rows: per term and per step, per encoding and lattice, variants `general` (su2qc general plaquette), `compressed` (su2qc archive plaquette), and for the spin network the package's own synthesis as baseline (`data/enc_compare`, `validation/ENC_compare.json`).

## 10. Decoder statistics (`fenc.decoder_stats`)

For a sector: accepted strings $\mathcal A$ (unit codecs: the codewords; `twelve`: the support strings); random acceptance $a=|\mathcal A|/2^{N_q}$; single-flip detection = fraction of pairs $(s\in\mathcal A,\ q)$ whose flipped string is rejected, with the reasons counted. Exhaustive at 2×2 and 2×3; at 2×4 a seeded sample (strings drawn as: uniform label of the sector, then a string with its Born probability), sample size and seed recorded.

## 11. SKQD protocol (R001 §g) — M5

States $|\psi_{r,k}\rangle=S(k\Delta t)|b_r\rangle$, $r$ over `krylov.references`, $k=1..4$ (label basis, `krylov.coarse_states`; equal to the circuits' output by M3). Sampling, noiseless: unit codecs — multinomial over labels with $|\psi_b|^2$, `encode`, `decode`; `twelve` — class $C=(\{j\},\{n\})$ with $w_C=\sum_{b\in C}|\psi_b|^2$, then string $s\in C$ with $|A(s)|^2/w_C$, $A(s)=\sum_\iota\psi_{(C,\iota)}\prod_xT^{(\iota_x)}_x(s_x)$, then the overlap rule. Subspace $B$ = decoded labels ∪ references; $E_R$, residual $r_H=\|(H-E_R)\psi_R\|$, Weinstein interval $[E_R-r_H,E_R]$ and recall of the 99.9 % support by `skqd.skqd.ritz / certify / support_metrics`. Grid: shots per circuit $\{10,30,100,300,10^3,3\cdot10^3,10^4\}$, seeds $20261116..20261120$. Identities to hold: $E_R\ge E_0-10^{-10}$; `spinnet` and `lsh` give identical $B$ for identical seeds.

## 12. Provenance

Every results JSON under `results/` carries git commit (+dirty flag), package versions, parameters, seeds, machine, wall time and the command; reports are rendered from JSON only.

## 13. Sources

arXiv:1912.06133 (PRD 101, 114502), arXiv:1812.07554, arXiv:2503.20828, arXiv:2212.14030, arXiv:2304.02527, arXiv:1306.3991, arXiv:1508.03273, arXiv:1403.2975, arXiv:2610.22367 (as cited by plan 001); Paulo's notes through the vendored project; SU2QC Project 2 manual rev. 2; the package and vendored files named above.
