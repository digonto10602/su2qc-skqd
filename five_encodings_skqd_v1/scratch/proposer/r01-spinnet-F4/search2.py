exec(open('search1.py').read().split('# BFS over')[0])
C=int(sys.argv[2])
start=(0,0,[],np.eye(16))
best={}
frontier=[start]; seen={(key(np.eye(16)),0):0}
res=[]
t0=time.time()
while frontier:
    nf=[]
    for cost,nr,seq,F in frontier:
        opts=[(gc,gn,G,0) for gc,gn,G in gates]+([(rc,rn,R,1) for rc,rn,R in rots] if nr==0 else [])
        for gc,gn,G,isr in opts:
            c2=cost+gc
            if c2>C: continue
            F2=G@F; k=(key(F2),nr+isr)
            if k in seen and seen[k]<=c2: continue
            seen[k]=c2
            item=(c2,nr+isr,seq+[gn],F2); nf.append(item)
            if nr+isr==1:
                ms=aligned(F2)
                if len(ms)==1:
                    m=next(iter(ms))
                    if m&(m-1)==0: res.append((c2,seq+[gn],m))
    frontier=nf
print("seen",len(seen),"time",time.time()-t0)
res.sort()
for r in res[:40]: print(r)
print(len(res))
