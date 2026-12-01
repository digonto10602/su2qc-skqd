"""Workstream A: the self-contained CHUNK UNIT of the noisy SKQD campaign (importable read-only, e.g. by workstream C).

    import sys; sys.path.insert(0, "noisy_encodings_skqd_v1/src")
    import a_chunk
    d = a_chunk.chunk_counts(cell, device, circuit, chunk, shots=N)          # JSON-serialisable dict
    arrays, meta = a_chunk.run_chunk(cell, device, circuit, chunk, shots=N)  # per-shot arrays + metadata

A chunk = `shots` noisy trajectories (one shot = one trajectory) of ONE circuit under ONE device model, simulated by
a_engine.FastEngine (speed-ups (a), (b); validated, results/campaign/validation_speedups.json) on the circuit's IR
(a_common.load_circuit: in-order IR for the m7 cells = speed-up (c); genie's IR for dupflux).

SEEDING RULE (deterministic; the campaign's files were all produced with it):
    seed_simulator = zlib.crc32(f"A|{cell}|{device}|{circuit}|{engine}|{tag}|{chunk}".encode()) % 2**31
    seed_readout   = seed_simulator + 1
  engine = "fast" (campaign) or "base" (validation only); tag = "" for the campaign.  The generator is
  numpy.random.default_rng(seed); with the same seed, numpy version and inputs a chunk is bit-for-bit reproducible.
  Passing seed=... overrides seed_simulator (readout still seed + 1) -- for a different machine's own seed stream; the
  campaign never does this.  Chunk i of a circuit covers shots [start, start + shots) of that circuit's sequence; the
  campaign's starts/sizes are in results/campaign/queue_plan.json "jobs" ([cell, device, circuit, chunk, start, shots,
  optional]); the start is metadata only (it does not enter the seed).
Inputs needed: the circuit cache results/campaign/cache/circuits/<cell>/<circuit>.pkl (built on demand otherwise, which
needs the fenc / genie builders), the noise spec files of 2x4_compression_using_ai_v1/noise/data, the package src/.
Threads: set OMP/OPENBLAS/MKL_NUM_THREADS = 1 before importing numpy (one chunk = one core).
"""
from __future__ import annotations

import os
import time
import zlib

import numpy as np

import a_common as A
import noise_models as nm
import traj_sparse as ts
from a_engine import FastEngine

SAMPLES = os.path.join(A.CAMPAIGN, "samples")
CK_EVERY, CK_MB = 50, 300            # campaign defaults (scripts/a_queue.py passes the same values)


def sample_dir(cell, device, cid, tag=""):
    return os.path.join(SAMPLES, cell, device + (f"/{tag}" if tag else ""), cid)


def chunk_path(cell, device, cid, chunk, tag=""):
    return os.path.join(sample_dir(cell, device, cid, tag), f"c{int(chunk):03d}.npz")


def chunk_seed(cell, device, cid, engine="fast", tag="", chunk=0):
    return zlib.crc32(f"A|{cell}|{device}|{cid}|{engine}|{tag}|{int(chunk)}".encode()) % 2 ** 31


class Sector:
    """Sector codewords on the data register and the exact target distribution over them."""

    def __init__(self, cell, twoB, ref, k):
        tgt = A.encoded_target(cell, twoB, ref, k)               # {data int: amp}
        c = A.CELLS[cell]
        Lx = c["Lx"]
        sec = np.asarray(A._model(Lx).basis.sector(twoB))
        if c["encoding"] == "dupflux":
            import targets as T
            codes = np.asarray(T.model(Lx)["ints"])[sec]
        else:
            from fenc.codecs import get_codec
            codec = get_codec(c["encoding"], Lx)
            codes = np.array([int(np.atleast_1d(codec.encode(int(b))[0])[0]) for b in sec], dtype=np.int64)
        o = np.argsort(codes)
        self.codes = codes[o]
        self.labels = sec[o]
        self.pc = np.array([abs(tgt.get(int(x), 0)) ** 2 for x in self.codes])
        self.pc = self.pc / self.pc.sum()
        self.target = tgt
        self.ref_code = int(self.codes[np.nonzero(self.labels == ref)[0][0]])
        self.p_ref = float(self.pc[np.nonzero(self.labels == ref)[0][0]])
        self.size = len(sec)

    def quantities(self, idx, pr, mask):
        """(TV_pre, w, p_ref_pre) of a pre-readout distribution pr over wire strings idx (data marginal)."""
        d = idx & mask
        pos = np.searchsorted(self.codes, d)
        pos[pos >= len(self.codes)] = len(self.codes) - 1
        hit = self.codes[pos] == d
        ps = np.bincount(pos[hit], weights=pr[hit], minlength=len(self.codes))
        ws = float(ps.sum())
        tv = 0.5 * float(np.abs(ps / ws - self.pc).sum()) if ws > 0 else 1.0
        jr = int(np.searchsorted(self.codes, self.ref_code))
        return tv, ws, float(ps[jr])


