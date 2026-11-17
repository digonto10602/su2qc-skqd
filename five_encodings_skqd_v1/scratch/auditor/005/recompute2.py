import json, glob, os
import numpy as np
R='results'; L={2:'2x2',3:'2x3',4:'2x4'}
print('== step totals (counts files)')
for enc in ['twelve','spinnet','lsh']:
    for Lx in (2,3,4):
        row=[]
        for var in ('general','compressed'):
            d=json.load(open(f'{R}/counts/{var}_{enc}_{L[Lx]}.json'))
            s=[s for s in d['steps'] if s['label']=='step'][0]
            th=d['provenance']['parameters'].get('theta')
            row.append((s['logical_whole_step']['cx'], s['T_1e-6'], s['logical_whole_step']['n_rot'], s['cz']['median'], s['ancillas'], s['wires']))
            # T sum over circuits consistency
        print(enc, L[Lx], row, 'theta', th)
print('== theta param keys', json.load(open(f'{R}/counts/general_twelve_2x4.json'))['provenance']['parameters'])
