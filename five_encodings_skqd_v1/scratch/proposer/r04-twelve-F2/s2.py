from solveW import *
from snf import syndrome_map, syn
import time, collections
tr0,ph0=run_classical(OLD, st)
def eq_rows():
    R=[]; const=[]; acol=[]
    for c in weak:
        cen=[i for i in c if np.sum(abs(h[i,c])>1e-12)==2][0]; lv=[i for i in c if i!=cen]
        for l in lv:
            r=np.zeros(80,dtype=np.int64); r[cen]+=1; r[l]-=1; R.append(r); const.append(sgn8(cen,l)); acol.append([-1,0,0])
    cen=[i for i in strong if np.sum(abs(h[i,strong])>1e-12)==4]; mids=[i for i in strong if i not in cen]
    for grp,col in ((cen,1),(mids,2)):
        for i in grp:
            r=np.zeros(80,dtype=np.int64); r[i]=1; R.append(r); const.append(-ph0[i]); a=[0,0,0]; a[col]=-1; acol.append(a)
    return np.array(R),np.array(const),np.array(acol)
R,const,acol=eq_rows()
def setup(ops, even=True, wires=range(9)):
    traj,ph=run_classical(ops,st)
    vp=[(t,w) for t in range(len(ops)+1) for w in wires]
    mul=2 if even else 1
    Fv=np.zeros((80,len(vp)),dtype=np.int64)
    for j,(t,w) in enumerate(vp): Fv[:,j]=mul*((traj[t]>>w)&1)
    Amat=np.concatenate([(R@Fv)%8,acol],1)%8
    L,mods=syndrome_map(Amat)
    target=(-(R@ph+const))%8
    return traj,L,mods,syn(L,mods,target)
def extras_list(traj, nops, kinds=('cz','cs','csdg')):
    out=[]
    for pos in range(nops+1):
        b=traj[pos]
        for a,c in itertools.combinations(range(9),2):
            prod=((b>>a)&1)*((b>>c)&1)
            for kd,v in (('cz',4),('cs',2),('csdg',6)):
                if kd in kinds: out.append(((kd,a,c),pos,(v*prod)%8))
    return out
if __name__=='__main__':
    base=TAUp+FLAGS; ops=base+WCORE
    for even in [True, False]:
        traj,L,mods,tsyn=setup(ops,even)
        print('even',even,'target zero?', all(v==0 for v in tsyn))
        ex=extras_list(traj,len(ops))
        S=collections.defaultdict(list)
        for g,pos,vec in ex:
            S[syn(L,mods,(R@vec)%8)].append((g,pos))
        if tsyn in S: print('single', S[tsyn][:5])
        cnt=0; sols=[]
        keys=list(S.keys())
        for k1 in keys:
            need=tuple((np.array(tsyn)-np.array(k1))%mods)
            if need in S:
                sols.append((S[k1][0],S[need][0])); cnt+=1
        print('pairs (syndrome classes)',cnt, sols[:10])
