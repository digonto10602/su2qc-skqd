from sim import *
B=[cx(M,X0),cx(M,X1),cx(MP,Y0),cx(MP,Y1),cx(J,X0),cx(J,Y0),cx(X0,X1),cx(X0,Y0),cx(X0,Y1)]
def f2(c): return f"x0={c&1} px={(c>>1)&1} v0={(c>>2)&1} v1={(c>>3)&1} | mp={(c>>4)&1} m={(c>>5)&1} j={(c>>6)&1}"
S_,H=problem()
for c,nb in chains():
    cc=list(run(B,c))[0]
    print(f2(cc),' <- ', [ (f2(list(run(B,l))[0]), round(v.real*2*np.sqrt(2))) for l,v in nb])
