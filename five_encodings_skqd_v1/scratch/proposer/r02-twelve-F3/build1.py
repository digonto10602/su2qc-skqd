exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/tool.py').read())
X0,X1,Y0,Y1,MP,M,J=range(7)
# tau frame: x1<-t2, x0<-t3, y0<-t1^t2, y1<-u
TAU=[('cx',X0,X1),('cx',J,X1),            # x1 = x0^x1^j = t2
     ('cx',Y0,X0),('cx',M,X0),('cx',MP,X0),# x0 = x0^y0^m^mp = t3
     ('cx',Y1,Y0),('cx',J,Y0),            # y0 = y0^y1^j = t1^t2
     ('cx',MP,Y1)]                         # y1 = u
T3,T2,T12,U=X0,X1,Y0,Y1
def ccx(a,b,t,pa=1,pb=1): return ('ccx',a,pa,b,pb,t)
chains=[]
idx={int(s):i for i,s in enumerate(S)}
for i,s in enumerate(S):
    if not (s>>J)&1:
        nb=[int(S[k]) for k in range(80) if abs(H[i,k])>1e-12]
        if nb: chains.append((int(s),nb))
def run(gates,c):
    v={c:1.0}
    for g in gates: v=apply_gate(v,g)
    assert len(v)==1
    return list(v)[0]
def offsets(gates):
    out=[]
    for c,nb in chains:
        if len(nb)!=2: continue
        cc=run(gates,c); a=run(gates,nb[0]); b=run(gates,nb[1])
        out.append((c,cc,cc^a,cc^b))
    return out
def uniform(gates):
    o=offsets(gates)
    sets=set(frozenset((x[2],x[3])) for x in o)
    return sets
if __name__=='__main__':
    ALIGN=[('cx',U,M),ccx(T2,M,U),('cx',U,M),('cx',MP,M),ccx(T12,M,MP)]
    for c,cc,oa,ob in offsets(TAU+ALIGN):
        print(format(c,'07b'),'->',format(cc,'07b'),'offs',format(oa,'07b'),format(ob,'07b'), 'W',format(oa^ob,'07b'))
