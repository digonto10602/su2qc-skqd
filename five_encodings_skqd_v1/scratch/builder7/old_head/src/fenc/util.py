"""Small helpers."""
from __future__ import annotations


def strict_abs_diffs(a, b) -> list:
    """|a_i - b_i| for two sequences that must have the same length (ValueError otherwise; no silent truncation)."""
    a, b = list(a), list(b)
    if len(a) != len(b):
        raise ValueError(f"length mismatch: {len(a)} != {len(b)}")
    return [abs(x - y) for x, y in zip(a, b)]
