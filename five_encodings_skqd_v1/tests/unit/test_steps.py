"""Step 3.8: coarse-step assembly (term order of krylov.term_groups; LSH transcoder once at each end)."""
import pytest

import fenc  # noqa: F401
import fenc.ks as ks
from fenc import counts
from fenc.terms import build_step, build_term, term_sequence

ENC = ("twelve", "spinnet", "lsh")


@pytest.mark.parametrize("Lx", (2, 3))
def test_term_sequence_is_the_group_order(Lx):
    seq = term_sequence(Lx)
    names = ks.group_names(Lx)
    assert [("diag" if k == "diag" else f"{k}{i}") for k, i in seq] == names
    assert seq[0] == ("diag", 0) and [k for k, _ in seq] == sorted((k for k, _ in seq), key=("diag", "hop", "plaq").index)


@pytest.mark.parametrize("name", ENC)
def test_step_lists_and_cx_sum(name):
    Lx, theta, g2 = 2, 0.31, 4.0
    step = build_step(name, Lx, theta, g2)
    seq = term_sequence(Lx)
    if name == "lsh":
        assert len(step) == len(seq) + 2
        T, Td, mid = step[0], step[-1], step[1:-1]
        assert T.meta["kind"] == "transcoder" and Td.meta["kind"] == "transcoder_dagger"
        want = [build_term("spinnet", Lx, k, i, theta, g2) for k, i in seq]
        for a, b in zip(mid, want):
            assert a.n_anc == b.n_anc and counts.logical(a.circuit)["cx"] == counts.logical(b.circuit)["cx"]
            assert [T.meta["spin_wire"][q] for q in b.qubits] == a.qubits
        assert counts.logical(T.circuit)["cx"] == counts.logical(Td.circuit)["cx"]
    else:
        assert len(step) == len(seq)
        for tc, (k, i) in zip(step, seq):
            ref = build_term(name, Lx, k, i, theta, g2)
            assert tc.qubits == ref.qubits and tc.n_anc == ref.n_anc
            assert (tc.meta["kind"], tc.meta["index"]) == (k, i)
            assert counts.logical(tc.circuit)["cx"] == counts.logical(ref.circuit)["cx"]
    assert all("construction" in tc.meta for tc in step)
