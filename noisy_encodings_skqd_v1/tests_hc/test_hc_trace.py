"""Unit tests of the trace checker src/hc_trace.py (small hand-made gate lists; no builder, no simulation)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import hc_trace as T  # noqa: E402


def test_cancel_across_commuting_gates():
    parent = [("cx", [0, 1], None), ("rz", [0], 0.3), ("x", [1], None), ("cx", [0, 2], None), ("cx", [0, 1], None)]
    cand = [("rz", [0], 0.3), ("x", [1], None), ("cx", [0, 2], None)]
    r = T.check(parent, cand, [{"op": "cancel_cx", "i": 0, "j": 4}])
    assert r["accepted"], r
    assert set(r["rules_used"]) == {"C1", "R2", "R3", "R4"}


def test_cancel_blocked_by_gate_on_target():
    parent = [("cx", [0, 1], None), ("rz", [1], 0.3), ("cx", [0, 1], None)]
    r = T.check(parent, [("rz", [1], 0.3)], [{"op": "cancel_cx", "i": 0, "j": 2}])
    assert not r["accepted"] and "does not commute" in r["reason"]


def test_illegal_swap_rejected_legal_swap_accepted():
    parent = [("cx", [0, 1], None), ("cx", [1, 2], None)]
    r = T.check(parent, parent[::-1], [{"op": "swap", "i": 0}])
    assert not r["accepted"] and "do not commute" in r["reason"]
    parent2 = [("cx", [0, 1], None), ("cx", [0, 2], None)]
    assert T.check(parent2, parent2[::-1], [{"op": "swap", "i": 0}])["accepted"]


def test_merge_and_blocked_merge():
    parent = [("rz", [0], 0.25), ("cx", [1, 2], None), ("rz", [0], 0.5)]
    assert T.check(parent, [("rz", [0], 0.75), ("cx", [1, 2], None)], [{"op": "merge_1q", "i": 0, "j": 2}])["accepted"]
    parent_b = [("rz", [0], 0.25), ("cx", [0, 2], None), ("rz", [0], 0.5)]
    r = T.check(parent_b, [("rz", [0], 0.75), ("cx", [0, 2], None)], [{"op": "merge_1q", "i": 0, "j": 2}])
    assert not r["accepted"]


def test_cx_resynth_same_and_wrong_permutation():
    run = [("cx", [0, 1], None), ("cx", [1, 0], None), ("cx", [0, 1], None)]      # = swap(0, 1)
    swap_other = [[1, 0], [0, 1], [1, 0]]
    assert T.check(run, [("cx", [1, 0], None), ("cx", [0, 1], None), ("cx", [1, 0], None)],
                   [{"op": "cx_resynth", "start": 0, "stop": 3, "new": swap_other}])["accepted"]
    r = T.check(run, [("cx", [0, 1], None)], [{"op": "cx_resynth", "start": 0, "stop": 3, "new": [[0, 1]]}])
    assert not r["accepted"] and "permutation" in r["reason"]


def test_final_mismatch_rejected():
    parent = [("rz", [0], 0.1)]
    r = T.check(parent, [("rz", [0], 0.1 + 1e-9)], [])
    assert not r["accepted"] and "parameters differ" in r["reason"]
