import json, subprocess, glob, os, collections, math
R='five_encodings_skqd_v1/results/verify/'
root='/home/digimonk/Projects/su2qc-skqd'
os.chdir(root)
def old(f): return json.loads(subprocess.check_output(['git','show','fenc-milestone-6:'+R+f]))
proto={}
for fn in ('proto_patterns_2x2_2x3.json','proto_patterns_2x4.json'):
    for r in json.load(open(f'five_encodings_skqd_v1/scratch/planner/p004/{fn}')):
        proto[(r['enc'],r['Lx'],r['term'])]=r
files=sorted(os.path.basename(f) for f in glob.glob(root+'/'+R+'*.json'))
out={'files':len(files),'problems':[],'grown':[],'per_file':{},'added':collections.defaultdict(lambda:[0,0]),'rows_total':0}
commits=set(); dirty=set()
for f in files:
    n=json.load(open(R+f)); o=old(f)
    P=n['provenance']; commits.add(P['git_commit']); dirty.add(P['git_dirty_study'])
    def prob(s): out['problems'].append(f'{f}: {s}')
    if n['summary']['status']!='PASS': prob('status')
    if P['git_dirty_study'] is not False: prob('dirty')
    if P['provenance_errors']: prob('provenance_errors '+str(P['provenance_errors']))
    cov=P['parameters'].get('cover','')
    if not cov.startswith('pattern-complete'): prob('cover '+cov)
    for k in ('encoding','Lx','variant'):
        if n.get(k)!=o.get(k): prob(f'{k} differs')
    r05='rows' in n
    nt,ot=(n['rows'],o['rows']) if r05 else (n['terms'],o['terms'])
    if r05:
        for a,b in zip(nt,ot):
            if a['n_label_cover']!=b['n_columns'] or a['n_columns']!=a['n_label_cover']: prob('r05 cover '+a['term'])
            for k in ('none','zero','gauss'):
                A={x:y for x,y in a[k].items() if x!='wall_s'}; B={x:y for x,y in b[k].items() if x!='wall_s'}
                if A!=B: prob(f'r05 {k} differs {a["term"]} {A} {B}')
            if a['gauss']['error']>1e-10: prob('r05 gauss error')
        out['per_file'][f]=dict(r05=True,rows=len(nt),status=n['summary']['status']); continue
    if len(nt)!=len(ot): prob(f'term rows {len(nt)} vs {len(ot)}')
    maxerr=0; dmax=0
    for a,b in zip(nt,ot):
        for k in ('g2','m','theta','term','hop_construction'):
            if a.get(k)!=b.get(k): prob(f'row key {k}: {a.get(k)} vs {b.get(k)} ({a["term"]})')
        for k in set(b)-{'n_columns','error','wall_s'}-set():
            if a.get(k)!=b.get(k): prob(f'old field {k} differs on {a["term"]}')
        if 'n_label_cover' not in a: prob('no n_label_cover'); continue
        if a['n_label_cover']!=b['n_columns']: prob(f'n_label_cover {a["n_label_cover"]} != old n_columns {b["n_columns"]} ({a["term"]})')
        if a['n_columns']<a['n_label_cover']: prob('n_columns<label')
        if a['term'].startswith('plaq') or a['term']=='diag':
            if a['n_columns']!=a['n_label_cover']: prob(f'{a["term"]} grew')
        if a['error']>1e-10: prob(f'error {a["error"]} {a["term"]}')
        maxerr=max(maxerr,a['error'])
        ratio=a['error']/b['error'] if b['error']>0 else float('inf')
        if ratio>10: out['grown'].append(dict(file=f,term=a['term'],cons=a.get('hop_construction'),g2=a['g2'],old=b['error'],new=a['error'],ratio=ratio))
        add=a['n_columns']-a['n_label_cover']
        out['rows_total']+=1
        enc=n['encoding']
        key=(n['variant'] if 'variant' in n else 'r05', enc)
        if add>0:
            out['added'][f"{n['variant']}:{enc}"][0]+=1; out['added'][f"{n['variant']}:{enc}"][1]+=add
        # prototype
        if a['term'].startswith('hop') and (enc,n['Lx'],a['term']) in proto:
            pr=proto[(enc,n['Lx'],a['term'])]
            if (pr['label_cover'],pr['pattern_cover'])!=(a['n_label_cover'],a['n_columns']): prob(f'proto mismatch {enc} 2x{n["Lx"]} {a["term"]}: proto {pr["label_cover"]},{pr["pattern_cover"]} file {a["n_label_cover"]},{a["n_columns"]}')
            out.setdefault('proto_matched',0); out['proto_matched']+=1
        elif a['term'].startswith('hop'): prob(f'no proto for {enc} {n["Lx"]} {a["term"]}')
        elif (enc,n['Lx'],a['term']) in proto:
            pr=proto[(enc,n['Lx'],a['term'])]
            if (pr['label_cover'],pr['pattern_cover'])!=(a['n_label_cover'],a['n_columns']): prob(f'proto plaq mismatch {enc} {n["Lx"]} {a["term"]}')
            out.setdefault('proto_plaq_matched',0); out['proto_plaq_matched']+=1
        if a['term']=='diag' or a['term'].startswith('plaq'):
            d=abs(a['error']-b['error']); dmax=max(dmax,d)
            out.setdefault('nonhop_err_change',[]).append((f,a['term'],b['error'],a['error']))
    # steps unchanged?
    if n['steps']!=o['steps']:
        ds=[(x['error'],y['error']) for x,y in zip(n['steps'],o['steps'])]
        diffs=[k for k in range(len(ds)) if ds[k][0]!=ds[k][1]]
        out.setdefault('steps_changed',[]).append((f,len(diffs),max(abs(a-b) for a,b in ds)))
        # compare all fields except wall_s & error
        for x,y in zip(n['steps'],o['steps']):
            for k in set(y)-{'wall_s','error','error_per_reference'}:
                if x.get(k)!=y.get(k): prob('step field '+k)
    if n['summary']['max_error']!=o['summary']['max_error']: out.setdefault('summary_max_changed',[]).append((f,o['summary']['max_error'],n['summary']['max_error']))
    out['per_file'][f]=dict(max_term_err=maxerr, summary_max=n['summary']['max_error'], old_summary_max=o['summary']['max_error'], status=n['summary']['status'], keys_new=sorted(n), keys_old=sorted(o))
out['commits']=sorted(commits); out['dirty']=sorted(dirty)
out['added']=dict(out['added'])
json.dump(out,open('five_encodings_skqd_v1/scratch/tester/042/c70.json','w'),indent=1,default=str)
print('files',len(files),'commits',commits,'dirty',dirty)
print('problems',len(out['problems'])); print('\n'.join(out['problems'][:30]))
print('added',out['added'], 'tot', sum(v[1] for v in out['added'].values()), 'rows', sum(v[0] for v in out['added'].values()))
print('proto matched',out.get('proto_matched'),out.get('proto_plaq_matched'))
print('grown>10x',len(out['grown']))
for g in out['grown']: print(g)
print('steps changed',out.get('steps_changed'))
print('summary max changed',out.get('summary_max_changed'))
