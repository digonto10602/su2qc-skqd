import json, random, math, re, itertools
R=random.Random(36)   # seed 36
rep=open('scratch/tester/036/out/five_encodings_report.md').read()
enc=['twelve','spinnet','lsh']; Ls=['2x2','2x3','2x4']
out=[]
# 1 T2
e=R.choice(enc); L=R.choice(Ls); sec=R.choice(['B=0','B=1'])
d=json.load(open(f'results/decoder/{e}_{L}.json'))['sectors'][sec]
dn=json.load(open(f'results/decoder/{e}_{L}_nosector.json'))
out.append(('T2',f'decoder/{e}_{L}.json sectors.{sec}', {k:d[k] for k in ['flips','detected','detected_fraction','random_acceptance','mode']}))
out.append(('T2-nosector-keys',f'decoder/{e}_{L}_nosector.json',list(dn)))
# 2 T4
var=R.choice(['general','compressed']); e2=R.choice(enc); L2=R.choice(Ls)
c=json.load(open(f'results/counts/{var}_{e2}_{L2}.json'))
s=c['steps'][0]
out.append(('T4',f'counts/{var}_{e2}_{L2}.json steps[0]',{'T_1e-6':s['T_1e-6'],'cz_whole_step_min/max':[s['cz_whole_step']['min'] if 'min' in s['cz_whole_step'] else None], 'n_circuits':s['n_circuits'],'logical_whole_step':s['logical_whole_step']}))
# 3 T6
var=R.choice(['compressed']); e3=R.choice(enc); L3=R.choice(Ls)
v=json.load(open(f'results/verify/compressed_{e3}_{L3}.json'))
out.append(('T6',f'verify/compressed_{e3}_{L3}.json terms[plaq*].error',[ (t['term'],t['error'],t['cx'],t.get('archive_id')) for t in v['terms'] if t['term'].startswith('plaq')]))
# 4,5 T7
for i in range(2):
    e4=R.choice(enc); L4=R.choice(Ls); g=R.choice(['g2','g4']); sec=R.choice([0,2]); sh=R.choice([100,10000,100000])
    d=json.load(open(f'results/skqd/{e4}_{L4}_{g}.json'))
    recs=[r for r in d['records'] if r['twoB']==sec and r['shots']==sh]
    out.append(('T7',f'skqd/{e4}_{L4}_{g}.json records twoB={sec} shots={sh}',{'n':len(recs),'mean_error':sum(r['error'] for r in recs)/len(recs),'mean_size':sum(r['size'] for r in recs)/len(recs),'ncirc':recs[0]['n_circuits'],'dim':recs[0]['dim'],'gap_true':sum(r['gap_assumption_holds'] for r in recs)}))
for o in out: print(o)
