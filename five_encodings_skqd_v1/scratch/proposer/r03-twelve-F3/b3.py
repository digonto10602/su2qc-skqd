from sim import *
# wires in frame: 0=x0, 1=px, 2=v0, 3=v1, 4=mp, 5=m, 6=j
P=[cx(M,X0),cx(M,X1),cx(MP,Y0),cx(MP,Y1),cx(J,X0),cx(J,Y0),cx(X0,X1),cx(X0,Y0),cx(X0,Y1)]
PY=Y1  # we will compute py into wire 3? v1 -> v0^v1 ; keep v0
P+= [cx(Y0,Y1)]   # wire3 = v0^v1 = py
def f2(c): return f"x0={c&1} px={(c>>1)&1} v0={(c>>2)&1} py={(c>>3)&1} | mp={(c>>4)&1} m={(c>>5)&1} j={(c>>6)&1}"
HS=[('h',M,[(J,1),(X1,0)]), ('h',MP,[(J,1),(Y1,0)])]
# H on x0 when px=j and py=j: use temp cx(j,px), cx(j,py)
HS+=[cx(J,X1),cx(J,Y1),('h',X0,[(X1,0),(Y1,0)]),cx(J,X1),cx(J,Y1)]
G=P+HS
for cvec,bvec,nrm in brights():
    c=list(cvec)[0]
    cc=apply_vec(G,cvec); bb=apply_vec(G,bvec)
    print(round(nrm,3), ' C:', '; '.join(f2(k)+f" {a.real:+.2f}" for k,a in cc.items()), '  B:', '; '.join(f2(k)+f" {a.real:+.2f}" for k,a in bb.items()))
