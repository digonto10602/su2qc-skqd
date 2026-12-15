"""Workstream H x HC: the noisy VQE estimator on the frozen compressed circuits hc_v1 (src/h_hcv1.py, `--circuits`).

Small 2x3 cells at the H2 noiseless optimum.  The hc_v1 builds (40-100 s each, hc_circuits worker process) are cached
on disk (env HC_FROZEN_CACHE, default results/h/cache/hc_v1_frozen_ir); a cached circuit is re-checked against the
frozen header by hc_circuits.  Tolerances: N1 1e-9 (PLAN-H-vqe.md section 4); N2 / N3 3 standard errors (same).
"""
from __future__ import annotations

import functools
import json
import math
import os
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, os.path.join(STUDY, "scripts"))

import h_chunk as HK      # noqa: E402
import h_hcv1 as HV       # noqa: E402
import h_noisy as HN      # noqa: E402

N1_TOL = 1e-9
SIGMA = 3.0
DEV = "quantinuum_h2_2"
CELLS = [("dupflux", 3, 0, "HD", 1), ("spinnet", 3, 0, "HD", 1)]


@functools.lru_cache(maxsize=None)
def circ(enc, Lx, twoB, var, L, src, wmax=None):
    ch = HN.angles_for(Lx, twoB, var, L)
    assert ch is not None, "H2 noiseless optimum missing"
    if src == "h3":
        return HN.Circuit(enc, Lx, twoB, var, L, ch)
    return HN.Circuit(enc, Lx, twoB, var, L, ch, circuits=src, wmax=wmax)


def _zero_noise_estimate(c, kind):
    P = HN.Projector(c)
    E = HN.zero_noise(HN.make_engine(kind, c, DEV))
    P0 = HN.engine_P0(E)
    idx, amp, bnd = HN.engine_clean(E)
    m = P.measure(idx, amp)
    est = HN.stratified(P0, m, [], [], np.zeros((0, len(m[2]))), np.zeros((0, len(m[3]))), nboot=0)
    return P0, est, bnd, (idx, amp)


@pytest.mark.parametrize("cell", CELLS, ids=lambda c: f"{c[0]}_2x{c[1]}_B{c[2] // 2}_{c[3]}_L{c[4]}")
def test_noiseless_limit_equals_h3(cell):
    """N1 on hc_v1 (fast and block engine): every fault probability zero -> Y = 1 and E_PS = noiseless energy, and
    the hc_v1 noiseless energy equals the h3 one to 1e-9 (same ansatz and angles; the frozen circuit is exact)."""
    hv, h3 = circ(*cell, "hc_v1"), circ(*cell, "h3")
    assert hv.info["circuits"] == "hc_v1" and hv.info["unit"].endswith(f"{cell[3]} L={cell[4]}")
    assert hv.E_ansatz == h3.E_ansatz                          # same h_ansatz energy (same x): not a circuit property
    _, e3, _, _ = _zero_noise_estimate(h3, "fast")
    for kind in ("fast", "block"):
        P0, est, bnd, _ = _zero_noise_estimate(hv, kind)
        assert P0 == 1.0
        assert abs(est["Y"] - 1.0) <= N1_TOL, (kind, est["Y"])
        assert abs(est["E_PS"] - hv.E_ansatz) <= N1_TOL, (kind, est["E_PS"], hv.E_ansatz)
        assert abs(est["E_PS"] - e3["E_PS"]) <= N1_TOL, (kind, est["E_PS"], e3["E_PS"])
        assert bnd <= 1e-9


def test_block_rule_cover_and_exact_against_gate_by_gate():
    """The hc_v1 block rule covers the gate list with consecutive pieces of <= wmax wires, and BlockEngine on those
    blocks gives the same per-trajectory (w, e, a_s, b_s) as the gate-by-gate FastEngine for the same fault lists
    (several widths, both encodings' rule; noise incl. gphase / unitary gates of the frozen circuit)."""
    hv = circ("spinnet", 3, 0, "HD", 1, "hc_v1")
    P = HN.Projector(hv)
    Ef = HN.make_engine("fast", hv, DEV)
    rng = np.random.default_rng(HN.seed_of("test_h_hc_v1_blocks"))
    faults = [Ef.sample_faults_given_one(rng) for _ in range(25)]
    ref = [P.measure(*HN.trajectory(Ef, f)[:2]) for f in faults]
    import d_block as DB
    for w in (4, 8, HV.WMAX[3]):
        bl = HV.blocks(hv.ir, w)
        assert bl[0][0] == 0 and bl[-1][1] == len(hv.ir)
        assert all(a[1] == b[0] for a, b in zip(bl, bl[1:]))
        assert max(len({q for g in hv.ir[s:e] for q in g[1]}) for s, e in bl) <= w
        Eb = DB.BlockEngine(hv.ir, hv.n_wires, DEV, bl)
        assert HN.engine_P0(Eb) == pytest.approx(HN.engine_P0(Ef), rel=1e-13)
        for f, r in zip(faults, ref):
            idx, amp, bnd, nf = HN.trajectory(Eb, f)
            got = P.measure(idx, amp)
            assert bnd <= 1e-9
            assert abs(got[0] - r[0]) <= 1e-10 and abs(got[1] - r[1]) <= 1e-10
            assert np.abs(got[2] - r[2]).max() <= 1e-10 and np.abs(got[3] - r[3]).max() <= 1e-10


