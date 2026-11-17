import sys, numpy as np
sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import ks, skqd_run
from fenc.codecs import get_codec
Lx=3; g2=4.0
refs, st = ks.coarse_states(Lx,g2,0,0.75,4)
psi=st[(refs[0],2)]
cls_of, members = skqd_run._classes(Lx)
codec=get_codec("twelve",Lx)
tot=0; mixed=0; zero_prod=0; noise_prod=0; n_multi=0; dif=0
for c,mem in enumerate(members):
    if len(mem)<2: continue
    n_multi+=1
    keys,T=skqd_run._class_table(Lx,c)
    pr=np.abs(T@psi[mem])**2
    amp={}
    for b in mem:
        k,a=codec.encode(int(b))
        for kk,aa in zip(k,a): amp[int(kk)]=amp.get(int(kk),0)+psi[b]*aa
    pr2=np.array([abs(amp[int(s)])**2 for s in keys])
    tot+=len(keys)
    zero_prod+=np.sum(pr==0); noise_prod+=np.sum((pr>0)&(pr<1e-28)); 
    dif+=np.sum((pr==0)!=(pr2==0))
print("classes with >1 label:",n_multi,"strings:",tot,"pr==0:",zero_prod,"0<pr<1e-28 (rounding noise):",noise_prod,"entries where exact-zero status differs between the two summations:",dif)
