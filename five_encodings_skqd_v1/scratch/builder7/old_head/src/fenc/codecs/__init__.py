"""Codecs of the three Kogut-Susskind encodings (plan 002 section 4.2)."""
from __future__ import annotations

import functools

from .base import Codec, Decoded, Reject

NAMES = ("twelve", "spinnet", "lsh")


@functools.lru_cache(maxsize=None)
def get_codec(name: str, Lx: int) -> Codec:
    """Codec of encoding `name` ('twelve', 'spinnet', 'lsh') on the 2 x Lx ladder, cached."""
    if name == "twelve":
        from .twelve import TwelveCodec as cls
    elif name == "spinnet":
        from .spinnet import SpinnetCodec as cls
    elif name == "lsh":
        from .lsh import LshCodec as cls
    else:
        raise ValueError(f"unknown encoding {name!r}; expected one of {NAMES}")
    return cls(int(Lx))


__all__ = ["Codec", "Decoded", "Reject", "get_codec", "NAMES"]
