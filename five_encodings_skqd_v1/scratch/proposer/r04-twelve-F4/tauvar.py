import itertools, pickle
X0,X1,Y0,Y1,MP,M,QJ=range(7)
TAU=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
def app(rows,c,t):
    r=list(rows); r[t]^=r[c]; return tuple(r)
I=tuple(1<<k for k in range(7))
T=I
for _,c,t in TAU: T=app(T,c,t)
moves=[(c,t) for c in range(7) for t in range(7) if c!=t]
dist={T:0}; fr=[T]
for d in range(1,5):
    nf=[]
    for s in fr:
        for c,t in moves:
            n=app(s,c,t)
            if n not in dist: dist[n]=d; nf.append(n)
    fr=nf
print('bwd states',len(dist))
sols=[]
def dfs(s,path,d):
    r=7-d
    if r<=4:
        if dist.get(s,99)>r: return
    if d==7:
        if s==T: sols.append(list(path))
        return
    for c,t in moves:
        path.append((c,t)); dfs(app(s,c,t),path,d+1); path.pop()
dfs(I,[],0)
print('solutions',len(sols))
pickle.dump(sols,open('tausols.pkl','wb'))
useful=0
for p in sols:
    s=I; fs=set()
    for c,t in p:
        s=app(s,c,t); fs.add(s[t])
    if 0b11 in fs: useful+=1
print('with x0^x1:',useful)
