import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from tool import *
x0,x1,y0,y1,p,m,q=range(7)
fr=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1)]
V=run(fr)
# print chains in new labels
img=[int(np.argmax(np.abs(V[:,k]))) for k in range(80)]
H=H1.real
def lab(i): return f"q{(i>>6)&1} A{i&1} B{(i>>2)&1} Vx{(i>>1)&1} Vy{(i>>3)&1} m{(i>>5)&1} p{(i>>4)&1}"
for k in range(80):
    if (S[k]>>6)&1==0:
        nb=[j for j in range(80) if abs(H[k,j])>1e-12]
        if nb: print(lab(img[k]),"->",[(lab(img[j]),round(H[k,j]*2*np.sqrt(2))) for j in nb])
