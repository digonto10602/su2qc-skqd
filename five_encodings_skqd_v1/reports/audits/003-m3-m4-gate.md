# Audit 003 — M3 + M4 gate (general and compressed circuits of the three Kogut–Susskind encodings)

- Date: 2026-11-17
- Commit audited: `e97810c0` (range `fenc-milestone-2..e97810c0`, restricted to `five_encodings_skqd_v1/`, `scratch/` excluded). Master HEAD at writing: `9466a492` (later commits are M5 and outside this audit).
- Plans in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` (M3), `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (M3 remainder, M4). Methods: `docs/METHODS.md` §3–§9, §12.
- Related: tester reports `reports/tests/009`–`019` (M3 steps), `021`–`027` (M4 steps), `029` (M3+M4 gate, mode `full`, PASS with a provenance exception); previous audits `reports/audits/001-m1-gate.md`, `002-m2-gate.md`.
- Auditor's own runs: a clean export of `e97810c0` (`git archive`) in the session scratchpad, environment `coding`, `taskset -c 9-14`, one thread, `FENC_SRC` unset, each job below 8 GB. The two scripts whose numbers carry findings are reproduced in the appendix so that the numbers stay traceable after the scratchpad is cleared.

## Verdict: PASS WITH NOTES

There are no blocking issues. The physics checks hold: every term circuit and every step circuit matches $e^{-i\theta H_\gamma}$ (and the coarse step) at the $10^{-13}$ level, **with the global phase as well**, and the conventions (angle signs, $\beta=\theta/2g^2$, Jordan–Wigner, transcoder placement, Gauss-law rewiring) are right. There are seven notes. Two must be handled before later gates:

- N2 (the dirty provenance flags) before M6: its done-check requires `git_dirty_study: false` everywhere.
- N3 (the unseeded $\Delta t$) before M5 production runs.

## 1. What was checked and how

Read: `src/fenc/terms/{__init__,archive,twelve,spinnet,spinnet_wrap,lsh}.py`, the docstring and local problem of `twelve_hop_structured.py`, `sim.py`, `verify.py`, `counts.py`, `timed_cz.py`, `params.py`, `provenance.py`, `ks.py` (reference and $\Delta t$ path), `scripts/m3_counts.py`, `scripts/m4_counts.py`, the 40 JSON files under `results/counts|verify` (general and compressed, plus `table_variants.json` and the `r05-F2-005` verdicts), the locked `tests/acceptance/m4/test_compressed.py` (structure, caps, production entry points), and the package routines they rely on (`skqd.exact.sector_reference`, `skqd.fermions.PSI/PARITY` usage). I oriented myself with `graphify query`.

Independent runs:

| id | check | result |
|---|---|---|
| A1 | global phase of the archive programs `r05-F4-005`, `r05-F2-005` (twelve) and `r02-F1-002` (spinnet) at $\beta\in\{0.1,-0.37,1.3\}$, and of the built compressed twelve term | `qc.global_phase = 0.0` in all 9 programs and in the term |
| A2 | data-qubit **pattern** coverage: the distinct bit patterns on `tc.qubits`, reached by `verify.local_cover` vs. reached by all labels of $2B\in\{0,2\}$ (unit codecs, every hop and plaquette, 2×2–2×4) | plaquettes: fully covered everywhere. Hops that jump over a site are **not**: spinnet 2×4 hop3 170 of 340 patterns; lsh 2×4 hop5 192 of 556; lsh 2×2 hop0 44 of 46 (18 hop/lattice cases in all) |
| A3 | `verify.term_error` on a **pattern-complete** column set (local cover plus one label per unreached pattern), every hop of A2, both points $(g^2,m)=(4,0.75),(2,0.375)$, $\theta=\Delta t_{B=0}$ | 36 runs, 4256 added columns, max error $1.7\cdot10^{-14}$ (lsh 2×4); error on the added columns alone $\le1.7\cdot10^{-14}$ |
| A4 | twelve hop patterns at 2×3 (all strings of all 1103 labels) vs. cover strings; are the unreached patterns reached after reducing the between-site mode bits to their parity? | unreached 21/23/43/59 patterns (hop0/2/3/5); **all** reached after the parity reduction, as the CZ-layer structure requires |
| A5 | fitted global phase $\varphi$ of every term (general and compressed) and of every step ($B=0$ and $B=1$ separately, first two references), 2×2 and 2×3, $g^2=4$, all three encodings | 57 terms: max error $1.7\cdot10^{-13}$, $\max\lvert\varphi\rvert=1.8\cdot10^{-16}$; 24 steps: max error $3.7\cdot10^{-13}$, $\max\lvert\varphi\rvert=7.8\cdot10^{-16}$ |
| A6 | $\Delta t$ at 2×4 (both points, both sectors) in 3 separate processes: package route `ks.reference` vs. `eigsh` with a fixed start vector `v0` (seed 20261117, `tol=1e-12`) | package $\Delta t$: **three different bit patterns** in every cell (relative spread up to $5\cdot10^{-15}$); seeded route: bit-identical in all three processes; seeded vs package $\le5.2\cdot10^{-15}$ relative |
| A7 | provenance of the 40 M3/M4 result files | general: `519ba460`, all clean; compressed, r05, table: `84e1850d`, **15 files with `git_dirty_study: true`** (all 2×2, 2×3 and the table; the 2×4 files are clean), the same list as tester 029 §2c |
| A8 | CX bookkeeping, general − compressed per step | twelve $549=3\times(294-111)$ at 2×4; spinnet and lsh $69=3\times23$; all whole-step CZ rows `cz_mode = whole_step`; $\lvert\text{whole}-\text{sum of terms}\rvert\le2$ CZ in all 21 step rows |

