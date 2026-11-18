"""Fixed parameters of the study (plan 002 section 4, docs/METHODS.md sections 1 and 11)."""
from __future__ import annotations

LATTICES = (2, 3, 4)                       # 2 x Lx ladders
ENCODINGS = ("twelve", "spinnet", "lsh")
# (g^2 -> m): the package's parameter line m = 3 g^2 / 16 (skqd.exact.mass_default)
POINTS = {4.0: 0.75, 2.0: 0.375}
SECTORS = (0, 2)                           # 2B = 0 (B = 0), 2 (B = 1)
KMAX = 4                                   # Krylov-like coarse steps k = 1..KMAX
SEED = 20261116
SHOTS = (10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000)   # shots per circuit (plan 003 section 3.2)
SEEDS = tuple(range(20261116, 20261121))   # 5 seeds
CZ_SEEDS = (7, 8, 9)                       # transpiler seeds of gate S2
TOL_EXACT = 1e-10
VARIANTS = ("general", "compressed", "m7")
ARCHIVE = {"twelve": "r05-F4-005", "spinnet": "r02-F1-002"}   # su2qc-encoding archive entries of variant "compressed"
# variant "m7" (step 7.6): {task id: archive entry id} pins the entry of a loop task; a task that is absent (or None) uses `fenc.compress.archive.best(task)`
# at build time (the valid entry with the smallest key, ties by id).  The only place where the choice of the m7 entries can be changed.
M7_PIN: dict = {}
TOL_W = 1e-6                               # plan section 7, T2
TOL_DT = 1e-8
