"""Tests of src/h_noisy.py (PLAN-H-vqe.md step H4).  Fast: 2x3 only (plus the 2x4 commuting sets), one thread.
The full checks N1-N3 and the timing pass are scripts/h_noisy_eval.py.  Seeds fixed; no expected number typed in:
every reference value is computed (sector-basis energy, explicit mixture formula, the other engine)."""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
os.makedirs(os.path.join(STUDY, "results", "h", "noisy", "tmp"), exist_ok=True)
os.environ.setdefault("TMPDIR", os.path.join(STUDY, "results", "h", "noisy", "tmp"))
sys.path.insert(0, os.path.join(STUDY, "src"))

import h_noisy as HN           # noqa: E402

SEED = 20261202
N1_TOL = 1e-9                  # PLAN-H-vqe.md section 4, N1
ENGINE_TOL = 1e-10             # two exact engines on the same fault list (pruning 1e-12 per amplitude)
DEV = "quantinuum_h2_2"


@pytest.fixture(scope="module")
def dup():
    ch = HN.angles_for(3, 0, "HPD", 1, allow_random=True)
    c = HN.Circuit("dupflux", 3, 0, "HPD", 1, ch)
    return c, HN.Projector(c)


@pytest.fixture(scope="module")
def spin():
    ch = HN.angles_for(3, 0, "HPD", 1, allow_random=True)
    c = HN.Circuit("spinnet", 3, 0, "HPD", 1, ch)
    return c, HN.Projector(c)


@pytest.mark.parametrize("Lx", [3, 4])
def test_commuting_sets(Lx):
    r = HN.check_commutators(Lx)
    assert r["status"] == "PASS", r
    lat = HN.HA.model(Lx).lat
    for lab, ns in HN.commuting_sets(Lx):
        if lab.startswith("hops"):
            sites = [s for n in ns for s in lat.links[int(n[3:])][:2]]
            assert len(sites) == len(set(sites)), (lab, ns)
        if lab.startswith("plaqs"):
            pl = lat.plaquettes
            links = [pl[int(n[4:])][k] for n in ns for k in ("b", "r", "t", "l")]
            assert len(links) == len(set(links)), (lab, ns)


def test_stratified_equals_population_mixture():
    """A population of shots: n_c clean (all equal) + faulty ones.  Plain estimator over the whole population must
    equal the stratified estimator with P0 = n_c / n and the faulty shots as the faulty stratum."""
    rng = np.random.default_rng(SEED)
    n_c, n_f, S = 300, 700, 4
    clean = (0.999, -5.1, rng.normal(size=S), rng.random(S) + 1)
    wf = rng.random(n_f)
    ef = -rng.random(n_f) * 3 * wf
    af = rng.normal(size=(n_f, S))
    bf = rng.random((n_f, S)) + 2
    w = np.concatenate([np.full(n_c, clean[0]), wf])
    e = np.concatenate([np.full(n_c, clean[1]), ef])
    a = np.vstack([np.tile(clean[2], (n_c, 1)), af])
    b = np.vstack([np.tile(clean[3], (n_c, 1)), bf])
    st = HN.stratified(n_c / (n_c + n_f), clean, wf, ef, af, bf, seed=SEED)
    pl = HN.plain(w, e, a, b, nboot=20, seed=SEED)
    assert abs(st["Y"] - pl["Y"]) <= 1e-12
    assert abs(st["E_PS"] - pl["E_PS"]) <= 1e-12
    assert np.allclose(st["set_var"], pl["set_var"], atol=1e-12, rtol=0)
    # explicit formula of the plan
    P0 = n_c / (n_c + n_f)
    Y = P0 * clean[0] + (1 - P0) * wf.mean()
    assert abs(st["Y"] - Y) <= 1e-15
    assert abs(st["E_PS"] - (P0 * clean[1] + (1 - P0) * ef.mean()) / Y) <= 1e-13
    # bootstrap reproducible with the recorded seed
    assert HN.stratified(P0, clean, wf, ef, seed=SEED)["se_E_PS"] == HN.stratified(P0, clean, wf, ef, seed=SEED)["se_E_PS"]


def test_sigma_shot_formula():
    var = np.array([0.5, 0.25, 0.0])
    N, Y = 3000, 0.4
    # N/3 shots per set, Y of them kept: variance of the sum of the set means
    ref = np.sqrt(sum(v / (N / 3 * Y) for v in var))
    assert abs(HN.sigma_shot(var, Y, N) - ref) <= 1e-15


