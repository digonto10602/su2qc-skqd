import pickle, time, sys, prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
k=sys.argv[1]
d=D[k]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
res=[]; t0=time.time()
for pe in 'xy':
  for fm in c.mode_options(pe):
    for gz in (0,1):
      for fs in range(4):
        for sub,perm in (((0,2),(0,2,1)),((0,2),(2,0,1)),((1,3),(0,2,1)),((),(0,))):
          desc=(pe,fm,0,gz,0,'y',0,0,'marg',0,sub,perm,fs)
          try: r=c.evaluate(desc,maxs=1)
          except Exception as e: r=None
          if r is None: continue
          res.append((r[0],desc))
res.sort(); print(k,'stage1',res[:5],round(time.time()-t0,1),flush=True)
fin=[]
seen=[]
for cost,desc in res:
    if desc in seen: continue
    seen.append(desc)
    if len(seen)>6: break
    r=c.evaluate(desc,maxs=2)
    if r: fin.append((r[0],desc))
fin.sort(); print(k,'final',fin[:4],round(time.time()-t0,1),flush=True)
