from wb import *
c=ctx(1); S=np.asarray(c.states); H=np.asarray(c.h)
Hf=np.zeros((128,128),complex); Hf[np.ix_(S,S)]=H
for a in S:
    if (a>>6)&1: continue
    js=np.where(np.abs(Hf[a])>1e-9)[0]
    if len(js)==0: print('j0 isolated', bs(a)); continue
    print('centre',bs(a),'->',[(bs(j),round(Hf[a,j].real*2*np.sqrt(2),3)) for j in js])
for a in S:
    if (a>>6)&1 and len(np.where(np.abs(Hf[a])>1e-9)[0])>1:
        js=np.where(np.abs(Hf[a])>1e-9)[0]
        print('j1/2 multi',bs(a),[ (bs(j),round(Hf[a,j].real,3)) for j in js])