## 2. Checklist

| item | verdict | where |
|---|---|---|
| Diagonal term: $e^{-i\theta(mM+\frac{g^2}{2}E)}$ = `p(-θ m s_x)` on both mode qubits, `p(-3g²θ/8)` on $q_j$ ($\tfrac{g^2}{2}\cdot\tfrac12\cdot\tfrac32=\tfrac{3g^2}{8}$) | OK | `terms/twelve.py:48-64`; METHODS §4 |
| Twelve hop: $e^{-i\theta P_{\rm between}K}=C\,e^{-i\theta K}C$, $C=\prod_q{\rm CZ}(q,x_0){\rm CZ}(q,x_1)$ $\Rightarrow$ $C=Z_x^{N_{\rm between}}$, with $Z_xKZ_x=-K$ | OK | `twelve.py:215-246`; local generator $\psi^\dagger_{x,a}P_x\tilde U_{ab}\psi_{y,b}$ (`twelve.py:206`, `twelve_hop_structured.py:47`) is the JW string $\prod_{x\le z<y}P_z$ split as $P_x\cdot P_{\rm between}$ |
| Plaquette angle map: twelve $U_B(+\theta/2g^2)$, spinnet/lsh $U_B(-\theta/2g^2)$ inside $V_P$, archive *step* programs at $\alpha=0$ | OK | `twelve.py:80,138`; `spinnet.py:84`; METHODS §7. Pinned by A5 ($\varphi\approx0$; a sign error gives $O(10^{-2})$, locked C3 controls) |
| Global phases (controlled use, steps assembled from terms) | OK | A5: every term and step is exact **including** the phase, so controlled use would be safe. `gphase` and the ZYZ phases are tracked (`ir_qiskit.py:61-68`), the wrapper adds the inner phase (`spinnet_wrap.py:283`), and the LSH transcoder phase cancels between $T$ and $T^\dagger$ (`lsh.py:196,242,245`). Latent defect N4 |
| Outer-wire refusal (`outer="none"`) | OK | `twelve.py:154-177`, `archive.py:132-144`: any instruction on an outer wire raises; `r05-F2-005` refused on every plaquette (`results/verify/twelve_r05_F2_005_2x*.json`, message = outer-wire `cx`). Script-side caveat N6 |
| Gauss-law rewiring soundness | OK | `twelve.py:93-112,162-173`. Physical-subspace identity: the singlet condition at corner $x$ is $j_a\oplus j_b\oplus j_{\rm third}\oplus n_{x,0}\oplus n_{x,1}=0$, so the vendored read $j(o_0)\oplus j(o_1)$ ($=j_a\oplus j_b$ by the pure-gauge Gauss law of the 2D plaquette) equals $n_{x,0}\oplus n_{x,1}\oplus j_{\rm third}$. Only adjacent `cx` pairs onto one target are rewritten, so only the XOR is ever used. Full cover: gauss $\le3.1\cdot10^{-13}$, zero $0.029$–$0.21$. Valid only on Gauss-law states; not used in production (`r05-F4-005` is) |
| LSH transcoder placement | OK | terms: $T^\dagger C T$ on the term's sites, clearing the copies of the links the term changes (`lsh.py:226-248`, with assertions that the copies stay consistent); step: full $T$ once at the start, $T^\dagger$ once at the end, every copy cleared (`lsh.py:290-315`). rccx is self-inverse (phases $i,-1,-i$ on $\lvert110\rangle,\lvert101\rangle,\lvert111\rangle$, `lsh.py:50`), so the reversed list is $T^\dagger$; A5 $\varphi\approx0$ |
| Basis, endianness, site/link labels | OK | `qubits[i]` = wire $i$, bit $q$ of the key (`sim.py:252-256`); between sites `range(x+1, y)` in the index $2x_1+x_2$ (`verify.py:34`, `twelve.py:227`) |
| **Local-cover exactness ⇒ exactness on the sector** | ISSUE (N1) | `verify.py:6-8, 23-47`; METHODS §8 l.74 and §14 l.116. The claim holds for the operator, not for the circuit's data patterns. A2 shows the gap, A3/A4 close it empirically |
| Tolerances and caps | OK | production verify uses the **full** cover (`m3_counts.py:242`, `m4_counts.py:184,230`, `limit` only for `--dry-run`); the 400-column cap applies only to the locked 2×4 test rows (`m4/test_compressed.py:33`, plan 002 T8); $10^{-10}$ throughout |
| Normalisation; real/complex | OK | complex128 in `sim`, `verify`, references (`expm_multiply` complex128); no float32/complex64 anywhere in `src/fenc` or the scripts |
| T-count method | OK, comparability note N5 | `counts.py:26-32`: $T_{\rm fixed}+\sum_r$ pygridsynth$(\theta_r,10^{-6})$ on the vendored level-0 lowering; angles within $10^{-9}$ of $k\pi/4$ count as Clifford+T (`su2plaq/metrics/logical.py:89-92`) |
| CX/CZ comparability (all-to-all, seeds 7/8/9, same settings) | OK | one routine for all encodings (`counts.py:35-49`: level 3, basis `rz,sx,x,cz`, no coupling map); the logical CX count comes from the same lowering (rccx 3, ccx 6, cz 1); all step rows are `whole_step`, per-seed values recorded |
| Fallback flag of the whole-step CZ | OK, cosmetic N7 | `m3_counts.py:193-209`, `m4_counts.py:107-121`; never triggered |
| Randomness / seeds | ISSUE (N3) | transpiler seeds fixed. The 2×4 $\Delta t$ comes from unseeded ARPACK (`skqd/exact.py:74,77` via `ks.py:37-51`); A6 |
| Tests exercise the production path | OK | the M4 tests call `fenc.terms.build_term/build_step` and the locked `conftest` simulator (independent of `fenc.sim`); the step reference is `skqd.krylov.apply_groups` |
| Hard-coded expected numbers in source | OK | none in `src/fenc` (searched for 111/113/115/294/35/105/175/544/552/58/128/198); `GAUSS_READS` wire ids are structure; `ZERO_MIN=1e-3` is plan T10 |
| Silently caught exceptions | OK, N6 | `timed_cz.py:17` reports to the parent; `spinnet.py:36` re-raises; `m4_counts.py:235` records the message (N6) |
| Provenance (commit, parameters, seed) | ISSUE (N2) | the 15 dirty flags of A7; $\theta$ is stored with full `repr` precision, so every count is reproducible from the JSON |
| General results still valid after the M4 code changes | OK | `git diff 519ba460 e97810c0` on `terms/` only adds the compressed dispatch; the general path is unchanged; M4 N1 and `identity_to_general` check this gate for gate |

