import numpy as np, math, cmath, importlib.util
from scipy.linalg import expm
from sim import apply, load
def cxcount(ops):
    c={'cx':1,'cz':1,'ch':1,'rccx':3,'ccx':6,'ccz':6,'cp':2,'swap':3,'crx':2,'crz':2}
    return sum(c.get(o[0],0) for o in ops)
def check(ops_fn, n=9, keys=('etai','etap1','etam1'), thetas=(0.37,-0.91), verbose=True):
    worst=0
    for key in keys:
        st,h,eta=load(key)
        phi=cmath.phase(eta)
        for th in thetas:
            ops=[('p',-phi,0),('p',-phi,1)]+ops_fn(th)+[('p',phi,0),('p',phi,1)]
            psi=np.zeros((2**n,len(st)),complex)
            for i,s in enumerate(st): psi[s,i]=1
            for o in ops: psi=apply(psi,o,n)
            U=psi[st,:]; T=expm(-1j*th*h)
            leak=abs(np.linalg.norm(psi)**2-np.linalg.norm(U)**2)
            ph=np.vdot(T.flatten(),U.flatten()); ph/=abs(ph)
            e=np.linalg.norm(U-ph*T,2)
            worst=max(worst,e,leak)
            if verbose: print(key,th,'err %.2e leak %.2e'%(e,leak))
    return worst
def load_prog(path):
    spec=importlib.util.spec_from_file_location('p',path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
if __name__=='__main__':
    m=load_prog('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F2/003-open-gray-mux.py')
    f=lambda th: m._ops(th,7,8)
    print('cx',cxcount(f(0.3)))
    print(check(f))
