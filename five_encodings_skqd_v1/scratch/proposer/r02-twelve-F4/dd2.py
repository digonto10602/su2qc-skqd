import sys,os; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from beam2 import *
x0,x1,y0,y1,p,m,q=range(7)
tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
sol=eval(sys.argv[1]); L=S.copy()
for g in tau+sol: L=apply_gate(L,g)
print([bin(L[a]^L[b]) for _,a,b in W])
print("centers", [bin(L[c]) for c,_,_ in W])
