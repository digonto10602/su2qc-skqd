"""Variant "m7" of the term circuits (plan 003 section 4.3 / step 7.6, plan 004 section 5, METHODS section 14 "Adoption").

"m7" = "compressed" (the plaquette of the su2qc-encoding archive) with the hopping circuits, the LSH transcoder and the LSH diagonal replaced by the
frozen circuit programs of the compression loop (`compress/programs/<task>/...`, archive entries `compress/archive/<task>/entries/*.json`) wherever a
program's circuit has strictly fewer CX than the circuit it replaces; everywhere else the circuit is the one of "compressed" gate for gate.

Which entry is used (the ONE place): `entry(task)` = `fenc.compress.archive.best(task)` at build time (smallest key, ties by id), unless
`fenc.params.M7_PIN[task]` names an entry id.  A program is loaded by path and sha256 (the bytes hashed are the bytes executed; the contract header and
the import whitelist are re-checked by the evaluator's scanner) and run in this process on the context the evaluator builds
(`fenc.compress.tasks.Case.context`), at the angle (and, for `lsh-diag`, the coupling and mass) of the term; the circuit it returns passes the evaluator's
gate-set and wire checks again.  The program is trusted only because it is an archived, hash-checked, validated entry.

A program that falls back to `ctx.baseline()` (several of the frozen programs do, for a case they cannot improve) delivers the production circuit, so it
cannot be cheaper; the fallback is DETECTED (the context's `baseline` is wrapped), the production circuit is used, and the fact is recorded in
`meta["m7_fallback"]` -- it is never hidden.

meta of every "m7" term: `meta["m7"]` is None (the circuit is that of "compressed") or {"task", "entry", "program" (relative to the study folder),
"program_sha256"} of the entry that supplied the circuit; an LSH term that uses two entries (spin-network hop program and transcoder site maps) names the
first in `meta["m7"]` and all of them in `meta["m7_all"]`; `meta["m7_detail"]` carries the CX before / after and the fallback records.
"""
from __future__ import annotations

import functools
import hashlib
import pathlib
import sys
import types

from .. import counts, params
from ..paths import STUDY
from . import TermCircuit

_ETA_KEY = {1j: "eta=i", 1.0 + 0j: "eta=+1", -1.0 + 0j: "eta=-1"}


# ------------------------------------------------------------------------------------------------ entries and programs
def _cx(circuit) -> int:
    return int(counts.logical(circuit)["cx"])


def entry(task_id: str):
    """The archive entry adopted for `task_id`: `M7_PIN[task_id]` if set, else `archive.best(task_id)`; None if there is none or it is the seed (the
    production circuit itself).  ValueError if the entry is not a valid full-mode entry or its program file does not have the recorded sha256."""
    import json

    from ..compress import archive as A

    pin = params.M7_PIN.get(task_id)
    if pin:
        f = A.archive_dir(task_id) / "entries" / f"{pin}.json"
        if not f.is_file():
            raise ValueError(f"M7_PIN[{task_id!r}] = {pin!r}: no such archive entry {f}")
        e = json.loads(f.read_text())
    else:
        e = A.best(task_id)
    if e is None or e.get("family") == "seed":
        return None
    if e.get("valid") is not True or e.get("reason") != "ok" or e.get("mode") != "full" or not e.get("error_finite", False):
        raise ValueError(f"archive entry {task_id}/{e.get('id')} is not a valid, finite, full-mode entry")
    path = STUDY / e["program"]
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != e["program_sha256"]:
        raise ValueError(f"archive program {e['program']} has sha256 {got}, the entry {e['id']} records {e['program_sha256']}")
    return e


def info(e: dict) -> dict:
    """The meta["m7"] record of an archive entry."""
    return {"task": e["task"], "entry": e["id"], "program": e["program"], "program_sha256": e["program_sha256"]}


