"""Workstream HC, step HC7: the frozen compressed family `hc_v1` as a circuit source for workstream H (plan section 6
"How H consumes the result": `ansatz_ir(builder, ans, x)` with the return signature of `h_circuits.ansatz_ir`).

The family (scripts/hc_freeze.py -> compress_h/frozen/hc_v1/<encoding>_2x<Lx>/header.json) stores, per unit case,
the recipe the level record verified end to end (pieces with their program chains, adopted passes, every program by
sha256) and the reference circuit at the record's angle set.  `ansatz_ir` maps an h_ansatz.Ansatz (variant HPD or
HD, angle mode tied, L = 1, 2, 3, start B=0 vacuum or B=1 fixed-symmetry start) and its parameter vector x to the unit
case U3 (L = 1) / U4 (L = 2, 3) and its sign pattern, rebuilds the circuit at those angles with the A6 build path
(hc_evaluate.run_assembly of hc_evaluate.assembly_job: worker process, fresh program modules per job) and refuses
(FrozenMismatch) unless every program file still has its frozen sha256 and the rebuilt circuit has the frozen
skeleton and counts (n_2q, two-qubit depth, n_1q, n_gates, gate histogram) -- and, at the reference angles, the
frozen IR sha256.  Nothing is pruned or changed by angle value.

Not covered (ValueError): angle mode perterm, variant PKG, the single-reference start, L > 3 (plan section 2: "Not
compressed").  Builds are cached on disk (results/hc/cache/frozen_ir, env HC_FROZEN_CACHE) under a key of the frozen
recipe, the sign pattern and the exact angles (float.hex); a cached circuit is re-checked against the header.

Return value (ir, info) as h_circuits.ansatz_ir: the IR is a list of (name, qubits, parameter) on builder.n_wires
wires; info has the same keys, with `ir_sha256` / `skeleton_sha256` in the h_circuits convention, plus the frozen
identification (`circuits`, `unit`, `signs`, `ir_sha256_hc`).  `start_n_2q`, `layer_n_2q_raw` and `total_n_2q_raw`
are None: an assembled and finished circuit has no separate start or raw layer count.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import pathlib
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import hc_common as C                                             # noqa: E402
import hc_units as U                                              # noqa: E402

FAMILY = "hc_v1"
FROZEN = pathlib.Path(C.COMPRESS) / "frozen" / FAMILY
CACHE_ENV = "HC_FROZEN_CACHE"
CACHE_DEFAULT = pathlib.Path(C.RESULTS) / "cache" / "frozen_ir"
COUNT_FIELDS = ("n_2q", "depth_2q", "n_1q", "n_gates", "gate_hist")

_HEADERS = {}


class FrozenMismatch(RuntimeError):
    """A program file or a rebuilt circuit differs from the frozen family: never returned, always raised."""


def family_dir(enc: str, Lx: int, root=None) -> pathlib.Path:
    return pathlib.Path(root or FROZEN) / f"{enc}_2x{int(Lx)}"


def header(enc: str, Lx: int, root=None) -> dict:
    key = (str(family_dir(enc, Lx, root)),)
    if key not in _HEADERS:
        p = family_dir(enc, Lx, root) / "header.json"
        if not p.exists():
            raise FileNotFoundError(f"{C.rel(p)}: family {FAMILY} not frozen for {enc} 2x{Lx} (scripts/hc_freeze.py)")
        h = json.loads(p.read_text())
        if h.get("family") != FAMILY or h.get("encoding") != enc or int(h.get("Lx")) != int(Lx):
            raise FrozenMismatch(f"{C.rel(p)}: header is not {FAMILY} {enc} 2x{Lx}")
        _HEADERS[key] = h
    return _HEADERS[key]


def unit_id(variant: str, L: int, sector_start: str, Lx: int) -> str:
    return f"{'U3' if int(L) == 1 else 'U4'} 2x{int(Lx)} {sector_start} {variant} L={int(L)}"


def _abs(p: str) -> str:
    return os.path.join(C.STUDY, p)


def _check_programs(cs: dict):
    for el in [e for p in cs["pieces"] for e in p["chain"]] + list(cs["passes"]):
        p = _abs(el["path"])
        if not os.path.exists(p) or C.sha256_file(p) != el["sha256"]:
            raise FrozenMismatch(f"program {el['path']} is missing or differs from its frozen sha256 {el['sha256']}")


def spec_of(cs: dict) -> dict:
    """The assembly spec of a frozen case (absolute program paths), the input of hc_evaluate.assembly_job."""
    el = lambda e: {"path": _abs(e["path"]), "sha256": e["sha256"], "kind": e["kind"]}    # noqa: E731
    return {"pieces": [dict(p, chain=[el(e) for e in p["chain"]]) for p in cs["pieces"]],
            "passes": [el(e) for e in cs["passes"]]}


def reference_ir(enc: str, Lx: int, uid: str, signs, root=None) -> list:
    """The frozen reference circuit (record angle set) of a unit and sign pattern, file sha256 checked."""
    import hc_evaluate as E
    cs = header(enc, Lx, root)["cases"][uid]
    sp = cs["sign_patterns"][str(list(signs))]
    blob = (family_dir(enc, Lx, root) / sp["file"]).read_bytes()
    if hashlib.sha256(blob).hexdigest() != sp["file_sha256"]:
        raise FrozenMismatch(f"{sp['file']}: file sha256 differs from the header")
    ir = E.ir_from_json(json.loads(gzip.decompress(blob)))
    if E.ir_sha256(ir) != sp["ir_sha256"]:
        raise FrozenMismatch(f"{sp['file']}: IR sha256 differs from the header")
    return ir


def _check_ir(ir, sp: dict, what: str, at_reference: bool):
    import hc_evaluate as E
    c = E.counts(ir)
    got = {**{k: c[k] for k in COUNT_FIELDS}, "skeleton_sha256": E.skeleton_sha256(ir)}
    if at_reference:
        got["ir_sha256"] = E.ir_sha256(ir)
    bad = sorted(k for k in got if got[k] != sp[k])
    if bad:
        raise FrozenMismatch(f"{what}: rebuilt circuit differs from the frozen family in {bad}")


# ------------------------------------------------------------------------------------------------ H's ansatz -> unit
def resolve(builder, ans, x) -> dict:
    """Unit case, sign pattern and angle dict of an h_ansatz.Ansatz at parameter vector x."""
    import h_ansatz as HA
    enc, Lx = builder.encoding, int(builder.Lx)
    if ans.mode != "tied":
        raise ValueError(f"{FAMILY} covers angle mode 'tied' only, not {ans.mode!r}")
    if ans.order not in U.VARIANTS:
        raise ValueError(f"{FAMILY} covers variants {U.VARIANTS}, not {ans.order!r}")
    if int(ans.L) not in U.UNIT_L:
        raise ValueError(f"{FAMILY} covers L in {U.UNIT_L}, not {ans.L}")
    if int(ans.sec.Lx) != Lx:
        raise ValueError(f"ansatz lattice 2x{ans.sec.Lx} differs from the builder's 2x{Lx}")
    twoB = int(ans.sec.twoB)
    st = {0: "B0", 2: "B1"}.get(twoB)
    if st is None:
        raise ValueError(f"no sector start for 2B = {twoB}")
    start = ans.start
    if st == "B0":
        ref = U.start_object(Lx, "B0")
        if not isinstance(start, HA.StartBasis) or int(start.r) != int(ref.r) or int(start.p) != int(ref.p):
            raise ValueError(f"{FAMILY} B=0 circuits start from the vacuum reference {ref.r}; got {start.describe()}")
        signs = []
    else:
        if not isinstance(start, HA.StartSym):
            raise ValueError(f"{FAMILY} B=1 circuits start from the fixed-symmetry start; got {start.describe()}")
        signs = [int(s) for s in start.signs]
        ref = U.start_object(Lx, "B1", signs)
        if not (np.array_equal(ref.u1, start.u1) and np.array_equal(ref.u2, start.u2)
                and [list(o) for o in ref.orbits] == [list(o) for o in start.orbits]):
            raise ValueError(f"fixed-symmetry start with signs {signs} differs from hc_units.start_object")
    uid = unit_id(ans.order, ans.L, st, Lx)
    case = U.get_case(f"{enc}-start", f"2x{Lx}:{st}:start+{U.canon(U._layers(Lx, ans.order, int(ans.L)))}")
    ng = len(ans.layer_names)
    fac = [(k // ng, g.name) for k, g in enumerate(ans.gates)]
    if fac != [tuple(f) for f in case.factors]:
        raise ValueError(f"ansatz factor sequence differs from the unit case {case.key}")
    x = np.asarray(x, dtype=float)
    if len(x) != ans.n_params:
        raise ValueError(f"parameter vector length {len(x)} != n_params {ans.n_params}")
    th = x[:ans.n_angles][ans.pm]
    angles = {}
    for (off, nm), t in zip(case.factors, th):
        lab = U.factor_label(off, nm)
        if lab in angles and angles[lab] != float(t):
            raise ValueError(f"angle label {lab} carries two values (not tied)")
        angles[lab] = float(t)
    extra = x[ans.n_angles:]
    if case.has_a():
        if len(extra) != 1:
            raise ValueError(f"B=1 start needs one start angle, got {len(extra)}")
        angles["a"] = float(extra[0])
    elif len(extra):
        raise ValueError(f"B=0 start takes no start angle, got {len(extra)}")
    if sorted(angles) != sorted(list(case.labels) + (["a"] if case.has_a() else [])):
        raise ValueError(f"angle labels {sorted(angles)} differ from the case's {case.labels}")
    return {"encoding": enc, "Lx": Lx, "unit": uid, "case": case, "signs": signs, "sector_start": st,
            "angles": angles}


# ------------------------------------------------------------------------------------------------ build
def _cache_dir():
    return pathlib.Path(os.environ.get(CACHE_ENV) or CACHE_DEFAULT)


def _cache_key(cs: dict, uid: str, signs, angles: dict) -> str:
    rec = {"family": FAMILY, "unit": uid, "case": cs["case"], "spec_signature": cs["spec_signature"],
           "programs": [e["sha256"] for p in cs["pieces"] for e in p["chain"]] + [e["sha256"] for e in cs["passes"]],
           "signs": list(signs), "angles": {k: float(v).hex() for k, v in sorted(angles.items())}}
    return hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest()


def frozen_ir(enc: str, Lx: int, uid: str, signs, angles: dict, use_cache: bool = True, cores=None,
              root=None) -> tuple:
    """(IR, record) of the frozen unit `uid` at the angle dict `angles` ({label: angle}, 'a' for B=1)."""
    import hc_evaluate as E
    h = header(enc, Lx, root)
    if uid not in h["cases"]:
        raise KeyError(f"{uid!r} is not a case of {FAMILY} {enc} 2x{Lx}")
    cs = h["cases"][uid]
    sk = str(list(signs))
    if sk not in cs["sign_patterns"]:
        raise KeyError(f"{uid}: sign pattern {sk} not frozen")
    sp = cs["sign_patterns"][sk]
    if sorted(angles) != sorted(cs["angle_labels"]):
        raise ValueError(f"{uid}: angle labels {sorted(angles)} != {sorted(cs['angle_labels'])}")
    at_ref = all(float(angles[k]) == float(sp["angles"][k]) for k in cs["angle_labels"])
    _check_programs(cs)
    what = f"{FAMILY} {enc} 2x{Lx} {uid} signs={sk}"
    key = _cache_key(cs, uid, signs, angles)
    path = _cache_dir() / f"{key}.json.gz"
    if use_cache and path.exists():
        ir = E.ir_from_json(json.loads(gzip.decompress(path.read_bytes())))
        _check_ir(ir, sp, what + " (cached)", at_ref)
        return ir, {"cached": True, "cache_key": key, "at_reference_angles": at_ref}
    case = U.get_case(cs["task"], cs["case"])
    job = {"case": case.key, "tag": f"hc_circuits {uid} signs={sk}", "signs": list(signs),
           "angles": {k: float(v) for k, v in angles.items()}}
    irs, _ = E.run_assembly([E.assembly_job(job, case, spec_of(cs))], n_workers=1, cores=cores)
    ir = irs[0]
    _check_ir(ir, sp, what, at_ref)
    if use_cache:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp")
        with os.fdopen(fd, "wb") as fh:
            fh.write(gzip.compress(json.dumps(E.ir_to_json(ir), separators=(",", ":")).encode(), mtime=0))
        os.replace(tmp, path)
    return ir, {"cached": False, "cache_key": key, "at_reference_angles": at_ref}


def ansatz_ir(builder, ans, x, finish=True, use_cache=True, cores=None, root=None):
    """The frozen hc_v1 circuit of start + L layers for an h_ansatz.Ansatz `ans` at the parameter vector x (the
    signature and return value of h_circuits.ansatz_ir).  Returns (ir, info).  `finish` must be True: the frozen
    circuits are the finished ones (there is no unfinished frozen circuit)."""
    import h_circuits as HC
    import hc_evaluate as E
    if not finish:
        raise ValueError(f"{FAMILY} holds finished circuits only (finish=False has no frozen counterpart)")
    r = resolve(builder, ans, x)
    cs = header(r["encoding"], r["Lx"], root)["cases"][r["unit"]]
    ir, brec = frozen_ir(r["encoding"], r["Lx"], r["unit"], r["signs"], r["angles"], use_cache, cores, root)
    wires = HC.touched(ir)
    if wires and max(wires) >= int(builder.n_wires):
        raise FrozenMismatch(f"{r['unit']}: wire {max(wires)} outside the builder's {builder.n_wires} wires")
    ir = [(nm, list(qs), p) for nm, qs, p in ir]
    info = {"start": {"kind": "basis" if r["sector_start"] == "B0" else "fixed_symmetry",
                      "sector_start": r["sector_start"], "signs": r["signs"], "describe": ans.start.describe()},
            "start_n_2q": None, "layer_n_2q_raw": None, "total_n_2q_raw": None, "finished": True,
            "total_n_2q": HC.n2q(ir), "n_gates": len(ir), "gate_hist": HC.gate_hist(ir),
            "skeleton_sha256": HC.skeleton_sha256(ir), "ir_sha256": HC.ir_sha256(ir),
            "circuits": FAMILY, "unit": r["unit"], "case": cs["case"], "signs": r["signs"],
            "contract": cs["contract"]["class"], "angles": r["angles"], "ir_sha256_hc": E.ir_sha256(ir),
            "frozen_counts": {k: cs["sign_patterns"][str(r["signs"])][k] for k in COUNT_FIELDS},
            **brec}
    return ir, info