## 3. Notes (non-blocking)

### N1 — "local cover" does not reach every data pattern of the hops that jump over a site; the verify docstring and METHODS overstate what the cover proves
- **Where:** `src/fenc/verify.py:6-8` ("A term acts on its local label only, so exactness on the cover is exactness on the whole sector"), `verify.py:23-47` (key = touched-vertex labels + between parity); `docs/METHODS.md` §8 (l.74) and §14 (l.116).
- **Why it is wrong as stated:** the *operator* $H_\gamma$ depends only on the local label. The *circuit*, however, reads every qubit of `tc.qubits`, and for the spin network and LSH those include qubits that the label key does not fix: the link bits and vertex bit of the between site of an $x$-link (whose parity alone enters $H$), and for LSH all matter and gluonic wires of the transcoded sites $x..y$. Two labels with the same key can therefore present different input patterns, and the cover tests only one of them. **Failure scenario:** a block-synthesised or proposer-written (M7) hop circuit that is exact on the patterns in the cover but wrong on a pattern that differs only in the between site's individual link bits passes `results/verify` with "FULL local cover … PASS". At 2×4 this concerns up to $364/556$ patterns (lsh hop5). The M7 evaluator inherits the same argument (METHODS §14 l.116).
- **Evidence that today's circuits are right anyway:** A3 (pattern-complete covers, both points, max $1.7\cdot10^{-14}$); testers 013/017 (all 37 165 labels at 2×4, one point); twelve: A4 shows that its unreached patterns differ only in between-site bits of equal parity, on which $C$ acts identically by construction. Compressed hops are the general ones gate for gate.
- **Fix:** in `verify.local_cover` (or a new `verify.pattern_cover(codec, tc, Lx, kind, index, twoBs)`), add one label for every distinct pattern of `tc.qubits` over the sector codewords (unit codecs: the codeword restricted to `tc.qubits`; twelve: keep the label key plus the structural CZ argument, stated). Regenerate `results/verify/*`, which costs seconds (A3: 0.1–4.8 s per term). Correct the sentence in `verify.py` and METHODS §8/§14 to say "exact on every data-qubit pattern of the term circuit that occurs in the sector". **M7's evaluator must use the pattern-complete set.** A planner decision, because it touches METHODS and possibly the locked tests' cover helper.

