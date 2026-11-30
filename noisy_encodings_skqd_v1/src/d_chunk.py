"""Workstream D: the CHUNK UNIT of the term-block engine (same interface and output schema as A's src/a_chunk.py).

    import sys; sys.path.insert(0, "noisy_encodings_skqd_v1/src")
    import d_chunk
    d = d_chunk.chunk_counts(cell, device, circuit, chunk, shots=N)          # JSON-serialisable dict
    arrays, meta = d_chunk.run_chunk(cell, device, circuit, chunk, shots=N)  # per-shot arrays + metadata

NUMPY/SCIPY ONLY.  A chunk reads its circuit from an EXPORT (scripts/d_export.py, run on the desktop):
results/d/export/<cell>/circuits/<cid>.json.gz = A's in-order IR gate list (a_common.load_circuit's list, element for
element), the term blocks of src/d_block.py, and the sector tables.  No qiskit, fenc or skqd.exact import is needed
(tested under an import blocker, scripts/d_chunk_check.py).

Engine: d_block.BlockEngine (term blocks, exact; validated against traj_sparse.Engine, results/d/validate.json) with
fault pushing (d_push, exact for every computational-basis measurement) unless push=False.  The fault law, the
fault-free shortcut and the sampling order are those of A's chunk (a_engine.FastEngine):
    rng = default_rng(seed_simulator)
    fault-free flags  ff = rng.random(shots) < P0
    fault-free shots  rng.choice(clean support, size = #ff, p = |clean amp|^2)
    each faulty shot  faults = first faulty location from p_i prod_{j<i}(1-p_j), later locations independently
                      (A's sample_faults_given_one, same arithmetic), trajectory, rng.choice(support, p = |amp|^2)
    readout           default_rng(seed_simulator + 1), A's flip rule on the data bits.

SEEDING RULE (A's rule with engine tag "block"):
    seed_simulator = zlib.crc32(f"A|{cell}|{device}|{circuit}|block|{tag}|{chunk}".encode()) % 2**31
    seed_readout   = seed_simulator + 1
  seed=... overrides seed_simulator (used only by the tests that replay A's seeds).

Per-shot arrays (A's schema plus one array):
  post   uint32/uint64  data-register string after readout flips (qubit q = bit q)
  nf     uint16         number of faults drawn for the shot (before pushing; 0 = fault-free)
  tv_pre float32        TV distance of the pre-readout data distribution, restricted to the sector's accepted strings
                        and renormalised, from the target distribution (unit codecs: A's Sector.quantities; twelve:
                        from the clean output restricted the same way, which equals the exact target to ~1e-13)
  w      float32        pre-readout weight on the sector's accepted strings (twelve: the overlap-rule acceptance,
                        codec.classify == 0 with the target sector)
  p_ref  float32        pre-readout probability of the reference (unit codecs: its codeword; twelve: the strings
                        of |enc(ref)>)
  anc    bool           pre-readout string has a non-zero ancilla bit
  bound  float64        rigorous bound on || state - untruncated state || for this shot (sum of dropped norms)
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
ROOT = os.path.dirname(STUDY)
for _p in (os.path.join(ROOT, "src"), os.path.join(ROOT, "2x4_compression_using_ai_v1", "noise", "src"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import noise_models as nm      # noqa: E402
import d_block as DB           # noqa: E402

D_RES = os.path.join(STUDY, "results", "d")
EXPORT = os.path.join(D_RES, "export")
SAMPLES = os.path.join(D_RES, "samples")
ENGINE = "block"
FORMAT = "noisy_encodings_skqd_v1/results/d export v1"

CODE_FILES = [
    "noisy_encodings_skqd_v1/src/d_chunk.py",
    "noisy_encodings_skqd_v1/src/d_block.py",
    "noisy_encodings_skqd_v1/src/d_push.py",
    "2x4_compression_using_ai_v1/noise/src/traj_sparse.py",
    "2x4_compression_using_ai_v1/noise/src/noise_models.py",
    "2x4_compression_using_ai_v1/noise/src/circuits.py",
    "src/skqd/sparse_sim.py",
]


def _sha_file(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def code_hashes():
    return {rel: _sha_file(os.path.join(ROOT, rel)) for rel in CODE_FILES}


def parse(cid):
    b, r, k = cid.split("_")
    return 2 * int(b[1:]), int(r[3:]), int(k[1:])


def chunk_seed(cell, device, cid, engine=ENGINE, tag="", chunk=0):
    return zlib.crc32(f"A|{cell}|{device}|{cid}|{engine}|{tag}|{int(chunk)}".encode()) % 2 ** 31


def sample_dir(cell, device, cid, tag="", root=SAMPLES):
    return os.path.join(root, cell, device + (f"/{tag}" if tag else ""), cid)


def chunk_path(cell, device, cid, chunk, tag="", root=SAMPLES):
    return os.path.join(sample_dir(cell, device, cid, tag, root), f"c{int(chunk):03d}.npz")


def export_path(cell, cid, root=EXPORT):
    return os.path.join(root, cell, "circuits", cid + ".json.gz")


# ------------------------------------------------------------------------------------------------ fingerprint
def fingerprint(idx, amp):
    """sum_j amp_j exp(2 pi i h(idx_j)), h = a fixed 64-bit multiplicative hash: a deterministic complex number that
    identifies a sparse state to ~1e-12 without storing it (used for the twelve 2x4 clean states)."""
    h = (np.asarray(idx, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(11)
    ph = h.astype(np.float64) * (2.0 ** -53)
    return complex(np.sum(np.asarray(amp) * np.exp(2j * np.pi * ph)))


# ------------------------------------------------------------------------------------------------ export format
def encode_export(obj) -> bytes:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return gzip.compress(raw, compresslevel=9, mtime=0)


def load_export(cell, cid, root=EXPORT):
    with open(export_path(cell, cid, root), "rb") as fh:
        blob = fh.read()
    obj = json.loads(gzip.decompress(blob))
    obj["ir"] = [(g[0], list(g[1]), g[2]) for g in obj["ir"]]
    obj["blocks"] = [tuple(b) for b in obj["blocks"]]
    obj["sha256"] = hashlib.sha256(blob).hexdigest()
    return obj


# ------------------------------------------------------------------------------------------------ sector tables
class UnitSector:
    """A's a_chunk.Sector (unit codecs) from exported tables; quantities() is A's arithmetic."""

    def __init__(self, s):
        self.codes = np.asarray(s["codes"], dtype=np.int64)
        self.labels = np.asarray(s["labels"], dtype=np.int64)
        self.pc = np.asarray(s["pc"], dtype=np.float64)
        self.ref_code, self.p_ref, self.size = int(s["ref_code"]), float(s["p_ref"]), int(s["size"])

    def prepare(self, cidx, cpr, mask):
        pass

    def quantities(self, idx, pr, mask):
        d = idx & mask
        pos = np.searchsorted(self.codes, d)
        pos[pos >= len(self.codes)] = len(self.codes) - 1
        hit = self.codes[pos] == d
        ps = np.bincount(pos[hit], weights=pr[hit], minlength=len(self.codes))
        ws = float(ps.sum())
        tv = 0.5 * float(np.abs(ps / ws - self.pc).sum()) if ws > 0 else 1.0
        jr = int(np.searchsorted(self.codes, self.ref_code))
        return tv, ws, float(ps[jr])


class TwelveSector:
    """Acceptance of the 12-qubit codec with the target sector (fenc TwelveCodec.classify == 0, same arithmetic, from
    the exported per-vertex tables) and the quantities of the module docstring."""

    def __init__(self, s):
        self.n_links, self.n_sites, self.mode0 = int(s["n_links"]), int(s["n_sites"]), int(s["mode0"])
        self.ends = [[(int(l), r) for l, r in e] for e in s["ends"]]
        self.n_vac = [int(x) for x in s["n_vac"]]
        self.tabs = [np.asarray(t, dtype=bool) for t in s["tabs"]]
        self.twoB = int(s["twoB"])
        self.ref_keys = np.asarray(s["ref_keys"], dtype=np.int64)
        self.size = int(s["size"])
        self.codes = None

    def accepted(self, k):
        k = np.asarray(k, dtype=np.int64)
        code_bad = np.zeros(len(k), dtype=bool)
        for l in range(self.n_links):
            c = (k >> (3 * l)) & 7
            code_bad |= (c != 0) & ((c & 4) == 0)
        ntot = np.zeros(len(k), dtype=np.int64)
        gauss_bad = np.zeros(len(k), dtype=bool)
        for s in range(self.n_sites):
            m0, m1 = (k >> (self.mode0 + 2 * s)) & 1, (k >> (self.mode0 + 2 * s + 1)) & 1
            ntot += m0 + m1 - self.n_vac[s]
            loc = np.zeros(len(k), dtype=np.int64)
            for e, (l, role) in enumerate(self.ends[s]):
                qj = (k >> (3 * l + 2)) & 1
                eb = (k >> (3 * l + 1 if role == "out" else 3 * l)) & 1
                loc |= (qj | (eb << 1)) << (2 * e)
            loc |= (m0 | (m1 << 1)) << (2 * len(self.ends[s]))
            gauss_bad |= ~self.tabs[s][loc]
        return ~code_bad & ~gauss_bad & (ntot == self.twoB)

    def _marginal(self, idx, pr, mask):
        d = idx & mask
        u, inv = np.unique(d, return_inverse=True)
        p = np.bincount(inv.ravel(), weights=pr, minlength=len(u))
        acc = self.accepted(u)
        return u[acc], p[acc]

    def prepare(self, cidx, cpr, mask):
        """Reference distribution = the clean output restricted to accepted strings (equals the exact target to the
        clean-state check of the export)."""
        self.codes, pc = self._marginal(cidx, cpr, mask)
        self.pc = pc / pc.sum()

    def quantities(self, idx, pr, mask):
        u, p = self._marginal(idx, pr, mask)
        ws = float(p.sum())
        if ws > 0:
            allk = np.union1d(u, self.codes)
            a = np.zeros(allk.size)
            b = np.zeros(allk.size)
            a[np.searchsorted(allk, u)] = p / ws
            b[np.searchsorted(allk, self.codes)] = self.pc
            tv = 0.5 * float(np.abs(a - b).sum())
        else:
            tv = 1.0
        pref = float(p[np.isin(u, self.ref_keys)].sum())
        return tv, ws, pref


def make_sector(sec):
    return TwelveSector(sec) if sec["kind"] == "twelve" else UnitSector(sec)


# ------------------------------------------------------------------------------------------------ the chunk
_ENGINES = {}


def _engine(rec, device):
    key = (rec["cell"], rec["cid"], rec["sha256"])
    E = _ENGINES.get(key)
    if E is None:
        _ENGINES.clear()                                  # one circuit at a time per process (memory)
        E = DB.BlockEngine(rec["ir"], rec["n_wires"], device, rec["blocks"])
        _ENGINES[key] = {device: E}
        return E, False
    if device not in E:
        E[device] = next(iter(E.values())).for_device(device)
    return E[device], True


def _sample_faults_given_one_A(E, rng):
    """A's a_engine.FastEngine.sample_faults_given_one, arithmetic and random-number use unchanged."""
    if not hasattr(E, "_A_qcum"):
        lp = np.log1p(-np.clip(E.ev_p, 0, 1 - 1e-300))
        E._A_P0 = float(math.exp(float(lp.sum())))
        pre = np.concatenate([[0.0], np.cumsum(lp)[:-1]])
        q = E.ev_p * np.exp(pre)
        E._A_qcum = np.cumsum(q) / q.sum() if q.sum() > 0 else q
        E._A_labels = [[lab for lab, _ in e[3]] for e in E.events]
        E._A_labp = [np.array([p for _, p in e[3]]) / sum(p for _, p in e[3]) for e in E.events]
    i = int(np.searchsorted(E._A_qcum, rng.random() * E._A_qcum[-1], side="right"))
    i = min(i, len(E.events) - 1)
    while E.ev_p[i] <= 0:
        i += 1
    rest = np.nonzero(rng.random(len(E.events) - i - 1) < E.ev_p[i + 1:])[0] + i + 1
    out = []
    for e_i in [i] + list(rest):
        pos, qs, kind, _ = E.events[e_i]
        labs = E._A_labels[e_i]
        lab = labs[rng.choice(len(labs), p=E._A_labp[e_i])]
        out.append((pos, qs, kind, lab))
    return out


