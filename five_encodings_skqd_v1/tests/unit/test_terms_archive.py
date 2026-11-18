"""Step 4.1: fenc.terms.archive (sha256-checked vendored archive) and the twelve compressed plaquette."""
import hashlib
import json
import pathlib
import shutil

import pytest

import fenc  # noqa: F401
from fenc import counts
from fenc.terms import archive, build_step, build_term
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


def test_unknown_variant_is_refused_twelve():
    with pytest.raises(ValueError):
        build_term("twelve", 2, "diag", 0, 0.4, 4.0, variant="nope")      # "m7" exists since plan 003 step 7.6 (tests/unit/test_terms_m7.py)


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


# ------------------------------------------------------------------------------------------------ step 4.2 follow-up (N1)
def _fake_program(monkeypatch, gates, n_anc=3):
    """Patch archive.program_circuit to return a 12 + 16 + n_anc wire circuit with the given (name, wires) gates."""
    from qiskit import QuantumCircuit

    qc = QuantumCircuit(12 + 16 + n_anc)
    for name, w in gates:
        getattr(qc, name)(*w)
    monkeypatch.setattr(archive, "program_circuit", lambda *a, **k: (qc, 12, 16))


@pytest.mark.parametrize("gates", [
    [("cx", (13, 5))],                                   # lone read
    [("cx", (13, 5)), ("cx", (15, 6))],                  # pair on different targets
    [("cx", (13, 5)), ("h", (5,)), ("cx", (15, 5))],     # not adjacent
    [("cx", (13, 5)), ("cx", (21, 5))],                  # wires of different corners
    [("cx", (13, 5)), ("cx", (13, 5))],                  # same wire twice
    [("cx", (13, 28))],                                  # target is an ancilla but the read is alone
])
def test_gauss_refuses_reads_that_are_not_adjacent_same_target_pairs(monkeypatch, gates):
    _fake_program(monkeypatch, gates)
    with pytest.raises(ValueError, match="rewiring"):
        twelve.plaquette_archive(2, 0, 0.4, 4.0, entry_id=F2, outer="gauss")


@pytest.mark.parametrize("pair", [((13, 5), (15, 5)), ((15, 28), (13, 28)), ((21, 5), (23, 5)), ((23, 6), (21, 6))])
def test_gauss_accepts_adjacent_pairs_in_either_order(monkeypatch, pair):
    _fake_program(monkeypatch, [("cx", pair[0]), ("cx", pair[1])])
    tc = twelve.plaquette_archive(2, 0, 0.4, 4.0, entry_id=F2, outer="gauss")
    assert len(tc.qubits) == 16 and tc.n_anc == 3
    assert len(_cx_ops(tc.circuit)) == 2                 # 2x2: the corners are 2-valent: one mode qubit per read wire


def test_gauss_on_an_outer_blind_entry_is_a_value_error_not_unused_wires():
    with pytest.raises(ValueError, match="no outer wire"):
        twelve.plaquette_archive(3, 0, 0.4, 4.0, entry_id=ENTRY, outer="gauss")


def test_gauss_parity_exhaustive_on_every_valid_state_2x2_2x3():
    """j_b xor j_l = (read wires 13, 15 of corner c00) and j_r xor j_t = (21, 23 of c11), with j taken from the basis label and
    the rewired bits from every key of every encoded state of both sectors (tester 023, check 3a, 2x2 and 2x3)."""
    from fenc.codecs import get_codec
    from fenc.ks import model

    for Lx in (2, 3):
        M = model(Lx)
        codec = get_codec("twelve", Lx)
        states = [int(c) for t in (0, 2) for c in M.basis.sector(t)]
        for P in range(Lx - 1):
            pl = M.lat.plaquettes[P]
            _, wmap = twelve.gauss_rewiring(codec, P)
            for c in states:
                j2 = M.basis.labels[c][0]
                e0 = (j2[pl["b"]] & 1) ^ (j2[pl["l"]] & 1)
                e2 = (j2[pl["r"]] & 1) ^ (j2[pl["t"]] & 1)
                keys, _ = codec.encode(c)
                for k in keys:
                    par = lambda ws: sum((int(k) >> q) & 1 for w in ws for q in wmap[w]) & 1
                    assert par((13, 15)) == e0 and par((21, 23)) == e2


