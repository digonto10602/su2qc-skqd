from gen import *
from g2 import tail, mux_best
base=D.P_ops(('ccx',)*5,(0,)*5)
ti=[i for i,o in enumerate(base) if o[0]=='tof']
variants=[]
for i in ti:
    _,c1,p1,c2,p2,t,kd=base[i]
    variants.append((f'drop{i}',[o for j,o in enumerate(base) if j!=i]))
    for (c,p),name in (((c1,p1),'c1'),((c2,p2),'c2')):
        rep=[('cx',c,t)] if p else [('cx',c,t)]  # polarity 0 -> cx plus x on target (x is free; emulate with cx then not)
        ops=list(base); ops[i]=('cx',c,t)
        variants.append((f'cx{i}{name}',ops))
for name,ops in variants:
    sols=solve_frame_all(ops,tail)
    if not sols: print(name,'infeasible'); continue
    for ph,f in sols[:4]:
        print(name,f,mux_best(ops,ph,maxw=7),flush=True)
