"""Local exactness + cost check over all full-mode cases (scratch only)."""
import sys, importlib.util, time
from common import *
from qiskit.quantum_info import Operator
COST = {'cx':(1,0,0),'cz':(1,0,0),'ccx':(6,7,0),'ccz':(6,7,0),'ch':(1,2,0),'cp':(2,0,3),'crx':(2,0,2),'crz':(2,0,2),'rccx':(3,4,0),'swap':(3,0,0),'t':(0,1,0),'tdg':(0,1,0),'rz':(0,0,1),'p':(0,0,1)}
def load(path):
    spec=importlib.util.spec_from_file_location('prog',path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def expmh(h,theta):
    w,v=np.linalg.eigh(h); return (v*np.exp(-1j*theta*w))@v.conj().T
def check(prog, mode='full', thetas=(0.37,-0.91,1.7), only=None, verbose=True):
    m=load(prog); tot=[0,0,0]; worst=0
    for c in TASK.cases(mode):
        if only and c.key not in only: continue
        errs=[]; skel=None
        for th in thetas:
            ctx=c.context(th); b=m.build(ctx); qc=b.circuit(); nq=qc.num_qubits; n=ctx.n_data
            sk=[(ins.operation.name, tuple(qc.find_bit(q).index for q in ins.qubits)) for ins in qc.data if len(ins.qubits)>1]
            if skel is None: skel=sk
            elif sk!=skel: errs.append('SKELETON')
            U=Operator(qc).data
            st=[int(s) for s in ctx.states]
            cols=U[:,st]  # ancillas start at 0 -> index = s
            tgt=expmh(np.asarray(ctx.h),th)
            # projected onto code states with ancillas 0
            sub=cols[st,:]
            mask=np.ones(U.shape[0],bool); mask[st]=False; leak=np.linalg.norm(cols[mask])**2
            ph=np.vdot(tgt.ravel(),sub.ravel()); ph=ph/abs(ph)
            err=np.linalg.norm(sub-ph*tgt,2)
            errs.append(max(err, np.sqrt(abs(leak))))
            if th==thetas[0]:
                cnt={}
                for ins in qc.data:
                    nm=ins.operation.name; cnt[nm]=cnt.get(nm,0)+1
                cx=sum(COST.get(k,(0,0,0))[0]*v for k,v in cnt.items())
                rot=0
                for ins in qc.data:
                    if ins.operation.name in ('rz','p'):
                        a=float(ins.operation.params[0])/(np.pi/4)
                        if abs(a-round(a))>1e-9: rot+=1
                tfix=sum(COST.get(k,(0,0,0))[1]*v for k,v in cnt.items())
                key=(cx,rot,tfix,nq)
        e=max(e if isinstance(e,float) else 9 for e in errs)
        worst=max(worst,e)
        tot[0]+=key[0]; tot[1]+=key[1]; tot[2]+=key[2]
        if verbose: print(f"{c.key:10s} err {e:.2e} cx {key[0]:4d} rot {key[1]:3d} tfix {key[2]:3d} wires {key[3]} {'SKEL' if 'SKELETON' in errs else ''}")
    print('TOTAL cx', tot[0], 'rot', tot[1], 'tfix', tot[2], 'worst err %.2e'%worst)
if __name__=='__main__':
    only=sys.argv[3:] if len(sys.argv)>3 else None
    check(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else 'full', only=only)
