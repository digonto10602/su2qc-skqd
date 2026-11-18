import pickle, sys, time, glob
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
src={}
for f in ['off_a.pkl']: src.update(pickle.load(open(f,'rb')))
blocks=[]
for key,(sig,res) in src.items():
    for cost,desc in res[:40]:
        b=desc[3:12]
        if b not in blocks: blocks.append(b)
print(len(blocks),'blocks',flush=True)
out={}
tag=sys.argv[1]
for key in sys.argv[2:]:
    d=D[key]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    t0=time.time(); res=[]
    inter=any(c.ends[E]['ang'] is not None for E in 'xy')
    for pe in 'xy':
        for fm in c.mode_options(pe):
            for b in blocks:
                desc=(pe,fm,0)+b
                r=c.evaluate(desc,maxs=1)
                if r is None: continue
                res.append((r[0],desc))
    res.sort()
    # refine top 6 with fs / cshift and maxs=2
    fin=[]
    bases=[]
    for cost,desc in res:
        if desc not in bases: bases.append(desc)
        if len(bases)>=6: break
    for b in bases:
        for fs in range(4):
            for csh in ((0,1,-1) if inter else (0,)):
                desc=b[:2]+(csh,)+b[3:12]+(fs,)
                r=c.evaluate(desc,maxs=2)
                if r is not None: fin.append((r[0],desc))
    fin.sort()
    out[key]=(c.signature(),fin[:20])
    print(key,c.signature(),'stage1',res[0][0] if res else None,'final',fin[0] if fin else None,round(time.time()-t0,1),flush=True)
    pickle.dump(out,open('off3_'+tag+'.pkl','wb'))
