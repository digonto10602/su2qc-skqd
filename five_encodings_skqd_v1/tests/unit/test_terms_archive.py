"""Step 4.1: fenc.terms.archive (sha256-checked vendored archive) and the twelve compressed plaquette."""
import hashlib
import json
import pathlib
import shutil

import pytest

import fenc  # noqa: F401
from fenc import counts
from fenc.terms import archive, build_term
from fenc.terms import twelve

REAL = pathlib.Path(__file__).resolve().parents[2] / "vendor" / "su2qc-encoding-0eb4b72"
ENTRY = "r05-F4-005"


def _fake_vendor(tmp_path, program_bytes=None):
    """A copy of one archive entry and its program under tmp_path, laid out like the vendored tree."""
    e = json.loads((REAL / "compress/archive/twelve/entries" / f"{ENTRY}.json").read_text())
    (tmp_path / "compress/archive/twelve/entries").mkdir(parents=True)
    shutil.copy(REAL / "compress/archive/twelve/entries" / f"{ENTRY}.json", tmp_path / "compress/archive/twelve/entries")
    dst = tmp_path / e["program_path"]
    dst.parent.mkdir(parents=True)
    dst.write_bytes((REAL / e["program_path"]).read_bytes() if program_bytes is None else program_bytes)
    return e


def test_entry_returns_json_and_absolute_path():
    e = archive.entry("twelve", ENTRY)
    assert e["id"] == ENTRY and e["valid"] is True and e["metrics_raw"]["cx"] == 111
    assert pathlib.Path(e["path"]).is_absolute()
    assert hashlib.sha256(pathlib.Path(e["path"]).read_bytes()).hexdigest() == e["program_sha256"]


def test_entry_unknown_id_is_a_value_error():
    with pytest.raises(ValueError):
        archive.entry("twelve", "r99-F9-999")


def test_entry_untouched_copy_passes_and_modified_program_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "VENDOR", tmp_path)
    e = _fake_vendor(tmp_path)
    assert archive.entry("twelve", ENTRY)["program_sha256"] == e["program_sha256"]
    prog = tmp_path / e["program_path"]
    prog.write_bytes(prog.read_bytes() + b"\n# modified\n")
    with pytest.raises(ValueError, match="sha256"):
        archive.entry("twelve", ENTRY)
    with pytest.raises(ValueError, match="sha256"):
        archive.program_circuit("twelve", ENTRY, 0.0, 0.1)


def test_program_circuit_shape_and_counts():
    qc, nd, no = archive.program_circuit("twelve", ENTRY, 0.0, 0.3)
    assert (nd, no) == (12, 16) and qc.num_qubits == 12 + 16 + 4
    lm = counts.logical(qc)
    assert (lm["cx"], lm["n_rot"], lm["t_fixed"]) == (111, 9, 104)


def test_program_circuit_writes_nothing_into_the_vendored_tree():
    before = sorted(p for p in REAL.rglob("*.pyc"))
    archive.program_circuit("twelve", ENTRY, 0.0, 0.2)
    assert sorted(p for p in REAL.rglob("*.pyc")) == before


@pytest.mark.parametrize("Lx", (2, 3))
def test_twelve_compressed_plaquette_layout(Lx):
    tc = build_term("twelve", Lx, "plaq", 0, 0.4, 4.0, variant="compressed")
    assert len(tc.qubits) == 12 and tc.n_anc == 4 and tc.circuit.num_qubits == 16
    assert tc.meta["variant"] == "compressed" and tc.meta["archive_id"] == ENTRY
    assert tc.meta["program_sha256"] == archive.entry("twelve", ENTRY)["program_sha256"]
    g = counts.logical(tc.circuit)
    assert (g["cx"], g["n_rot"], g["t_fixed"]) == (111, 9, 104)


def test_plaquette_archive_outer_modes():
    with pytest.raises(ValueError):
        twelve.plaquette_archive(2, 0, 0.4, 4.0, outer="bogus")
    with pytest.raises(NotImplementedError):
        twelve.plaquette_archive(2, 0, 0.4, 4.0, outer="zero")


def test_plaquette_archive_outer_none_refuses_a_program_with_a_gate_on_an_outer_wire():
    # r05-F2-005 reads outer wires (13, 15, 21, 23): outer="none" must refuse it
    with pytest.raises(ValueError, match="outer"):
        twelve.plaquette_archive(2, 0, 0.4, 4.0, entry_id="r05-F2-005", outer="none")


def test_compressed_diag_and_hop_are_not_in_step_4_1():
    with pytest.raises(NotImplementedError):
        build_term("twelve", 2, "diag", 0, 0.4, 4.0, variant="compressed")
