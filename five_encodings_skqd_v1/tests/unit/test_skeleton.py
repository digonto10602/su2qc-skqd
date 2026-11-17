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
    for name in ("twelve", "spinnet", "lsh"):
        with pytest.raises(NotImplementedError):
            get_codec(name, 2)


def test_other_stubs():
    import fenc.counts, fenc.decoder_stats, fenc.sim, fenc.skqd_run, fenc.terms
    from fenc.terms import spinnet_wrap
    with pytest.raises(NotImplementedError):
        fenc.counts.logical(None)
    with pytest.raises(NotImplementedError):
        fenc.counts.t_count(None)
    with pytest.raises(NotImplementedError):
        fenc.counts.cz_all_to_all(None, 7)
    with pytest.raises(NotImplementedError):
        fenc.decoder_stats.single_flip("lsh", 2, 0)
    with pytest.raises(NotImplementedError):
        fenc.sim.apply(None, None, None, None, 1)
    with pytest.raises(NotImplementedError):
        fenc.skqd_run.sample("lsh", 2, None, 10, None)
    with pytest.raises(NotImplementedError):
        fenc.skqd_run.subspace("lsh", 2, {}, 0, [])
    with pytest.raises(NotImplementedError):
        fenc.skqd_run.run_cell("lsh", 2, 4.0, 0, 10, 1)
    with pytest.raises(NotImplementedError):
        spinnet_wrap.solve(2, 0)
    for name in ("twelve", "spinnet", "lsh"):
        with pytest.raises(NotImplementedError):
            fenc.terms.build_term(name, 2, "diag", 0, 0.1, 4.0)
        with pytest.raises(NotImplementedError):
            fenc.terms.build_prepare(name, 2, 0)
        with pytest.raises(NotImplementedError):
            fenc.terms.build_step(name, 2, 0.1, 4.0)
    with pytest.raises(ValueError):
        fenc.terms.build_term("lsh", 2, "bad", 0, 0.1, 4.0)
    tc = fenc.terms.TermCircuit(circuit=None, qubits=[0], n_anc=0)
    assert tc.meta == {}


def test_full_space_check_is_a_stub():
    import fenc.ks
    with pytest.raises(NotImplementedError):
        fenc.ks.full_space_check(2)
