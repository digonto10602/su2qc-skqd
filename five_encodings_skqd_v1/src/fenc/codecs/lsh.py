"""Loop-string-hadron encoding with quarks, METHODS section 6 -- step 2.2."""
from __future__ import annotations

from .base import Codec


class LshCodec(Codec):
    name = "lsh"

    def __init__(self, Lx: int):
        raise NotImplementedError("fenc.codecs.lsh: plan 002 step 2.2")
