"""M5 -- noiseless SKQD comparison (plan 002 section 4.4, METHODS section 11); signatures fixed with the m5 tests."""
from __future__ import annotations


def sample(name: str, Lx: int, psi, shots: int, rng) -> dict:
    """Noiseless sampling of the encoded state: {int key: count}."""
    raise NotImplementedError("fenc.skqd_run.sample: plan 002 step 5.1")


def subspace(name: str, Lx: int, counts: dict, twoB: int, refs):
    """(np.ndarray indices, dict rejections): decoded labels union references."""
    raise NotImplementedError("fenc.skqd_run.subspace: plan 002 step 5.2")


def run_cell(name: str, Lx: int, g2: float, twoB: int, shots: int, seed: int) -> dict:
    """ER, E0, error, size, recall, rH, weinstein, variational_ok."""
    raise NotImplementedError("fenc.skqd_run.run_cell: plan 002 step 5.2")
