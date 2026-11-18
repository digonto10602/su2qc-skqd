from par import *
import itertools
W=[0,2,3,4,5,6,7]
def classify(g):
    lam=lam_of(g)
    weak=[];strong=[];zero=[];free=[]
    for s,(v,o1,o2) in lam.items():
        if abs(abs(v)-0.5)<1e-9: weak.append(s)
        elif abs(abs(v)-1)<1e-9: strong.append(s)
        elif o1 or o2: zero.append(s)
        else: free.append(s)
    return weak,strong,zero,free
def cubes_avoiding(zero, maxlit=7):
    zs=set(zero)
    res=[]
    for k in range(0,maxlit+1):
        for ws in itertools.combinations(W,k):
            for vals in itertools.product([0,1],repeat=k):
                # cube: wires ws fixed to vals
                ok=True
                mask=sum(1<<w for w in ws); val=sum(v<<w for w,v in zip(ws,vals))
                for z in zs:
                    if z&mask==val: ok=False;break
                if ok: res.append((k,mask,val))
    return res
if __name__=='__main__':
    full=P.frame()
    for name,g in [('with kill',full)]:
        weak,strong,zero,free=classify(g)
        print(name,len(weak),len(strong),len(zero),len(free))
        cs=cubes_avoiding(zero+strong,5)
        # maximal cubes covering weak points
        best={}
        for w in weak:
            cov=[(k,m,v) for k,m,v in cs if w&m==v]
            kmin=min(k for k,m,v in cov)
            best[w]=kmin
            print(format(w,'08b')[::-1], 'min literals', kmin, [ (format(m,'08b')[::-1],format(v,'08b')[::-1], sum(1 for x in weak if x&m==v)) for k,m,v in cov if k==kmin][:4])
        cs2=cubes_avoiding(zero,5)
        st=strong[0]
        cov=[(k,m,v) for k,m,v in cs2 if st&m==v]
        print('strong minlit', min(k for k,m,v in cov))
