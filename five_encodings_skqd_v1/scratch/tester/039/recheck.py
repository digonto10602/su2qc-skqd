import json,glob,collections,math
c=json.load(open('results/models/ks_references.json'))['cells']
print('== gaps E1-E0')
gap={}
for k,v in c.items():
    gap[k]=v['energies'][1]-v['energies'][0]
    print(k,'%.4e'%gap[k],'dt %.4f'%v['dt'])
b0=[g for k,g in gap.items() if k.endswith('2B=0')]; b1=[g for k,g in gap.items() if k.endswith('2B=2')]
print('every B=1 gap < every B=0 gap:',max(b1)<min(b0),'max B1 %.3e min B0 %.3e'%(max(b1),min(b0)))
dts=[v['dt'] for v in c.values()]; print('dt range',min(dts),max(dts))
# skqd records
rec=[];files=sorted(glob.glob('results/skqd/*_2x*_g*.json'))
for f in files:
    d=json.load(open(f))
    for r in d['records']: r['_enc']=d['job']['encoding']; rec.append(r)
print('records',len(rec))
# smallest rH in 2x4 B=1 cells
for g2 in (4.0,2.0):
    rs=[r['rH'] for r in rec if r['Lx']==4 and r['twoB']==2 and r['g2']==g2]
    print('2x4 B=1 g2',g2,len(rs),'min rH %.3e'%min(rs), 'gap holds',sum(1 for r in rec if r['Lx']==4 and r['twoB']==2 and r['g2']==g2 and r['gap_assumption_holds']))
# empty kato exact
cell=collections.Counter()
for r in rec:
    if r['kato_temple_exact_E1'] is None: cell[(r['Lx'],r['g2'],r['twoB'])]+=1
print('empty KT exact',sum(cell.values()),dict(cell))
print('ER>=E1 in all those:',all(r['ER']>=r['E1'] for r in rec if r['kato_temple_exact_E1'] is None), 'and conversely ER<E1 => available:',all(r['kato_temple_exact_E1'] is not None for r in rec if r['ER']<r['E1']))
# routes
rt=collections.defaultdict(list)
for r in rec: rt[r['route']].append(r['size'])
print({k:(len(v),min(v),max(v)) for k,v in rt.items()})
# shots rejected
tot=sum(r['shots_total'] for r in rec); rej=sum(sum(r['rejected'].values()) for r in rec); acc=sum(r['accepted'] for r in rec)
print('shots_total',tot,'accepted',acc,'rejected',rej, 'acc+rej==total per record:',all(r['accepted']+sum(r['rejected'].values())==r['shots_total'] for r in rec))
print('n_circuits*shots==shots_total:',all(r['n_circuits']*r['shots']==r['shots_total'] for r in rec))
print('circuits/4 per (Lx,twoB):',{(Lx,tb):sorted({r['n_circuits']//4 for r in rec if r['Lx']==Lx and r['twoB']==tb}) for Lx in (2,3,4) for tb in (0,2)})
# twelve vs unit paired
by={}
for r in rec: by[(r['_enc'],r['Lx'],r['g2'],r['twoB'],r['shots'],r['seed'])]=r
lo=hi=eq=0;n=0
for k,r in by.items():
    if k[0]!='twelve' or k[1]==2: continue
    s=by[('spinnet',)+k[1:]]; n+=1
    tol=1e-12*max(1,abs(r['E0']))
    dlt=r['ER']-s['ER']
    if abs(dlt)<=tol: eq+=1
    elif dlt<0: lo+=1
    else: hi+=1
print('paired',n,'lower',lo,'higher',hi,'equal',eq)
# mean error ratios and size ratios per (cell,shots)
ratios=[];sz=[]
cellmean=collections.defaultdict(list)
for k,r in by.items(): cellmean[(k[0],)+k[1:5]].append(r)
for (e,Lx,g2,tb,sh),rs in cellmean.items():
    if e!='twelve' or Lx==2: continue
    ss=cellmean[('spinnet',Lx,g2,tb,sh)]
    et=sum(x['error'] for x in rs)/5; es=sum(x['error'] for x in ss)/5
    sz.append(sum(x['size'] for x in rs)/sum(x['size'] for x in ss))
    if et>1e-12 and es>1e-12: ratios.append(et/es)
print('pairs',len(sz),'size larger %.2f%% .. %.2f%%'%((min(sz)-1)*100,(max(sz)-1)*100),'| ratio pairs',len(ratios),'%.4f..%.4f'%(min(ratios),max(ratios)))
