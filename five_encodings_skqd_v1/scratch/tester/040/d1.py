import json
t=json.load(open('results/counts/table_variants.json'))
e=json.load(open('../data/enc_compare/dedup_ir_counts.json'))['ir_gate_counts']
for Lx in (2,3,4):
    g=json.load(open(f'results/counts/general_spinnet_2x{Lx}.json'))
    c=json.load(open(f'results/counts/compressed_spinnet_2x{Lx}.json'))
    pk=[r for r in t['rows'] if r['encoding']=='spinnet' and r['Lx']==Lx][0]['package_synthesis']
    raw=pk['cx']; ncp=pk['ir_gates'].get('cp',0); low=raw+2*ncp
    stepg=g['steps'][0]['logical_whole_step']['cx']; stepc=c['steps'][0]['logical_whole_step']['cx']
    hop=sum(x['logical']['cx'] for x in g['terms'] if x['kind']=='hop'); diag=sum(x['logical']['cx'] for x in g['terms'] if x['kind']=='diag')
    plg=sum(x['logical']['cx'] for x in g['terms'] if x['kind']=='plaq'); plc=sum(x['logical']['cx'] for x in c['terms'] if x['kind']=='plaq')
    print(f'2x{Lx}: raw {raw} ncp {ncp} lowered {low} | general step {stepg} compressed {stepc} | diff raw {raw-stepg} lowered {low-stepg},{low-stepc} | implied plaq lowered {low-hop-diag} (hop {hop} diag {diag}) | general plaq {plg} compressed {plc}')
# independent confirmation from the package per-term file (raw)
for pre in ('2x2','2x3'):
    pl=sum(v['cx'] for k,v in e.items() if k.startswith(pre+'|dedup|term|plaq'))
    dg=e[pre+'|dedup|term|diag']; print(pre,'package per-term plaq raw',pl,'diag raw',dg['cx'],'cp',dg.get('cp',0),'diag lowered',dg['cx']+2*dg.get('cp',0))
