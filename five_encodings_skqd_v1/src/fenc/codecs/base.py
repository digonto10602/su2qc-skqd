"""Codec interface (plan 002 section 4.2)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np


class Reject(Exception):
    """A bit string is not decoded; str(e) is the reason."""


@dataclass(frozen=True)
class Decoded:
    indices: tuple      # ascending basis indices
    overlaps: tuple     # <string | enc(b)> for those indices (1.0 for unit codecs)


class Codec:
    """Common interface.  Attributes (set by subclasses): name, Lx, n_qubits, unit (bool), basis (skqd Basis),
    reasons (tuple of rejection reasons)."""

    name: str = ""
    Lx: int = 0
    n_qubits: int = 0
    unit: bool = False
    reasons: tuple = ()

    def layout(self) -> dict:
        raise NotImplementedError

    def encode(self, k: int):
        """(keys int64, amps complex128): distinct bit strings and amplitudes of basis state k."""
        raise NotImplementedError

    def decode(self, key: int, target_twoB: Optional[int] = None) -> Decoded:
        """Decode one bit string; raises Reject(reason)."""
        raise NotImplementedError

    def accepts(self, keys: np.ndarray, target_twoB: Optional[int] = None) -> np.ndarray:
        """Vectorised boolean acceptance; must handle 2^24 keys in chunks of 2^20."""
        raise NotImplementedError

    def support_count(self, twoB: int) -> int:
        raise NotImplementedError