def test_gphase_and_constant_unitary_in_the_device_model():
    """Every frozen circuit carries one zero-wire gphase (no noise event: ir_events skips it, so the events of the
    circuit without it are identical) and constant 2x2 `unitary` gates, which the device model merges into the 1q run
    of their wire like any named 1q gate (one gate_1q event per non-diagonal run, same probability)."""
    import traj_sparse as ts
    import hc_circuits as HCC
    hdr = HCC.header("dupflux", 3)["cases"]
    ir = None
    for uid in sorted(hdr):                       # the first frozen 2x3 dupflux circuit with a non-diagonal unitary
        for sk in sorted(hdr[uid]["sign_patterns"]):
            cand = HCC.reference_ir("dupflux", 3, uid, json.loads(sk))
            if any(g[0] == "unitary" and abs(np.asarray(g[2])[0, 1]) > 1e-6 for g in cand):
                ir = cand
                break
        if ir is not None:
            break
    assert ir is not None
    gp = [k for k, g in enumerate(ir) if g[0] == "gphase"]
    assert len(gp) == 1 and len(ir[gp[0]][1]) == 0
    units = [g for g in ir if g[0] == "unitary"]
    assert units and all(np.asarray(g[2]).shape == (2, 2) and len(g[1]) == 1 for g in units)
    ev, _ = ts.ir_events(ir, 20, DEV)
    ev_no, _ = ts.ir_events([g for g in ir if g[0] != "gphase"], 20, DEV)
    k = gp[0]
    remap = [(p if p < k else p + 1, q, kd, pl) for p, q, kd, pl in ev_no]   # positions after gphase shift by one
    assert sorted(ev, key=repr) == sorted(remap, key=repr)
    assert all(e[1] for e in ev)                                       # no event on zero wires
    # constant non-diagonal unitary == any non-diagonal named 1q gate: one gate_1q event after the run, same p
    U = next(np.asarray(g[2]) for g in units if max(abs(np.asarray(g[2])[0, 1]), abs(np.asarray(g[2])[1, 0])) > 1e-6)
    a, _ = ts.ir_events([("unitary", [0], U), ("cz", [0, 1], None)], 2, DEV)
    b, _ = ts.ir_events([("h", [0], None), ("cz", [0, 1], None)], 2, DEV)
    assert a == b and sum(1 for e in a if e[2] == "gate_1q") == 1
    # an exactly diagonal unitary is a virtual Rz (no event), like p
    D = np.diag([1.0, np.exp(0.3j)]).astype(complex)
    assert abs(D[0, 0]) == 1.0
    c, _ = ts.ir_events([("unitary", [0], D), ("cz", [0, 1], None)], 2, DEV)
    d, _ = ts.ir_events([("p", [0], 0.3), ("cz", [0, 1], None)], 2, DEV)
    assert c == d and not any(e[2] == "gate_1q" for e in c)
    # the sparse simulator: gphase is a global phase only
    from skqd.sparse_sim import SparseState, apply_ir
    s1, s2 = SparseState(2), SparseState(2)
    apply_ir(s1, [("h", [0], None), ("gphase", [], 0.7)])
    apply_ir(s2, [("h", [0], None)])
    s1.to_sparse(), s2.to_sparse()
    assert np.array_equal(s1.idx, s2.idx) and np.allclose(s1.amp, np.exp(0.7j) * s2.amp, atol=1e-15)


def test_n2_n3_validity_on_hc_v1():
    """N2 / N3 type check on one hc_v1 cell (dupflux 2x3 B=0 HD L=1, H2-2): stratified estimator (FastEngine) vs plain
    sampling of all shots with the unmodified traj_sparse.Engine, within 3 combined standard errors for Y and E_PS;
    the plain fault-free fraction vs P0 within 3 binomial standard errors."""
    hv = circ("dupflux", 3, 0, "HD", 1, "hc_v1")
    P = HN.Projector(hv)
    Ef = HN.make_engine("fast", hv, DEV)
    Eb = HN.make_engine("base", hv, DEV)
    P0 = HN.engine_P0(Ef)
    assert P0 == pytest.approx(HN.engine_P0(Eb), rel=1e-13)
    cm = P.measure(*HN.engine_clean(Ef)[:2])
    rf = HN.run_faulty(Ef, P, 1500, HN.seed_of("test_h_hc_v1_n2_strat"))
    S = HN.stratified(P0, cm, rf["w"], rf["e"], nboot=200, seed=HN.seed_of("test_h_hc_v1_n2_boot_s"))
    rp = HN.run_plain(Eb, P, 3000, HN.seed_of("test_h_hc_v1_n2_plain"), P.measure(*HN.engine_clean(Eb)[:2]))
    Pp = HN.plain(rp["w"], rp["e"], nboot=200, seed=HN.seed_of("test_h_hc_v1_n2_boot_p"))
    for q in ("Y", "E_PS"):
        se = math.hypot(S["se_" + q], Pp["se_" + q])
        assert abs(S[q] - Pp[q]) <= SIGMA * se, (q, S[q], Pp[q], se)
    N = len(rp["nf"])
    ff = int((rp["nf"] == 0).sum())
    assert abs(ff / N - P0) <= SIGMA * math.sqrt(P0 * (1 - P0) / N)


