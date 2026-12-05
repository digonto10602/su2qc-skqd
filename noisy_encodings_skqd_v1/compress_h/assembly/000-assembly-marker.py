"""Marker program of the assembler (src/hc_assemble.py): evaluate_program(..., assembly=...) builds every case from
the archived pieces and the adopted passes; this file only satisfies the program contract and is never run on a gate
list of its own.

SUMMARY: marker of an assembled unit (pieces = archived segments, then the adopted passes).
WHY: segments exact on the valid states compose to an exact unit (compose_exact_on_invariant); checked end to end.
"""
FAMILY = "assembly"
PARENT = None
KIND = "pass"
SEGMENTS = ["layer:*"]
RULES = []


def rewrite(ir, ctx):
    return ir
