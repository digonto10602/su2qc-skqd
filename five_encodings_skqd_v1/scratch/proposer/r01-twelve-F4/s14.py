import numpy as np, itertools, sys
from t10 import table
from t13 import variant2
names='x0 x1 y0 y1 p m'.split()
bits=np.array([[(u>>i)&1 for i in range(6)] for u in range(64)],dtype=np.int8)
CUBES=[]  # (cost, name, vec)
LC={0:0,1:2,2:8,3:14}
maxlit=int(sys.argv[1]) if len(sys.argv)>1 else 3
for k in range(0,maxlit+1):
    for idx in itertools.combinations(range(6),k):
        for pol in itertools.product((0,1),repeat=k):
            v=np.ones(64,dtype=np.int8)
            for i,p in zip(idx,pol): v&=(bits[:,i]==p)
            CUBES.append((LC.get(k,6*(k-1)+2), '&'.join(('' if p else '~')+names[i] for i,p in zip(idx,pol)) or 'ALL', v))
W=[1,-1,2,-2,3,-3]
TERMS=[(c,n,w,w*v) for c,n,v in CUBES for w in W]
print('terms',len(TERMS),flush=True)
def run(target):
    tgt=np.array([int(round(target.get(u,0))) for u in range(64)],dtype=np.int8)
    best=(10**9,None)
    # 1 and 2 term direct
    table2={}
    for i,(c1,n1,w1,v1) in enumerate(TERMS):
        k=v1.tobytes()
        if k not in table2 or table2[k][0]>c1: table2[k]=(c1,[(n1,w1)])
        for j in range(i+1,len(TERMS)):
            c2,n2,w2,v2=TERMS[j]
            s=v1+v2; k=s.tobytes(); c=c1+c2
            if k not in table2 or table2[k][0]>c: table2[k]=(c,[(n1,w1),(n2,w2)])
    table2[np.zeros(64,dtype=np.int8).tobytes()]=(0,[])
    print('table2',len(table2),flush=True)
    for k,(c,terms) in table2.items():
        v=np.frombuffer(k,dtype=np.int8)
        r=(tgt-v).tobytes()
        if r in table2:
            c2,t2=table2[r]
            if c+c2<best[0]: best=(c+c2,terms+t2)
    return best
if __name__=='__main__':
    for tq in (0,1):
        for tm in (0,1):
            for g in ('b','c'):
                t=table(variant2(tq,tm,g))
                print(tq,tm,g,run(t),flush=True)
