import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from tool import *
x0,x1,y0,y1,p,m,q=range(7)
fr=eval(sys.argv[1])
V=run(fr)
img=[int(np.argmax(np.abs(V[:,k]))) for k in range(80)]
sg=[V[img[k],k] for k in range(80)]
H=H1.real
def lab(i): return f"q{(i>>6)&1} x{i&1}{(i>>1)&1} y{(i>>2)&1}{(i>>3)&1} m{(i>>5)&1} p{(i>>4)&1}"
for k in range(80):
    if (S[k]>>6)&1==0:
        nb=[j for j in range(80) if abs(H[k,j])>1e-12]
        if nb: print(lab(img[k]),"->",[(lab(img[j]),round((H[k,j]*2*np.sqrt(2)*sg[j]/sg[k]).real)) for j in nb])
