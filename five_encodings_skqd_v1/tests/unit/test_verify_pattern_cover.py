"""Plan 004 step 7.0b: fenc.verify.pattern_cover / data_patterns (small systems, fixed inputs).

Golden cover sizes come from the planner's prototype run `scratch/planner/p004/proto_patterns_2x2_2x3.json`
(script `scratch/planner/p004/proto_patterns.py`, research note reports/research/003-pattern-complete-covers.md section 2):
`label_cover` = len(verify.local_cover), `pattern_cover` = size of the pattern-complete cover, per (encoding, lattice, term).
"""
import json
import pathlib
import types

import numpy as np
import pytest

from fenc import ks, terms, verify
from fenc.codecs import get_codec

STUDY = pathlib.Path(__file__).resolve().parents[2]
PROTO = STUDY / "scratch" / "planner" / "p004" / "proto_patterns_2x2_2x3.json"
GOLDEN = json.loads(PROTO.read_text())
G2, MASS, THETA = 4.0, 0.75, 0.3

# the rows named in plan 004 section 5, step 7.0b: (encoding, Lx, term, label cover, pattern cover)
NAMED = [("lsh", 2, "hop0", 50, 52), ("spinnet", 3, "hop2", 152, 223), ("twelve", 3, "hop5", 152, 217)]


def _split(term):
    return ("hop", int(term[3:])) if term.startswith("hop") else ("plaq", int(term[4:]))


def _tc(enc, Lx, kind, index):
    return terms.build_term(enc, Lx, kind, index, THETA, G2)


@pytest.mark.parametrize("enc,Lx,term,label,pattern", NAMED)
def test_named_rows(enc, Lx, term, label, pattern):
    kind, index = _split(term)
    codec = get_codec(enc, Lx)
    tc = _tc(enc, Lx, kind, index)
    assert len(verify.local_cover(Lx, kind, index)) == label
    assert len(verify.pattern_cover(codec, tc, Lx, kind, index)) == pattern


@pytest.mark.parametrize("row", GOLDEN, ids=lambda r: f"{r['enc']}-2x{r['Lx']}-{r['term']}")
def test_golden_sizes_of_the_prototype(row):
    enc, Lx = row["enc"], row["Lx"]
    kind, index = _split(row["term"])
    codec = get_codec(enc, Lx)
    tc = _tc(enc, Lx, kind, index)
    label = verify.local_cover(Lx, kind, index)
    cover = verify.pattern_cover(codec, tc, Lx, kind, index)
    assert len(label) == row["label_cover"] and len(cover) == row["pattern_cover"]
    assert cover == sorted(set(cover)) and set(label) <= set(cover)
    sectors = [int(k) for t in (0, 2) for k in ks.model(Lx).basis.sector(t)]
    assert verify.data_patterns(codec, tc.qubits, cover) == verify.data_patterns(codec, tc.qubits, sectors)


def test_diag_is_the_whole_sector_list_and_ignores_tc():
    codec = get_codec("lsh", 2)
    M = ks.model(2)
    want = sorted(int(k) for t in (0, 2) for k in M.basis.sector(t))
    assert verify.pattern_cover(codec, None, 2, "diag", 0) == want
    assert verify.pattern_cover(codec, None, 2, "diag", 0, twoBs=(2,)) == sorted(int(k) for k in M.basis.sector(2))


def test_limit_twoBs_and_bad_kind():
    codec = get_codec("lsh", 3)
    tc = _tc("lsh", 3, "hop", 2)
    full = verify.pattern_cover(codec, tc, 3, "hop", 2)
    assert verify.pattern_cover(codec, tc, 3, "hop", 2, limit=4) == full[:4]
    assert verify.pattern_cover(codec, tc, 3, "hop", 2, limit=10 ** 6) == full
    only0 = verify.pattern_cover(codec, tc, 3, "hop", 2, twoBs=(0,))
    sector0 = [int(k) for k in ks.model(3).basis.sector(0)]
    assert set(only0) <= set(sector0) and len(only0) < len(full)
    assert verify.data_patterns(codec, tc.qubits, only0) == verify.data_patterns(codec, tc.qubits, sector0)
    for bad in ("nope", "step", ""):
        with pytest.raises(ValueError):
            verify.pattern_cover(codec, tc, 3, bad, 0)


