# STATUS — five_encodings_skqd_v1

Last updated: 2026-11-17 (coordinator, omnicommander)

## Goal
SKQD for SU(2) + staggered quarks on 2x2, 2x3, 2x4 ladders ($j_{\max}=\tfrac12$, $g^2=4$ and 2, $m=0.75$, sectors
$B=0$, $B=1$) in the three Kogut–Susskind encodings of su2qc-encoding — 12-qubit, spin network, LSH — with their
general and compressed circuits; compare qubits, gate counts, decoder strength, SKQD energies.

## Plan in force
`prompts/003-compressed-skqd-report-hopping-compression-plan.md` **as amended by `prompts/004-m7-pattern-complete-cover-evaluator-amendment.md`** (004 locked: tag `fenc-acceptance-v3`; 003 locked: commit 83402a04, tag `fenc-acceptance-v2`;
continues 002 for M0–M3, replaces its §4.4 and M4–M7). Plan 002 locked at 22706f6c, tag `fenc-acceptance-v1`.
Lock tools: `acceptance-lock`/`acceptance-check` do not fit this subfolder; use plan 002 §9 commands.

## Current milestone / step
M0 DONE (0.1 folder/vendor; 0.2-0.3 planner kickoff: R001, plan 002, METHODS, tests m1-m3 = 191 collected, 50 slow).
M1 steps 1.1-1.4 DONE (tester PASS, reports/tests/001, 002). M1 gate: tester full PASS (002); auditor PASS WITH NOTES (reports/audits/001); notes N1-N3, N5 → builder step 1.5 after 2.2, then regenerate ks_references.json on a clean tree, benchmark, tag. M2 steps 2.1-2.2 DONE (tester PASS, reports/tests/003, 004). Step 1.5 (audit notes) DONE (tester PASS, reports/tests/005). Step 2.3 (twelve encode) DONE (tester PASS, reports/tests/006). **M1 CLOSED** (tag fenc-milestone-1: tester full 002, audit 001 PASS WITH NOTES, fixes 005, benchmark 001 PASS). M2 steps 2.1-2.5 DONE (tests 003, 004, 006, 007, 008). M2 gate next (tester full → auditor → benchmark → tag). Steps 3.1-3.7 DONE (tests 009, 011, 013, 015, 016, 017); 3.8-3.9 DONE (tests 018, 019); results/counts + results/verify generated on clean 519ba460 (18 PASS). Next: M3 gate (tester full → auditor → benchmark → tag); planner prompts/003 running (resumed after usage limit) (m3_counts.py) → M3 gate → planner prompts/003 (M4, M5, M7 tests). Step 3.2 DONE (tester PASS, reports/tests/011). Builder: step 2.6 provenance fix. M2 gate: tester full PASS (010, clean worktree of 26c8aef0); auditor PASS WITH NOTES (audits/002); benchmark PASS (benchmarks/002) → **M2 CLOSED** (tag fenc-milestone-2).

## Open failures (attempt counters)
| Check | Builder attempts | Tester rounds w/o progress | Fixer runs | Notes |
|---|---|---|---|---|
| — | — | — | — | — |

## Decisions
- 2026-11-16 (Digonto, chat): plan 001 approved ("go ahead with the plan") with changes: (1) only the encodings of the
  KS theory — 12-qubit, spin network, LSH; rishon and fuzzy dropped (plan §1 items for QLM/fuzzy, M1.2–1.4 rishon/fuzzy
  parts, decisions 5.1–5.3 void); (2) share resources with the other Claude session and keep 2 cores open for Digonto —
  already set (affinity: su2qc-encoding session 0-8, this session 9-17, 18-19 free; shared 24 GB su2qc.slice), nothing
  changed; (3) use the listed agents (global roster: planner, builder, tester, fixer, auditor) to compare SKQD results for
  3 lattices × 3 encodings and their compressed circuits.
- Defaults of plan 001 §5 kept: package normalisation in force (su2qc-encoding circuits re-angled), sampling rule for
  the 12-qubit encoding = overlap rule (planner confirms), sectors B=0/B=1 only, noiseless SKQD only.
- Add-only rule: no existing file of su2qc-skqd and nothing in su2qc-encoding is edited; commits stage only
  `five_encodings_skqd_v1/` (never `git add -A`); no push.

- 2026-11-16 (planner, plan 002, running with defaults pending owner answer): second point $(g^2,m)=(2,0.375)$ (Q1);
  LSH register 12/24/36 qubits (Q2); M7 hopping compression not started (Q3); 12-qubit sampling = overlap rule (confirmed);
  12-qubit compressed = archive `r05-F4-005` (outer-blind, 111 CX), not `r05-F2-005`.

