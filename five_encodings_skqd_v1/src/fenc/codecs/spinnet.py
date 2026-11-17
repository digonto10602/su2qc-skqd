"""Spin-network encoding = skqd.codec_dedup.DedupCodec, METHODS section 5 -- step 2.1."""
from __future__ import annotations

from .base import Codec


class SpinnetCodec(Codec):
    name = "spinnet"

    def __init__(self, Lx: int):
        raise NotImplementedError("fenc.codecs.spinnet: plan 002 step 2.1")
