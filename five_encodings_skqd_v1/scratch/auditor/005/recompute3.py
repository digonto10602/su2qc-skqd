import json, glob, os, collections
import numpy as np
R='results'
recs=[]
for f in sorted(glob.glob(f'{R}/skqd/*_g*.json')):
    recs+=json.load(open(f))['records']
print('records', len(recs))
key=lambda r:(r['name'],r['Lx'],r['g2'],r['twoB'],r['shots'],r['seed'])
by={key(r):r for r in recs}
print('unique', len(by))
encs=['twelve','spinnet','lsh']; shots=sorted({r['shots'] for r in recs}); seeds=sorted({r['seed'] for r in recs})
cells=sorted({(r['Lx'],r['g2'],r['twoB']) for r in recs})
# rejected
print('rejected total', sum(sum(r['rejected'].values()) for r in recs), 'variational_ok', sum(r['variational_ok'] for r in recs))
print('kato_temple key present in records (raw):', sum('kato_temple' in r for r in recs))
# spinnet == lsh
eq=sum(by[('spinnet',)+k[1:]]['indices_sha256']==by[('lsh',)+k[1:]]['indices_sha256'] for k in by if k[0]=='spinnet')
print('spinnet==lsh', eq, 'of', sum(1 for k in by if k[0]=='spinnet'))
eq2=sum(len({by[(e,)+k[1:]]['indices_sha256'] for e in encs})==1 for k in by if k[0]=='spinnet' and k[1]==2)
print('2x2 all equal', eq2)
# shots needed
print('== shots needed (max over seeds <= thr)')
nc={}
for c in cells:
    for e in encs:
        for thr in (1e-2,1e-3):
            sn=None
            for s in shots:
                mx=max(by[(e,)+c+(s,sd)]['error'] for sd in seeds)
                if mx<=thr: sn=s; break
            nc[(e,c,thr)]=sn
for c in cells:
    for thr in (1e-2,1e-3):
        vals=[nc[(e,c,thr)] for e in encs]
        ncirc=by[('twelve',)+c+(10,seeds[0])]['n_circuits']
        print(c, thr, vals, 'circuits', ncirc)
# twelve vs spinnet means
lo=hi=0; larger=0; npairs=0; ratios=[]
for c in cells:
    if c[0]==2: continue
    for s in shots:
        et=np.mean([by[('twelve',)+c+(s,sd)]['error'] for sd in seeds]); es=np.mean([by[('spinnet',)+c+(s,sd)]['error'] for sd in seeds])
        zt=np.mean([by[('twelve',)+c+(s,sd)]['size'] for sd in seeds]); zs=np.mean([by[('spinnet',)+c+(s,sd)]['size'] for sd in seeds])
        npairs+=1; larger+= zt>zs
        if et>1e-12 and es>1e-12:
            if et<es: lo+=1
            elif et>es: hi+=1; print('twelve higher at', c, s, et, es)
            ratios.append(et/es)
print('pairs', npairs, 'lower', lo, 'higher', hi, 'larger size', larger, 'ratio range', min(ratios), max(ratios))
# paired per-record comparison
pl=pg=pe=0
for k,r in by.items():
    if k[0]!='twelve' or k[1]==2: continue
    rs=by[('spinnet',)+k[1:]]
    if r['ER']<rs['ER']-1e-12: pl+=1
    elif r['ER']>rs['ER']+1e-12: pg+=1
    else: pe+=1
print('per-record twelve ER < spinnet', pl, '>', pg, '=', pe)
# certificates
print('== certificates')
for c in cells:
    for e in encs:
        rr=[by[(e,)+c+(s,sd)] for s in shots for sd in seeds]
        gh=[r for r in rr if r['gap_assumption_holds']]
        wc=sum(r['weinstein_contains_E0'] for r in gh)
        kt=[r for r in rr if r['kato_temple_exact_E1'] not in (None,[]) ]
        ktc=sum(1 for r in kt if r['kato_temple_exact_E1'][0]<=r['E0']+1e-12 and r['E0']<=r['kato_temple_exact_E1'][1]+1e-12)
        top=[r for r in rr if r['shots']==shots[-1] and r['gap_assumption_holds']]
        w=max([r['rH'] for r in top]) if top else None
        print(c,e,len(rr),sum(r['variational_ok'] for r in rr),len(gh),wc,len(kt),ktc,len(top),w)
empt=sum(1 for r in recs if r['kato_temple_exact_E1'] in (None,[]))
print('KT exact empty', empt, ' of which ER>=E1:', sum(1 for r in recs if r['kato_temple_exact_E1'] in (None,[]) and r['ER']>=r['E1']))
print('ER>=E1 total', sum(r['ER']>=r['E1'] for r in recs))
# weinstein contains E0 when gap fails? 
print('gap fails but weinstein_contains_E0 true', sum(1 for r in recs if not r['gap_assumption_holds'] and r['weinstein_contains_E0']))
# ratio rH/error at top shots with gap holds
print('== ratios at 1e5')
for Lx in (2,3,4):
    rr=[r for r in recs if r['Lx']==Lx and r['shots']==shots[-1] and r['gap_assumption_holds']]
    fl=[r for r in rr if r['error']<1e-12]
    q=[r['rH']/r['error'] for r in rr if r['error']>=1e-12]
    print(Lx, 'n', len(rr), 'floor', len(fl), 'ratio', (min(q),max(q)) if q else None, 'rH range', min(r['rH'] for r in rr), max(r['rH'] for r in rr))
print('min raw error', min(r['error'] for r in recs))
# fall factor 2x4 1e4 -> 1e5
fs=[]
for c in cells:
    if c[0]!=4: continue
    for e in encs:
        a=np.mean([by[(e,)+c+(10000,sd)]['error'] for sd in seeds]); b=np.mean([by[(e,)+c+(100000,sd)]['error'] for sd in seeds]); fs.append(a/b)
print('2x4 fall factor', min(fs), max(fs))
# 2x4 B=1 gap holds
print('2x4 B1 gap holds', sum(r['gap_assumption_holds'] for r in recs if r['Lx']==4 and r['twoB']==2), 'of', sum(1 for r in recs if r['Lx']==4 and r['twoB']==2))
# spot T7b
for k in [('twelve',4,2.0,2,100000),('spinnet',4,2.0,2,100000),('twelve',3,4.0,0,100)]:
    rr=[by[k+(sd,)] for sd in seeds]
    print(k, 'err mean %.3e min %.3e max %.3e' % (np.mean([r['error'] for r in rr]),min(r['error'] for r in rr),max(r['error'] for r in rr)),
          'size', np.mean([r['size'] for r in rr]), 'cw %.6f min %.6f' % (np.mean([r['captured_weight'] for r in rr]),min(r['captured_weight'] for r in rr)),
          'recall', np.mean([r['recall'] for r in rr]), 'fp max', max(r['false_positives'] for r in rr), 'supp', rr[0]['exact_support_size'], 'tot', rr[0]['shots_total'])