- 2026-11-16 (coordinator): audit 001 notes handled as step 1.5 (builder): N1 provenance states unseeded ARPACK start;
  N2 regenerate results on a clean committed tree + hash of data/references.json; N3 full_space_check refuses Lx≠2 and
  reports orthonormality/leakage; N5 no silent git-error fallback, strict length check, PASS includes dim/W/dt.
  N4 (K1/G1 partly test the wrapper; add stored Δ0 to R2) goes to the planner run at the M3 gate (tests are planner-only).

- 2026-11-17 (builder, step 3.1): claims the locked helper `tests/acceptance/conftest.py::apply_term_circuit` sums
  dirty-ancilla norms before merging equal outputs (may misreport slack). Tester 009 assessing; if it can let a wrong
  circuit pass → stop and ask Digonto (locked test). Tester 009 verdict (a) harmless: helper under-reports a coherent
  leak by at most sqrt(N) (N keys per column, ≤576), so only leaks in (1e-10, ~2.4e-9) could slip; O(1) errors and T3
  controls always caught; possible false FAIL for an ancilla dirty per key but clean in superposition (watch in M4
  compressed twelve). → planner at M3 gate: consider merge-before-square in the helper (with N4 of audit 001).

- 2026-11-17 (coordinator): audit 002 notes. N1 done (results regenerated f3c1e7ed). N2 (exact 2x4 detection for
  spinnet/LSH; binomial error bars on sampled twelve) and N4 (TwelveCodec refuses static charges) → builder step 2.7
  after M2 tag. N2's "decoder assumes target sector" point → planner at M3 gate (touches METHODS §10 + locked test).
  N3 (LSH numbers are for the 12/24/36 register) → M6 report.

- 2026-11-17 (Digonto, chat: "yes to everything"): Q1 second point $(g^2,m)=(2,0.375)$ accepted; Q2 LSH register
  12/24/36 accepted; Q3 M7 (hopping-circuit compression loop with the proposer) approved — runs after M6 as plan 002 §5;
  the planner run at the M3 gate (prompts/003) also plans M7.

- 2026-11-17 (planner, plan 003, defaults pending owner answer): Q4 M7 cost key CX first (T reported alongside);
  Q5 shot grid extended by 3e4 and 1e5; Q6 M7 cap 52 proposer runs, LSH tasks kept; Q7 M6 report renders to
  results/report/five_encodings_report.md. Changes to m1–m3 scope: C1 locked helper merges equal outputs before
  squaring (report 009 item 3); C2 new helpers; C3 new m1/test_ks_reference_v2.py (audit 001 N4). Audit 002 N2 handled
  in m5/test_decoder_sector.py. 450 acceptance tests (118 slow).

## Known issues
- (fixed 2026-11-17, step 2.6) provenance dirty flag per output file; results regenerated on clean a1bd38a4.
- Vendored `build_UB` circuits use macro gates (ccx, rccx, mcx); CX counts must come from the lowered circuit
  (su2plaq metrics), not raw `count_ops` (smoke test: twelve 50 / spinnet 12 macro-level cx).
- 12-qubit compressed best r05-F2-005 reads 4 outer bits (16 blocks): validity on the ladder is open (plan M4.1).
- LSH has no compressed circuit in su2qc-encoding (its M8 loop never ran); M4 gives a derived row (transcoder ∘ spinnet).
- Hopping dominates the step gate count (R001 §h.4); compression differences are 1-3 % of a step.
- `tools/pytest-safe` needs absolute test paths; run with `PYTHONDONTWRITEBYTECODE=1`; `FENC_SRC` must be unset.

