"""T(1e-6) at several rotation angles, and where every circuit of a step comes from (plan prompts/005 sections 3.1, 3.3, 4; METHODS sections 9, 14).

Words: an *angle point* (our label) is one triple (theta, g2, m) at which a circuit is built and counted; the *counting point* is the one at which the
counts files of M3 / M4 / M7 were made, theta = dt(Lx, g2 = 4, 2B = 0).

  points(Lx)                       the 21 angle points of a 2 x Lx lattice: 5 generic angles (the evaluator's three and the two of reports/tests/055)
                                   and the 16 production angles k * dt(Lx, g2, 2B), g2 in (4, 2), 2B in (0, 2), k = 1..4
  task_points(task_id, case_key)   the points of a case of a loop task of `fenc.compress.tasks`
  classify(tc, general_tc)         the source of a circuit: "uncompressed" iff it equals the circuit of variant "general" gate for gate (decided by
                                   comparing the circuits, never from `meta`); else "loop" / "archive" / "loop+archive" with `parts`
  step_rows / term_rows            one row per circuit of `terms.build_step` / per term of `terms.term_sequence`: CX, rotations, fixed T, T(1e-6), source
  count_point(..., isolated=False) rows of a step and of its terms at one point; isolated=True: computed by a fresh interpreter (`python -m fenc.angles`,
                                   PYTHONHASHSEED=0) that builds the step first and then the terms -- the protocol for variant "m7" (plan 005 D26)

Row = {"term", "kind", "index", "cx", "n_rot", "t_fixed", "T", "source", "parts", "why", "fallback"}.  Nothing here is typed by hand: every number is
counted on the circuit that `fenc.terms` builds, by `fenc.counts`.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

from . import counts, ks, params, terms
from .compress import tasks as T

GENERIC_THETAS = (0.37, -0.91, 1.7, 0.123, -2.9)       # tasks.THETAS + the two further angles of reports/tests/055
COUNTING_POINT = "prod:g2=4:2B=0:k=1"
EPS_T = 1e-6
SOURCES = ("uncompressed", "archive", "loop", "loop+archive")
WHY = ("variant general", "no compressed circuit for this term", "loop program not cheaper", "loop program called ctx.baseline()")
TOL_PARAM = 1e-12                                       # plan 005 T27: gate-for-gate equality, parameters


# ------------------------------------------------------------------------------------------------ the points
def points(Lx) -> list:
    """The 21 angle points of a 2 x `Lx` lattice (plan 005 section 3.1), in order: the generic angles, then the production angles.
    point = {"id", "origin" ("generic" | "production"), "theta", "g2", "m", "twoB", "k"}; ids `gen:<theta:g>` and `prod:g2=<g2:g>:2B=<twoB>:k=<k>`;
    generic points have twoB = k = None and (g2, m) = tasks.diag_point(theta); the production theta is k * dt of the sector (`fenc.ks.reference`)."""
    out = []
    for th in GENERIC_THETAS:
        g2, m = T.diag_point(th)
        out.append({"id": f"gen:{th:g}", "origin": "generic", "theta": float(th), "g2": float(g2), "m": float(m), "twoB": None, "k": None})
    for g2, m in params.POINTS.items():
        for twoB in params.SECTORS:
            dt = ks.reference(int(Lx), g2, twoB)["dt"]
            for k in range(1, params.KMAX + 1):
                out.append({"id": f"prod:g2={g2:g}:2B={twoB}:k={k}", "origin": "production", "theta": float(k * dt), "g2": float(g2), "m": float(m),
                            "twoB": int(twoB), "k": int(k)})
    return out


def task_points(task_id, case_key) -> list:
    """The points of the case `case_key` of the loop task `task_id` (plan 005 section 3.1).  spinnet-hop (`2x<L>-hop<l>`) and lsh-diag (`2x<L>`):
    points(L); twelve-hop (one circuit per eta for all lattices): the generic points and the production points of 2x2, 2x3 and 2x4 with ids
    `prod:2x<L>:g2=...` (53 in all); lsh-transcoder (no rotation): the generic points.  ValueError for an unknown task."""
    T.get(task_id)
    generic = len(GENERIC_THETAS)
    if task_id in ("spinnet-hop", "lsh-diag"):
        return points(int(str(case_key).split("-")[0][2:]))
    if task_id == "lsh-transcoder":
        return points(params.LATTICES[0])[:generic]
    out = points(params.LATTICES[0])[:generic]
    for Lx in params.LATTICES:
        out += [dict(p, id=p["id"].replace("prod:", f"prod:2x{Lx}:")) for p in points(Lx)[generic:]]
    return out


# ------------------------------------------------------------------------------------------------ counts and labels
def count(tc) -> dict:
    """{"cx", "n_rot", "t_fixed", "T"} of the circuit of a TermCircuit (fenc.counts: the logical counts and T(1e-6))."""
    lg = counts.logical(tc.circuit)
    return {"cx": lg["cx"], "n_rot": lg["n_rot"], "t_fixed": lg["t_fixed"], "T": counts.t_count(tc.circuit, EPS_T)}


def _ops(qc) -> list:
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(p) for p in i.operation.params)) for i in qc.data]


def same_circuit(a, b) -> bool:
    """Gate-for-gate equality of two TermCircuits (plan 005 T27): same data qubits, same number of wires, same gate names and wires in order,
    parameters equal to 1e-12."""
    if list(a.qubits) != list(b.qubits) or a.circuit.num_qubits != b.circuit.num_qubits:
        return False
    x, y = _ops(a.circuit), _ops(b.circuit)
    return len(x) == len(y) and all(n1 == n2 and q1 == q2 and len(p1) == len(p2) and all(abs(u - v) <= TOL_PARAM for u, v in zip(p1, p2))
                                    for (n1, q1, p1), (n2, q2, p2) in zip(x, y))


def classify(tc, general_tc) -> dict:
    """{"source", "parts", "why", "fallback"} of the TermCircuit `tc`, given the circuit `general_tc` of variant "general" for the same term (None:
    there is none, the circuit is never "uncompressed").

    "uncompressed" iff `tc` equals `general_tc` gate for gate; then `why` is "variant general", or, from the record of `fenc.terms.m7` ("m7_fallback",
    "m7_detail"), "loop program called ctx.baseline()" / "loop program not cheaper", else "no compressed circuit for this term".  Otherwise `parts` lists
    "loop:<task>/<entry>" (from meta["m7_all"]) and "archive:<twelve|spinnet>/<entry>" (the su2qc-encoding archive circuit); `source` is "loop",
    "archive" or "loop+archive" and `why` None.  A circuit that differs from the general one and names no part is a ValueError, never a guess.
    `fallback` is the `m7_fallback` record of the circuit."""
    meta = tc.meta
    fallback = bool(meta.get("m7_fallback"))
    if general_tc is not None and same_circuit(tc, general_tc):
        detail = meta.get("m7_detail") or {}
        if meta.get("variant") == "general":
            why = WHY[0]
        elif fallback:
            why = WHY[3]
        elif detail and detail.get("adopted") is False:
            why = WHY[2]
        else:
            why = WHY[1]
        return {"source": "uncompressed", "parts": [], "why": why, "fallback": fallback}
    loops = [f"loop:{x['task']}/{x['entry']}" for x in (meta.get("m7_all") or [])]
    arch = []
    if meta.get("archive_id"):
        arch = [f"archive:{'twelve' if meta.get('encoding') == 'twelve' else 'spinnet'}/{meta['archive_id']}"]
    elif meta.get("derived"):
        aid = params.ARCHIVE["spinnet"]
        if aid not in str(meta.get("derived_from")):
            raise ValueError(f"derived circuit does not name the archive entry {aid}: {meta.get('derived_from')!r}")
        arch = [f"archive:spinnet/{aid}"]
    if not loops and not arch:
        raise ValueError(f"unattributed circuit: {meta.get('encoding')} {meta.get('kind')}{meta.get('index')} differs from the general circuit "
                         "and names no source")
    source = "loop+archive" if loops and arch else ("loop" if loops else "archive")
    return {"source": source, "parts": loops + arch, "why": None, "fallback": fallback}


def _name(tc) -> str:
    kind = tc.meta.get("kind")
    if kind in ("diag", "transcoder", "transcoder_dagger"):
        return kind
    return f"{kind}{tc.meta.get('index')}"


def _row(tc, general_tc) -> dict:
    return {"term": _name(tc), "kind": tc.meta.get("kind"), "index": tc.meta.get("index"), **count(tc), **classify(tc, general_tc)}


def term_rows(encoding, Lx, variant, theta, g2, m=None) -> list:
    """One row per term of `terms.term_sequence(Lx)`: the circuit of `terms.build_term(...)` of `variant`, labelled against the general one."""
    out = []
    for kind, index in terms.term_sequence(Lx):
        tc = terms.build_term(encoding, Lx, kind, index, theta, g2, m, variant)
        out.append(_row(tc, terms.build_term(encoding, Lx, kind, index, theta, g2, m, "general")))
    return out


def step_rows(encoding, Lx, variant, theta, g2, m=None) -> list:
    """One row per circuit of `terms.build_step(...)` of `variant`, in order; each is labelled against the circuit of the general step of the same name
    (the LSH step also holds the transcoder and its adjoint)."""
    general = {_name(tc): tc for tc in terms.build_step(encoding, Lx, theta, g2, m, "general")}
    return [_row(tc, general.get(_name(tc))) for tc in terms.build_step(encoding, Lx, theta, g2, m, variant)]


def count_point(encoding, Lx, variant, theta, g2, m=None, isolated=False) -> dict:
    """{"encoding", "Lx", "variant", "theta", "g2", "m", "step": {"cx", "n_rot", "t_fixed", "T", "n_circuits"}, "circuits": step_rows, "terms": term_rows}.
    The step is built before the terms (the build order of the isolated protocol).  isolated=True: the same dict computed by a fresh interpreter
    (`python -m fenc.angles`, PYTHONHASHSEED=0), because the circuit of an adopted loop program may depend on what its process built before
    (audit 006 N2, plan 005 D26)."""
    if isolated:
        return _isolated(encoding, Lx, variant, theta, g2, m)
    circuits = step_rows(encoding, Lx, variant, theta, g2, m)
    term = term_rows(encoding, Lx, variant, theta, g2, m)
    step = {k: sum(r[k] for r in circuits) for k in ("cx", "n_rot", "t_fixed", "T")}
    step["n_circuits"] = len(circuits)
    return {"encoding": encoding, "Lx": int(Lx), "variant": variant, "theta": float(theta), "g2": float(g2), "m": float(ks._mass(g2, m)),
            "step": step, "circuits": circuits, "terms": term}


def _isolated(encoding, Lx, variant, theta, g2, m) -> dict:
    import fenc

    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=str(pathlib.Path(fenc.__file__).resolve().parents[1]) + os.pathsep + os.environ.get("PYTHONPATH", ""))
    arg = json.dumps([encoding, int(Lx), variant, repr(float(theta)), repr(float(g2)), None if m is None else repr(float(m))])
    p = subprocess.run([sys.executable, "-m", "fenc.angles", arg], capture_output=True, text=True, env=env)
    if p.returncode != 0:
        raise RuntimeError(f"isolated count failed (exit {p.returncode}): {p.stderr[-800:]}")
    return json.loads(p.stdout.splitlines()[-1])


if __name__ == "__main__":
    _e, _L, _v, _th, _g2, _m = json.loads(sys.argv[1])
    print(json.dumps(count_point(_e, _L, _v, float(_th), float(_g2), None if _m is None else float(_m))))
