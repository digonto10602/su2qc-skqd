from t4 import *
import t4
def core2(info,d,fix):
    ops=t4.core_ops(info,d,False)
    i=[k for k,o in enumerate(ops) if o[0]=='ch'][0]
    return ops[:i]+fix(info)+ops[i:]
fixes={'none':lambda I:[], 'zvy':lambda I:[('z',I['vy'])], 'zvx':lambda I:[('z',I['vx'])], 'zboth':lambda I:[('z',I['vy']),('z',I['vx'])],
 'zL':lambda I:[('z',I['L'])],'zP':lambda I:[('z',I['yo'][-1])]}
key='2x2-hop0'; d=D[key]; info=frame_gates(d)
for nm,f in fixes.items():
    core=core2(info,d,f)
    F=Operator(build_F(info,core)).data
    H,st=fullH(d,info['nq']); Hp=F@H@F.conj().T
    occ=set()
    for s in st:
        for i in np.where(np.abs(F[:,s])>1e-9)[0]: occ.add(int(i))
    ms={}
    for i in occ:
        for j in occ:
            if i<j and abs(Hp[i,j])>1e-9: ms[i^j]=ms.get(i^j,0)+1
    print(nm, ms)
