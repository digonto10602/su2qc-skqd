"""Step 1.3/1.4 helpers: provenance block and the shape of the M1 results file (when present)."""
import json

import pytest

from fenc import paths
from fenc.provenance import provenance


def test_provenance_keys():
    p = provenance(command="x", parameters={"a": 1}, seeds=[1])
    for k in ("git_commit", "git_dirty_study", "package_commit", "command", "parameters", "seeds", "hostname", "timestamp_utc"):
        assert k in p
    assert p["parameters"] == {"a": 1} and p["seeds"] == [1]


def test_ks_references_json_if_present():
    f = paths.RESULTS / "models" / "ks_references.json"
    if not f.exists():
        pytest.skip("results/models/ks_references.json not produced yet (run scripts/m1_references.py)")
    d = json.load(open(f))
    assert len(d["cells"]) == 12 and d["summary"]["n_cells_with_stored_value"] == 8
    assert d["summary"]["max_abs_diff_energies"] <= 1e-10
    for c in d["cells"].values():
        assert len(c["energies"]) == 6 and c["E0"] == c["energies"][0]


def test_full_space_check_signature():
    import inspect

    import fenc.ks as ks
    assert list(inspect.signature(ks.full_space_check).parameters) == ["Lx"]
