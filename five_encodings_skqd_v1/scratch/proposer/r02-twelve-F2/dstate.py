from frame import *
Ta=[("cx",M,MP),("x",X1),("ccx",X1,MP,M),("x",X1)]
Tb=[("cx",M,X0),("ccx",QJ,X0,M),("cx",M,X0)]
Tc=[("cx",X1,Y1),("x",Y1),("cx",MP,M),("ccx",Y1,M,MP),("cx",MP,M),("x",Y1),("cx",X1,Y1)]
Td=[("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
off=[("cx",A1,X0)]
def show(W,name):
    Ds=set(); Es=[]
    for (ci,l1,l2,a1,a2) in chains:
        xc,_=run(PRE+W,int(S[ci])); x1,_=run(PRE+W,int(S[l1])); x2,_=run(PRE+W,int(S[l2]))
        Ds.add(x1^x2); Es.append(tuple(sorted((xc^x1,xc^x2))))
    print(name,"D:",[format(d,'07b')[::-1] for d in Ds],"E distinct pairs:",len(set(Es)))
for name,W in [("pre",[]),("off+Ta",off+Ta),("off+Ta+Tc",off+Ta+Tc),("off+Ta+Tb",off+Ta+Tb),("off+Ta+Tb+Tc",off+Ta+Tb+Tc),("all",off+Ta+Tb+Tc+Td)]:
    show(W,name)