# ------------------------------------------------------------------------------------------------ step 4.3: spinnet
SN = "r02-F1-002"
SN_CX = {(2, 0): 35, (3, 0): 105, (3, 1): 105, (4, 0): 105, (4, 1): 175, (4, 2): 105}


@pytest.mark.parametrize("Lx,P", sorted(SN_CX))
def test_spinnet_compressed_counts_and_meta(Lx, P):
    from fenc.params import ARCHIVE

    assert ARCHIVE["spinnet"] == SN
    tc = build_term("spinnet", Lx, "plaq", P, 0.4, 4.0, variant="compressed")
    assert counts.logical(tc.circuit)["cx"] == SN_CX[(Lx, P)]
    assert tc.meta["variant"] == "compressed" and tc.meta["archive_id"] == SN
    assert tc.meta["program_sha256"] == archive.entry("spinnet", SN)["program_sha256"]
    start, stop = tc.meta["inner_span"]
    assert 0 < start < stop < len(tc.circuit.data)
    wires = tc.meta["inner_wires"]
    assert len(wires) == 8 + 1 and len(set(wires)) == 9            # 8 data wires + the program's single ancilla
    assert all(w >= len(tc.qubits) for w in wires[4:])
    # the inner span is the program, gate for gate (outer wires removed): count of instructions and of cx
    qc, nd, no = archive.program_circuit("spinnet", SN, 0.0, -0.4 / 8.0)
    assert stop - start == len(qc.data)
    inner = [tc.circuit.data[i] for i in range(start, stop)]
    assert [i.operation.name for i in inner] == [i.operation.name for i in qc.data]


def test_spinnet_general_meta_has_no_inner_span():
    tc = build_term("spinnet", 2, "plaq", 0, 0.4, 4.0)
    assert "inner_span" not in tc.meta and tc.meta["variant"] == "general"


def test_spinnet_unknown_variant_is_refused():
    with pytest.raises(ValueError):
        build_term("spinnet", 2, "plaq", 0, 0.4, 4.0, variant="nope")


def test_strip_outer_refuses_a_gate_on_an_outer_wire():
    from qiskit import QuantumCircuit

    qc = QuantumCircuit(8 + 8 + 1)
    qc.cx(0, 8)
    with pytest.raises(ValueError, match="outer"):
        archive.strip_outer(qc, 8, 8)
    qc2 = QuantumCircuit(17, global_phase=0.3)
    qc2.cx(0, 16)
    out, n_anc = archive.strip_outer(qc2, 8, 8)
    assert n_anc == 1 and out.num_qubits == 9 and abs(out.global_phase - 0.3) < 1e-15
    assert [out.find_bit(q).index for q in out.data[0].qubits] == [0, 8]


# ------------------------------------------------------------------------------------------------ step 4.4: lsh (derived)
LSH_CX = {(2, 0): 107, (3, 0): 229, (3, 1): 229, (4, 0): 229, (4, 1): 351, (4, 2): 229}


@pytest.mark.parametrize("Lx,P", sorted(LSH_CX))
def test_lsh_compressed_is_the_general_transcoder_around_the_compressed_spinnet_circuit(Lx, P):
    c = build_term("lsh", Lx, "plaq", P, 0.4, 4.0, variant="compressed")
    g = build_term("lsh", Lx, "plaq", P, 0.4, 4.0, variant="general")
    s_c = build_term("spinnet", Lx, "plaq", P, 0.4, 4.0, variant="compressed")
    s_g = build_term("spinnet", Lx, "plaq", P, 0.4, 4.0, variant="general")
    cx = lambda tc: counts.logical(tc.circuit)["cx"]
    assert cx(c) == LSH_CX[(Lx, P)]
    assert cx(c) - cx(s_c) == cx(g) - cx(s_g)            # the transcoder part is the same
    assert list(c.qubits) == list(g.qubits)              # same transcoded sites and wires
    assert c.n_anc == s_c.n_anc
    assert c.meta["variant"] == "compressed" and c.meta["derived"] is True and c.meta["archive_id"] is None
    assert c.meta["inner"]["archive_id"] == SN and c.meta["inner"]["program_sha256"] == s_c.meta["program_sha256"]
    assert g.meta["variant"] == "general" and "derived" not in g.meta


