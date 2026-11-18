from muxlp import sparse_walsh
import itertools
# lambda0 over bits: 0=sL 1=f 2=sR 3=jL 4=jR (jR free except jR=jL^f physical)
sv={}
for sL,f,sR,jL in itertools.product((0,1),repeat=4):
    jR=jL^f
    if sL: v=0
    elif f: v=0.5*(-1)**(sR+jL+1)
    elif sR: v=0.5 if jL else -1.0
    else: v=0
    sv[sL|(f<<1)|(sR<<2)|(jL<<3)|(jR<<4)]=v
out,err=sparse_walsh(sv,[0,1,2,3,4]); print(len(out),err); print(out)
out,err=sparse_walsh(sv,[0,1,2,3]); print(len(out),err)