## Next action
M1-M6 CLOSED (tags fenc-milestone-1..6). M6 history: step 6.1 (scripts/m6_report.py): builder R1-R4 wording
fixes done; tester re-check reports/tests/037 PASS; script committed (468196c6); results/report/ rendered on clean 468196c6 and committed → M6 gate done (tests 038, audit 005 + step 6.3, benchmark 005, tag fenc-milestone-6). Planner prompts/004 done and locked (fenc-acceptance-v3). Steps 7.0a-7.0d, 7.1, 7.1b, 7.2 DONE (evaluator frozen at 8e9e9dd3). NEXT: step 7.3 ideation (P1 twelve-hop, P2 spinnet-hop first; P3/P4 after P1, P2 stop). Was: step 7.2 (LSH tasks, spec/brief/archive, seeds) — fold in: R1 of report 045 (per-job checks wrapped → build_error), NaN error stored as null + flag in archive JSON, tester per-round forgery check = in-process rebuild gate-for-gate (scratch/tester/045/detect_forgery.py), brief section 'This study's contract' (plan 004 §8.2). Lock check now against fenc-acceptance-v3. Proposer runs: coordinator compares `git status --porcelain -- five_encodings_skqd_v1` before/after each run + lock check (plan 004 §8.1); every proposer brief overrides su2qc-encoding commands in ~/.claude/agents/proposer.md (§8.2). next-num resolves against the repo root: run it from the repo root with the study prefix, as done.

## Log
- 2026-11-16: plan 001 written, reviewed, approved with scope cut. Vendor copy `vendor/su2qc-encoding-0eb4b72/` (287 files,
  4.4 MB, `results/spinnet/tester/` dropped); smoke import of su2plaq twelve/spinnet/lsh circuits + skqd codec_dedup/krylov/skqd OK.