def run_chunk(cell, device, cid, chunk, start=0, shots=1000, engine="fast", tag="", seed=None,
              ck_every=None, ck_mb=None, time_limit=None):
    """Simulate one chunk.  Returns (arrays, meta): arrays = {post, nf, tv_pre, w, p_ref, anc} in shot order
    (post = data-register string after readout flips, qubit q = bit q); meta = JSON-serialisable metadata."""
    t0 = time.time()
    twoB, ref, k = A.parse(cid)
    rec = A.load_circuit(cell, cid)
    gates, n, nd = rec["ir"], rec["n_wires"], rec["n_data"]
    mask = (1 << nd) - 1
    S = Sector(cell, twoB, ref, k)
    seed_rule = chunk_seed(cell, device, cid, engine, tag, chunk)
    seed = seed_rule if seed is None else int(seed)
    if engine == "base":
        E = ts.Engine(gates, n, device)
    else:
        E = FastEngine(gates, n, nd, device, checkpoint_every=ck_every or 400,
                       ck_budget_bytes=(ck_mb * 2 ** 20 if ck_mb else None))
    # noiseless check of this circuit: clean state vs the encoded exact target (data register, ancillas |0>)
    E.clean.to_sparse()
    cidx, camp = E.clean.idx, E.clean.amp
    anc0 = (cidx >> nd) == 0
    tkeys = np.array(sorted(S.target), dtype=np.int64)
    tamp = np.array([S.target[int(x)] for x in tkeys])
    sim_on_t = np.zeros(len(tkeys), dtype=complex)
    pos = np.searchsorted(cidx, tkeys)
    pos[pos >= len(cidx)] = len(cidx) - 1
    f_ = cidx[pos] == tkeys
    sim_on_t[f_] = camp[pos[f_]]
    ov = np.vdot(tamp, sim_on_t)
    clean_dev = float(np.abs(sim_on_t * np.exp(-1j * np.angle(ov)) - tamp).max())
    clean_fid = float(abs(ov) ** 2)
    leak = float(1.0 - np.sum(np.abs(camp[anc0]) ** 2 * np.isin(cidx[anc0], tkeys)))
    t_init = time.time() - t0
    rng = np.random.default_rng(seed)
    raw = np.zeros(shots, dtype=np.int64)
    nf = np.zeros(shots, dtype=np.uint16)
    tvp = np.zeros(shots, dtype=np.float32)
    w = np.zeros(shots, dtype=np.float32)
    pref = np.zeros(shots, dtype=np.float32)
    prune = 0.0
    t1 = time.time()
    done = shots
    clean_q = S.quantities(cidx, np.abs(camp) ** 2, mask)
    if engine == "fast":
        ff = rng.random(shots) < E.P0
        nclean = int(ff.sum())
        pr = E.clean_pr / E.clean_pr.sum()
        raw[ff] = cidx[rng.choice(len(cidx), size=nclean, p=pr)]
        tvp[ff], w[ff], pref[ff] = clean_q
        prune = E.clean_prune
        for s in np.nonzero(~ff)[0]:
            faults = E.sample_faults_given_one(rng)
            idx, amp, b, kf = E.trajectory(faults)
            pr_ = np.abs(amp) ** 2
            raw[s] = idx[rng.choice(len(idx), p=pr_ / pr_.sum())]
            tvp[s], w[s], pref[s] = S.quantities(idx, pr_, mask)
            nf[s] = min(kf, 65535)
            prune = max(prune, b)
            if time_limit and time.time() - t0 > time_limit:
                done = int(s) + 1
                break
    else:
        for s in range(shots):
            faults = E.sample_faults(rng)
            idx, amp, b, kf = E.trajectory(faults)
            pr_ = np.abs(amp) ** 2
            raw[s] = idx[rng.choice(len(idx), p=pr_ / pr_.sum())]
            tvp[s], w[s], pref[s] = S.quantities(idx, pr_, mask)
            nf[s] = min(kf, 65535)
            prune = max(prune, b)
            if time_limit and time.time() - t0 > time_limit:
                done = s + 1
                break
    t_sim = time.time() - t1
    raw, nf, tvp, w, pref = raw[:done], nf[:done], tvp[:done], w[:done], pref[:done]
    anc = (raw >> nd) != 0
    p10, p01 = nm.readout_probs(device)
    rrng = np.random.default_rng(seed + 1)
    data = raw & mask
    bits = ((data[:, None] >> np.arange(nd)) & 1).astype(np.int8)
    u = rrng.random(bits.shape)
    flip = np.where(bits == 0, u < p10, u < p01)
    post = ((bits ^ flip).astype(np.int64) << np.arange(nd)).sum(axis=1)
    meta = {"cell": cell, "device": device, "circuit": cid, "twoB": twoB, "reference": ref, "k": k,
            "engine": engine, "tag": tag, "chunk": int(chunk), "start": int(start), "shots": int(done),
            "shots_requested": int(shots), "truncated_by_time_limit": bool(done < shots),
            "seed_simulator": seed, "seed_readout": seed + 1, "seed_is_rule": bool(seed == seed_rule),
            "n_wires": n, "n_data": nd,
            "sector_size": int(S.size), "reference_code": S.ref_code, "p_ref": S.p_ref,
            "readout_p10_p01": [p10, p01], "budget": E.budget, "f_gate": E.budget["f_gate"],
            "P0_no_fault": float(np.exp(np.log1p(-E.ev_p).sum())),
            "clean_state_max_abs_dpsi": clean_dev, "clean_state_fidelity": clean_fid,
            "clean_state_leakage": leak, "clean_prune_bound": E.clean_prune, "prune_bound_max": prune,
            "fault_free_fraction": float(np.mean(nf == 0)),
            "checkpoints": {"n": len(E.ck), "bytes": int(sum(s_.idx.nbytes + s_.amp.nbytes for s_ in E.ck.values())),
                            "positions": sorted(int(x) for x in E.ck)},
            "clean_support": int(len(cidx)),
            "engine_desc": ("traj_sparse.Engine unmodified + skqd_sample per-shot loop" if engine == "base" else
                            "a_engine.FastEngine: (a) bulk fault-free + conditional faults, (b) checkpoint restart"),
            "noise_placement": "IR level (traj_sparse.ir_events)",
            "noise_spec_file": os.path.relpath(nm.spec_path(device), A.ROOT),
            "noise_spec_sha256": nm.spec_sha256(device), "noise_model_params": nm.params(device),
            "timing_s": {"init": t_init, "simulate": t_sim, "per_shot": t_sim / max(done, 1),
                         "total": time.time() - t0},
            "provenance": A.provenance()}
    arrays = {"post": post.astype(np.uint64 if nd > 32 else np.uint32), "nf": nf, "tv_pre": tvp, "w": w,
              "p_ref": pref, "anc": anc}
    return arrays, meta


