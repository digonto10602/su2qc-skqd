# STATUS — five_encodings_skqd_v1

Last updated: 2026-11-16 (coordinator, omnicommander)

## Goal
SKQD for SU(2) + staggered quarks on 2x2, 2x3, 2x4 ladders ($j_{\max}=\tfrac12$, $g^2=4$ and 2, $m=0.75$, sectors
$B=0$, $B=1$) in the three Kogut–Susskind encodings of su2qc-encoding — 12-qubit, spin network, LSH — with their
general and compressed circuits; compare qubits, gate counts, decoder strength, SKQD energies.

## Plan in force
`prompts/001-five-encodings-ladder-skqd-plan.md` (approved with scope cut, see Decisions) until the planner's 002 lands.

## Current milestone / step
M0 step 0.1 DONE (folder, README, vendor copy at 0eb4b72 with SHA256SUMS, STATUS). Step 0.2/0.3: planner kickoff running.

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

## Known issues
- Vendored `build_UB` circuits use macro gates (ccx, rccx, mcx); CX counts must come from the lowered circuit
  (su2plaq metrics), not raw `count_ops` (smoke test: twelve 50 / spinnet 12 macro-level cx).
- 12-qubit compressed best r05-F2-005 reads 4 outer bits (16 blocks): validity on the ladder is open (plan M4.1).
- LSH has no compressed circuit in su2qc-encoding (its M8 loop never ran).

## Next action
Planner kickoff (prompts/002, METHODS, locked tests m1–m3) → acceptance-lock → builder step 1.1.

## Log
- 2026-11-16: plan 001 written, reviewed, approved with scope cut. Vendor copy `vendor/su2qc-encoding-0eb4b72/` (287 files,
  4.4 MB, `results/spinnet/tester/` dropped); smoke import of su2plaq twelve/spinnet/lsh circuits + skqd codec_dedup/krylov/skqd OK.
