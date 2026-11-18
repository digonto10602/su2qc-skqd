from tool import *
import importlib.util
spec = importlib.util.spec_from_file_location('p3','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/003-strong-in-weak-coords.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
A1,A2,A3=7,8,9
sub=lambda ops:[tuple({"A1":A1,"A2":A2,"A3":A3}.get(x,x) if isinstance(x,str) and x.startswith("A") else x for x in o) for o in ops]
flags=[("x",X1),("x",Y0),("rccx",X1,Y0,A1),("x",Y0),("x",Y1),("rccx",X1,Y1,A2),("x",X1),("x",Y1)]
pre=P.TAU+flags+[("rccx",A2,Y0,A3)]
wf=P._lower(sub(P.WFRAME))
for name,ops in [('after wf',pre+wf),('after G',pre+wf+P.GSTRONG)]:
    Mf=frame(ops,10); hp=Mf@H@Mf.conj().T
    occ=np.einsum('ik,ik->i',Mf,Mf.conj()).real
    print(name)
    for i in np.nonzero(occ>1e-9)[0]:
        if (i>>A3)&1:
            print('  ',bstr(i,10), 'x0 mp m qj=',(i>>0)&1,(i>>4)&1,(i>>5)&1,(i>>6)&1, round(occ[i],3))
    # strong pair
    w,v=np.linalg.eigh(hp)
    k=np.argmax(w); vec=v[:,k]; nz=np.nonzero(abs(vec)>1e-6)[0]
    print('  top eig',w[k],[(bstr(i,10),np.round(vec[i],3)) for i in nz])
