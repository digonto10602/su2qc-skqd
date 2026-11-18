import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from beam2 import *
x0,x1,y0,y1,p,m,q=range(7)
tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
sol=eval(sys.argv[1])
L=S.copy()
for g in tau+sol: L=apply_gate(L,g)
typ={}
for c,a,b in W: typ[c]="C";typ[a]="L";typ[b]="L"
for k in ST[:2]: typ[k]="SC"
for k in ST[2:]: typ[k]="SM"
tab={}
for k in range(80):
    l=int(L[k]); tab.setdefault(l&~64,["..",".."])[(l>>6)&1]=typ.get(k,"i")
# leaves: mark the one at center slot
print("slot bits: x0 x1 y0 y1 p m")
for s in sorted(tab):
    print(format(s,'06b')[::-1], tab[s])