@functools.lru_cache(maxsize=None)
def _module(rel: str, sha: str):
    """Module of the program `rel` (relative to the study folder): the bytes are hashed and executed from memory."""
    from ..compress import evaluate as E

    path = STUDY / rel
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"archive program {rel} changed while loading (sha256 differs from {sha})")
    E._scan(raw)                                                    # contract header and import whitelist (vendored scanner)
    name = "fenc_m7_program_" + sha[:16]
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    sys.modules[name] = mod
    try:
        exec(compile(raw, str(path), "exec"), mod.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return mod


@functools.lru_cache(maxsize=None)
def _cases(task_id: str):
    from ..compress import tasks as T

    return {c.key: c for c in T.get(task_id).cases("full")}


@functools.lru_cache(maxsize=None)
def _built(task_id: str, rel: str, sha: str, case_key: str, theta: float, point):
    """(QuantumCircuit, fallback) of the program's build(ctx) for the case at theta (`point` = (g2, m) for `lsh-diag`, else None).  `fallback` is True
    iff the program called ctx.baseline().  RuntimeError (never a silent default) if the program does not return a Builder, uses a gate outside the
    set, or has the wrong number of data wires."""
    from su2plaq.compress import builder as B

    from ..compress import evaluate as E
    from ..compress import tasks as T

    case = _cases(task_id)[case_key]
    ctx = case.context(float(theta))
    if point is not None:                                           # lsh-diag at the coupling and mass of the term (the case's own point is the angle's)
        g2, m = point
        Lx = ctx.Lx
        ctx.g2, ctx.m = float(g2), float(m)
        ctx.amps = T.diag_target(Lx, float(theta), float(g2), float(m))[2]
    called = []
    orig = ctx.baseline

    def baseline(theta=None):
        called.append(True)
        return orig(theta)

    ctx.baseline = baseline
    b = _module(rel, sha).build(ctx)
    if not isinstance(b, B.Builder):
        raise RuntimeError(f"{rel}: build({case_key}) did not return a Builder")
    qc = b.circuit()
    bad = E._gate_violations(qc)
    if bad:
        raise RuntimeError(f"{rel}: {case_key}: gates outside the allowed set: {bad}")
    if int(b.n_fixed) != case.n_data or qc.num_qubits < case.n_data or qc.num_qubits > T.MAX_WIRES:
        raise RuntimeError(f"{rel}: {case_key}: {b.n_fixed} data wires, {qc.num_qubits} wires")
    return qc, bool(called)


def program_circuit(task_id: str, e: dict, case_key: str, theta: float, point=None):
    """(circuit copy, fallback) of the entry's program for the case."""
    qc, fb = _built(task_id, e["program"], e["program_sha256"], case_key, float(theta), None if point is None else (float(point[0]), float(point[1])))
    return qc.copy(), fb


# ------------------------------------------------------------------------------------------------ decision
def _tag(cur: TermCircuit, variant: str = "m7") -> TermCircuit:
    """`cur` (a circuit of variant "compressed") as an m7 term without any loop circuit in it."""
    meta = dict(cur.meta, variant=variant, m7=None, m7_all=[], m7_detail={})
    return TermCircuit(circuit=cur.circuit, qubits=list(cur.qubits), n_anc=cur.n_anc, meta=meta)


def _decide(cur: TermCircuit, cand: TermCircuit, e: dict, fallback: bool, label: str) -> TermCircuit:
    """`cand` (built from the program of entry `e`) if it has strictly fewer CX than `cur`, else `cur`; the decision is recorded in meta["m7_detail"]."""
    cx_cur, cx_cand = _cx(cur.circuit), _cx(cand.circuit)
    out = _tag(cur)
    detail = {"entry": e["id"], "task": e["task"], "cx_compressed": cx_cur, "cx_program": cx_cand, "fallback_to_baseline": bool(fallback), "case": label}
    if cx_cand < cx_cur and not fallback:
        meta = dict(cand.meta, variant="m7", m7=info(e), m7_all=[info(e)], m7_detail=dict(detail, adopted=True))
        return TermCircuit(circuit=cand.circuit, qubits=list(cand.qubits), n_anc=cand.n_anc, meta=meta)
    out.meta["m7_detail"] = dict(detail, adopted=False)
    if fallback:
        out.meta["m7_fallback"] = {"task": e["task"], "entry": e["id"], "case": label, "reason": "the program called ctx.baseline()"}
    return out


# ------------------------------------------------------------------------------------------------ hopping terms
def twelve_hop(Lx, index, theta, g2, m, cur: TermCircuit) -> TermCircuit:
    """The 12-qubit hop of link `index`: the program's core of the case eta (CZ layers of METHODS section 4 added as in the evaluator's `embed`)."""
    from ..codecs import get_codec
    from ..compress import tasks as T

    e = entry("twelve-hop")
    if e is None:
        return _tag(cur)
    codec = get_codec("twelve", Lx)
    eta = complex(codec.lat.eta(int(index)))
    key = next((k for v, k in _ETA_KEY.items() if abs(v - eta) < 1e-12), None)
    if key is None:
        raise ValueError(f"twelve hop {index} of 2x{Lx}: eta = {eta} is not one of the cases of twelve-hop")
    qc, fb = program_circuit("twelve-hop", e, key, theta)
    from ..compress import evaluate as E

    _c, ns = E.embed(T.get("twelve-hop"), _cases("twelve-hop")[key], qc, Lx, int(index))
    cand = TermCircuit(circuit=ns.circuit, qubits=list(ns.qubits), n_anc=ns.n_anc, meta=dict(cur.meta, construction=f"loop program {e['id']} (twelve-hop, {key})"))
    if list(cand.qubits) != list(cur.qubits):
        raise AssertionError(f"twelve hop {index} of 2x{Lx}: the embedded program circuit acts on {cand.qubits}, the production term on {cur.qubits}")
    return _decide(cur, cand, e, fb, f"2x{Lx}-hop{index} {key}")


def spinnet_hop(Lx, index, theta, g2, m, cur: TermCircuit) -> TermCircuit:
    """The spin-network hop of link `index`: the program's circuit of the case `2x<Lx>-hop<index>` on the support of the production term."""
    from ..compress import evaluate as E
    from ..compress import tasks as T

    e = entry("spinnet-hop")
    if e is None:
        return _tag(cur)
    key = f"2x{Lx}-hop{int(index)}"
    qc, fb = program_circuit("spinnet-hop", e, key, theta)
    _c, ns = E.embed(T.get("spinnet-hop"), _cases("spinnet-hop")[key], qc, Lx, int(index))
    if [int(q) for q in ns.qubits] != [int(q) for q in cur.qubits]:
        raise AssertionError(f"spinnet hop {index} of 2x{Lx}: the program's support {ns.qubits} differs from the production term's {cur.qubits}")
    cand = TermCircuit(circuit=ns.circuit, qubits=list(cur.qubits), n_anc=ns.n_anc,
                       meta=dict(cur.meta, construction=f"loop program {e['id']} (spinnet-hop, {key})"))
    return _decide(cur, cand, e, fb, key)


# ------------------------------------------------------------------------------------------------ LSH
def site_maps():
    """(maps, adopted, records): {"corner": circuit, "interior": circuit} for `lsh.transcoder_from_site_maps` / `lsh.build_term(site_maps=)`.  A kind
    takes the program's site map of the entry for `lsh-transcoder` where that has strictly fewer CX than the production site map and is no fallback;
    else the production site map.  adopted = [info of the entry] if any kind is adopted else []; records = per-kind decisions."""
    from . import lsh
    from ..compress import tasks as T

    e = entry("lsh-transcoder")
    maps, recs, used = {}, [], False
    for kind in ("corner", "interior"):
        prod = lsh.site_map_circuit(kind)
        if e is None:
            maps[kind] = prod
            continue
        qc, fb = program_circuit("lsh-transcoder", e, kind, T.THETAS[0])
        cx_p, cx_c = _cx(prod), _cx(qc)
        take = cx_c < cx_p and not fb
        maps[kind] = qc if take else prod
        used |= take
        recs.append({"kind": kind, "entry": e["id"], "cx_production": cx_p, "cx_program": cx_c, "fallback_to_baseline": bool(fb), "adopted": bool(take)})
    return maps, ([info(e)] if used else []), recs


@functools.lru_cache(maxsize=None)
def _site_maps_cached():
    return site_maps()


def lsh_diag(Lx, theta, g2, m, cur: TermCircuit) -> TermCircuit:
    """The LSH diagonal: the program's circuit on the whole LSH register (case `2x<Lx>` of `lsh-diag` at the term's (theta, g2, m))."""
    from ..codecs import get_codec

    e = entry("lsh-diag")
    if e is None:
        return _tag(cur)
    codec = get_codec("lsh", Lx)
    qc, fb = program_circuit("lsh-diag", e, f"2x{Lx}", theta, point=(g2, m))
    cand = TermCircuit(circuit=qc, qubits=list(range(codec.n_qubits)), n_anc=qc.num_qubits - codec.n_qubits,
                       meta=dict(cur.meta, construction=f"loop program {e['id']} (lsh-diag, 2x{Lx}) on the LSH register, no transcoder"))
    return _decide(cur, cand, e, fb, f"2x{Lx}")


def lsh_term(Lx, kind, index, theta, g2, m=None) -> TermCircuit:
    """LSH term of variant m7: diag = the lsh-diag program if cheaper; hop = T^dagger C T with the transcoder site maps of the lsh-transcoder program
    and the spin-network hop of the spinnet-hop program where those are cheaper; plaq = the same transcoder around the compressed plaquette."""
    from .. import ks
    from . import build_term as _build
    from . import lsh

    Lx = int(Lx)
    m = ks._mass(g2, m)
    cur = lsh.build_term(Lx, kind, index, theta, g2, m, "compressed")
    if kind == "diag":
        return lsh_diag(Lx, theta, g2, m, cur)
    maps, adopted, recs = _site_maps_cached()
    sp = _build("spinnet", Lx, kind, index, theta, g2, m, "m7")
    codec = lsh.get_codec("lsh", Lx)
    meta = {"kind": kind, "index": int(index), "theta": float(theta), "g2": float(g2), "m": sp.meta.get("m"), "variant": "m7"}
    if kind == "plaq":
        meta.update({"derived": True, "archive_id": None, "derived_from": "spinnet compressed plaquette " + str(sp.meta.get("archive_id"))})
    use_maps = maps if adopted else None
    cand = lsh._wrap(Lx, sp, lsh._term_sites(codec, kind, index), lsh._changed_links(codec, kind, index), meta, use_maps)
    used = list(adopted) + ([sp.meta["m7"]] if sp.meta.get("m7") else [])
    detail = {"cx_compressed": _cx(cur.circuit), "cx_m7_candidate": _cx(cand.circuit), "site_maps": recs,
              "inner": sp.meta.get("m7_detail")}
    fallbacks = [r for r in recs if r["fallback_to_baseline"]] + ([sp.meta["m7_fallback"]] if sp.meta.get("m7_fallback") else [])
    if used and _cx(cand.circuit) < _cx(cur.circuit):
        cand.meta.update(m7=used[0], m7_all=used, m7_detail=dict(detail, adopted=True))
        if fallbacks:
            cand.meta["m7_fallback"] = fallbacks
        return cand
    out = _tag(cur)
    out.meta["m7_detail"] = dict(detail, adopted=False)
    if fallbacks:
        out.meta["m7_fallback"] = fallbacks
    return out


def lsh_step(Lx, theta, g2, m=None) -> list:
    """The LSH coarse step of variant m7: [diagonal (loop program, on the LSH register, if adopted)], T, the spin-network terms (m7) on the transcoded
    wires, T^dagger.  The diagonal acts first in the group order, so it may come before T; the step is the same operator as that of "compressed"."""
    from .. import ks
    from . import _plain_step, lsh

    Lx = int(Lx)
    m = ks._mass(g2, m)
    maps, adopted, recs = _site_maps_cached()
    if adopted:
        T = lsh.transcoder_from_site_maps(Lx, maps, None, True, False)
        Td = lsh.transcoder_from_site_maps(Lx, maps, None, True, True)
    else:
        T, Td = lsh.transcoder(Lx, None, True, False), lsh.transcoder(Lx, None, True, True)
    sw = T.meta["spin_wire"]
    for tc, nm in ((T, "transcoder once at the start"), (Td, "transcoder^dagger once at the end")):
        tc.meta.update(variant="m7", step_construction=nm, m7=adopted[0] if adopted else None, m7_all=list(adopted),
                       m7_detail={"site_maps": recs, "adopted": bool(adopted)})
    mid = []
    for tc in _plain_step("spinnet", Lx, theta, g2, m, "m7"):
        meta = dict(tc.meta, encoding="lsh", step_construction="spin-network term on the transcoded wires",
                    construction="C_spinnet between T and T^dagger of the step: " + str(tc.meta.get("construction")))
        if tc.meta.get("kind") == "plaq":
            meta.update(derived=True, archive_id=None, derived_from="spinnet compressed plaquette " + str(tc.meta.get("archive_id")))
        mid.append(TermCircuit(circuit=tc.circuit, qubits=[sw[q] for q in tc.qubits], n_anc=tc.n_anc, meta=meta))
    cur_diag = lsh.build_term(Lx, "diag", 0, theta, g2, m, "compressed")
    d = lsh_diag(Lx, theta, g2, m, cur_diag)
    if d.meta.get("m7") is None:
        return [T] + mid + [Td]
    d.meta["step_construction"] = "diagonal (loop program) on the LSH register before the transcoder"
    return [d, T] + mid[1:] + [Td]
