"""Planner prototype (plan 005): T(1e-6) of the whole step at several angle points; timing.  Not production code.
usage: python proto_step_t.py <enc> <Lx> <variant> <out.json> [point-indices comma separated]"""
import json, sys, time, pathlib
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "src"))
import fenc  # noqa
from fenc import counts, ks, terms
from fenc.params import POINTS

GENERIC = [(0.37, 4.0), (-0.91, 2.0), (1.7, 4.0), (0.123, 4.0), (-2.9, 4.0)]

def points(Lx):
    out = [dict(label=f"gen{i}", origin="generic", theta=th, g2=g2, m=POINTS[g2]) for i, (th, g2) in enumerate(GENERIC)]
    for g2 in (4.0, 2.0):
        for twoB in (0, 2):
            dt = ks.reference(Lx, g2, twoB)["dt"]
            for k in (1, 2, 3, 4):
                out.append(dict(label=f"prod g2={g2:g} 2B={twoB} k={k}", origin="production", theta=k * dt, g2=g2, m=POINTS[g2]))
    return out

def main():
    enc, Lx, variant, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
    pts = points(Lx)
    if len(sys.argv) > 5:
        pts = [pts[int(i)] for i in sys.argv[5].split(",")]
    rows = []
    for p in pts:
        t0 = time.time()
        st = terms.build_step(enc, Lx, p["theta"], p["g2"], p["m"], variant=variant)
        tb = time.time() - t0
        per = []
        for tc in st:
            lg = counts.logical(tc.circuit)
            per.append(dict(kind=tc.meta.get("kind"), index=tc.meta.get("index"), cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"],
                            T=counts.t_count(tc.circuit, 1e-6), m7=(tc.meta.get("m7") or {}).get("entry") if isinstance(tc.meta.get("m7"), dict) else None,
                            fallback=bool(tc.meta.get("m7_fallback"))))
        row = dict(p, T=sum(x["T"] for x in per), cx=sum(x["cx"] for x in per), n_rot=sum(x["n_rot"] for x in per), t_fixed=sum(x["t_fixed"] for x in per),
                   build_s=round(tb, 2), wall_s=round(time.time() - t0, 2), circuits=per)
        rows.append(row)
        print(enc, Lx, variant, p["label"], "theta %.6f" % p["theta"], "T", row["T"], "cx", row["cx"], "n_rot", row["n_rot"], "build", row["build_s"], "wall", row["wall_s"], flush=True)
    json.dump(dict(enc=enc, Lx=Lx, variant=variant, rows=rows), open(outp, "w"), indent=1)

main()
