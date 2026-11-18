import sys, importlib.util, math, re, itertools
sys.path.insert(0,'.')
from pfix import *
from depth import depth_of
cs=ctxs('full',0.37)+ctxs('full',-0.91)
spec=importlib.util.spec_from_file_location('pf','p004h.py'); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
for cz2 in [("cz",2,6),("cz",6,2)]:
    P.CZ2=cz2; P.LOWER_SMUX=True
    raw=lambda c: P._raw(float(c.theta),math.atan2(c.eta.imag,c.eta.real),7)
    ops=raw(cs[0]); nL=2+len(P.TAU)+len(P._rccx(1,3,7,1,1))+len(P.WFRAME); nR=len(ops)-nL
    sol=solve(raw,8,cs,range(0,nL+1),range(nR,len(ops)+1),range(8),verbose=False)
    slots=[(p,w,k) for _,p,w,k in sol]
    src=open('p004h.py').read().replace('CZ2 = ("cz", Y0, QJ)','CZ2 = %r'%(cz2,)).replace('LOWER_SMUX = False','LOWER_SMUX = True')
    src=re.sub(r'SLOTS = \[.*?\]\n','SLOTS = %r\n'%slots,src,flags=re.S)
    fn='p004i_%d.py'%(cz2[1]==6); open(fn,'w').write(src)
    # exactness check via sim
    spec=importlib.util.spec_from_file_location('q',fn); Q=importlib.util.module_from_spec(spec); spec.loader.exec_module(Q)
    errs=[check(Q._ops(float(c.theta),math.atan2(c.eta.imag,c.eta.real),7),8,c)[0] for c in ctxs('full',1.7)]
    print(cz2,'depth',depth_of(fn),'err',max(errs),fn,flush=True)