def test_data_patterns_bit_order_and_empty():
    codec = get_codec("spinnet", 2)
    assert verify.data_patterns(codec, [0, 1], []) == set()
    k = int(ks.model(2).basis.sector(0)[0])
    key = int(codec.encode(k)[0][0])
    qubits = [3, 0, 5]
    p = (((key >> 3) & 1)) | (((key >> 0) & 1) << 1) | (((key >> 5) & 1) << 2)
    assert verify.data_patterns(codec, qubits, [k]) == {p}


def test_twelve_hop_cover_is_the_occupation_keys_and_contains_the_label_cover():
    Lx, index = 3, 5                      # hop over the site in between
    codec = get_codec("twelve", Lx)
    M = ks.model(Lx)
    ends = M.lat.ends()
    x, y, _ = M.lat.links[index]
    cover = verify.pattern_cover(codec, None, Lx, "hop", index)          # tc is not used for twelve
    keys = {}
    for t in (0, 2):
        for k in M.basis.sector(t):
            j2, n, io = M.basis.labels[int(k)]
            keys.setdefault((t,) + tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in (x, y)) + tuple(n[z] for z in range(x + 1, y)), int(k))
    assert cover == sorted(keys.values())
    assert set(verify.local_cover(Lx, "hop", index)) <= set(cover)
    assert len(cover) > len(verify.local_cover(Lx, "hop", index))


def _flip_pattern(tc, pattern):
    """tc preceded by a sign flip of exactly one pattern of its data wires (x, ccx, cz; k - 2 fresh clean ancillas)."""
    from qiskit import QuantumCircuit
    k, n0 = len(tc.qubits), tc.circuit.num_qubits
    qc = QuantumCircuit(n0 + k - 2)
    anc = list(range(n0, n0 + k - 2))
    zeros = [i for i in range(k) if not (pattern >> i) & 1]
    ladder = [(0, 1, anc[0])] + [(i, anc[i - 2], anc[i - 1]) for i in range(2, k - 1)]
    for i in zeros:
        qc.x(i)
    for a, b, t in ladder:
        qc.ccx(a, b, t)
    qc.cz(anc[k - 3], k - 1)
    for a, b, t in reversed(ladder):
        qc.ccx(a, b, t)
    for i in zeros:
        qc.x(i)
    qc.compose(tc.circuit, qubits=list(range(n0)), inplace=True)
    return types.SimpleNamespace(circuit=qc, qubits=[int(q) for q in tc.qubits], n_anc=(n0 - k) + (k - 2), meta={})


@pytest.mark.parametrize("enc,Lx,index", [("lsh", 2, 0), ("spinnet", 3, 2), ("twelve", 2, 2)])
def test_sign_flip_on_a_missed_pattern_is_caught_by_the_pattern_cover_only(enc, Lx, index):
    codec = get_codec(enc, Lx)
    tc = _tc(enc, Lx, "hop", index)
    label = verify.local_cover(Lx, "hop", index)
    cover = verify.pattern_cover(codec, tc, Lx, "hop", index)
    missed = sorted(verify.data_patterns(codec, tc.qubits, cover) - verify.data_patterns(codec, tc.qubits, label))
    assert missed
    args = (Lx, "hop", index, THETA, G2, MASS)
    assert verify.term_error(codec, tc, *args, cover) <= 1e-10
    bad = _flip_pattern(tc, missed[len(missed) // 2])
    assert verify.term_error(codec, bad, *args, label) <= 1e-10          # the gap of audit 003 N1
    assert verify.term_error(codec, bad, *args, cover) >= 1e-3
