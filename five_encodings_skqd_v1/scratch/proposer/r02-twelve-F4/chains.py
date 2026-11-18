import numpy as np
S=np.load("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/S.npy")
H=np.load("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/H1.npy").real
weak=[];strong=None
for k in range(80):
    if (S[k]>>6)&1==0:
        nb=[j for j in range(80) if abs(H[k,j])>1e-12]
        if len(nb)==2: weak.append((k,nb[0],nb[1]))
        elif len(nb)==4:
            if strong is None: strong=[k]+nb
            else: strong.insert(1,k)
# strong = [c1,c2,m1..m4]
print(weak,strong)
np.save("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/weak.npy",np.array(weak)); np.save("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/strong.npy",np.array(strong))
