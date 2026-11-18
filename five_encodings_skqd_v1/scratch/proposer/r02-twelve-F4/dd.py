import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from beam import *
from pipe import TAU
sol=eval(sys.argv[1])
L=S.copy()
for g in TAU+sol: L=apply_gate(L,g)
for d in range(6):
    print(d, [bin(L[a]^L[b]) for _,a,b in W][:12])
    break
st=ST; print("strong", [bin(L[i]) for i in st])