def test_projector_sets_sum_to_energy(dup):
    c, P = dup
    rng = np.random.default_rng(SEED)
    keys = P.keys[rng.choice(len(P.keys), 50, replace=False)]
    extra = rng.integers(1 << c.n_data, size=50)                   # mostly invalid strings
    idx = np.unique(np.concatenate([keys, extra]))
    amp = rng.normal(size=len(idx)) + 1j * rng.normal(size=len(idx))
    w, e, a, b = P.measure(idx, amp)
    v = P.vector(idx, amp)
    assert abs(w - np.vdot(v, v).real) <= 1e-12
    assert abs(a.sum() - e) <= 1e-10 * max(1.0, abs(e))
    assert np.all(b >= a ** 2 / max(w, 1e-300) - 1e-9)             # Cauchy-Schwarz: <v|H^2|v><v|v> >= <v|H|v>^2


@pytest.mark.parametrize("kind", ["fast", "base"])
def test_n1_zero_noise(dup, kind):
    c, P = dup
    E = HN.make_engine(kind, c, DEV)
    assert HN.engine_P0(E) < 1.0
    HN.zero_noise(E)
    assert HN.engine_P0(E) == 1.0
    idx, amp, _ = HN.engine_clean(E)
    m = P.measure(idx, amp)
    st = HN.stratified(HN.engine_P0(E), m, [], [], nboot=0)
    assert abs(st["Y"] - 1.0) <= N1_TOL
    assert abs(st["E_PS"] - c.ans.energy(c.x)) <= N1_TOL
    r = HN.run_plain(E, P, 30, SEED, m)
    assert int(r["nf"].sum()) == 0
    assert abs(HN.plain(r["w"], r["e"], nboot=2, seed=SEED)["E_PS"] - c.ans.energy(c.x)) <= N1_TOL


def test_conditional_faults_and_P0(dup):
    c, _ = dup
    E = HN.make_engine("fast", c, DEV)
    assert abs(HN.engine_P0(E) - float(np.prod(1 - E.ev_p))) <= 1e-12
    rng = np.random.default_rng(SEED)
    assert all(len(E.sample_faults_given_one(rng)) >= 1 for _ in range(200))


def test_fast_equals_base_on_same_faults(dup):
    c, P = dup
    Ef = HN.make_engine("fast", c, DEV)
    Eb = HN.make_engine("base", c, DEV)
    rng = np.random.default_rng(SEED)
    for _ in range(10):
        f = Ef.sample_faults_given_one(rng)
        mf = P.measure(*HN.trajectory(Ef, f)[:2])
        mb = P.measure(*HN.trajectory(Eb, f)[:2])
        assert abs(mf[0] - mb[0]) <= ENGINE_TOL and abs(mf[1] - mb[1]) <= ENGINE_TOL


def test_block_equals_fast_spinnet(spin):
    c, P = spin
    Ef = HN.make_engine("fast", c, DEV)
    Eb = HN.make_engine("block", c, DEV)
    assert abs(HN.engine_P0(Ef) - HN.engine_P0(Eb)) <= 1e-14
    mcf = P.measure(*HN.engine_clean(Ef)[:2])
    mcb = P.measure(*HN.engine_clean(Eb)[:2])
    assert abs(mcf[1] - mcb[1]) <= ENGINE_TOL
    assert abs(mcf[1] / mcf[0] - c.ans.energy(c.x)) <= N1_TOL
    rng = np.random.default_rng(SEED)
    for _ in range(10):
        f = Ef.sample_faults_given_one(rng)
        mf = P.measure(*HN.trajectory(Ef, f)[:2])
        mb = P.measure(*HN.trajectory(Eb, f)[:2])
        assert abs(mf[0] - mb[0]) <= ENGINE_TOL and abs(mf[1] - mb[1]) <= ENGINE_TOL
        assert np.allclose(mf[2], mb[2], atol=ENGINE_TOL, rtol=0)


def test_run_faulty_reproducible(dup):
    c, P = dup
    E = HN.make_engine("fast", c, DEV)
    r1 = HN.run_faulty(E, P, 20, SEED)
    r2 = HN.run_faulty(E, P, 20, SEED)
    for k in ("w", "e", "a", "b", "nf", "support"):
        assert np.array_equal(r1[k], r2[k]), k
    assert np.all(r1["nf"] >= 1)
