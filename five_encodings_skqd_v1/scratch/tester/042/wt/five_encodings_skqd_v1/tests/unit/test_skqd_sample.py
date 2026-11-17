"""Plan 003 step 5.2: fenc.skqd_run.circuit_rng / sample -- determinism, the label-draw coupling, input checks."""
import numpy as np
import pytest

import fenc.ks as ks
from fenc import skqd_run
from fenc.codecs import get_codec


def _state(Lx, twoB, seed):
    idx = np.asarray(ks.model(Lx).basis.sector(twoB))
    r = np.random.default_rng(seed)
    v = r.standard_normal(len(idx)) + 1j * r.standard_normal(len(idx))
    psi = np.zeros(ks.model(Lx).basis.dim, dtype=complex)
    psi[idx] = v / np.linalg.norm(v)
    return psi


def test_circuit_rng_is_default_rng_of_the_triple():
    a = skqd_run.circuit_rng(20261116, 1000, 7).integers(0, 2 ** 62, 5)
    b = np.random.default_rng([20261116, 1000, 7]).integers(0, 2 ** 62, 5)
    assert list(a) == list(b)
    for other in ((20261117, 1000, 7), (20261116, 999, 7), (20261116, 1000, 8)):
        assert list(skqd_run.circuit_rng(*other).integers(0, 2 ** 62, 5)) != list(b)


@pytest.mark.parametrize("name", ("twelve", "spinnet", "lsh"))
def test_same_seed_shots_c_gives_the_same_counts(name):
    psi = _state(3, 0, 5)
    a = skqd_run.sample(name, 3, psi, 2000, skqd_run.circuit_rng(1, 2000, 3))
    b = skqd_run.sample(name, 3, psi, 2000, skqd_run.circuit_rng(1, 2000, 3))
    c = skqd_run.sample(name, 3, psi, 2000, skqd_run.circuit_rng(1, 2000, 4))
    assert a == b and list(a) == list(b) and a != c
    assert sum(a.values()) == 2000


@pytest.mark.parametrize("name", ("twelve", "spinnet", "lsh"))
def test_input_checks(name):
    psi = _state(2, 0, 1)
    for bad in (1.0 + 2e-9, 1.0 - 2e-9):
        with pytest.raises(ValueError):
            skqd_run.sample(name, 2, psi * np.sqrt(bad), 10, np.random.default_rng(0))
    skqd_run.sample(name, 2, psi * np.sqrt(1.0 + 5e-10), 10, np.random.default_rng(0))     # inside the tolerance
    with pytest.raises(ValueError):
        skqd_run.sample(name, 2, np.zeros(ks.model(2).basis.dim), 10, np.random.default_rng(0))
    with pytest.raises(ValueError):
        skqd_run.sample(name, 2, psi[:-1], 10, np.random.default_rng(0))
    with pytest.raises(ValueError):
        skqd_run.sample(name, 2, np.full_like(psi, np.nan), 10, np.random.default_rng(0))
    assert skqd_run.sample(name, 2, psi, 0, np.random.default_rng(0)) == {}


def test_twelve_first_draw_is_the_label_draw_and_the_rest_of_the_stream_is_class_ordered():
    """Independent re-derivation at 2x3: draws -> class counts -> per-class multinomial in ascending class order."""
    from skqd.krylov import sample_counts
    Lx = 3
    codec = get_codec("twelve", Lx)
    psi = _state(Lx, 2, 9)
    got = skqd_run.sample("twelve", Lx, psi, 777, np.random.default_rng(12))
    r = np.random.default_rng(12)
    want_labels = sample_counts(psi, 777, np.random.default_rng(12))
    r.multinomial(777, np.abs(psi) ** 2 / np.sum(np.abs(psi) ** 2))                          # first use of the generator
    classes = {}
    for b, lab in enumerate(codec.basis.labels):
        classes.setdefault((lab[0], lab[1]), []).append(b)
    nC = {c: sum(want_labels.get(b, 0) for b in m) for c, m in classes.items()}
    want = {}
    for c, m in classes.items():                                   # dict order = ascending smallest label index
        if nC[c] == 0:
            continue
        enc = [codec.encode(b) for b in m]
        keys = np.unique(np.concatenate([k for k, _ in enc]))
        A = np.zeros(len(keys), dtype=complex)
        for b, (k, a) in zip(m, enc):
            A[np.searchsorted(keys, k)] += psi[b] * a
        q = np.abs(A) ** 2
        d = r.multinomial(nC[c], q / q.sum())
        want.update({int(keys[i]): int(d[i]) for i in np.nonzero(d)[0]})
    assert got == want
