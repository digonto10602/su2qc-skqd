import json, csv
R='results'; bad=0; n=0
rows=list(csv.DictReader(open(f'{R}/report/tables/T2_decoder.csv')))
for r in rows:
    enc=r['encoding'].split(' ')[0]; lat=r['lattice']; B='B=0' if 'B=0' in r['sector'] else 'B=1'
    k=json.load(open(f'{R}/decoder/{enc}_{lat}.json'))['sectors'][B]
    b=json.load(open(f'{R}/decoder/{enc}_{lat}_nosector.json'))['sectors'][B]
    chk={'single flips tested':k['flips'],'undetected, sector known':k['flips']-k['detected'],'undetected, sector blind':b['flips']-b['detected'],
         'strings tested':k['strings_tested'],'strings in the sector':k['n_strings']}
    for c,v in chk.items():
        n+=1
        if int(r[c])!=v: bad+=1; print('MISMATCH',enc,lat,B,c,r[c],v)
    for c,v in {'detected fraction, sector known (operational)':k['detected_fraction'],'detected fraction, sector blind':b['detected_fraction'],
                'random acceptance a, sector known':k['random_acceptance'],'random acceptance a, sector blind':b['random_acceptance']}.items():
        n+=1
        if abs(float(r[c])-v)>1e-12*max(1,abs(v)): bad+=1; print('MISMATCH',enc,lat,B,c,r[c],v)
    # independent a for unit codecs: dim / 2^nq
    if enc!='twelve':
        n+=1
        if abs(k['random_acceptance']-k['dim']/2**k['n_qubits'])>1e-15: bad+=1; print('a mismatch', enc, lat, B)
print('T2 fields checked', n, 'mismatches', bad)
# sector-blind a for spinnet 2x2: total physical states / 2^8