def test_lsh_unknown_variant_is_refused():
    with pytest.raises(ValueError):
        build_term("lsh", 2, "plaq", 0, 0.4, 4.0, variant="nope")


# ------------------------------------------------------------------------------------------------ step 4.5: other terms, steps
def _gates(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(x) for x in i.operation.params))
            for i in qc.data]


@pytest.mark.parametrize("name", ("twelve", "spinnet", "lsh"))
@pytest.mark.parametrize("kind,index", [("diag", 0), ("hop", 0), ("hop", 2)])
def test_compressed_diag_and_hop_are_the_general_circuits(name, kind, index):
    c = build_term(name, 3, kind, index, 0.37, 4.0, variant="compressed")
    g = build_term(name, 3, kind, index, 0.37, 4.0, variant="general")
    assert c.meta["variant"] == "compressed" and g.meta["variant"] == "general"
    assert list(c.qubits) == list(g.qubits) and c.n_anc == g.n_anc
    assert _gates(c.circuit) == _gates(g.circuit) and c.circuit.global_phase == g.circuit.global_phase


@pytest.mark.parametrize("name,saving", [("twelve", 183), ("spinnet", 23), ("lsh", 23)])
@pytest.mark.parametrize("Lx", (2, 3))
def test_compressed_step_structure_and_cx_saving(name, saving, Lx):
    sg = build_step(name, Lx, 0.4, 4.0, variant="general")
    sc = build_step(name, Lx, 0.4, 4.0, variant="compressed")
    assert len(sg) == len(sc)
    cx = lambda st: sum(counts.logical(t.circuit)["cx"] for t in st)
    assert cx(sg) - cx(sc) == (Lx - 1) * saving
    # only the plaquette circuits differ (gate for gate for every other term, same qubits)
    for a, b in zip(sg, sc):
        if b.meta.get("kind") == "plaq":
            assert b.meta["variant"] == "compressed"
            continue
        assert list(a.qubits) == list(b.qubits) and _gates(a.circuit) == _gates(b.circuit)


def test_lsh_compressed_step_is_T_then_the_spinnet_terms_then_T_dagger():
    sc = build_step("lsh", 2, 0.4, 4.0, variant="compressed")
    ss = build_step("spinnet", 2, 0.4, 4.0, variant="compressed")
    assert len(sc) == len(ss) + 2
    assert sc[0].meta["variant"] == "compressed" and sc[-1].meta["variant"] == "compressed"
    for tl, ts in zip(sc[1:-1], ss):
        assert _gates(tl.circuit) == _gates(ts.circuit)               # the spin-network circuit, unchanged
        assert tl.meta["kind"] == ts.meta["kind"]
        if ts.meta["kind"] == "plaq":
            # inner_span / inner_wires keep indexing the (unshifted) spin-network circuit
            assert tl.meta["inner_span"] == ts.meta["inner_span"] and tl.meta["inner_wires"] == ts.meta["inner_wires"]
            assert tl.meta["derived"] is True and tl.meta["archive_id"] is None


# ------------------------------------------------------------------------------------------------ audit 003 N4
@pytest.mark.parametrize("outer,gates", [
    ("none", [("cx", (0, 1)), ("cx", (2, 28))]),
    ("zero", [("cx", (0, 1)), ("cx", (2, 28))]),
    ("gauss", [("cx", (13, 5)), ("cx", (15, 5)), ("cx", (0, 1))]),
])
def test_plaquette_archive_keeps_the_global_phase_of_the_program(monkeypatch, outer, gates):
    """A program with a nonzero global phase keeps it through every outer mode (the unitary is exact including the phase)."""
    import numpy as np
    from qiskit import QuantumCircuit

    qc = QuantumCircuit(12 + 16 + 3, global_phase=0.7)
    for name, w in gates:
        getattr(qc, name)(*w)
    monkeypatch.setattr(archive, "program_circuit", lambda *a, **k: (qc, 12, 16))
    tc = twelve.plaquette_archive(2, 0, 0.4, 4.0, entry_id=F2, outer=outer)
    assert np.isclose(float(tc.circuit.global_phase), 0.7, atol=1e-15)
