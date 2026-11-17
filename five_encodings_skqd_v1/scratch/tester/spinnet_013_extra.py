"""Tester 013 extras: (a) ALL 37165 labels of 2x4 for each wrapped plaquette and the hops (theta random, seed 13_900_000, point (4,.75));
(b) stop condition of spinnet_wrap.solve: wrong recoupling / wrong sign table must raise RuntimeError (no fallback);
(c) static code review greps."""
import json, pathlib, sys, re, subprocess
import numpy as np
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src")); sys.path.insert(0, str(STUDY / "scratch/tester"))
import importlib.util
spec = importlib.util.spec_from_file_location("s13", STUDY / "scratch/tester/spinnet_013.py")
src = (STUDY / "scratch/tester/spinnet_013.py").read_text()
# import only the helper definitions (everything before '# ---------------- (1) exactness')
head = src.split("# ---------------- (1) exactness")[0].replace("LXS = [int(a) for a in sys.argv[1].split(\",\")] if len(sys.argv) > 1 else [2, 3, 4]", "LXS=[4]")
ns = {"__file__": str(STUDY / "scratch/tester/spinnet_013.py")}
exec(compile(head, "s13_head", "exec"), ns)
from fenc import ks
from fenc.terms import build_term
from fenc.terms import spinnet_wrap as sw
res = {"full": [], "stop": []}
Lx, (g2, m) = 4, (4.0, 0.75)
ctx = ns["ctxs"][4]
groups = ks.groups(Lx, g2, m); names = ks.group_names(Lx)
rng = np.random.default_rng(13_900_000)
theta = float(rng.uniform(0.05, 3.0))
for gi, name in enumerate(names):
    if name == "diag": continue
    kind = "hop" if name.startswith("hop") else "plaq"
    index = int(name[3:] if kind == "hop" else name[4:])
    tc = build_term("spinnet", Lx, kind, index, theta, g2, m)
    parts = [ns["compare"](ctx, tc, groups[gi], theta, np.arange(lo, min(lo + 2000, ctx.dim))) for lo in range(0, ctx.dim, 2000)]
    r = {k: (max(p[k] for p in parts) if k != "ncols" else sum(p[k] for p in parts)) for k in parts[0]}
    r.update(term=name, theta=theta)
    res["full"].append(r)
    print(f"FULL 2x4 {name:6s} theta={theta:.4f} cols={r['ncols']} err={r['err']:.2e} err+slack={r['err_with_slack']:.2e} leak={r['leak']:.1e} slack={r['slack']:.1e}", flush=True)

# (b) stop condition
import scipy.linalg
orig = sw.recoupling
def wrong_rec(roles, pair):
    v, M = orig(roles, pair)
    c, s = np.cos(0.4), np.sin(0.4)
    return v @ np.array([[c, -s], [s, c]]), M
for label, patch in (("recoupling rotated by 0.4 rad", wrong_rec), ("recoupling = identity", lambda roles, pair: (np.eye(2), None))):
    sw.recoupling = patch
    sw._solve.cache_clear()
    for Lx_, P in ((3, 0), (4, 1)):
        try:
            w = sw.solve(Lx_, P)
            res["stop"].append(dict(case=label, Lx=Lx_, P=P, raised=False, result_keys=list(w)))
            print(f"STOP {label} 2x{Lx_} P{P}: DID NOT RAISE")
        except RuntimeError as e:
            res["stop"].append(dict(case=label, Lx=Lx_, P=P, raised=True, msg=str(e)[:160]))
            print(f"STOP {label} 2x{Lx_} P{P}: RuntimeError: {str(e)[:140]}")
sw.recoupling = orig
sw._solve.cache_clear()
# the unpatched solve succeeds again
w = sw.solve(3, 0); print("restored solve ok, const", w["const"], "links", w["links"], "choice", w["choice"])
(STUDY / "scratch/tester/spinnet_013_extra.json").write_text(json.dumps(res, indent=1, default=str))
