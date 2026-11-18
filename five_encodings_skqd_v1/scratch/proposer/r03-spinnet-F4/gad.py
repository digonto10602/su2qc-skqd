import numpy as np, itertools, math
q=math.pi/4
def ry(a):
    c,s=math.cos(a/2),math.sin(a/2); return np.array([[c,-s],[s,c]])
X=np.array([[0,1],[1,0.]]); Z=np.diag([1,-1.])
def gadgets():
    out={}
    for G in itertools.product(('cx','cz'),repeat=3):
        for order in (('a','b','a'),('b','a','b')):
            for r in itertools.product((q,-q),repeat=4):
                signs=[]; ok=True
                for A in (0,1):
                    for B in (0,1):
                        bits={'a':A,'b':B}
                        U=ry(r[0])
                        for k in range(3):
                            g=(X if G[k]=='cx' else Z) if bits[order[k]] else np.eye(2)
                            U=ry(r[k+1])@g@U
                        T=X if (A and B) else np.eye(2)
                        D=U@T.T  # should be diag +-1
                        if np.max(np.abs(D-np.diag(np.diag(D))))>1e-9 or np.max(np.abs(np.abs(np.diag(D))-1))>1e-9:
                            ok=False;break
                        signs+= [int(round(D[0,0])),int(round(D[1,1]))]
                    if not ok: break
                if not ok: continue
                key=tuple(signs)
                ncz=sum(1 for g in G if g=='cz')
                if key not in out or ncz<out[key][0]:
                    out[key]=(ncz,G,order,r)
    return out
if __name__=='__main__':
    g=gadgets()
    for k,v in sorted(g.items()): print(k,v)
    print(len(g))
