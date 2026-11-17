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


# ---------------------------------------------------------------- step 1.5 (audit 001 N1, N2, N3, N5)
def test_provenance_records_eigensolver_hashes_and_package_commit():
    import hashlib
    p = provenance(command="x")
    assert "FIXED start vector" in p["eigensolver"] and "v0" in p["eigensolver"] and "unseeded" in p["eigensolver"]
    want = hashlib.sha256((paths.DATA / "references.json").read_bytes()).hexdigest()
    assert p["sha256"]["data/references.json"] == want
    assert p["package_commit"] and p["git_dirty_data"] in (True, False) and p["provenance_errors"] == []


def test_provenance_records_thread_settings(monkeypatch):
    monkeypatch.setenv("OMP_NUM_THREADS", "1"); monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    monkeypatch.delenv("MKL_NUM_THREADS", raising=False)
    t = provenance(command="x")["threads"]
    assert t["OMP_NUM_THREADS"] == "1" and t["OPENBLAS_NUM_THREADS"] == "1" and t["MKL_NUM_THREADS"] is None
    assert isinstance(t["threadpoolctl"], (list, str))
    assert "FIXED BLAS thread count" in provenance(command="x")["eigensolver"]


def test_provenance_extra_file_hash(tmp_path):
    f = tmp_path / "a.txt"; f.write_text("abc")
    p = provenance(files=[f])
    assert p["sha256"][str(f)] == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_provenance_git_failure_is_recorded_not_hidden(monkeypatch):
    import fenc.provenance as pv
    monkeypatch.setattr(pv.paths, "REPO", paths.REPO / "does-not-exist")
    p = pv.provenance(command="x")
    assert p["git_commit"] is None and p["package_commit"] is None
    assert p["provenance_errors"], "a failed git call must be reported"


def test_strict_abs_diffs():
    from fenc.util import strict_abs_diffs
    assert strict_abs_diffs([1.0, 2.0], [1.5, 1.0]) == [0.5, 1.0]
    with pytest.raises(ValueError):
        strict_abs_diffs([1.0, 2.0, 3.0], [1.0, 2.0])


def _script():
    import importlib.util
    spec = importlib.util.spec_from_file_location("m1_references", paths.STUDY / "scripts" / "m1_references.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cell(**over):
    d = {"max_diff_energies": 1e-14, "diff_W": 1e-13, "diff_dt": 1e-15, "diff_m": 0.0, "dim_equal": True}
    d.update(over)
    return {"vs_stored": d}


def test_script_pass_logic():
    mod = _script()
    cells = {f"c{i}": _cell() for i in range(8)}
    cells["none"] = {"vs_stored": None}
    assert mod.summarise(cells, [])["status"] == "PASS"
    for bad in ({"max_diff_energies": 1e-9}, {"diff_W": 1e-5}, {"diff_dt": 1e-7}, {"dim_equal": False}, {"diff_m": 1e-3}):
        c = dict(cells); c["c0"] = _cell(**bad)
        assert mod.summarise(c, [])["status"] == "FAIL", bad
    assert mod.summarise(cells, ["git failed"])["status"] == "FAIL"
    assert mod.summarise({k: v for k, v in cells.items() if k != "c0"}, [])["status"] == "FAIL"   # wrong number of stored cells


def test_script_runs_into_a_temp_file(tmp_path, monkeypatch):
    """The whole script (12 cells, 2x4 included, ~10 s) writes to a temp path; the committed results file is untouched."""
    mod = _script()
    out = tmp_path / "ks.json"
    monkeypatch.setattr(mod, "OUT", out)
    assert mod.main() == 0
    d = json.load(open(out))
    assert d["summary"]["status"] == "PASS" and d["summary"]["checks"]["dt"] and d["summary"]["checks"]["W"]
    assert "data/references.json" in d["provenance"]["sha256"] and "scripts/m1_references.py" in "".join(d["provenance"]["sha256"])


def test_full_space_check_rejects_other_lattices():
    import fenc.ks as ks
    for Lx in (3, 4, 1):
        with pytest.raises(ValueError):
            ks.full_space_check(Lx)


def test_cached_groups_cannot_be_corrupted():
    import numpy as np
    import fenc.ks as ks
    g1 = ks.groups(2, 4.0)
    ref = g1[0].toarray().copy()
    g1[0].data *= 7.0                      # caller mutates its own copy
    g1[1].data[:] = 0.0
    g2 = ks.groups(2, 4.0)
    assert np.array_equal(g2[0].toarray(), ref)
    assert g2[1].nnz > 0 and np.abs(g2[1].data).max() > 0
    # the cache itself is read-only, and the package matrices are not frozen by us
    cached = ks._groups(2, 4.0, 0.75)
    with pytest.raises(ValueError):
        cached[0].data[0] = 1.0
    assert ks.model(2).terms.hop[0].data.flags.writeable
    # step still works from the frozen cache and equals a step through the copies
    from skqd.krylov import apply_groups
    psi = np.zeros(ks.model(2).basis.dim, dtype=complex); psi[5] = 1
    assert np.linalg.norm(ks.step(2, 4.0, psi, 0.3) - apply_groups(ks.groups(2, 4.0), psi, 0.3)) < 1e-13
