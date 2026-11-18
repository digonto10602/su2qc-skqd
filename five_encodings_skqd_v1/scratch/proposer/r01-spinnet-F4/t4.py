from pipe import *
import sys
exec(open('t3.py').read().split('key=sys.argv[1]')[0].split('from pipe import *')[1])
def core_ops(info, d, zfix):
    L,vx,vy,xo,yo,gx,gy=info['L'],info['vx'],info['vy'],info['xo'],info['yo'],info['gx'],info['gy']
    ops=[]
    for side,v,g in (('x',vx,gx),('y',vy,gy)):
        if g is not None:
            a=clebsch_angle(d,side); assert len(a)==1; a=a.pop()
            if abs(a)>1e-9: ops.append(('ucry',v,(L,g),{(1,1):a}))
    Pw=yo[-1]
    for w in xo+yo[:-1]: ops.append(('cx',w,Pw))
    for w in xo: ops.append(('cx',w,L))
    sx=L
    ops.append(('marg',vx,Pw,sx))
    ops.append(('cx',vy,vx))
    if zfix: ops.append(('z',vy))
    ops.append(('ch',vx,vy))
    ops+= [('x',Pw),('marg',sx,Pw,vx),('x',Pw)]
    return ops
def analyse(key, zfix):
    d=D[key]; info=frame_gates(d)
    core=core_ops(info,d,zfix)
    F=Operator(build_F(info,core)).data
    H,st=fullH(d,info['nq'])
    Hp=F@H@F.conj().T
    occ=set()
    for s in st:
        for i in np.where(np.abs(F[:,s])>1e-9)[0]: occ.add(int(i))
    ms={}
    for i in occ:
        for j in occ:
            if i<j and abs(Hp[i,j])>1e-9: ms[i^j]=ms.get(i^j,0)+1
    return info,core,F,Hp,sorted(occ),ms
if __name__=="__main__":
    for key in D:
        for z in (False,True):
            info,core,F,Hp,occ,ms=analyse(key,z)
            ok = list(ms)==[1<<info['L']]
            if ok: break
        print(key, 'zfix',z, 'ok',ok, {bin(m):c for m,c in ms.items()})
