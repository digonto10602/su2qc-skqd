"""Tests of the Perlmutter part of scripts/h_report.py (workstream H, step H8): the report reads the import records and
the merged cells, and refuses a number that is not a JSON leaf.  Fast, no simulation, no random numbers."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "scripts"))

import h_report as HR           # noqa: E402


def test_perlmutter_run_reads_both_imports():
    pm = HR.perlmutter_run()
    assert [s["tag"] for s in pm] == ["first", "n4"]
    for st in pm:
        assert st["verify"]["status"] == "PASS"
        assert st["verify"]["chunks_imported"] == st["verify"]["chunks_planned"]
        for j in st["jobs"]:
            assert j["slurm_state"] == "COMPLETED" and j["exit_code"] == 0 and j["sha256_ok"] and j["node_hours"] > 0
    assert sum(j["manifest_chunks"] for st in pm for j in st["jobs"]) == sum(
        st["verify"]["chunks_imported"] for st in pm)


def test_n4_cells_match_their_own_check_and_the_rule():
    cells = HR.n4_cells()
    assert cells, "no cell with Perlmutter chunks found"
    for x in cells:
        n4 = x["N4"]
        assert n4["status"] in ("PASS", "FLAGGED")
        assert (n4["status"] == "PASS") == (n4["se_E_PS"] <= n4["tolerance"])      # the plan's N4 rule, per cell
        assert x["cell"]["N_f"] == n4["N_f_used"] and x["first_merge"] is not None


def test_number_scan_rejects_an_unregistered_number():
    N = HR.Numbers({1.5})
    s = N.f(1.5, 1, "leaf")
    _, bad = HR.scan(f"value {s} and also 2.5", N)
    assert len(bad) == 1 and bad[0].startswith("2.5")
    with pytest.raises(SystemExit):
        N.f(2.5, 1, "not a leaf")
