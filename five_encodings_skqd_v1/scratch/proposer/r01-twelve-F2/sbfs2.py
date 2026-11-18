import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import numpy as np, itertools, heapq
from sim import *; from circ import *
from data import load, desc
ctx,S,H=load()
n=9
frame_name=sys.argv[1]
pre={'T':tauf+flag,'postD':tauf+flag+W+D,'postCH':tauf+flag+W+D+CH,'postW':tauf+flag+W}[frame_name]
blk=[]
for i in range(len(S)):
    w=apply(pre,np.eye(2**n)[:,[S[i]]].astype(complex),n)[:,0]
    k=np.nonzero(np.abs(w)>1e-9)[0][0]
    if all(((k>>q)&1)==b for q,b in ((X1,0),(Y0,1),(Y1,1))): blk.append(i)
assert len(blk)==10
A=[i for i in blk if desc(S[i]) in ("[-|y0y1|j=0 m=0 m'=0]","[x0x1|-|j=0 m=0 m'=0]")]
def to4(w):
    out=np.zeros(16,complex)
    for k in np.nonzero(np.abs(w)>1e-9)[0]:
        out[(k>>X0&1)|(k>>M&1)<<1|(k>>MP&1)<<2|(k>>QJ&1)<<3]+=w[k]
    return out
O=[]
for i in blk:
    O.append(to4(apply(pre,np.eye(2**n)[:,[S[i]]].astype(complex),n)[:,0]))
O=np.array(O).T  # 16x10
phi=sum(O[:,blk.index(i)] for i in A)/np.sqrt(2)
hb=H[np.ix_(blk,blk)]@np.array([1/np.sqrt(2) if i in A else 0 for i in blk]); wb=O@hb
# 4-qubit gates: q0=w,q1=m,q2=mp,q3=qj
I2=np.eye(2); Hm=np.array([[1,1],[1,-1]])/np.sqrt(2); Xm=np.array([[0,1],[1,0]])
def one(U,q):
    out=np.array([[1.]])
    for j in range(3,-1,-1): out=np.kron(out,U if j==q else I2)
    return out
def ctrl(U,c,t):
    P0=np.diag([1,0]);P1=np.diag([0,1])
    def kr(ops):
        out=np.array([[1.]])
        for j in range(3,-1,-1): out=np.kron(out,ops.get(j,I2))
        return out
    return kr({c:P0})+kr({c:P1,t:U})
gates=[]
for q in range(4): gates.append((0,('h',q),one(Hm,q)))
for c,t in itertools.permutations(range(4),2):
    gates.append((1,('cx',c,t),ctrl(Xm,c,t))); gates.append((1,('ch',c,t),ctrl(Hm,c,t)))
    gates.append((1,('chn',c,t),one(Xm,c)@ctrl(Hm,c,t)@one(Xm,c)))
def evalst(O,phi,wb):
    P=O@np.linalg.pinv(O)
    occ=np.array([np.linalg.norm(P[:,l])>1e-9 for l in range(16)])
    sp=np.nonzero(np.abs(phi)>1e-9)[0]; sw=np.nonzero(np.abs(wb)>1e-9)[0]
    if len(sp)!=1 or len(sw)!=1: return None
    a,b=sp[0],sw[0]; d=a^b
    if bin(d).count('1')!=1: return None
    t=d.bit_length()-1; best=None
    for k in (1,2):
        for bits in itertools.combinations([q for q in range(4) if q!=t],k):
            sel=[l for l in range(16) if all((l>>q)&1==(a>>q)&1 for q in bits)]
            if all((l in (a,b)) or (not occ[l] and not occ[l^d]) for l in sel):
                return (t,bits,a,b)
    return None
seen=set(); pq=[(0,0,0,O,phi,wb,())]; cnt=0; tick=0
while pq and cnt<6:
    c,L,_,O1,p1,w1,path=heapq.heappop(pq)
    key=(np.round(np.abs(O1@np.linalg.pinv(O1)),6).tobytes(),np.round(np.abs(p1),6).tobytes(),np.round(np.abs(w1),6).tobytes())
    if key in seen: continue
    seen.add(key)
    r=evalst(O1,p1,w1)
    if r: print(c,path,r); cnt+=1; continue
    if L>=7 or c>=7: continue
    for gc,g,U in gates:
        tick+=1; heapq.heappush(pq,(c+gc,L+1,tick,U@O1,U@p1,U@w1,path+(g,)))
print('done',len(seen))