- 2026-11-16: planner kickoff done; acceptance locked (22706f6c, tag fenc-acceptance-v1); builder step 1.1 launched.
- 2026-11-16: steps 1.1-1.2 built (src/fenc skeleton + fenc.ks); tester PASS 18/18 m1 non-slow, 29 unit, 123 pending all NotImplementedError (reports/tests/001).
- 2026-11-16: steps 1.3-1.4 built (full_space_check, scripts/m1_references.py → results/models/ks_references.json, max |ΔE| 2.8e-14 over 8 stored cells); tester full M1 PASS 19/19 + 31 unit, F1 246 s, controls 0.04-1.41 (reports/tests/002).
- 2026-11-16: step 2.1 spinnet codec (wraps DedupCodec); tester PASS, exhaustive accept/reject identical to package incl. all 2^18 strings (reports/tests/003).
- 2026-11-16: step 2.2 LSH codec 12/24/36; tester PASS; rules-accepted strings at 2x4 counted by transfer sum = 37165 = basis dim (rules ⇔ codewords proved); single flips detected exactly 1 at 2x2/2x3 (reports/tests/004).
- 2026-11-16: step 1.5 audit follow-ups N1/N2-code/N3/N5; tester PASS incl. perturbed-input FAIL checks (reports/tests/005). ks_references.json still to be regenerated on a clean tree.
- 2026-11-16: step 2.3 twelve encode; tester PASS, independent 2^20 qubit operators at 2x2 reproduce package terms to ≤1.3e-15, controls 0.7-2.0 (reports/tests/006).
- 2026-11-16: ks_references.json regenerated on clean 317de47f (8645db6b); M1 benchmark PASS, all costs ≤ plan §11 (F1 177 s, 1.9 GiB) (reports/benchmarks/001); tag fenc-milestone-1.
- 2026-11-17: steps 2.4 (twelve decoder, overlap rule; 2x4 52.7M single flips all rejected) and 2.5 (decoder stats, 9 JSON; spinnet equals data/enc_compare/detect.json) tester PASS (reports/tests/007, 008).
- 2026-11-17: step 3.1 sim.apply + counts; tester PASS, UB counts equal vendored (twelve 294 CX, spinnet 54), CZ settings = gate S2 (reports/tests/009).
- 2026-11-17: M2 gate tester full PASS on clean worktree 26c8aef0: unit 83, m1 19, m2 47 incl. slow; scripts reproduce results (reports/tests/010).
- 2026-11-17: step 2.6 provenance captured once per run; tester PASS incl. throwaway-worktree end-to-end and negative control (reports/tests/012).
- 2026-11-17: results/decoder + ks_references.json regenerated on clean a1bd38a4 (all git_dirty_study false). Step 3.2 diag + prepare: tester PASS, diag exact to 1.8e-15, prep overlap +1 to 3.3e-16, twelve prep ≤8 CX (reports/tests/011).
- 2026-11-17: M2 audit PASS WITH NOTES: twelve conventions verified, locked T1 pins per-vertex signs (controls 2.0-3.46), overlap rule = gauge projection, LSH per RS20 (reports/audits/002).
- 2026-11-17: step 2.7 (audit 002 N2, N4): 2x4 spinnet/LSH detection exhaustive (spinnet 0.804096/0.861752, LSH 1), twelve 2x4 sampled with string-level stderr, static-charge guard; tester PASS (reports/tests/014).
- 2026-11-17: steps 3.4-3.5 spinnet hop (package block synthesis) + wrapped plaquette; tester PASS: full 2x4 (37165 labels) max error 1.8e-14, inner circuit gate-for-gate vendored build_UB(-β), CX plaq 58/128/198, hop sums 232/1480/3884 (reports/tests/013).
- 2026-11-17: M2 benchmark PASS (reports/benchmarks/002); M1-row slowdowns traced to load (A/B vs fenc-milestone-1: -1.1..+8.8 %); tag fenc-milestone-2. Step 3.6b structured twelve hop core: 544 CX vs 1158 (2nd attempt), to be wired after tester 015.
- 2026-11-17: steps 3.3 (twelve plaquette = vendored build_UB(θ/2g²), 294 CX) + 3.6a (twelve hop block synthesis 1158/1166 CX per link); tester PASS, errors ≤6.1e-13, controls 0.02-0.31 (reports/tests/015).
- 2026-11-17: step 3.6b structured twelve hop (singlet frame + pair rotations) adopted as default: 544/552 CX, 22 rot, T(1e-6) ≈1960 vs block 1158/1166 CX, ≈59000 T; tester PASS, exact incl. phase, ancillas clean per key, identity on invalid codes (reports/tests/016). Note: no unit test pins 544/552 (private skqd.circuits_ir helpers) — step 3.9 counts JSON will record it.
- 2026-11-17: step 3.7 LSH circuits = T† C_spinnet T (T 8 CX/corner, 21/interior, no ancilla); tester PASS: T exact phase +1 on all 37165 2x4 labels, terms ≤6.9e-13 incl. full 2x4, leakage 0, controls 0.03-2.0 (reports/tests/017).
- 2026-11-17: step 3.8 build_step (LSH: T once each end); tester PASS: all 125 m3 green; repeated steps k≤4 error ≤7.6e-13, controls 0.04-1.41; CX/step twelve 2486/4428/6370, spinnet 298/1756/4370, lsh 370/1918/4622 (reports/tests/018). Watch: timing-dependent flake in builder's test_m3_counts_script.py.
- 2026-11-17: step 3.9 scripts/m3_counts.py (+ fenc.verify, fenc.timed_cz); tester PASS: 18 JSON PASS, max error 1.7e-12, full-basis 2x3 hop check 1.4e-14, CZ seeds 7/8/9 identical, flake not reproduced (only false-FAIL possible) (reports/tests/019). Flag for planner: at 2x4 local cover of long-range hops reaches fewer data-qubit patterns than the sector (2x3 full-basis check clean).
- 2026-11-17: planner run → prompts/003, R002, METHODS §14, tests m4/m5/m7 + m1 v2; locked fenc-acceptance-v2 (83402a04). M3 gate tester full running on 0ac5db39 (v1 tests).
- 2026-11-17: M4 step 4.0 (stubs) — builder; tester reports/tests/021 FAIL (lru_cache moved onto plaquette_archive) → coordinator one-line fix → re-check PASS (m3 125/125, m4/m5/m7 failures NotImplementedError only, unit 251). Committed. Note for 7.1: tasks.get must raise ValueError for unknown ids. Next: step 4.1.
- 2026-11-17: M4 step 4.1 (archive reader + twelve compressed plaquette r05-F4-005, 111 CX/plaquette vs 294 general) — tester reports/tests/022 PASS (13/13 ids; independent expm check max 9.7e-15; no vendor writes). Committed. Next: step 4.2.
- 2026-11-17: M4 step 4.2 (plaquette_archive outer=zero/gauss, r05-F2-005) — tester reports/tests/023 PASS (F1 6/6; independent parity check 0 violations; gauss vs exact <=1.4e-13; zero 5.6e-3..2.1e-1; CX 111/113/113/113/115/113). Committed. Follow-up N1 (pairing assertion for gauss) folded into step 4.3 brief. Next: step 4.3.
- 2026-11-17: M3 gate tester (report 020, first attempt) stalled after /usr/bin/time missing (exit 127, no output since 02:42) → stopped; relaunched on clean worktree of b78294a4 with v2 tests. Step 4.3 (spinnet compressed r02-F1-002 + N1) built; tester report 024 running.
- 2026-11-17: M4 step 4.3 (spinnet compressed r02-F1-002, CX 35/105/175; T higher than general) + N1 — tester reports/tests/024 PASS (31/31 ids; expm check <=1.0e-15; sign control 2.1e-2). Committed. Next: step 4.4 (lsh).
- 2026-11-17: M4 step 4.4 (lsh compressed = T† C_spinnet-compressed T, CX 107/229/351) — tester reports/tests/025 PASS (43/43 ids; full local covers <=9.2e-16). Committed. Note for 4.5/M7: lsh meta inner_span/inner_wires index the spinnet circuit (offset n_T). Next: step 4.5.
- 2026-11-17: M4 step 4.5 (compressed diag/hop = general, build_step compressed for 3 encodings) — tester reports/tests/026 PASS (m4 68/68; compressed vs general step <=1.4e-14, vs package <=5.8e-13; CX table = plan §2). 3 obsolete stub assertions in unit tests moved to m7 (tester: not a weakening). Committed. Note for M6: compressed spinnet/lsh steps have MORE T than general. Next: step 4.6 (m4_counts.py results).
- 2026-11-17: M4 step 4.6 (scripts/m4_counts.py) — tester reports/tests/027 PASS (22 files PASS; max err 1.6e-12; CX = §2; spot checks reproduced). Note for auditor: 2x4 dt comes from unseeded ARPACK (rel 6e-15 jitter → rz/n_1q counts ±1-3 at 2x4; CX/CZ/T identical). Committed; results to be generated on clean worktree.
- 2026-11-17: M4 results generated on clean worktree of 84e1850d (22 files PASS, git_dirty false; max err 1.6e-12; times 10-230 s/job, 3 parallel on 15-17). Next: M4 gate (after M3 gate tester returns).
- 2026-11-17: M3 gate tester retry also stalled (no output 04:55-07:00) → stopped; report number 020 left unwritten. Coordinator runs the gate suites (unit, m1-m4, slow incl.) on clean worktree of e97810c0, cores 9-14 → combined M3+M4 gate evidence; tester/auditor to follow. Step 5.1 (decoder no-sector) built; tester report 028 running.
- 2026-11-17: M5 step 5.1 (single_flip sector_known=False; m2_decoder --statistic) — tester reports/tests/028 PASS (D1-D3 9/9; twelve & lsh detect every flip without sector; spinnet drops to 0.39-0.60). Committed; nosector results generated on clean worktree.
- 2026-11-17: gate tester reports/tests/029 PASS (m1-m4 267/267 slow incl., unit 330; 2x2 results reproduce bit-for-bit) with exception: 15 M4 files git_dirty_study=true (coordinator ran 9 jobs in one worktree). Regenerated those 15 at 84e1850d with --out outside worktree: numbers identical (only timings/source paths/dirty flags differ); no result file is dirty now. Step 5.2 built; tester 030 next.
- 2026-11-17: audit reports/audits/003-m3-m4-gate.md PASS WITH NOTES (no blockers). N2 (15 dirty-provenance files) already fixed at 9466a492. Open: N3 (2x4 Δt from unseeded ARPACK → seed v0 inside fenc or read Δt from results/models/ks_references.json) BEFORE M5 step 5.3/5.5 production; N4 (twelve.py:149 drops archive global phase — fix before M7); N6 (m4_counts.py:235 any ValueError → "refused"; check message); N7 cosmetic; N5 (T-count ε=1e-6 per rotation → total bound; state in M6 tables); N1 (local cover not pattern-complete for site-crossing hops; pattern-complete check 1.7e-14 passes; METHODS §8 claim to be corrected; planner decision before M7 evaluator relies on it). Benchmark 003 running.
- 2026-11-17: M5 step 5.2 (circuit_rng, sample; twelve two-stage) — tester reports/tests/030 PASS (21 ids; unit streams = package bit-for-bit; twelve chi2 p 0.25-0.98, incoherent alternative rejected). Committed. Next: audit fixes N3/N4/N6 (builder), then step 5.3.
- 2026-11-17: benchmark reports/benchmarks/003-m3-m4-circuits.md PASS (no regression; 2x4 m3_counts twelve peak 4.37 GiB > plan <4 GB (soft); M5 grid projected ~1 h one core, longest job 13 min). M3+M4 gate complete → tags fenc-milestone-3, fenc-milestone-4.
- 2026-11-17: audit 003 fixes N3 (seeded eigsh for 2x4 in fenc.ks; bit-identical at 1 thread; ≤2.7e-15 vs package), N4 (archive global phase), N6 (refusal message check) — tester reports/tests/031 PASS. Committed. Follow-up O2: record BLAS thread vars in provenance + METHODS §11 sentence (fold into step 5.3). Next: regenerate 2x4 m3/m4 results with seeded Δt; step 5.3.
- 2026-11-17: 2x4 M3/M4 results + table regenerated on clean 94942b5d with seeded Δt (13 files, all PASS, clean provenance). CX/CZ/T identical; only rz/n_1q/depth moved (≤45 fields, ±1-7).
- 2026-11-17: M5 step 5.3 (subspace, solve dense evr subset; O2 threads in provenance) — tester reports/tests/032 PASS (64 random subsets: |ΔE_R|≤1.5e-14, |Δr_H|≤5.3e-15; whole sectors E_R=E0; twelve 2x4 decode 1-3 s at 1e5 shots). Notes: O1 kato_temple key uses 2nd Ritz value (non-rigorous, missed E0 3/56) → M6 must quote kato_temple_exact_E1; O2 METHODS: state degenerate-Ritz convention; O4 dense solve unbounded → sparse route 5.4 needed. Committed. Next: step 5.4.
- 2026-11-17: M5 step 5.4 (run_cell, sparse solve |B|>4000) — tester reports/tests/033 PASS (m5 57/57; sparse vs dense ≤2.6e-14 over 24 subsets; R4 margins 3-4x, no tuning; spinnet=lsh and 2x2 all-equal over 252 records). Notes N1/N2 METHODS wording (KT clause direction, tol 1e-10 vs 1e-12), N3 size guard for dense-degenerate fallback — fold into 5.5. Committed. Next: step 5.5 (m5_skqd.py + grid).
- 2026-11-17: M5 step 5.5 (scripts/m5_skqd.py, N3 guard, METHODS N1/N2) — tester reports/tests/034 PASS (grid 1620/1620 bit-identical to builder trial; §2/R002 reproduced: unit codecs exact over 1066 records, twelve within seed range). N1 (twelve streams sensitive to 1e-33 rounding weights across BLAS/CPU) → documented in METHODS §11 (coordinator), no sampler change. Committed; production grid next on clean worktree.
- 2026-11-17: M5 production grid on clean 88012b39: 18 jobs, 6 parallel (cores 9-14), longest 210 s; summary PASS (1620/1620, all checks true incl. provenance_clean, single commit); records identical to tester 034 grid. results/skqd committed. Next: M5 gate (tester full m1-m5 → auditor → benchmark).
- 2026-11-17: M5 gate suites on clean 49663548 (unit 379, m1-m5 324/324 slow incl.; logs scratch/coordinator/gate5) — tester reports/tests/035 PASS (summary recomputed independently, 0 mismatches; re-run bit-identical; all 78 results JSONs clean). Auditor 004 running; benchmark after.
- 2026-11-17: audit reports/audits/004-m5-gate.md PASS WITH NOTES (no blockers; independent package-only recomputation of 1040 records exact). Constraints for M6 (must honour): N1 recall tie-dependent → captured weight primary or recall as tie-closed range; N2 kato_temple key must NOT appear; quote variational_ok, weinstein only where gap_assumption_holds, kato_temple_exact_E1 labelled simulator-only; state 2x4 B=1 has no certified lower bound in grid; N4 shots are per circuit → also give total shots, "first value" is max over 5 seeds; N5 decoder no-sector caveats (operational = sector-known; denominator; 2x4 twelve sampled). N3 twelve 1e-33 reproducibility: documented OK. N6/N7 cosmetic. Benchmark 004 next.
- 2026-11-17: benchmark reports/benchmarks/004-m5-skqd.md PASS (grid 9.6 min one core vs plan ~2 h; longest job 149 s; output identical; no regression >20% except ks.reference 2x4 +16-22% from seeded ARPACK, ~0.05 s). Advisory: sparse switch at ~1000 would cut grid to ~145 s (not changed). M5 gate complete → tag fenc-milestone-5.
- 2026-11-17: M6 step 6.1 report script — tester reports/tests/036 PASS after fixes; builder R1-R4 wording (association not cause; rule of three per sector 3/2000 computed; false positive = package support_metrics thresholds read from source; rounding-floor exclusion counts 2x2 60/60, 2x3 5/60, 2x4 0/30). Coordinator: --check PASS (18 files), unit 15/15. Tester re-check reports/tests/037 PASS (R1-R4 recomputed; support_constants ReportError by monkeypatch; render deterministic). Optional W1 (print equal sector values once), W2 (support = at least 1-1e-3) → to M6 auditor. Committed.
- 2026-11-17: results/report/ (report + 15 CSV tables + 3 PDF figures) rendered on clean worktree of 468196c6, out dir outside the worktree; --check PASS there and in the repo. Next: M6 gate.
- 2026-11-17: M6 gate suites on clean a91615f1 (unit 394, m1-m5 324/324 incl. slow; lock diff empty; vendor sums OK; logs scratch/coordinator/gate6). Tester full reports/tests/038 PASS (718/718; re-render --check PASS in clean worktree; 5 numbers traced; audit 004 constraints met). Auditor reports/audits/005 PASS WITH NOTES (no blockers; all numbers recomputed independently). Notes N1 (cost comparison is partly construction not encoding; T5 compares plaquettes only; 2x2 package plaquette 14 CX cheaper than archives), N2 (B=1 gaps, e.g. 6.03e-3 at 2x4 g2=4, explain missing certificates), study-question points (twelve's lower error comes with larger subspace from the overlap rule; noiseless shots never rejected so decoder strength plays no part), N3-N6, W1, W2 → builder step 6.3 (prose only), tester re-check, re-render, then benchmark and tag.
- 2026-11-17: M6 step 6.3 (audit 005 notes) built; tester reports/tests/039 FAIL on D1 only (package plaquette CX subtraction mixes raw and lowered cp: 2x3 886 not 882, 2x4 66322 not 66314); all other new numbers verified (gaps, 335/2/23 of 360, 0 of 571982400 rejected, routes 1540/80/0). Back to builder with D1 + W-a..W-d.
- 2026-11-17: step 6.3 D1 fixed (package step lowered, cp=2 CX from ir_gates.cp: plaquette 14/886/66322) + W-a..W-d; tester reports/tests/040 PASS (mutation tests fail as they should; only D1/W lines changed). Committed (32a9e16e).
- 2026-11-17: results/report re-rendered on clean 32a9e16e (19 files, 2.1 s, --check PASS in worktree and repo, identical to builder render) and committed. Next: tester benchmark, tag fenc-milestone-6.
- 2026-11-17: benchmark reports/benchmarks/005-m6-report.md PASS (render median 3.7 s, check 3.5 s, 0.12 GiB; byte-identical; src/acceptance unchanged since M5). M6 gate complete → tag fenc-milestone-6. Next: planner on audit 003 N1 before M7 step 7.1.
- 2026-11-17: planner running: prompts/004-m7-pattern-complete-cover-evaluator-amendment.md (audit 003 N1 pattern-complete cover for verify + M7 evaluator, METHODS §8/§14 wording, new locked tests → fenc-acceptance-v3; tasks.get ValueError; proposer write-path hook check; --with-m7 fit).
- 2026-11-17: planner prompts/004 (research 003): pattern_cover (unit codecs: label cover + missed tc.qubits patterns; twelve: key with between-site occupations), negative control locked, M7 evaluator trial/full use pattern-complete sets, steps 7.0a-7.0d before 7.1 (7.0c regenerates 21 results/verify + re-renders M6 report; no table number may change). Tests: m3/test_pattern_cover.py 119 green; m7 *_patterns 117 red until steps; m1-m5 green on 5cc3b73b (scratch/planner/p004/logs). Owner questions Q8 (regenerate verify + re-render, default yes) and Q9 (proposer confinement by coordinator check, default) open, defaults in use. Locked fenc-acceptance-v3. Counters reset.
- 2026-11-17: M7 steps 7.0a+7.0b (stubs, ValueError for unknown task ids, verify.pattern_cover/data_patterns) — tester reports/tests/041 PASS (m7 19 green, 224 NotImplementedError only; independent cover check 51/51 rows, twelve ⊇ label cover in 84 cases; sign flip on missed pattern 1.0-2.0 vs label cover ≤1e-13). Committed. Next: step 7.0c (scripts use pattern_cover; regenerate 21 verify files, not committed before 7.0d).
- 2026-11-17: step 7.0c scripts committed (5eadada3; builder unit 460 pass; 2x2 comparison: errors unchanged except diag rows at 1e-16 from column order). 21 verify files regenerated on clean 5eadada3 (6 lanes cores 9-14, longest 312 s, all git_dirty_study false, cover pattern-complete; logs scratch/coordinator/s70c) and copied into results/verify (uncommitted until 7.0d). Builder on 7.0d (m6_report wording + checks); tester checks 7.0c files + 7.0d together.
- 2026-11-17: step 7.0d builder part done (renderer refuses non-pattern-complete/mixed verify sets; wording §3.5; unit 463). Coordinator rendered results/report in the tree: only report.md + provenance.csv differ from fenc-milestone-6 (all T*.csv and figures identical). Committed script + 21 verify + report in one commit; tester checks 7.0c+7.0d next.
- 2026-11-17: steps 7.0c-7.0d — tester reports/tests/042 PASS (84 hop rows gained columns = prototype sizes, 0 mismatches over 240 rows; errors ≤1e-10, max growth 1.13x; report diff = §3.4 only; renderer refuses old/mixed/bad-plaquette sets). Next: step 7.1 (evaluator).
- 2026-11-17: step 7.1 evaluator (twelve-hop, spinnet-hop; run_candidate CLI) — tester reports/tests/043 PASS (m7 39 green incl. slow, 204 NotImplementedError only; 38 adversarial programs, none wrong-but-valid; seed keys 544/5596). Soundness defects outside the locked tests → step 7.1b before 7.2 (evaluator frozen at 7.2): D1 gate set enforced only via Builder API (b._ops injection / subclass scored valid; unitary/reset raise uncaught ValueError), D2 SystemExit gives rc 0 with no output, D3 no timeout (program runs in-process). Trial mode: 2 angles; full: 3 + lattice. Committed.
- 2026-11-17: step 7.1b (worker subprocess, final-circuit gate check, BaseException → build_error) — tester reports/tests/044 FAIL: D1-D3 fixed, but N1 forged report (program writes meta.json/out.qpy; parent accepts short report → valid with 1 of 11 cases) and N2 NaN error → valid. N3 sys.audit bypass = known limitation (git-status check per proposer run). Timeout to scale with jobs; 'timeout' verdict to METHODS §14. Builder attempt 2.
- 2026-11-17: step 7.1b attempt 2 — tester reports/tests/045 PASS (N1 closed: guard denies all writes, parent validates report; N2 closed: non-finite → inexact; timeout 30+5×jobs; residual fd-forging only changes provenance, never validity — detectable by in-process rebuild; exit-code contract 110 runs). METHODS §14 'Evaluator isolation' note added by coordinator. Committed.
- 2026-11-17: step 7.2 (LSH tasks, spec/brief/archive, seeds) — tester reports/tests/046 PASS (seed keys 544/5596/29/504 = counts JSON; all seeds valid full mode, lattice ≤2.6e-14; adversarial LSH programs caught; lsh-diag target = independent H diagonal exactly; site_maps=None byte-identical; briefs carry 'This study's contract'). Notes N2-N4 fixed by builder (unit 561). Code committed = evaluator/tasks FROZEN for the loop; seed entries regenerated on clean worktree next.
- 2026-11-17: seed entries archived on clean worktree of 8e9e9dd3 (scratch/coordinator/seeds; PYTHONPATH=src needed): twelve-hop (544,1932,975,12) 2.1e-13; spinnet-hop (5596,209760,8412,9) 2.7e-13; lsh-transcoder (29,27,33,6) 2.6e-14; lsh-diag (504,5220,84,36) 1.6e-14; all valid, git_dirty_study false; archive --check consistent. Committed.
- 2026-11-17: step 7.3 ideation briefs rendered (twelve-hop, spinnet-hop); 2 proposer runs launched (budget: P1 1+20, P2 1+20 used 1 each). Pre-run git status snapshot scratch/coordinator/loop/pre_ideation_p12.txt.

## M7 proposer-run ledger (cap 52)
| task | ideation | rounds | runs used | best key | stop |
|---|---|---|---|---|---|
| twelve-hop (P1) | done: F1 endframe-givens, F2 spin1-diag, F3 fold-route, F4 shared-indicators (all kept) | 0 | 1 | (544,1932,975,12) seed | — |
| spinnet-hop (P2) | done: F1 vertex-frame, F2 class-mux, F3 canon-gadget, F4 walsh-mux (all kept) | 0 | 1 | (5596,209760,8412,9) seed | — |
| lsh-transcoder (P3) | after P1,P2 stop | 0 | 0 | (29,27,33,6) seed | — |
| lsh-diag (P4) | after P1,P2 stop | 0 | 0 | (504,5220,84,36) seed | — |
- 2026-11-17: step 7.3 ideation done; confinement check clean (only compress/ideation/ and scratch/proposer/ new; lock + vendor OK). Two empty stray files mk045.py/run45.sh in the repo root (created 14:35 during tester 045) removed. Families kept: 4 + 4 (recorded in ledger). Round-1 briefs rendered; round 1 starts (3 proposers in parallel, cores 15/16/17).
