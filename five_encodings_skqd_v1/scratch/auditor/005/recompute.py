"""Auditor 005: independent recomputation of report headline numbers from results/*.json (not using m6_report.py)."""
import json, glob, os, itertools, math
import numpy as np
R = 'results'
L = {2: '2x2', 3: '2x3', 4: '2x4'}
# 1. thetas and gaps
ks = json.load(open(f'{R}/models/ks_references.json'))['cells']
print('== cells: dt, E0, E1, gap')
for key, c in ks.items():
    en = sorted(c['energies'])
    print(key, 'dim', c['dim'], 'dt %.4f' % c['dt'], 'E0 %.6f' % c['E0'], 'E1-E0 %.4e' % (en[1]-en[0]), 'E2-E0 %.3e' % (en[2]-en[0]))
# 2. verify max error
print('== verify max errors')
mx = []
for f in sorted(glob.glob(f'{R}/verify/*.json')):
    d = json.load(open(f)); s = d['summary']
    mx.append((s['max_error'], os.path.basename(f), s['status']))
mx.sort(); print(len(mx), 'files; statuses', set(x[2] for x in mx)); print('max', mx[-1])
# 3. step totals
print('== step totals')
for enc in ['twelve','spinnet','lsh']:
    for Lx in (2,3,4):
        for var in ('general','compressed'):
            d = json.load(open(f'{R}/counts/{var}_{enc}_{L[Lx]}.json'))
            st = [s for s in d['steps'] if s.get('label') == 'step']
            s = st[0]
            # sum of T of the circuits
            print(enc, L[Lx], var, 'cx', s['logical_whole_step']['cx'], 'T', s['T_1e-6'], 'rot', s['logical_whole_step']['n_rot'],
                  'theta', round(d['terms'][0].get('theta', d.get('parameters',{}).get('theta', float('nan'))) if 'theta' in d['terms'][0] else d.get('provenance',{}).get('parameters',{}).get('theta'),4), 'cz', s['cz']['median'])
