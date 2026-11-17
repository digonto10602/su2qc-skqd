"""12-qubit (Paulo) encoding with quarks, METHODS section 4 -- steps 2.3, 2.4."""
from __future__ import annotations

from .base import Codec


class TwelveCodec(Codec):
    name = "twelve"

    def __init__(self, Lx: int):
        raise NotImplementedError("fenc.codecs.twelve: plan 002 steps 2.3-2.4")
