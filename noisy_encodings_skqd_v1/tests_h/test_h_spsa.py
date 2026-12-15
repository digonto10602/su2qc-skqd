"""Tests of src/h_spsa.py (PLAN-H-vqe.md step H7).  Fast (2x3 dupflux, a few trajectories), one thread, seeds fixed.
No expected number typed in: references are the formula constants of the module, the H5 cell files and a second run."""
import json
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
import h_spsa as SP            # noqa: E402

DEV = "quantinuum_h2_2"
H5 = os.path.join(STUDY, "results", "h", "noisy", "cells", "dupflux", "2x3", DEV, "B1_HD_L1.json")


def test_gains_and_delta():
    for k in (0, 1, 7, 99):
        a, c = SP.gains(k)
        assert a == SP.A_GAIN / (k + 1) ** SP.ALPHA and c == SP.C_GAIN / (k + 1) ** SP.GAMMA
        d = SP.delta(SP.SEED_BASE, k, 5)
        assert set(np.unique(d)) <= {-1.0, 1.0}
        assert np.array_equal(d, SP.delta(SP.SEED_BASE, k, 5))
    assert not np.array_equal(SP.delta(SP.SEED_BASE, 0, 40), SP.delta(SP.SEED_BASE, 1, 40))


def test_spsa_descends_on_a_quadratic():
    """Noise-free quadratic: SPSA with the plan's gains lowers f from the start."""
    x = np.array([0.4, -0.3, 0.2])
    f = lambda v: float(np.sum(v ** 2))
    f0 = f(x)
    for k in range(100):
        d = SP.delta(1, k, len(x))
        _, c = SP.gains(k)
        _, x = SP.spsa_step(x, k, f(x + c * d), f(x - c * d), d)
    assert f(x) < f0


def test_paired_difference_identity():
    rng = np.random.default_rng(3)
    S = {"P0": 0.3, "clean": (1.0, -4.0), "w": rng.random(50), "e": -rng.random(50)}
    r = SP.paired_difference(S, S, 50, [1, 2])
    assert r["difference"] == 0.0 and r["se_paired"] == 0.0


@pytest.fixture(scope="module")
def ne():
    with open(H5) as fh:
        h5 = json.load(fh)
    ch = HN.noiseless_choice(3, 2, "HD", 1)
    return SP.NoisyEnergy("dupflux", 3, 2, "HD", 1, ch["start_spec"], DEV), np.asarray(ch["x"]), h5


def test_start_matches_h5_and_is_deterministic(ne):
    NE, x0, h5 = ne
    r1 = NE.evaluate(x0, 20, [7, 1, 0], [7, 3, 0])
    r2 = NE.evaluate(x0, 20, [7, 1, 0], [7, 3, 0])
    assert r1["P0"] == h5["P0"]
    assert abs(r1["E_clean"] - h5["E_noiseless_ansatz"]) <= 1e-10
    for k in ("E_PS", "se_E_PS", "Y", "P0", "E_clean"):
        assert r1[k] == r2[k]


def test_perturbation_keeps_skeleton(ne):
    NE, x0, _ = ne
    d = SP.delta(5, 0, len(x0))
    rp = NE.evaluate(x0 + 0.05 * d, 5, [7, 1, 1], [7, 3, 1])
    rm = NE.evaluate(x0 - 0.05 * d, 5, [7, 1, 1], [7, 3, 1])
    assert rp["skeleton_sha256"] == rm["skeleton_sha256"] == NE.skeleton
    assert rp["n_events"] == rm["n_events"]
    assert rp["ir_sha256"] != rm["ir_sha256"]


def test_per_trajectory_seeds(ne):
    """Trajectory t uses default_rng(prefix + [t]) alone: its faults and values do not depend on the others."""
    NE, x0, _ = ne
    E = HN.make_engine("fast", NE.circuit(x0), DEV)
    r6 = SP.run_faulty_per_trajectory(E, NE.proj, 6, [7, 1, 2])
    r3 = SP.run_faulty_per_trajectory(E, NE.proj, 3, [7, 1, 2])
    for k in ("w", "e", "a", "b", "nf", "support"):
        assert np.array_equal(r6[k][:3], r3[k])
    f = E.sample_faults_given_one(np.random.default_rng([7, 1, 2, 4]))
    assert r6["nf"][4] == len(f)