def write_chunk(arrays, meta, out):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out[:-4] + f".tmp{os.getpid()}.npz"
    np.savez_compressed(tmp, **arrays)
    A.dump(meta, out[:-4] + ".json")
    os.replace(tmp, out)


def chunk_counts(cell, device, cid, chunk, seed=None, start=0, shots=1000, engine="fast", tag="",
                 ck_every=CK_EVERY, ck_mb=CK_MB):
    """THE chunk unit: (cell, device, circuit, chunk index, seed) -> JSON-serialisable dict with
    counts {post-readout data string (decimal str): count}, faults_hist {n faults: count}, ancilla_nonzero (shots) and
    the full metadata (seeds, timings, noise spec sha256, clean-state fidelity, provenance).  Order-kept per-shot
    arrays (needed for the CV prefix analysis) come from run_chunk instead."""
    arr, meta = run_chunk(cell, device, cid, chunk, start=start, shots=shots, engine=engine, tag=tag, seed=seed,
                          ck_every=ck_every, ck_mb=ck_mb)
    u, c = np.unique(arr["post"].astype(np.int64), return_counts=True)
    fu, fc = np.unique(arr["nf"].astype(np.int64), return_counts=True)
    return {"counts": {str(int(x)): int(n) for x, n in zip(u, c)},
            "faults_hist": {str(int(x)): int(n) for x, n in zip(fu, fc)},
            "ancilla_nonzero": int(arr["anc"].sum()), "meta": meta}
