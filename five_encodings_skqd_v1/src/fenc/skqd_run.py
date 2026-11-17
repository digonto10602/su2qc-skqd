"""M5 -- noiseless SKQD comparison (plan 003 section 4.2, METHODS section 11); signatures fixed with the m5 tests.
Step 4.0: stubs only (every body raises NotImplementedError); implemented in plan 003 steps 5.2-5.4."""
from __future__ import annotations


def circuit_rng(seed: int, shots: int, c: int):
    """numpy.random.default_rng([seed, shots, c]) -- the generator of circuit c (plan 003 section 3.2)."""
    raise NotImplementedError("fenc.skqd_run.circuit_rng: plan 003 step 5.2")


def sample(name: str, Lx: int, psi, shots: int, rng) -> dict:
    """Noiseless sampling of the encoded state: {int key: count}; ValueError if |sum |psi|^2 - 1| > 1e-9."""
    raise NotImplementedError("fenc.skqd_run.sample: plan 003 step 5.2")


def subspace(name: str, Lx: int, counts: dict, twoB: int, refs):
    """(np.ndarray[int64] ascending, info): decoded labels union references; info = {"shots", "accepted",
    "rejected": {reason: shots}, "strings"}."""
    raise NotImplementedError("fenc.skqd_run.subspace: plan 003 step 5.3")


def solve(Lx: int, g2: float, twoB: int, indices, m=None) -> dict:
    """Ritz energy and certificates of the sector Hamiltonian restricted to `indices` (plan 003 section 4.2)."""
    raise NotImplementedError("fenc.skqd_run.solve: plan 003 step 5.3")


def run_cell(name: str, Lx: int, g2: float, twoB: int, shots: int, seed: int, m=None, keep: bool = False) -> dict:
    """solve(...) of the merged sample plus bookkeeping; keep=True adds "indices"."""
    raise NotImplementedError("fenc.skqd_run.run_cell: plan 003 step 5.4")
