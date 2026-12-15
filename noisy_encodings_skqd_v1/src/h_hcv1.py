"""Workstream H consumes workstream HC: the frozen compressed circuits `hc_v1` as the circuit source of the noisy VQE
runs (H4 timing pass / N1 = HC9, H5 queue).  Plan: notes/PLAN-HC-vqe-compression.md section 6 "How H consumes the
result"; owner decision 2026-12-14 (rerun H5 on the round-5 circuits).

Selection.  Every H5 script takes `--circuits h3|hc_v1` (default h3: every existing result, path and file is reproduced
unchanged).  hc_v1 outputs go to their own trees (never the h3 ones):
    results/h/export_hc_v1/      exports (format of src/h_chunk.py, read by h_chunk.load_export / run_chunk unchanged)
    results/h/noisy_hc_v1/       timing pass, N1 (scripts/h_noisy_eval.py) and the H5 queue (scripts/h_queue.py)
    results/h/cache/hc_v1_frozen_ir/   hc_circuits build cache (env HC_FROZEN_CACHE overrides; pointing it at
                                 results/hc/cache/frozen_ir shares HC8's builds -- every cached circuit is re-checked
                                 against the frozen header by hc_circuits on load)

Block rule (BlockEngine, src/d_block.py).  The H3 spin-network circuits are cut at term boundaries (h_noisy.Circuit.
_blocks); a compressed, finished hc_v1 circuit has no term boundaries (passes move gates across terms).  Rule here:
the whole gate list is cut greedily into consecutive pieces of at most `wmax` wires (d_block.split_blocks applied to
the single block [0, n_gates); the zero-wire `gphase` rides with the block it falls in).  Why it is exact:
  * the circuit unitary is the ordered product of the gates; any cut into consecutive pieces gives the same product,
    and a piece acting on wires W is U_W (x) 1 on the rest, which is what BlockEngine.apply_block applies (d_block
    module docstring: "a block partition never changes the result ... it only decides the cost");
  * every noise event of traj_sparse.ir_events sits at a position p and is applied after IR gate floor(p).  2q gate
    faults are at the gate's own index, on that gate's wires, so they lie inside its block; 1q faults (gate runs,
    memory, idle) are on one wire, which is either in the block (inserted at the same local slot) or outside it (the
    rest of the block does not touch that wire, so the Pauli commutes with it and is applied after the block).  A
    fault straddling a block is impossible for one-wire faults and raises AssertionError otherwise (never silent);
  * the only truncation is BlockEngine's certified pruning (|a| < 1e-12 per block, column residues < 1e-14), whose
    dropped norm is accumulated and reported per trajectory (`bound`) as for the H3 blocks.
The width bound only sets the cost (column simulations of the distinct local inputs vs. number of blocks).  Default
WMAX = 10: the fastest of w = 6, 8, 9, 10, 11 on spinnet 2x3 B=0 HPD L=2, 150 faulty trajectories per device
(scripts/h_hcv1_probe.py cell ..., results/h/noisy_hc_v1/probe/cell_spinnet_2x3_B0_HPD_L2.json); a first run of the same
probe with w = 8 ... 16, stopped during w = 14 (log ..._wmax8-16_stopped.log in the same folder), had w = 12 several
times slower than w = 10.  2x4 uses the same bound, NOT measured there (HC9's timing pass measures the cost; `--wmax`
overrides).
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
ROOT = os.path.dirname(STUDY)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

FAMILY = "hc_v1"
EXPORT_ROOT = os.path.join(STUDY, "results", "h", "export_hc_v1")
NOISY = os.path.join(STUDY, "results", "h", "noisy_hc_v1")
CACHE_DEFAULT = os.path.join(STUDY, "results", "h", "cache", "hc_v1_frozen_ir")
CACHE_ENV = "HC_FROZEN_CACHE"
WMAX = {3: 10, 4: 10}           # default block width bound per lattice 2xLx (cost only; see module docstring)
BLOCK_RULE = ("d_block.split_blocks(ir, [(0, n_gates)], wmax): consecutive pieces of <= wmax wires, cut greedily "
              "in gate order; gphase (no wires) rides with its block")


def export_root(circuits: str) -> str:
    import h_chunk as HK
    if circuits == "h3":
        return HK.EXPORT_ROOT
    if circuits == FAMILY:
        return EXPORT_ROOT
    raise ValueError(f"circuit source {circuits!r}")


def noisy_dir(circuits: str) -> str:
    if circuits == "h3":
        return os.path.join(STUDY, "results", "h", "noisy")
    if circuits == FAMILY:
        return NOISY
    raise ValueError(f"circuit source {circuits!r}")


# ------------------------------------------------------------------------------------------------ circuit and blocks
def ansatz_ir(b, ans, x):
    """hc_circuits.ansatz_ir (finished frozen circuit) with H's cache default (env HC_FROZEN_CACHE wins)."""
    if not os.environ.get(CACHE_ENV):
        os.environ[CACHE_ENV] = CACHE_DEFAULT
    import hc_circuits as HCC
    return HCC.ansatz_ir(b, ans, x, finish=True)


