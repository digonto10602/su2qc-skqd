"""Tests of src/h_circuits.py (PLAN-H-vqe.md step H3).  Fast: 2x3 only, one thread; the full H3 done-check is
scripts/h_verify_circuits.py.  Seeds are fixed; no expected number is typed in (every reference is computed)."""
import os
import sys

import numpy as np
import pytest
import scipy.sparse.linalg as spl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import h_ansatz as HA          # noqa: E402
import h_circuits as HC        # noqa: E402

SEED = 20261202
TERM_TOL = 1e-9                # PLAN-H-vqe.md H3 row
START_TOL = 1e-12


@pytest.fixture(scope="module")
def sec0():
    return HA.Sector(3, 0, eig=False)


@pytest.fixture(scope="module")
def sec2():
    return HA.Sector(3, 2, eig=False)


def _term_dev(b, sec, name, theta, cols):
    """(max deviation phase included, max deviation after one common phase) of the term circuit on sector states."""
    ir = b.term_ir(name, theta)
    G = sec.full_groups[name][sec.idx][:, sec.idx].tocsc().astype(complex)
    keys = b.codes[sec.idx]
    outs, ovl = [], 0j
    for j in cols:
        e = np.zeros(sec.dim, complex)
        e[j] = 1.0
        w = spl.expm_multiply(-1j * theta * G, e)
        nz = np.flatnonzero(w)
        idx, amp = HC.simulate(ir, b.n_wires, int(keys[j]))
        outs.append((idx, amp, keys[nz], w[nz]))
        ovl += np.vdot(w[nz], HC.amplitudes_on(idx, amp, keys[nz]))
    rot = np.exp(-1j * np.angle(ovl))
    raw = max(HC.sparse_diff(i, a, k, w) for i, a, k, w in outs)
    al = max(HC.sparse_diff(i, a * rot, k, w) for i, a, k, w in outs)
    return raw, al


def test_sparse_prep_exact_and_structure_amplitude_free():
    rng = np.random.default_rng(SEED)
    n = 12
    for trial in range(40):
        K = int(rng.integers(1, 5))
        keys = rng.choice(1 << n, K, replace=False)
        skel = set()
        for _ in range(3):
            a = rng.normal(size=K)
            a /= np.linalg.norm(a)
            ir, info = HC.sparse_prep_ir(keys, a, n)
            idx, amp = HC.simulate(ir, n, 0)
            assert HC.sparse_diff(idx, amp, np.asarray(keys, np.int64), a.astype(complex)) <= START_TOL
            skel.add(info["skeleton_sha256"])
        assert len(skel) == 1, "gate structure must not depend on the amplitudes"


@pytest.mark.parametrize("enc", ["dupflux", "spinnet"])
def test_b1_start_circuit_exact(enc, sec2):
    b = HC.get_builder(enc, 3)
    rng = np.random.default_rng(SEED + 1)
    for s in (1, -1):
        st = sec2.sym_start((s,))
        for a in rng.uniform(-np.pi, np.pi, 3):
            ir, _ = HC.start_ir(b, sec2, st, [a])
            vec, _ = st.vec(np.array([a]), sec2.dim)
            nz = np.flatnonzero(vec)
            idx, amp = HC.simulate(ir, b.n_wires, 0)
            assert HC.sparse_diff(idx, amp, b.codes[sec2.idx][nz], vec[nz]) <= START_TOL


def test_dupflux_term_exact_at_free_angle_phase_included(sec0):
    b = HC.get_builder("dupflux", 3)
    rng = np.random.default_rng(SEED + 2)
    cols = rng.choice(sec0.dim, 25, replace=False)
    for name in ("diag", "hop1", "plaq0"):
        raw, _ = _term_dev(b, sec0, name, float(rng.uniform(-np.pi, np.pi)), cols)
        assert raw <= TERM_TOL, (name, raw)          # class A contract: global phase included


def test_spinnet_term_exact_at_free_angle_up_to_global_phase(sec0):
    b = HC.get_builder("spinnet", 3)
    rng = np.random.default_rng(SEED + 3)
    cols = rng.choice(sec0.dim, 15, replace=False)
    for name in ("diag", "hop1", "plaq0"):
        _, al = _term_dev(b, sec0, name, float(rng.uniform(-np.pi, np.pi)), cols)
        assert al <= TERM_TOL, (name, al)


def test_dupflux_finished_skeleton_angle_independent(sec0):
    b = HC.get_builder("dupflux", 3)
    rng = np.random.default_rng(SEED + 4)
    lay = sec0.layer("HPD")
    sk = set()
    for _ in range(2):
        ir = [g for nm in lay for g in b.term_ir(nm, float(rng.uniform(-np.pi, np.pi)))]
        sk.add(HC.skeleton_sha256(b.finish(ir)))
    assert len(sk) == 1


@pytest.mark.parametrize("enc", ["dupflux", "spinnet"])
def test_one_layer_ansatz_matches_engine(enc, sec2):
    b = HC.get_builder(enc, 3)
    st = sec2.sym_start((1,))
    ans = HA.Ansatz(sec2, "HPD", "tied", 1, st)
    x = np.random.default_rng(SEED + 5).uniform(-0.5, 0.5, ans.n_params)
    ir, info = HC.ansatz_ir(b, ans, x, finish=True)
    idx, amp, bound, _, _ = HC.simulate_pruned(ir, b.n_wires, 1e-14)
    v, w = HC.sector_projection(b, sec2, idx, amp)
    psi = ans.state(x)
    fid = abs(np.vdot(psi, v)) ** 2 / (np.vdot(psi, psi).real * np.vdot(v, v).real)
    assert bound < 1e-12
    assert 1.0 - w <= 1e-10
    assert 1.0 - fid <= 1e-9
    assert info["total_n_2q"] <= info["total_n_2q_raw"]
