import numpy as np, itertools
from sim import *
def gray_cost(masks):
    pts=[0]+[m for m in masks if m]
    path=[0]; left=set(pts[1:])
    while left:
        cur=path[-1]; nxt=min(left,key=lambda m:(bin(m^cur).count('1'),m)); path.append(nxt); left.remove(nxt)
    path.append(0)
    c=lambda p: sum(bin(p[i]^p[i+1]).count('1') for i in range(len(p)-1))
    imp=True
    while imp:
        imp=False
        for i in range(1,len(path)-2):
            for j in range(i+1,len(path)-1):
                q=path[:i]+path[i:j+1][::-1]+path[j+1:]
                if c(q)<c(path): path=q; imp=True
    return c(path)
def muxcost(req, wires, maxterms=40):
    cons=[(s,v) for s,v in req.items() if v is not None]
    Sb=np.array([[(s>>w)&1 for w in wires] for s,_ in cons])
    r=np.array([v for _,v in cons])
    n=len(wires)
    masks=list(range(1<<n))
    M=(-1.0)**((Sb@np.array([[ (m>>k)&1 for m in masks] for k in range(n)]))%2)
    sel=[0]
    for it in range(maxterms):
        A=M[:,sel]; c,*_=np.linalg.lstsq(A,r,rcond=None); res=r-A@c
        if np.abs(res).max()<1e-9: break
        sc=np.abs(M.T@res); sc[sel]=-1; sel.append(int(np.argmax(sc)))
    else:
        return None, sel
    # prune zero coefficients
    sel=[m for m,cc in zip(sel,c) if abs(cc)>1e-12]
    return gray_cost(sel), sel
