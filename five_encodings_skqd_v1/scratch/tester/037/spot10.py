import csv,json,random,collections
R=random.Random(37)
O='scratch/tester/037/out/tables/'
def rows(n): return list(csv.DictReader(open(O+n)))
out=[]
# 1 T1 qubits
r=R.choice(rows('T1_qubits.csv')); print('T1 row',dict(list(r.items())[:8]))
enc=r['encoding'].split()[0]; Lx=int(r['lattice'][2])
d=json.load(open(f'results/counts/general_{enc}_2x{Lx}.json')); print('  JSON n_qubits',d['n_qubits'],'step wires',d['steps'][0]['wires'],'anc',d['steps'][0]['ancillas'])
c=json.load(open(f'results/counts/compressed_{enc}_2x{Lx}.json')); print('  compressed wires',c['steps'][0]['wires'],c['steps'][0]['ancillas'])
ks=json.load(open('results/models/ks_references.json')); 
# 2 T3 term row
r=R.choice(rows('T3_term_types.csv')); print('T3 row',r)
# 3 T2
r=R.choice(rows('T2_decoder.csv')); print('T2',{k:r[k] for k in list(r)[:10]})
# 4 T4 shares
r=R.choice(rows('T4_step_shares.csv')); print('T4s',{k:r[k] for k in list(r)[:12]})
# 5 certificates
r=R.choice(rows('T7_certificates.csv')); print('T7d',r)
# 6 twelve vs unit
r=R.choice(rows('T7_twelve_vs_unit.csv')); print('T7c',r)
