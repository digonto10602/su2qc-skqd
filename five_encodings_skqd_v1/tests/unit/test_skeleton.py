"""Step 1.1: every module of plan 002 section 4 imports, and every stub raises NotImplementedError."""
import importlib

import pytest

MODULES = [
    "fenc", "fenc.paths", "fenc.params", "fenc.ks", "fenc.codecs", "fenc.codecs.base", "fenc.codecs.twelve",
    "fenc.codecs.spinnet", "fenc.codecs.lsh", "fenc.decoder_stats", "fenc.sim", "fenc.counts", "fenc.terms",
    "fenc.terms.twelve", "fenc.terms.spinnet", "fenc.terms.spinnet_wrap", "fenc.terms.lsh", "fenc.terms.ir_qiskit",
    "fenc.skqd_run",
]


@pytest.mark.parametrize("mod", MODULES)
def test_module_imports(mod):
    importlib.import_module(mod)


def test_paths_and_params():
    import sys
    import fenc.paths as P
    import fenc.params as Q
    P.ensure(); P.ensure()
    assert sys.path.count(str(P.PACKAGE_SRC)) == 1 and sys.path.count(str(P.VENDOR_SRC)) == 1
    assert (P.PACKAGE_SRC / "skqd").is_dir() and (P.VENDOR_SRC / "su2plaq").is_dir()
    assert Q.LATTICES == (2, 3, 4) and Q.POINTS == {4.0: 0.75, 2.0: 0.375} and Q.SECTORS == (0, 2)
    assert Q.KMAX == 4 and Q.SEED == 20261116


def test_codec_stubs_and_errors():
    from fenc.codecs import Reject, get_codec
    assert issubclass(Reject, Exception)
    with pytest.raises(ValueError):
        get_codec("rishon", 2)
    # all three codecs are constructed since step 2.3 (twelve's decoder is still a stub: tests/unit/test_codec_twelve.py)
    for name in ("twelve", "spinnet", "lsh"):
        assert get_codec(name, 2).name == name


def test_other_stubs():
    import fenc.counts, fenc.decoder_stats, fenc.sim, fenc.skqd_run, fenc.terms
    # skqd_run.circuit_rng / sample are implemented since plan 003 step 5.2 (tests/unit/test_skqd_sample.py)
    # subspace / solve are implemented since plan 003 step 5.3 (tests/unit/test_skqd_solve.py)
    # run_cell is implemented since plan 003 step 5.4 (tests/unit/test_skqd_solve.py)
    # terms and steps are implemented (steps 3.2-3.8; tests/unit/test_terms_*.py, test_steps.py)
    # variant "compressed" exists since plan 003 steps 4.1-4.5, variant "m7" since step 7.6 (tests/unit/test_terms_m7.py); an unknown variant is refused
    for name in ("twelve", "spinnet", "lsh"):
        with pytest.raises(ValueError):
            fenc.terms.build_term(name, 2, "diag", 0, 0.1, 4.0, variant="nope")
    with pytest.raises(ValueError):
        fenc.terms.build_term("lsh", 2, "bad", 0, 0.1, 4.0)
    tc = fenc.terms.TermCircuit(circuit=None, qubits=[0], n_anc=0)
    assert tc.meta == {}
