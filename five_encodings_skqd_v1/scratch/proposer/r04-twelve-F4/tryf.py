import sys, importlib.util, math
sys.path.insert(0,'.')
from pfix import *
from depth import depth_of
import itertools
cs=ctxs('full',0.37)+ctxs('full',-0.91)
def load():
    spec=importlib.util.spec_from_file_location('pf','p004f.py'); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P); return P
for cz1,cz2,low in itertools.product([("cz",1,6),("cz",6,1)],[("cz",2,6),("cz",6,2)],[False,True]):
    P=load(); P.CZ1=cz1; P.CZ2=cz2; P.LOWER_SMUX=low
    P.WFRAME=[cz1 if g==("cz",1,6) else g for g in P.WFRAME]
    raw=lambda c: P._raw(float(c.theta),math.atan2(c.eta.imag,c.eta.real),7)
    ops=raw(cs[0]); 
    nL=2+len(P.TAU)+len(P._rccx(1,3,7,1,1))+len(P.WFRAME); nR=len(ops)-nL
    sol=solve(raw,8,cs,range(0,nL+1),range(nR,len(ops)+1),range(8),verbose=False)
    if sol is None: print(cz1,cz2,low,'NO'); continue
    slots=[(p,w,k) for _,p,w,k in sol]
    # write temp program with these settings
    src=open('p004f.py').read()
    src=src.replace('CZ1 = ("cz", 1, 6)','CZ1 = %r'%(cz1,)).replace('CZ2 = ("cz", Y0, QJ)','CZ2 = %r'%(cz2,)).replace('LOWER_SMUX = False','LOWER_SMUX = %r'%low)
    import re
    src=re.sub(r'SLOTS = \[.*?\]\n','SLOTS = %r\n'%slots,src,flags=re.S)
    fn='p004g_%d%d%d.py'%(cz1[1]==6,cz2[1]==6,low)
    open(fn,'w').write(src)
    print(cz1,cz2,low,'depth',depth_of(fn),fn,flush=True)