### N2 — 15 M4 result files carry `git_dirty_study: true` although generated from clean code
- **Where:** `results/counts/compressed_*_2x{2,3}.json`, `results/verify/compressed_*_2x{2,3}.json`, `results/verify/twelve_r05_F2_005_2x{2,3}.json`, `results/counts/table_variants.json`; cause in `src/fenc/provenance.py:48-50` (`git status --porcelain` counts the study's own untracked outputs). STATUS log line "M4 results generated on clean worktree of 84e1850d (22 files PASS, git_dirty false)" is incorrect for these files.
- **Why it matters:** the timestamps (2×4 jobs start 11:45:50Z, the others 11:48:52–11:50:35Z) support "dirty only from the sibling jobs' outputs", and tester 029 reproduced the 2×2 files bit for bit on a clean tree. But the machine-readable flag says otherwise, and plan 003 step 6.1 requires `git_dirty_study: false` in every source JSON. **Failure scenario:** `m6_report.py --check` fails, or a real source edit made during such a run would be indistinguishable from this benign case.
- **Fix:** regenerate the 15 files sequentially on a clean worktree, or give every parallel job its own worktree. Better still, record the list of dirty paths in provenance (`git status --porcelain` output) and exclude the run's own output directory from the flag, so that the benign and the real cases differ in the record.

### N3 — 2×4 $\Delta t$ is not bit-reproducible (unseeded ARPACK in the read-only package); remedy inside the study
- **Where:** `src/fenc/ks.py:37-51` → `skqd.exact.sector_reference` (`src/skqd/exact.py:74,77`: `eigsh(..., tol=1e-10)` for $E_0$, `eigsh(..., which="LA", tol=1e-8)` for $E_{\max}$, no `v0`).
- **Effect:** A6 measured three different bit patterns of $\Delta t=\pi/(E_{\max}-E_0)$ in three processes, with a relative spread $\le5.2\cdot10^{-15}$. Through the transpiler this gives the ±1–3 jitter in `rz`/`n_1q` at 2×4 that tester 027 reported; CX, CZ and $T(10^{-6})$ are identical. The physics is unaffected: the circuits are exact at any $\theta$, the error is $10^{-14}$ relative, and $\theta$ is stored to full precision. **Not blocking for M3/M4.** It matters for M5, where $\Delta t$ sets the Krylov states $S(k\Delta t)\lvert b_r\rangle$ that are sampled. A $10^{-15}$ change in $p_b$ can in principle flip a multinomial draw, which would break "same seed ⇒ same record" across processes for 2×4 cells.
- **Remedy (study-only, no package edit), either of:**
  1. `fenc.ks.reference(..., seeded=True)` for sectors above `DENSE_MAX`: `eigsh(h, k=1, which="SA"/"LA", tol=1e-12, v0=np.random.default_rng(SEED).standard_normal(dim))`. A6 shows bit-identical results across processes at one thread. Check it against the package value to $10^{-12}$ and record the route in provenance.
  2. Read $\Delta t$ for counts, verify and M5 from the committed `results/models/ks_references.json` (generated once on a clean tree) and record its sha256 in provenance.

  The package's dense path (`sector_reference(..., dense_max=13000)`) is also deterministic, but at 2×4 it needs about 2.6 GB per complex matrix plus workspace (close to the 8 GB cap) and tens of minutes. Option 1 is the cheapest.

### N4 — `twelve.plaquette_archive` drops the program's global phase
- **Where:** `src/fenc/terms/twelve.py:149` builds `out = QuantumCircuit(nd + ne + n_prog_anc)` without `global_phase=qc.global_phase`, unlike `archive.strip_outer` (`archive.py:138`) and `spinnet_wrap.py:283`.
- **Effect today:** none (A1: every archive program has global phase 0.0 at all tested angles; A5: the terms are exact including the phase).
- **Failure scenario:** in M7, a candidate program built by `Builder` with a non-zero global phase is rewired through this path. The term is then correct only up to a phase. That is invisible to the evaluator (one $\varphi$ allowed), but wrong once the step is used controlled (Hadamard-test Krylov variants).
- **Fix:** one argument, `QuantumCircuit(nd + ne + n_prog_anc, global_phase=qc.global_phase)`. Add a unit test with a program that has a non-zero phase.

### N5 — $T(10^{-6})$ is per rotation, so totals compare encodings at different overall synthesis accuracy
- **Where:** `src/fenc/counts.py:26-32`; METHODS §9.
- **Fact:** the step rotation counts at 2×4 are 264 (twelve), 2474 (spinnet/lsh general) and 2501 (compressed) (`table_variants.json`). The total gridsynth error bound $N_{\rm rot}\varepsilon$ is therefore $2.6\cdot10^{-4}$ for twelve but $2.5\cdot10^{-3}$ for the spin network. At equal *total* accuracy the spin-network $T$ count rises by about $3\log_2(N_{\rm rot}^{\rm sn}/N_{\rm rot}^{12})\approx10$ T per rotation, roughly $+2.4\cdot10^4$ T at 2×4 (Ross–Selinger leading term $3\log_2(1/\varepsilon)$, arXiv:1403.2975).
- **Fix (M6 report):** state the convention next to every $T$ number, and add one column at a fixed total budget $\varepsilon_{\rm tot}$ with $\varepsilon=\varepsilon_{\rm tot}/N_{\rm rot}$. No code change is needed for M4.

### N6 — the `r05-F2-005` "refused" verdict accepts any `ValueError`
- **Where:** `scripts/m4_counts.py:232-236`.
- **Failure scenario:** a missing or hash-mismatched archive entry raises `ValueError` from `archive.entry` and is recorded as `refused: True`. The `zero`/`gauss` calls would then crash the run, so it is not silent today, but the check itself is too broad. The committed messages are the correct outer-wire refusal.
- **Fix:** require `"instruction on outer wires" in str(e)`, or raise a dedicated exception class.

### N7 — `cz_mode` does not distinguish a worker error from a timeout
- **Where:** `scripts/m3_counts.py:197-205`, `scripts/m4_counts.py:111-119` (already raised as cosmetic in tester 019 item 5).
- **Effect:** the status text sits in `cz_attempt`, and all 21 step rows are `whole_step`.
- **Fix:** `cz_mode = "sum_of_terms (error)"` vs `"sum_of_terms (timeout)"`. M6 tables should refuse to compare a `sum_of_terms` row with a `whole_step` row without flagging it. Today the two differ by at most 2 CZ (A8).

## 4. What the results mean

The general and compressed circuits of all three encodings implement the package's term exponentials and coarse step exactly (errors $\le1.7\cdot10^{-12}$ in the committed verify files; A3/A5 independent $\le3.7\cdot10^{-13}$). The fitted global phase is zero to rounding, so the circuits are also correct as controlled operations.

The CX, CZ and T comparisons are like for like: one lowering, one transpiler setting, seeds 7/8/9, whole-step transpiles everywhere. The exception is the per-rotation $T$ convention (N5).

The one methodological gap is that the production "local cover" is not a proof of sector exactness for hops that jump over a site (N1). It is closed by evidence here and in testers 013/017, but should be closed by construction before M7's evaluator relies on the same argument.

## Appendix — auditor scripts (verbatim core; run with the clean export of `e97810c0` as `argv[1]`)

A3 (pattern-complete covers), `a2_pattern_complete.py`:

```python
import sys, json, time
sys.path.insert(0, sys.argv[1] + "/five_encodings_skqd_v1/src")
import fenc
from fenc import ks, terms, verify
from fenc.codecs import get_codec
from fenc.params import POINTS
rows = []
for enc in ("spinnet", "lsh"):
    for Lx in (2, 3, 4):
        codec = get_codec(enc, Lx); M = ks.model(Lx)
        allidx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
        keys = {k: int(codec.encode(k)[0][0]) for k in allidx}
        for kind, index in terms.term_sequence(Lx):
            if kind != "hop": continue
            for g2, m in POINTS.items():
                th = ks.reference(Lx, g2, 0)["dt"]
                tc = terms.build_term(enc, Lx, kind, index, th, g2)
                qs = list(tc.qubits); pat = lambda key: tuple((key >> q) & 1 for q in qs)
                cov = verify.local_cover(Lx, kind, index, (0, 2))
                seen = {pat(keys[k]) for k in cov}
                if len(seen) == len({pat(keys[k]) for k in allidx}): continue
                extra = {}
                for k in allidx:
                    p = pat(keys[k])
                    if p not in seen and p not in extra: extra[p] = k
                cols = sorted(set(cov) | set(extra.values()))
                rows.append(dict(enc=enc, Lx=Lx, term=f"hop{index}", g2=g2, n_extra=len(extra),
                                 error_all=verify.term_error(codec, tc, Lx, kind, index, th, g2, m, cols),
                                 error_extra_only=verify.term_error(codec, tc, Lx, kind, index, th, g2, m, sorted(extra.values()))))
json.dump(rows, open(sys.argv[2], "w"), indent=1)
```

A6 ($\Delta t$ reproducibility), `a4_dt.py`, run three times as separate processes:

```python
import sys, json, math, numpy as np, scipy.sparse.linalg as spl
sys.path.insert(0, sys.argv[1] + "/five_encodings_skqd_v1/src")
import fenc
from fenc import ks
M = ks.model(4); out = {}
for g2 in (4.0, 2.0):
    for twoB in (0, 2):
        r = ks.reference(4, g2, twoB)
        idx = np.asarray(M.basis.sector(twoB))
        h = M.H(g2, ks._mass(g2, None))[idx][:, idx].tocsr()
        v0 = np.random.default_rng(20261117).standard_normal(len(idx))
        e0 = float(spl.eigsh(h, k=1, which="SA", tol=1e-12, v0=v0)[0][0])
        em = float(spl.eigsh(h, k=1, which="LA", tol=1e-12, v0=v0)[0][0])
        out[f"g{g2}_2B{twoB}"] = {"package_dt": r["dt"].hex(), "seeded_dt": (math.pi / (em - e0)).hex()}
print(json.dumps(out))
```

A1, A4 and A5 (`a1_phase_patterns.py`, `a3_phase_twelve.py`) use the same entry points:

- A1 reads `archive.program_circuit(...).global_phase`.
- A4 compares the `twelve` string patterns on `tc.qubits` between the cover and all labels at 2×3, and repeats the comparison after reducing wires 7.. to their parity.
- A5 calls `verify.column_distances` and reports the fitted `phi` next to the error, for terms (cover, subsampled to $\le300$ columns) and for steps per sector.