def block_rule(enc: str, Lx: int, wmax=None) -> dict:
    w = int(WMAX[int(Lx)] if wmax is None else wmax)
    if w < 2:
        raise ValueError(f"wmax {w} < 2: a two-qubit gate would not fit in a block")
    return {"rule": BLOCK_RULE, "wmax": w, "wmax_source": "default h_hcv1.WMAX" if wmax is None else "option"}


def blocks(ir, wmax: int) -> list:
    """(start, stop) cover of the whole gate list by consecutive pieces of <= wmax wires (see module docstring)."""
    import a_common  # noqa: F401  (puts noise/src on sys.path for d_block's traj_sparse import)
    import d_block as DB
    if not ir:
        raise ValueError("empty circuit")
    out = [(s, e) for s, e in DB.split_blocks(ir, [(0, len(ir))], int(wmax)) if e > s]
    pos = 0
    for s, e in out:
        if s != pos:
            raise AssertionError(f"blocks do not cover the gate list contiguously at {pos}")
        if len({q for g in ir[s:e] for q in g[1]}) > int(wmax):
            raise AssertionError(f"block ({s}, {e}) wider than {wmax} wires")
        pos = e
    if pos != len(ir):
        raise AssertionError(f"blocks cover {pos} of {len(ir)} gates")
    return out


