import sys, math; sys.path.insert(0,'.')
from sim import *
import importlib.util
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
X0,X1,Y0,Y1,MP,M,QJ = range(7)
def ops(th, A1, A2, A3, conj, sgn):
    sub = lambda o: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) and x.startswith("A") else x for x in t) for t in o]
    flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sflag = [("rccx", A2, Y0, A3)]
    G = [("h", X0), ("cx", M, MP), ("sdg", M), ("x", M), ("ch", QJ, M), ("x", M), ("rccx", MP, M, QJ)]
    # cell: A3=1, x0=1, qj=0 ; pivot M
    smux = conj + P._mux(M, [X0, QJ, A3], lambda c: sgn*2*th if c == (1, 0, 1) else 0.0) + P._inv(conj)
    strong = G + smux + P._inv(G)
    wf = P._lower(sub(P.WFRAME))
    wk = wf + [("ch", QJ, P.WD)]
    ctrl = [{"A1": A1, "A2": A2}.get(c, c) for c in P.WCTRL]
    rot = [("h", QJ)] + P._mux(QJ, ctrl, lambda c: th * P.WCELLS.get(c, 0)) + [("h", QJ)]
    pre = P.TAU + flags + sflag
    return pre + wf + strong + [("ch", QJ, P.WD)] + rot + P._inv(wk) + P._inv(pre)
conjs = {'none':[], 'h':[('h',M)], 'sh':[('s',M),('h',M)], 'hs':[('h',M),('s',M)]}
for name,cj in conjs.items():
    for sgn in (1,-1):
        res=[]
        for ctx in ctxs():
            phi = math.atan2(ctx.eta.imag, ctx.eta.real)
            o = [('p',-phi,0),('p',-phi,1)] + ops(ctx.theta,7,8,9,cj,sgn) + [('p',phi,0),('p',phi,1)]
            res.append(check(o,10,ctx))
        print(name, sgn, [f'{e:.1e}/{l:.1e}' for e,l in res], cxcount(o))
