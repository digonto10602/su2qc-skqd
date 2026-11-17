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
    tz = twelve.plaquette_archive(2, 0, 0.4, 4.0, outer="zero")        # r05-F4-005 is outer-blind: zero keeps the wires
    assert tz.circuit.num_qubits == 32 and tz.n_anc == 20 and len(tz.qubits) == 12


def test_plaquette_archive_outer_none_refuses_a_program_with_a_gate_on_an_outer_wire():
    # r05-F2-005 reads outer wires (13, 15, 21, 23): outer="none" must refuse it
    with pytest.raises(ValueError, match="outer"):
        twelve.plaquette_archive(2, 0, 0.4, 4.0, entry_id="r05-F2-005", outer="none")


def test_compressed_diag_and_hop_are_not_in_step_4_1():
    with pytest.raises(NotImplementedError):
        build_term("twelve", 2, "diag", 0, 0.4, 4.0, variant="compressed")


# ------------------------------------------------------------------------------------------------ step 4.2: outer modes
F2 = "r05-F2-005"
# (Lx, plaquette) -> (number of 3-valent corners among c00, c11)
N3 = {(2, 0): 0, (3, 0): 1, (3, 1): 1, (4, 0): 1, (4, 1): 2, (4, 2): 1}


def _cx_ops(qc):
    return [tuple(qc.find_bit(q).index for q in i.qubits) for i in qc.data if i.operation.name == "cx"]


@pytest.mark.parametrize("Lx,P", sorted(N3))
def test_gauss_rewiring_map(Lx, P):
    from fenc.codecs import get_codec

    codec = get_codec("twelve", Lx)
    pl = codec.lat.plaquettes[P]
    ends = codec.lat.ends()
    links = {pl[k] for k in "brtl"}
    extra, wmap = twelve.gauss_rewiring(codec, P)
    assert sorted(wmap) == [13, 15, 21, 23]
    assert len(set(extra)) == len(extra) == 4 + N3[(Lx, P)]
    for corner, (wa, wb) in twelve.GAUSS_READS.items():
        x = pl[corner]
        m0 = codec.mode0 + 2 * x
        third = [3 * l + 2 for l, _ in ends[x] if l not in links]
        assert wmap[wa] == [m0] and wmap[wb] == [m0 + 1] + third
    assert all(q in extra for qs in wmap.values() for q in qs)


@pytest.mark.parametrize("Lx,P", [(2, 0), (3, 0), (3, 1)])
def test_gauss_law_parity_behind_the_rewiring(Lx, P):
    """On encoded states of both sectors, j_a xor j_b xor n_{x,0} xor n_{x,1} xor j_third = 0 at the corners c00, c11, i.e.
    the XOR of the two read wires' replacements equals j(a) xor j(b) of the plaquette links at that corner."""
    import numpy as np
    from fenc.codecs import get_codec

    codec = get_codec("twelve", Lx)
    pl = codec.lat.plaquettes[P]
    ends = codec.lat.ends()
    links = {pl[k] for k in "brtl"}
    for twoB in (0, 2):
        for k in np.asarray(codec.basis.sector(twoB))[:60]:
            keys, _ = codec.encode(int(k))
            for key in np.asarray(keys, dtype=np.int64)[:40]:
                bit = lambda q: (int(key) >> q) & 1
                for corner in ("c00", "c11"):
                    x = pl[corner]
                    inner = [3 * l + 2 for l, _ in ends[x] if l in links]
                    third = [3 * l + 2 for l, _ in ends[x] if l not in links]
                    n = bit(codec.mode0 + 2 * x) ^ bit(codec.mode0 + 2 * x + 1)
                    lhs = 0
                    for q in inner:
                        lhs ^= bit(q)
                    rhs = n
                    for q in third:
                        rhs ^= bit(q)
                    assert lhs == rhs


@pytest.mark.parametrize("Lx,P", sorted(N3))
def test_plaquette_archive_outer_zero_and_gauss_structure(Lx, P):
    tz = twelve.plaquette_archive(Lx, P, 0.4, 4.0, entry_id=F2, outer="zero")
    assert len(tz.qubits) == 12 and tz.n_anc == 16 + 3 and tz.circuit.num_qubits == 31
    assert tz.meta["outer"] == "zero" and tz.meta["archive_id"] == F2
    tg = twelve.plaquette_archive(Lx, P, 0.4, 4.0, entry_id=F2, outer="gauss")
    ne = 4 + N3[(Lx, P)]
    assert len(tg.qubits) == 12 + ne and tg.n_anc == 3 and tg.circuit.num_qubits == 12 + ne + 3
    assert counts.logical(tg.circuit)["cx"] == 111 + 2 * N3[(Lx, P)] == counts.logical(tz.circuit)["cx"] + 2 * N3[(Lx, P)]
    # no gate of the rewired circuit touches a wire beyond the extra wires except the program's ancillas, and the extra
    # wires are only ever control qubits of cx
    for inst in tg.circuit.data:
        idx = [tg.circuit.find_bit(q).index for q in inst.qubits]
        if any(12 <= i < 12 + ne for i in idx):
            assert inst.operation.name == "cx" and 12 <= idx[0] < 12 + ne and not (12 <= idx[1] < 12 + ne)


def test_plaquette_archive_gauss_refuses_a_program_that_is_not_read_only_on_outer_wires(monkeypatch):
    """A program with a non-cx gate on an outer wire is not covered by the rewiring: ValueError."""
    from qiskit import QuantumCircuit

    qc = QuantumCircuit(12 + 16 + 3)
    qc.h(13)
    monkeypatch.setattr(archive, "program_circuit", lambda *a, **k: (qc, 12, 16))
    with pytest.raises(ValueError, match="rewiring"):
        twelve.plaquette_archive(2, 0, 0.4, 4.0, entry_id=F2, outer="gauss")
