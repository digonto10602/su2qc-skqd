# Audit 002 — M2 gate (codecs and decoder strength)

- Date: 2026-11-17
- Git HEAD at writing: `123f1d32` (main tree; moved during the audit). **Audited range:** `fenc-milestone-1` (`84bba771`) `..26c8aef0`, restricted to `src/`, `scripts/`, `results/decoder/`, `tests/unit/`. The codec and decoder sources (`src/fenc/codecs/*.py`, `src/fenc/decoder_stats.py`) are byte-identical in the working tree and at `26c8aef0` (`git diff 26c8aef0 -- …` empty), so the live checks below exercise the audited code. Steps 2.1–2.3 (spinnet, LSH, twelve `encode`) were committed before the tag but belong to M2 and were reviewed too.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` (§2, §3.1, §4.2, §5 M2, §7 T4–T6, §8); conventions `docs/METHODS.md` §4, §6, §10, §12; research `reports/research/001-ks-encodings-ladder.md` §a, §c.
- Related: tester `reports/tests/003, 004, 006, 007, 008, 010` (010 = M2 full gate PASS); previous audit `reports/audits/001-m1-gate.md`.
- Raw numbers of this audit: `scratch/auditor/a002_twelve_checks.py` → `a002_twelve_checks.json`; `scratch/auditor/a002_unit_2x4_exhaustive.py` → `a002_unit_2x4_exhaustive.json` (env `coding`, `taskset -c 9-17`, one thread, `FENC_SRC` unset).

## 1. What was checked and how

Read: the four codecs, `decoder_stats.py`, `scripts/m2_decoder.py`, the nine `results/decoder/*.json`, the locked `tests/acceptance/m2/test_codecs.py` and `tests/acceptance/qubit_ops.py`, the unit-test diff, and the package files the 12-qubit codec relies on (`skqd/su2.py::spin_matrices`, `skqd/fermions.py`, `skqd/vertex.py`, `skqd/hamiltonian.py::HamiltonianBuilder.tensor/local_label`). Orientation by `graphify query`.

Independent runs (all at seed-fixed inputs):

| id | check | result |
|---|---|---|
| A1 | locked T1 relation $O^{\rm qubit}_\gamma\lvert{\rm enc}(b)\rangle=\sum_{b'}(O_\gamma)_{b'b}\lvert{\rm enc}(b')\rangle$ (every hopping and plaquette term, `qubit_ops` reference) on **all 1103** states of $2B\in\{0,2\}$ at 2×3 (locked test: 150) | max error $1.78\cdot10^{-15}$, $\max\lvert G^z\rvert=0$ exactly (5.9 s) |
| A2 | same on 300 states at 2×4 (seed 20261118; locked slow test: 40) | max error $1.88\cdot10^{-15}$, $G^z=0$ (6.7 s) |
| B | coverage of the **locked** T1 column samples: (vertex, local label) pairs visited by a column or one of its term neighbours | 2×3: 50/50; 2×4: 76/76 (all corner and interior local labels) |
| C1 | negative control: sign of one interior local label, $((1,1,1),n{=}1,\iota{=}1)$ at site 2, flipped | T1 error 3.46 (caught, $O(1)$) |
| C2 | negative control: $q_m\leftrightarrow q_{m'}$ swapped on link 0 | T1 error 2.00, $\max\lvert G^z\rvert=1$ (caught) |
| D | overlap rule vs explicit gauge projection: for 400 random strings $s$ of random classes at 2×3, ${\rm supp}\,P_{\rm phys}\lvert s\rangle=\{b:\langle{\rm enc}(b)\vert s\rangle\ne0\}$ computed from `encode` columns vs `decode(s)` indices and overlaps | 0 mismatches (33 strings decode to more than one label) |
| E | static charges in `ks.model(L)` | none at 2×2, 2×3, 2×4 |
| F | exhaustive single-flip detection of the unit codecs at 2×4 (all codewords × all qubits) vs the committed 2000-string sample, string-level bootstrap SE (2000 resamples) | spinnet $B{=}0$: exact 0.804096 vs sample $0.8050\pm0.0021$; $B{=}1$: exact 0.861752 vs $0.8642\pm0.0018$ (deviations $0.4\sigma$, $1.3\sigma$); LSH 1.000000 both (exact = sample) |

## 2. Checklist

| item | verdict | where |
|---|---|---|
| Link code and Paulo sign map: package $m=-\tfrac12\mapsto$ bit 1, sign $+1$; $m=+\tfrac12\mapsto$ bit 0, sign $-1$; out end → $q_m=3\ell+1$, in end → $q_{m'}=3\ell$; $q_j=3\ell+2$ | OK | `src/fenc/codecs/twelve.py:70-76`; package basis order $m=+\tfrac12,-\tfrac12$ (`skqd/su2.py:44-47`), so `mi==1` ⇔ $m=-\tfrac12$ is right |
| Fock index $c=2n_0+n_1$; mode 0 ($Q^z=+\tfrac12$) at $3N_\ell+2x$ | OK | `twelve.py:77-81`; `fermions.PSI=[kron(A1,I2), kron(P1,A1)]` gives $c=2n_0+n_1$ (`skqd/fermions.py:27`) |
| JW order $\mu=2x+i$, link qubits outside the string | OK | `tests/acceptance/qubit_ops.py:27-42` (reference); confirmed by A1/A2 |
| Vertex tensors and their signs | OK — inherited verbatim from `vertex.vertex_tensors` (iota = fusion-tree label, sign = largest component positive); the codec makes no per-vertex sign choice of its own | `twelve.py:66`, `skqd/vertex.py:84-106` |
| Is T1 strong enough to pin signs per vertex? | OK | T1 is invariant only under $\lvert{\rm enc}(b)\rangle\to\varepsilon_b\lvert{\rm enc}(b)\rangle$ with $\varepsilon_b=\varepsilon_{b'}$ whenever some term has $(O_\gamma)_{b'b}\ne0$, i.e. a sign constant on each connected component of the term graph — a per-sector global sign, physically void. A wrong sign at one vertex label is caught at $O(1)$ (C1). A uniform swap of the end-sign rule multiplies each label by $(-1)^{\#\text{flux ends}}=(-1)^{2\#\text{flux links}}=1$, so the map is fixed exactly up to an identity. The locked samples cover every local label (B), and the full 2×3 run (A1) leaves no room |
| `encode` produces the package's states (norm, orthonormality, $G^z=0$, diagonal terms) | OK | locked T1/T2 + A1/A2 |
| Overlap rule = smallest span of labels containing $P_{\rm phys}\lvert s\rangle$ | OK | `twelve.py:141-168`. Since the $\lvert{\rm enc}(b)\rangle$ are an orthonormal basis of the physical space on valid link codes, $P_{\rm phys}\lvert s\rangle=\sum_b\langle{\rm enc}(b)\vert s\rangle\lvert{\rm enc}(b)\rangle$ and its smallest coordinate span is $\{b:\langle{\rm enc}(b)\vert s\rangle\ne0\}$; overlaps are products of per-vertex entries above $10^{-14}$, so no product can cancel to zero. Matches R001 §a.5 rule 1; checked by D |
| Decoder priority code > sector > gauss identical in `decode` and `classify` | OK | `twelve.py:145-161` vs `220-224` |
| `support_count` = accepted strings | OK | an accepted string has a carried pattern at every vertex, hence a singlet at every vertex, hence its $(j,n)$ is a class of the basis; classes are disjoint and the strings of a class are the product of the per-vertex pattern unions (`twelve.py:231-248`). Locked T4 checks it with an independent count |
| Single-flip detection $=1$ for `twelve` (T6) | OK, and provable | a flipped $q_m$/$q_{m'}$ bit changes $G^z_x$ by $\pm1$ or makes code 001/010/011; a flipped $q_j$ bit makes an invalid code or changes the number of half-integer constituents at both end vertices (no singlet); a flipped mode bit changes $2B$ by $\pm1$ (and the constituent parity) |
| LSH quantum numbers (RS20 Eqs. 45–48 as transcribed in R001 §c.1) on corners and interior sites | OK | `src/fenc/codecs/lsh.py:35-44, 88-104, 120-135`. Hand check of all cases: corner 6 codes, interior 13 = the singlets. $N_L=n_l+n_o(1-n_i)$, $N_R=n_l+n_i(1-n_o)$; $(n_l,n_i,n_o)=(1,0,1)$ gives $N_L=2,N_R=1$ |
| LSH $\iota=[N_v=2]$ ⇔ package $J_{12}$ | OK | `skqd/vertex.py:16-18, 85-97`: label operator $C_2+7C_3$, $C_3=\tfrac34$ constant on the singlet space, so ascending `eigh` puts $\iota=0\leftrightarrow J_{12}=0$, and the ends are in link-index order = $e_1<e_2<e_3$ |
| Virtual-link Abelian Gauss law $N_v=N_L$; physical-link law via flux agreement of both ends | OK | `lsh.py:133-142, 174-184` |
| 12/24/36 vs 12/22/32 changes physics? | OK (no) | both registers are bijective with the same labels and the Hamiltonian is the package's matrix in that code; energies and circuits ($T^\dagger C_{\rm spinnet}T$) are unaffected. Only the decoder statistics depend on the register (the solved variant drops one bit and one check per interior vertex, so $a$ grows by $2^{N_s-4}$) — see note N3 |
| Orientation of the LSH matter site ($n_i\leftrightarrow n_o$) | OK | a qubit relabelling; changes no count, no statistic, no energy |
| Decoder statistics definitions (METHODS §10) | OK with note N2 | `src/fenc/decoder_stats.py:22-94`; twelve = flips of every support string, $a=\lvert\mathcal A\rvert/2^{N_q}$ exact |
| Normalisation; real overlaps | OK | T1/T2, A1/A2 |
| Precision (float64 / complex128 throughout) | OK | `twelve.py:84,103`; no float32 path |
| Randomness: seeds fixed and recorded | OK | seed 20261116 in every JSON; the same seed draws the same 2000 labels for spinnet, LSH and twelve at 2×4 (the label draw precedes the Born draw), so the three rows are paired |
| Statistics have error bars | ISSUE (N2) | 2×4 sampled fractions carry none |
| Tests exercise the production path; tolerances justified; no hard-coded answers in `src` | OK | T1 uses `codec.encode` against the independent `qubit_ops`; T3's reference is built from `encode` (same `_vertex_vector` as the decoder), so T3 alone tests decode-vs-encode consistency, but `encode` is pinned independently by T1, so the chain is closed; T4 uses an independent count from `vertex_tensors`; D1 uses gate ENC_compare golden values. No expected number in `src` (only `_TOL`, `CHUNK`) |
| Unit-test diff | OK | `tests/unit/test_skeleton.py` loses five stub assertions (`NotImplementedError`) for functions now implemented; no physics test weakened |
| Static-charge robustness | ISSUE (N4) | `twelve.py:119-123` vs `:66` |
| Provenance: commit, parameters, seed | ISSUE (N1, known) | `results/decoder/*.json` |
| Time-evolution sign / Trotter order | N/A | no evolution in M2 |
| Truncation $j_{\max}$ | N/A | fixed $\tfrac12$ by the package; no new cut-off |

## 3. Issues (none blocking)

**N1 — provenance of `results/decoder/*.json` (NON-BLOCKING, known open item).** All nine committed files carry `git_commit: 8645db6b` with `git_dirty_study: true`: that commit **precedes** the twelve decoder and `decoder_stats` (both enter at `26c8aef0`), so the files trace to an uncommitted tree, not to a commit. On top of that, the dirty flag is computed per output file (`scripts/m2_decoder.py:42-45`), the queued step-2.6 fix. Tester 010 regenerated the files from a clean `26c8aef0` worktree and found every non-provenance leaf identical, so the numbers are right; only their trace is missing. Fix: after step 2.6 is committed, regenerate on a clean tree and commit before tagging `fenc-milestone-2`. Also drop the `eigensolver` boilerplate from the decoder files (no eigensolver is used there) or mark it "not used".

**N2 — sampled 2×4 decoder statistics have no error bars and do not need to be sampled (NON-BLOCKING).** METHODS §10 and plan step 2.5 prescribe 2000 strings per sector at 2×4, and `decoder_stats.single_flip` reports the fraction with no uncertainty. For the unit codecs the exhaustive count costs seconds (F: 231 174 and 160 812 flips for spinnet; 462 348 and 321 624 for LSH). The sample is statistically consistent with the exact value, but the M6 table would quote, for example, 0.805 against an exact 0.804096 with no stated error. Two further points:
- **Twelve weighting.** The exhaustive twelve rows weight every support string equally, while the sampled 2×4 rows weight by uniform label × Born probability. The total fraction is 1 either way, but the `detected_by` splits (e.g. `code` 22.7 % at 2×2 vs 28.3 % at 2×4) are not comparable across lattice sizes.
- **Detection depends on the sector target.** Every row decodes with `target_twoB` given. For spinnet the `sector` check makes 47–56 % of all rejections at 2×4, so its detection without sector knowledge is much lower. Twelve and LSH stay at 1 without it (by the arguments in §2).

Suggested fix, through the planner (it touches METHODS §10 and a locked test's sample mode): either run all unit codecs exhaustively at 2×4 (and optionally twelve too: about $2.1\cdot10^8$ flips through vectorised `classify`, which tester 007 ran at $5.3\cdot10^7$), or add a string-level bootstrap standard error and the phrase "with replacement" to the JSON. State in M6 that the reason splits are not comparable across weighting modes, and that detection is measured with sector knowledge.

**N3 — LSH decoder strength is register-specific (NON-BLOCKING, reporting).** $a$ and the detection split for `lsh` belong to the unsolved 12/24/36 register (virtual law kept as a check). The solved 12/22/32 variant would have $a$ larger by a factor of 4 at 2×3 and 16 at 2×4 (one bit fewer per interior vertex). The physics is unchanged. M6 should name the register next to every LSH decoder number, as R001 §c.2 does.

**N4 — the static-charge path is inconsistent inside `TwelveCodec` (NON-BLOCKING, latent).** `_vertex_vector` takes tensors from `builder.tensor`, which appends a static index when `lat.is_static(s)` (`skqd/hamiltonian.py`, `tensor`), and then reads `idx[-1]` as the Fock index (`twelve.py:77`). Meanwhile `_patterns` calls `vertex_tensors(sig, n, False)` (`twelve.py:123`). On a lattice with static charges the codec would silently read the static spin as the Fock index. This study has no static sites (E: none at 2×2, 2×3, 2×4), so no result is affected. Fix: `if lat.static_sites: raise NotImplementedError(...)` in `TwelveCodec.__init__` (and likewise in `LshCodec`).

## 4. What the result means

The 12-qubit codec realises the package's physical states exactly, which settles the main convention question. The Paulo sign map, the out/in qubit assignment, the Fock index $c=2n_0+n_1$ and the JW order make every hopping and plaquette term intertwine to $\le1.9\cdot10^{-15}$. That holds on every state at 2×3 and on a sample 7.5 times the locked one at 2×4. The only freedom left is a per-sector global sign, which has no physical effect, and a single wrong vertex sign or swapped end bit is caught at $O(1)$. The overlap-rule decoder returns exactly the support of the gauge projection of the measured string, which is what the SKQD subspace needs. The LSH register matches the RS20 numbers as transcribed and the package's $J_{12}$ intertwiner. The decoder-strength numbers are correctly defined and reproducible. Their only defects are the missing commit trace (N1, already queued) and the missing uncertainty on the 2×4 sampled rows (N2).

**Limitation of this audit:** I could not open arXiv:1912.06133 here. The LSH check is against the equations as transcribed in R001 §c.1 and METHODS §6. The one convention that transcription could get wrong, the orientation $n_i\leftrightarrow n_o$, changes no number in this study.

VERDICT: PASS WITH NOTES
