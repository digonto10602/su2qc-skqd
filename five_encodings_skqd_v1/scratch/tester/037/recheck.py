import json,glob,collections,math
# R1
mn=collections.defaultdict(lambda:(9,None)); 
for f in sorted(glob.glob('results/decoder/*_2x*.json')):
    if 'nosector' in f: continue
    d=json.load(open(f)); e=d['encoding']
    for s,v in d['sectors'].items():
        mn[e]=min(mn[e],(v['detected_fraction'],f.split('/')[-1]+':'+s)) if mn[e][1] else (v['detected_fraction'],f.split('/')[-1]+':'+s)
    nq=d['sectors']['B=0']['n_qubits'] if 'n_qubits' in d['sectors']['B=0'] else None
    print(e,d['lattice'],'nq',nq,[round(v['detected_fraction'],6) for v in d['sectors'].values()],[v['mode'] for v in d['sectors'].values()])
print('min sector-known detected fraction:',dict(mn))
# R2
d=json.load(open('results/decoder/twelve_2x4.json'))
for s,v in d['sectors'].items(): print('R2',s,v['mode'],v['strings_tested'],v['flips'],v['detected'],v['detected_fraction_stderr'],'bound',3/v['strings_tested'])
# also other twelve/other sampled files?
print([ (f.split('/')[-1],[v['mode'] for v in json.load(open(f))['sectors'].values()]) for f in glob.glob('results/decoder/*.json') if 'sampled' in open(f).read()])
# R4
cnt={}
for f in sorted(glob.glob('results/skqd/*_2x*_g*.json')):
    d=json.load(open(f)); Lx=d['job']['Lx']
    c=cnt.setdefault(Lx,{'gap':0,'floor_lt':0,'floor_le':0,'ratios':[]})
    for r in d['records']:
        if r['shots']==100000 and r['gap_assumption_holds']:
            c['gap']+=1; c['floor_lt']+= r['error']<1e-12; c['floor_le']+= r['error']<=1e-12
            if r['error']>=1e-12: c['ratios'].append(r['rH']/r['error'])
for Lx,c in sorted(cnt.items()):
    rs=c.pop('ratios'); print('R4 Lx',Lx,c,len(rs),min(rs) if rs else None,max(rs) if rs else None)
# any gap-holding 1e5 record with error in (0, 1e-12] but >0 ? list errors near floor
import itertools
near=[r['error'] for f in glob.glob('results/skqd/*_2x*_g*.json') for r in json.load(open(f))['records'] if r['shots']==100000 and r['gap_assumption_holds'] and abs(r['error'])<1e-9]
print('near-floor errors (abs<1e-9): n',len(near),'max',max(near),'min',min(near))
