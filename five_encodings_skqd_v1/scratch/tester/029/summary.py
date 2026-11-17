import json, subprocess
R='results/'
out={'commit':subprocess.check_output(['git','rev-parse','--short','HEAD']).decode().strip(),'rows':[]}
md=[]
md.append('| enc | lattice | n_qubits (data) | general: wires | general CX | general T(1e-6) | compressed: wires | compressed CX | compressed T(1e-6) | dCX | dT | max err general | max err compressed |')
md.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
def step(d,label='step'):
    return [s for s in d['steps'] if s['label']==label][0]
for e in ['twelve','spinnet','lsh']:
    for L in [2,3,4]:
        g=json.load(open(f'{R}counts/general_{e}_2x{L}.json')); c=json.load(open(f'{R}counts/compressed_{e}_2x{L}.json'))
        vg=json.load(open(f'{R}verify/general_{e}_2x{L}.json')); vc=json.load(open(f'{R}verify/compressed_{e}_2x{L}.json'))
        sg=step(g); sc=step(c)
        r=dict(enc=e,L=L,n_qubits=g['n_qubits'],n_qubits_compressed=c['n_qubits'],g_wires=sg['wires'],g_cx=sg['logical_whole_step']['cx'],g_T=sg['T_1e-6'],g_cz=sg['cz']['median'],
               c_wires=sc['wires'],c_cx=sc['logical_whole_step']['cx'],c_T=sc['T_1e-6'],c_cz=sc['cz']['median'],err_g=vg['summary']['max_error'],err_c=vc['summary']['max_error'])
        out['rows'].append(r)
        md.append(f"| {e} | 2x{L} | {r['n_qubits']} | {r['g_wires']} | {r['g_cx']} | {r['g_T']} | {r['c_wires']} | {r['c_cx']} | {r['c_T']} | {r['c_cx']-r['g_cx']} | {r['c_T']-r['g_T']} | {r['err_g']:.2e} | {r['err_c']:.2e} |")
md.append('')
md.append('| lattice | r05-F2-005 max err (gauss) | min err (zero) | gauss cx (per plaq) | zero cx | status |')
md.append('|---|---|---|---|---|---|')
out['r05']=[]
for L in [2,3,4]:
    d=json.load(open(f'{R}verify/twelve_r05_F2_005_2x{L}.json')); s=d['summary']
    gcx=sorted({r['gauss']['cx'] for r in d['rows']}); zcx=sorted({r['zero']['cx'] for r in d['rows']})
    nonerefused=all(r['none']['refused'] for r in d['rows'])
    out['r05'].append(dict(L=L,max_error_gauss=s['max_error_gauss'],min_error_zero=s['min_error_zero'],gauss_cx=gcx,zero_cx=zcx,none_refused=nonerefused,status=s['status'],nrows=len(d['rows'])))
    md.append(f"| 2x{L} | {s['max_error_gauss']:.3e} | {s['min_error_zero']:.3e} | {gcx} | {zcx} | {s['status']} (none refused: {nonerefused}, rows {len(d['rows'])}) |")
md.append('')
tb=json.load(open(R+'counts/table_variants.json')); out['table_variants_status']=tb['summary']['status']
md.append('table_variants status: '+tb['summary']['status'])
# twelve block row
md.append('')
md.append('| lattice | twelve general block-hop CX | T(1e-6) |'); md.append('|---|---|---|')
for L in [2,3,4]:
    g=json.load(open(f'{R}counts/general_twelve_2x{L}.json')); b=step(g,'step_hop_block'); md.append(f"| 2x{L} | {b['logical_whole_step']['cx']} | {b['T_1e-6']} |")
json.dump(out,open('scratch/tester/029/summary.json','w'),indent=1)
open('scratch/tester/029/summary.md','w').write('\n'.join(md))
print('\n'.join(md))
