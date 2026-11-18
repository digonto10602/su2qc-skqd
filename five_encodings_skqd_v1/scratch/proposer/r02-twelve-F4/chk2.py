import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from pipe import *
sol=eval(sys.argv[1]); d2=int(sys.argv[2]) if sys.argv[2]!="-" else None
extra=eval(sys.argv[3]) if len(sys.argv)>3 else []
gates=TAU+expand(sol)+extra+[("ch",q,m)]
bad,f,occ,V=analyse(gates,d2)
print("bad",len(bad))
for b in bad[:20]:
    if b[0]=="cplx": print("cplx",label(b[1]),b[3])
    else: print(label(b[0]),label(b[1]))
print({label(a):round(v*2,3) for a,v in f.items()})
# occupancy of slots
slots={}
for i in range(128):
    if occ[i]: slots.setdefault(i&63,[]).append(i>>6)
print(len(slots),"occupied slots")
U=matrix(gates); VV=U@E; G=VV@H1@VV.conj().T
idx=[i for i in range(128) if (i&63) in (0b001000,0b001010)]
print([label(i) for i in idx]); print(np.round(G[np.ix_(idx,idx)].real,3))
