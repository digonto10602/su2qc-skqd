"""Tests of src/h_chunk.py (PLAN-H-vqe.md steps H5, H6): the exported, qiskit-free chunk unit must reproduce
src/h_noisy.py (the H4-validated estimator) exactly, and a chunk must be reproducible bit for bit.  2x3 only, one
thread.  No expected number typed in: every reference is computed by h_noisy on the same circuit and seed."""
import os
import sys
import tempfile

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
os.makedirs(os.path.join(STUDY, "results", "h", "noisy", "tmp"), exist_ok=True)
os.environ.setdefault("TMPDIR", os.path.join(STUDY, "results", "h", "noisy", "tmp"))
sys.path.insert(0, os.path.join(STUDY, "src"))

import h_chunk as HK           # noqa: E402
import h_noisy as HN           # noqa: E402

DEV = "quantinuum_h2_2"
N_TRAJ = 12


@pytest.fixture(scope="module")
def exported():
    root = tempfile.mkdtemp(prefix="h_chunk_test_", dir=os.environ["TMPDIR"])
    rec = HK.export_circuit("dupflux", 3, 0, "HPD", 1, root=root)
    return root, rec


def test_export_round_trip(exported):
    root, rec = exported
    X = HK.load_export(rec["cell"], rec["cid"], root)
    ch = HN.angles_for(3, 0, "HPD", 1)
    c = HN.Circuit("dupflux", 3, 0, "HPD", 1, ch)
    P = HN.Projector(c)
    assert HK.ir_equal(X["ir"], c.ir)
    assert np.array_equal(X["keys"], P.keys)
    assert (abs(X["H"] - P.H)).max() == 0
    assert len(X["Hs"]) == len(P.Hs) and all((abs(A - B)).max() == 0 for A, B in zip(X["Hs"], P.Hs))
    assert rec["engine"] == "fast" and rec["E0"] is not None and rec["E_ansatz"] >= rec["E0"] - 1e-9


def test_chunk_equals_h_noisy_and_is_reproducible(exported):
    root, rec = exported
    out1 = tempfile.mkdtemp(prefix="h_chunk_out1_", dir=os.environ["TMPDIR"])
    out2 = tempfile.mkdtemp(prefix="h_chunk_out2_", dir=os.environ["TMPDIR"])
    m1 = HK.run_chunk(rec["cell"], DEV, rec["cid"], 0, 0, N_TRAJ, out1, export_root=root)
    m2 = HK.run_chunk(rec["cell"], DEV, rec["cid"], 0, 0, N_TRAJ, out2, export_root=root)
    assert HK.run_chunk(rec["cell"], DEV, rec["cid"], 0, 0, N_TRAJ, out1, export_root=root) is None   # resumable
    f1 = HK.chunk_file(out1, rec["cell"], DEV, rec["cid"], 0)
    f2 = HK.chunk_file(out2, rec["cell"], DEV, rec["cid"], 0)
    assert HK.array_hashes(f1) == HK.array_hashes(f2)
    assert m1["seed_simulator"] == m2["seed_simulator"] == HK.chunk_seed(rec["cell"], DEV, rec["cid"], "", 0)
    # the H4 estimator on the same circuit, engine and seed
    ch = HN.angles_for(3, 0, "HPD", 1)
    c = HN.Circuit("dupflux", 3, 0, "HPD", 1, ch)
    P = HN.Projector(c)
    E = HN.make_engine("fast", c, DEV)
    r = HN.run_faulty(E, P, N_TRAJ, m1["seed_simulator"])
    z = np.load(f1)
    for k in ("w", "e", "a", "b", "nf", "support", "bound"):
        assert np.array_equal(z[k], r[k]), k
    assert m1["P0"] == HN.engine_P0(E)
    idx, amp, _ = HN.engine_clean(E)
    cm = P.measure(idx, amp)
    assert m1["clean"][0] == cm[0] and m1["clean"][1] == cm[1]


def test_shot_chunk_sampler_is_exact(exported):
    """Set sampler: eigen-decomposition reproduces every set's expectation exactly (no sampling); the shot chunk is
    reproducible and keeps only accepted shots with finite values."""
    root, rec = exported
    X = HK.load_export(rec["cell"], rec["cid"], root)
    SS = HK.SetSampler(X)
    rng = np.random.default_rng(20261202)
    v = rng.normal(size=len(X["keys"])) + 1j * rng.normal(size=len(X["keys"]))
    for k in range(1, len(X["Hs"])):
        lam, p = SS.probs(k, v)
        assert abs(p.sum() - np.vdot(v, v).real) <= 1e-9 * np.vdot(v, v).real
        assert abs((lam * p).sum() - np.vdot(v, X["Hs"][k] @ v).real) <= 1e-9 * np.vdot(v, v).real
    assert abs(np.vdot(v, SS.diag * v).real - np.vdot(v, X["Hs"][0] @ v).real) <= 1e-12 * np.vdot(v, v).real
    o1 = tempfile.mkdtemp(prefix="h_shot1_", dir=os.environ["TMPDIR"])
    o2 = tempfile.mkdtemp(prefix="h_shot2_", dir=os.environ["TMPDIR"])
    HK.run_shot_chunk(rec["cell"], DEV, rec["cid"], 0, 0, 60, o1, export_root=root)
    HK.run_shot_chunk(rec["cell"], DEV, rec["cid"], 0, 0, 60, o2, export_root=root)
    f1 = HK.chunk_file(o1, rec["cell"], DEV, rec["cid"], 0, "n6")
    assert HK.array_hashes(f1) == HK.array_hashes(HK.chunk_file(o2, rec["cell"], DEV, rec["cid"], 0, "n6"))
    z = np.load(f1)
    assert np.all(np.isfinite(z["value"][z["kept"]])) and np.all(np.isnan(z["value"][~z["kept"]]))
    assert set(np.unique(z["set"])) == set(range(len(X["Hs"])))