def test_export_and_chunk_on_hc_v1(tmp_path):
    """The hc_v1 export is read by the unchanged h_chunk loader and chunk runner (the H5 worker path): IR and blocks
    round-trip exactly, the chunk's P0 equals the engine's and hc_evaluate.minus_ln_p0 on the same IR (the HC level
    function), the clean energy equals the noiseless energy."""
    import hc_evaluate as HE
    root = str(tmp_path / "export")
    rec = HV.export_circuit("spinnet", 3, 0, "HD", 1, circuits="hc_v1", root=root)
    hv = circ("spinnet", 3, 0, "HD", 1, "hc_v1")
    assert rec["circuits"] == "hc_v1" and rec["engine"] == "block" and rec["n_blocks"] == len(hv.blocks)
    assert rec["frozen"]["unit"] == hv.info["unit"] and rec["ir_sha256_h_circuits"] == hv.info["ir_sha256"]
    X = HK.load_export(rec["cell"], rec["cid"], root)
    assert HK.ir_equal(X["ir"], hv.ir) and X["blocks"] == [tuple(b) for b in hv.blocks]
    m = HK.run_chunk(rec["cell"], DEV, rec["cid"], 0, 0, 6, str(tmp_path / "chunks"), export_root=root)
    P0_engine = HN.engine_P0(HN.make_engine("fast", hv, DEV))
    assert m["P0"] == pytest.approx(P0_engine, rel=1e-13)
    assert m["P0"] == pytest.approx(math.exp(-HE.minus_ln_p0(hv.ir, hv.n_wires)[DEV]["minus_ln_P0"]), rel=1e-12)
    assert abs(m["clean_E"] - hv.E_ansatz) <= N1_TOL
    with np.load(HK.chunk_file(str(tmp_path / "chunks"), rec["cell"], DEV, rec["cid"], 0)) as z:
        assert len(z["w"]) == 6 and np.all(z["bound"] <= 1e-9)


def _paths(env):
    code = ("import json, sys; sys.argv=['x']; sys.path.insert(0, 'scripts'); import h_queue as Q, h_noisy_eval as V;"
            "print(json.dumps({'queue': {k: getattr(Q, k) for k in ('NOISY', 'PLAN', 'CHUNKS', 'CELLS', 'SUMMARY',"
            " 'N6_JSON', 'BLOCKED', 'TIMING', 'EXPORT', 'N6_MODE')}, 'eval': {k: getattr(V, k) for k in "
            "('OUTD', 'PARTS', 'BLOCKED')}}))")
    e = {k: v for k, v in os.environ.items() if not k.startswith(("H_CIRCUITS", "H_QUEUE_", "H_NOISY_OUTD",
                                                                  "H_HCV1_WMAX"))}
    e.update(env)
    out = subprocess.run([sys.executable, "-c", code], cwd=STUDY, env=e, capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_default_paths_are_the_h3_paths_and_hc_v1_paths_are_separate():
    r = os.path.join(STUDY, "results", "h")
    d = _paths({})
    assert d["queue"]["NOISY"] == os.path.join(r, "noisy") and d["queue"]["EXPORT"] == HK.EXPORT_ROOT
    assert d["queue"]["TIMING"] == os.path.join(r, "noisy", "timing.json")
    assert d["queue"]["BLOCKED"] == os.path.join(r, "BLOCKED.json") and d["queue"]["N6_MODE"] == "run"
    assert d["eval"]["OUTD"] == os.path.join(r, "noisy") and d["eval"]["BLOCKED"] == os.path.join(r, "BLOCKED.json")
    h = _paths({"H_CIRCUITS": "hc_v1"})
    assert h["queue"]["EXPORT"] == HV.EXPORT_ROOT and h["queue"]["NOISY"] == HV.NOISY
    assert h["queue"]["N6_MODE"] == "inherit" and h["eval"]["OUTD"] == HV.NOISY
    h3vals = {v for g in d.values() for v in g.values() if isinstance(v, str) and v.startswith("/")}
    for g in h.values():
        for k, v in g.items():
            if isinstance(v, str) and v.startswith("/"):
                assert v not in h3vals, (k, v)


def test_h3_circuit_default_unchanged():
    c = circ("dupflux", 3, 0, "HD", 1, "h3")
    assert c.circuits == "h3" and c.blocks is None
    assert set(c.describe()) == {"encoding", "lattice", "sector", "variant", "mode", "L", "angles", "n_wires", "n_data",
                                 "n_2q", "n_gates", "skeleton_sha256", "ir_sha256", "n_blocks", "E_ansatz"}
    X = HK.load_export(HK.cell_name("dupflux", 3), HK.cid_name(0, "HD", 1))     # the H5 export of this cell
    assert HK.ir_equal(X["ir"], c.ir)
