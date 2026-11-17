# Vendored copy of su2qc-encoding at commit 0eb4b72

Source: `/home/digimonk/Projects/su2qc-encoding`, commit `0eb4b72` ("STATUS: E1 locked v21, report writers launched"),
extracted with `git archive 0eb4b72 <paths>` on 2026-11-16 by the coordinator of five_encodings_skqd_v1 (read only;
the source repository was not modified).

Scope: the three Kogut–Susskind encodings only (owner decision 2026-11-16): 12-qubit (Paulo), spin network, LSH.
Paths taken: `src/su2plaq` (whole package; rishon/fuzzy modules ride along but are not used), `refs/paulo`, `refs/trotter`,
`refs/su2_plaquette_*`, `tools/{pytest-safe,run-capped}`, `docs/METHODS{,-spinnet,-lsh}.md`, reports 1-3,
`compress/{programs,archive}/{twelve,spinnet}`, `compress/{specs,lean}`, `results/{twelve,spinnet,lsh,summary}`,
`pyproject.toml`, `pytest.ini`.  Removed after extraction: `results/spinnet/tester/` (28 MB of tester byproducts).

The package resolves its root as `parents[3]` of its modules, so this folder acts as its repository root.
Never edit files here; `SHA256SUMS` lists every file (`sha256sum -c SHA256SUMS` must pass).
Import with `sys.path.insert(0, "<this folder>/src")`.
