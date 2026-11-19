"""Plan 005 section 3.1-3.3 (prototype): angle points, T(1e-6) at a point, source label of a circuit."""
import json
import os
import pathlib
import subprocess
import sys

from . import counts, ks, params, terms
from .compress import tasks as T

GENERIC_THETAS = (0.37, -0.91, 1.7, 0.123, -2.9)
COUNTING_POINT = "prod:g2=4:2B=0:k=1"
EPS_T = 1e-6
SOURCES = ("uncompressed", "archive", "loop", "loop+archive")
WHY = ("variant general", "no compressed circuit for this term", "loop program not cheaper", "loop program called ctx.baseline()")


def points(Lx):
    out = []
    for th in GENERIC_THETAS:
        g2, m = T.diag_point(th)
        out.append(dict(id=f"gen:{th:g}", origin="generic", theta=float(th), g2=float(g2), m=float(m), twoB=None, k=None))
    for g2, m in params.POINTS.items():
        for twoB in params.SECTORS:
            dt = ks.reference(int(Lx), g2, twoB)["dt"]
            for k in range(1, params.KMAX + 1):
                out.append(dict(id=f"prod:g2={g2:g}:2B={twoB}:k={k}", origin="production", theta=float(k * dt), g2=float(g2), m=float(m), twoB=twoB, k=k))
    return out


def task_points(task_id, case_key):
    if task_id not in T.TASKS:
        T.get(task_id)
    if task_id in ("spinnet-hop", "lsh-diag"):
        return points(int(str(case_key).split("-")[0][2:]))
    if task_id == "lsh-transcoder":
        return points(2)[: len(GENERIC_THETAS)]
    out = points(2)[: len(GENERIC_THETAS)]
    for Lx in params.LATTICES:
        for p in points(Lx)[len(GENERIC_THETAS):]:
            out.append(dict(p, id=p["id"].replace("prod:", f"prod:2x{Lx}:")))
    return out


def count(tc):
    lg = counts.logical(tc.circuit)
    return dict(cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"], T=counts.t_count(tc.circuit, EPS_T))


def _ops(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(p) for p in i.operation.params)) for i in qc.data]


def _same(a, b):
    if list(a.qubits) != list(b.qubits) or a.circuit.num_qubits != b.circuit.num_qubits:
        return False
    x, y = _ops(a.circuit), _ops(b.circuit)
    return len(x) == len(y) and all(n1 == n2 and q1 == q2 and len(p1) == len(p2) and all(abs(u - v) <= 1e-12 for u, v in zip(p1, p2))
                                    for (n1, q1, p1), (n2, q2, p2) in zip(x, y))


def classify(tc, general_tc):
    meta = tc.meta
    fallback = bool(meta.get("m7_fallback"))
    if general_tc is not None and _same(tc, general_tc):
        det = meta.get("m7_detail") or {}
        if meta.get("variant") == "general":
            why = WHY[0]
        elif fallback:
            why = WHY[3]
        elif det and det.get("adopted") is False:
            why = WHY[2]
        else:
            why = WHY[1]
        return dict(source="uncompressed", parts=[], why=why, fallback=fallback)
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
        raise ValueError(f"unattributed circuit: {meta.get('encoding')} {meta.get('kind')}{meta.get('index')} differs from the general circuit and names no source")
    return dict(source="loop+archive" if loops and arch else ("loop" if loops else "archive"), parts=loops + arch, why=None, fallback=fallback)


def _name(tc):
    k = tc.meta.get("kind")
    return k if k in ("transcoder", "transcoder_dagger") else f"{k}{tc.meta.get('index')}" if k != "diag" else "diag"


def _row(tc, gen):
    return dict(term=_name(tc), kind=tc.meta.get("kind"), index=tc.meta.get("index"), **count(tc), **classify(tc, gen))


def term_rows(encoding, Lx, variant, theta, g2, m=None):
    out = []
    for kind, index in terms.term_sequence(Lx):
        tc = terms.build_term(encoding, Lx, kind, index, theta, g2, m, variant)
        out.append(_row(tc, terms.build_term(encoding, Lx, kind, index, theta, g2, m, "general")))
    return out


def step_rows(encoding, Lx, variant, theta, g2, m=None):
    gen = {_name(tc): tc for tc in terms.build_step(encoding, Lx, theta, g2, m, "general")}
    return [_row(tc, gen.get(_name(tc))) for tc in terms.build_step(encoding, Lx, theta, g2, m, variant)]


def count_point(encoding, Lx, variant, theta, g2, m=None, isolated=False):
    if isolated:
        import fenc
        env = dict(os.environ, PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(pathlib.Path(fenc.__file__).resolve().parents[1]) + os.pathsep + os.environ.get("PYTHONPATH", ""))
        arg = json.dumps([encoding, int(Lx), variant, repr(float(theta)), repr(float(g2)), None if m is None else repr(float(m))])
        p = subprocess.run([sys.executable, "-m", "fenc.angles", arg], capture_output=True, text=True, env=env)
        if p.returncode != 0:
            raise RuntimeError(f"isolated count failed: {p.stderr[-800:]}")
        return json.loads(p.stdout.splitlines()[-1])
    circ = step_rows(encoding, Lx, variant, theta, g2, m)         # the step first, then the terms: the build order of the isolated protocol
    trm = term_rows(encoding, Lx, variant, theta, g2, m)
    step = {k: sum(r[k] for r in circ) for k in ("cx", "n_rot", "t_fixed", "T")}
    step["n_circuits"] = len(circ)
    return dict(encoding=encoding, Lx=int(Lx), variant=variant, theta=float(theta), g2=float(g2), m=float(ks._mass(g2, m)), step=step, circuits=circ, terms=trm)


if __name__ == "__main__":
    e, L, v, th, g2, m = json.loads(sys.argv[1])
    print(json.dumps(count_point(e, L, v, float(th), float(g2), None if m is None else float(m))))
