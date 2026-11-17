# five_encodings_skqd_v1

A separate study, kept apart from the main package: SKQD (sample-based Krylov quantum diagonalization) for SU(2) +
staggered quarks on the 2x2, 2x3 and 2x4 ladders, built in the three Kogut–Susskind qubit encodings studied in
`~/Projects/su2qc-encoding` — **12-qubit (Paulo, $|j,m_L,m_R\rangle$ per link)**, **spin network**, **loop-string-hadron
(LSH)** — each with its general circuits and its compressed circuits, compared on qubits, gate counts, decoder strength
and SKQD energies.

- Plan: `prompts/001-five-encodings-ladder-skqd-plan.md` (approved 2026-11-16 with the scope cut to the KS encodings;
  rishon and fuzzy dropped). Detailed plan: the highest-numbered file in `prompts/`.
- State: `notes/STATUS.md` (physics loop of `~/.claude/CLAUDE.md`, this folder only).
- The package (`../src/skqd/`) is imported read-only; nothing outside this folder is modified.
- su2qc-encoding code is vendored at `vendor/su2qc-encoding-0eb4b72/` (see its `SOURCE.md`), never imported live.
- This folder carries no gate status of the package; its numbers are not package results.

Machine rules (omnicommander, 20 cores, 31 GiB): this session's agents use cores **9-17** only (`taskset -c 9-17`);
cores 0-8 belong to the su2qc-encoding session, 18-19 are kept free for Digonto. Heavy jobs run through
`vendor/su2qc-encoding-0eb4b72/tools/run-capped` (shared 24 GB `su2qc.slice`); pytest through `tools/pytest-safe`.