def run_chunk(cell, device, cid, chunk, start=0, shots=1000, engine=ENGINE, tag="", seed=None, push=True,
              time_limit=None, export_root=EXPORT, rec=None):
    """Simulate one chunk.  Returns (arrays, meta) in A's schema (+ per-shot `bound`)."""
    if engine != ENGINE:
        raise ValueError(f"d_chunk runs engine 'block' only, got {engine!r}")
    t0 = time.time()
    c0 = time.process_time()
    twoB, ref, k = parse(cid)
    if rec is None:
        rec = load_export(cell, cid, export_root)
    if (rec["cell"], rec["cid"]) != (cell, cid):
        raise RuntimeError(f"export {rec['cell']} {rec['cid']} != requested {cell} {cid}")
    n, nd = rec["n_wires"], rec["n_data"]
    mask = (1 << nd) - 1
    E, reused = _engine(rec, device)
    S = make_sector(rec["sector"])
    seed_rule = chunk_seed(cell, device, cid, ENGINE, tag, chunk)
    seed = seed_rule if seed is None else int(seed)
    cidx, camp = E.clean
    cpr_full = np.abs(camp) ** 2
    # clean-state check: against the exported exact target (if exported) and the export-time fingerprint
    chk = {"clean_support": int(cidx.size), "clean_norm": float(cpr_full.sum())}
    fp = fingerprint(cidx, camp)
    fx = complex(*rec["clean"]["fingerprint"])
    chk["fingerprint_abs_diff_vs_export"] = abs(fp - fx)
    if abs(fp - fx) > 1e-8 or cidx.size != rec["clean"]["support"]:
        raise RuntimeError(f"{cell} {cid}: clean state differs from the export (fingerprint {fp} vs {fx}, support "
                           f"{cidx.size} vs {rec['clean']['support']})")
    if rec.get("target") is not None:
        tkeys = np.asarray([t[0] for t in rec["target"]], dtype=np.int64)
        tamp = np.asarray([complex(t[1], t[2]) for t in rec["target"]])
        o = np.argsort(tkeys)
        tkeys, tamp = tkeys[o], tamp[o]
        pos = np.searchsorted(cidx, tkeys)
        pos[pos >= len(cidx)] = len(cidx) - 1
        f_ = cidx[pos] == tkeys
        sim = np.zeros(len(tkeys), dtype=complex)
        sim[f_] = camp[pos[f_]]
        ov = np.vdot(tamp, sim)
        chk["clean_state_fidelity"] = float(abs(ov) ** 2)
        chk["clean_state_max_abs_dpsi"] = float(np.abs(sim * np.exp(-1j * np.angle(ov)) - tamp).max())
        chk["clean_check"] = "against the exported exact encoded target"
    else:
        chk["clean_state_fidelity"] = float(rec["clean"]["fidelity_vs_target_at_export"])
        chk["clean_state_max_abs_dpsi"] = None
        chk["clean_check"] = "fingerprint identical to the export, whose fidelity with the exact target is quoted"
    S.prepare(cidx, cpr_full, mask)
    t_init = time.time() - t0
    rng = np.random.default_rng(seed)
    raw = np.zeros(shots, dtype=np.int64)
    nf = np.zeros(shots, dtype=np.uint16)
    tvp = np.zeros(shots, dtype=np.float32)
    w = np.zeros(shots, dtype=np.float32)
    pref = np.zeros(shots, dtype=np.float32)
    bound = np.zeros(shots, dtype=np.float64)
    nf_push = np.zeros(shots, dtype=np.uint16)
    t1 = time.time()
    c1 = time.process_time()
    done = shots
    clean_q = S.quantities(cidx, cpr_full, mask)
    E._fault_tables()
    P0 = float(math.exp(float(np.log1p(-np.clip(E.ev_p, 0, 1 - 1e-300)).sum())))
    ff = rng.random(shots) < P0
    nclean = int(ff.sum())
    pr = cpr_full / cpr_full.sum()
    raw[ff] = cidx[rng.choice(len(cidx), size=nclean, p=pr)]
    tvp[ff], w[ff], pref[ff] = clean_q
    bound[ff] = E.clean_bound
    for s in np.nonzero(~ff)[0]:
        faults = _sample_faults_given_one_A(E, rng)
        idx, amp, b, kf, xo = E.trajectory(faults, push=push)
        if xo:
            idx = idx ^ np.int64(xo)
            o = np.argsort(idx)
            idx, amp = idx[o], amp[o]
        pr_ = np.abs(amp) ** 2
        raw[s] = idx[rng.choice(len(idx), p=pr_ / pr_.sum())]
        tvp[s], w[s], pref[s] = S.quantities(idx, pr_, mask)
        nf[s] = min(len(faults), 65535)
        nf_push[s] = min(kf, 65535)
        bound[s] = b
        if time_limit and time.time() - t0 > time_limit:
            done = int(s) + 1
            break
    t_sim = time.time() - t1
    cpu_sim = time.process_time() - c1
    raw, nf, tvp, w, pref, bound = raw[:done], nf[:done], tvp[:done], w[:done], pref[:done], bound[:done]
    anc = (raw >> nd) != 0
    p10, p01 = nm.readout_probs(device)
    rrng = np.random.default_rng(seed + 1)
    data = raw & mask
    bits = ((data[:, None] >> np.arange(nd)) & 1).astype(np.int8)
    u = rrng.random(bits.shape)
    flip = np.where(bits == 0, u < p10, u < p01)
    post = ((bits ^ flip).astype(np.int64) << np.arange(nd)).sum(axis=1)
    import platform
    meta = {"cell": cell, "device": device, "circuit": cid, "twoB": twoB, "reference": ref, "k": k,
            "engine": ENGINE, "tag": tag, "chunk": int(chunk), "start": int(start), "shots": int(done),
            "shots_requested": int(shots), "truncated_by_time_limit": bool(done < shots),
            "seed_simulator": seed, "seed_readout": seed + 1, "seed_is_rule": bool(seed == seed_rule),
            "n_wires": n, "n_data": nd, "sector_size": int(S.size),
            "sector_kind": rec["sector"]["kind"],
            "readout_p10_p01": [p10, p01], "budget": E.budget, "f_gate": E.budget["f_gate"],
            "P0_no_fault": P0, **chk,
            "clean_state_leakage": None, "clean_prune_bound": E.clean_bound,
            "prune_bound_max": float(bound.max()) if done else E.clean_bound,
            "fault_free_fraction": float(np.mean(nf == 0)) if done else None,
            "push": bool(push), "faults_removed_by_push": int(np.sum((nf > 0) & (nf_push[:done] == 0))),
            "n_blocks": len(rec["blocks"]),
            "engine_stats": {k_: v_ for k_, v_ in E.stats.items() if not k_.endswith("_s")},
            "engine_reused_in_process": reused,
            "export_file_sha256": rec["sha256"],
            "engine_desc": "d_block.BlockEngine (term blocks, exact; pruning |a| < 1e-12 with per-shot bound) + "
                           "d_push fault pushing" + ("" if push else " (off)") + "; A's fault law and sampling order",
            "noise_placement": "IR level (traj_sparse.ir_events)",
            "noise_spec_file": os.path.relpath(nm.spec_path(device), ROOT),
            "noise_spec_sha256": nm.spec_sha256(device), "noise_model_params": nm.params(device),
            "code_sha256": code_hashes(),
            "timing_s": {"init": t_init, "simulate": t_sim, "per_shot": t_sim / max(done, 1),
                         "cpu_simulate": cpu_sim, "cpu_per_shot": cpu_sim / max(done, 1),
                         "total": time.time() - t0, "cpu_total": time.process_time() - c0,
                         **{"engine_" + k_: v_ for k_, v_ in E.stats.items() if k_.endswith("_s")}},
            "provenance": {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "node": platform.node(),
                           "python": platform.python_version(), "numpy": np.__version__,
                           "command": " ".join([sys.executable] + sys.argv),
                           "threads": {v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS")}}}
    arrays = {"post": post.astype(np.uint64 if nd > 32 else np.uint32), "nf": nf, "tv_pre": tvp, "w": w,
              "p_ref": pref, "anc": anc, "bound": bound}
    return arrays, meta


def _dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, path)


def write_chunk(arrays, meta, out):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out[:-4] + f".tmp{os.getpid()}.npz"
    np.savez_compressed(tmp, **arrays)
    _dump(meta, out[:-4] + ".json")
    os.replace(tmp, out)


def chunk_counts(cell, device, cid, chunk, seed=None, start=0, shots=1000, engine=ENGINE, tag="", push=True,
                 export_root=EXPORT):
    """THE chunk unit (A's chunk_counts schema): counts {post string: n}, faults_hist, ancilla_nonzero, meta."""
    arr, meta = run_chunk(cell, device, cid, chunk, start=start, shots=shots, engine=engine, tag=tag, seed=seed,
                          push=push, export_root=export_root)
    u, c = np.unique(arr["post"].astype(np.int64), return_counts=True)
    fu, fc = np.unique(arr["nf"].astype(np.int64), return_counts=True)
    return {"counts": {str(int(x)): int(n) for x, n in zip(u, c)},
            "faults_hist": {str(int(x)): int(n) for x, n in zip(fu, fc)},
            "ancilla_nonzero": int(arr["anc"].sum()), "bound_max": float(arr["bound"].max()) if arr["bound"].size else None,
            "meta": meta}


# ------------------------------------------------------------------------------------------------ runner adapters
def verify_manifest(cell, device, export_root=EXPORT):
    """The (cell, device) manifest of scripts/d_export.py; checks that the code this process runs is the code the
    export was made with (sha256 of CODE_FILES) and that the noise spec is unchanged."""
    p = os.path.join(export_root, cell, device, "manifest.json")
    with open(p) as fh:
        man = json.load(fh)
    if man.get("engine", {}).get("engine") != ENGINE:
        raise RuntimeError(f"{p}: engine {man.get('engine')} is not '{ENGINE}'")
    have = code_hashes()
    bad = sorted(k for k, v in man["code_sha256"].items() if have.get(k) != v)
    if bad:
        raise RuntimeError(f"{p}: source files differ from the export: {bad}")
    if nm.spec_sha256(device) != man["noise"]["spec_sha256"]:
        raise RuntimeError(f"{p}: noise spec sha256 differs from the export")
    return man


def run_chunk_to(cell, device, cid, chunk, start, shots, out_root=SAMPLES, tag="", export_root=EXPORT):
    """Drop-in twin of perlmutter/cpu_chunk.run_chunk (same signature and return): one chunk of the block engine,
    written to out_root/<cell>/<device>[/<tag>]/<cid>/cNNN.npz + .json (A's layout).  Returns the meta dict, or None
    if the chunk file exists (A's resume rule).  The export file's sha256 must equal the manifest's."""
    out = chunk_path(cell, device, cid, chunk, tag, out_root)
    if os.path.exists(out):
        return None
    man = verify_manifest(cell, device, export_root)
    rec = load_export(cell, cid, export_root)
    if rec["sha256"] != man["circuits"][cid]["sha256"]:
        raise RuntimeError(f"{cell} {cid}: export sha256 differs from the manifest")
    arrays, meta = run_chunk(cell, device, cid, int(chunk), start=int(start), shots=int(shots), tag=tag, rec=rec,
                             export_root=export_root)
    write_chunk(arrays, meta, out)
    return meta
