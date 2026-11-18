import t4
from t4 import *
orig=t4.core_ops
def mk(swap1,swap2,zf):
    def core(info,d,zfix):
        ops=orig(info,d,False)
        out=[]
        mi=0
        for o in ops:
            if o[0]=='marg':
                sw = swap1 if mi==0 else swap2; mi+=1
                if sw: o=('marg',o[2],o[1],o[3])
            if o[0]=='ch' and zf: out.append(('z',info['vy']))
            out.append(o)
        return out
    return core
for key in ['2x2-hop0','2x2-hop1','2x3-hop0','2x3-hop4','2x4-hop3','2x4-hop5']:
    res=[]
    for s1 in (0,1):
        for s2 in (0,1):
            for zf in (0,1):
                t4.core_ops=mk(s1,s2,zf)
                info,core,F,Hp,occ,ms=analyse(key,False)
                dg=max(abs(Hp[i,i]) for i in range(len(Hp)))
                ok = list(ms)==[1<<info['L']] and dg<1e-9
                if ok: res.append((s1,s2,zf))
    print(key,res)