# ------------------------------------------------------------------------------------------------ export
def export_circuit(enc, Lx, twoB, variant, L, circuits="h3", root=None, engine=None, wmax=None):
    """The export of one (encoding, lattice, sector, variant, L) circuit at the H2 noiseless optimum.
    circuits='h3': h_chunk.export_circuit, called unchanged.  circuits='hc_v1': the same files and record keys
    (h_chunk.FORMAT, so h_chunk.load_export / run_chunk / run_shot_chunk read it unchanged) built from
    h_noisy.Circuit(circuits='hc_v1'), plus the frozen identification and the block rule.  Idempotent: an existing
    export whose files match their recorded sha256 is returned unchanged."""
    import h_chunk as HK
    if circuits == "h3":
        kw = {} if root is None else {"root": root}
        if wmax is not None:
            raise ValueError("wmax applies to hc_v1 blocks only")
        return HK.export_circuit(enc, Lx, twoB, variant, L, engine=engine, **kw)
    if circuits != FAMILY:
        raise ValueError(f"circuit source {circuits!r}")
    root = EXPORT_ROOT if root is None else root
    cell, cid = HK.cell_name(enc, Lx), HK.cid_name(twoB, variant, L)
    d = HK.export_dir(cell, cid, root)
    meta_p = os.path.join(d, "export.json")
    if os.path.exists(meta_p):
        with open(meta_p) as fh:
            rec = json.load(fh)
        if all(HK.sha256_file(os.path.join(d, f)) == s for f, s in rec["files"].items()):
            return rec
        raise RuntimeError(f"{d}: export files differ from export.json (delete the folder to rebuild)")
    t0 = time.time()
    import h_noisy as HN
    import a_chunk
    ch = HN.angles_for(int(Lx), int(twoB), variant, int(L))
    if ch is None:
        raise RuntimeError(f"no H2 noiseless optimum for {cell} {cid}")
    c = HN.Circuit(enc, int(Lx), int(twoB), variant, int(L), ch, circuits=FAMILY, wmax=wmax)
    P = HN.Projector(c)
    t_build = time.time() - t0
    eng = engine or ("block" if enc == "spinnet" else "fast")
    os.makedirs(d, exist_ok=True)
    circ = {"format": HK.FORMAT, "cell": cell, "cid": cid, "encoding": enc, "Lx": int(Lx), "twoB": int(twoB),
            "variant": variant, "mode": "tied", "L": int(L), "n_wires": c.n_wires, "n_data": c.n_data,
            "ir": [[str(n), [int(q) for q in qs], HK._enc_par(p)] for n, qs, p in c.ir],
            "blocks": [[int(s), int(e)] for s, e in c.blocks]}
    blob = gzip.compress(json.dumps(circ, sort_keys=True, separators=(",", ":")).encode(), compresslevel=9, mtime=0)
    arrs = {"keys": np.ascontiguousarray(P.keys, dtype=np.int64)}
    arrs.update(HK._csr_arrays("H", P.H))
    for k, M in enumerate(P.Hs):
        arrs.update(HK._csr_arrays(f"S{k}", M))
    tmp = os.path.join(d, f"circuit.json.gz.tmp{os.getpid()}")
    with open(tmp, "wb") as fh:
        fh.write(blob)
    os.replace(tmp, os.path.join(d, "circuit.json.gz"))
    tmp = os.path.join(d, f"sector.tmp{os.getpid()}.npz")
    np.savez_compressed(tmp, **arrs)
    os.replace(tmp, os.path.join(d, "sector.npz"))
    X = HK.load_export(cell, cid, root, check=False)              # round trip, exact
    if not HK.ir_equal(X["ir"], c.ir):
        raise AssertionError(f"{cell} {cid}: decoded IR differs from h_noisy.Circuit.ir")
    if X["blocks"] != [tuple(b) for b in c.blocks]:
        raise AssertionError("decoded blocks differ")
    if not np.array_equal(X["keys"], P.keys):
        raise AssertionError("decoded keys differ")
    for A_, B_ in [(X["H"], P.H)] + list(zip(X["Hs"], P.Hs)):
        dd = abs(A_ - B_)
        if dd.nnz and dd.max() != 0:
            raise AssertionError("decoded sector matrix differs")
    desc = c.describe()
    rec = {"format": HK.FORMAT, "cell": cell, "cid": cid, "encoding": enc, "lattice": f"2x{int(Lx)}",
           "twoB": int(twoB), "sector": f"B={int(twoB) // 2}", "variant": variant, "mode": "tied", "L": int(L),
           "engine": eng, "ck_every": int(a_chunk.CK_EVERY), "ck_mb": int(a_chunk.CK_MB),
           "n_wires": c.n_wires, "n_data": c.n_data, "dim": int(len(P.keys)),
           "sets": [lab for lab, _ in P.sets], "set_terms": [ns for _, ns in P.sets],
           "sum_sets_minus_H_max": P.sum_residual,
           "circuit": desc, "E_ansatz": c.E_ansatz, "angles": ch,
           "E0": (None if ch.get("E_stored") is None else ch["E_stored"] - ch["E_minus_E0_stored"]),
           "ir_sha256_h_circuits": c.info["ir_sha256"], "n_gates": len(c.ir),
           "circuits": FAMILY, "frozen": desc["frozen"], "block_rule": c.block_rule, "n_blocks": len(c.blocks),
           "frozen_cache_dir": os.environ.get(CACHE_ENV),
           "files": {"circuit.json.gz": HK.sha256_bytes(blob),
                     "sector.npz": HK.sha256_file(os.path.join(d, "sector.npz"))},
           "bytes": {"circuit.json.gz": len(blob), "sector.npz": os.path.getsize(os.path.join(d, "sector.npz"))},
           "build_s": t_build, "export_wall_s": time.time() - t0, "peak_rss_MiB": HK.peak_rss_mib(),
           "round_trip": "decoded IR, blocks, keys and every sector matrix identical to h_noisy.Circuit / Projector",
           "written_by": "src/h_hcv1.export_circuit", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    tmp = meta_p + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(rec, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, meta_p)
    return rec
