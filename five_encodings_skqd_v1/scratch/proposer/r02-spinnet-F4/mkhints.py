import pickle, glob, pprint
H={}
allres={}
for f in sorted(glob.glob('off_*.pkl')):
    allres.update(pickle.load(open(f,'rb')))
for key,(sig,res) in sorted(allres.items()):
    if not res: print('NO RESULT',key); continue
    best=res[0][0]
    tops=[d for c,d in res if c==best][:2]
    print(key,sig,best,len(tops))
    for d in tops:
        H.setdefault(sig,[])
        if d not in H[sig]: H[sig].append(d)
open('hints.txt','w').write('HINTS = '+pprint.pformat(H,width=110)+'\n')
print(sum(len(v) for v in H.values()),'hints')
print('total', sum(res[0][0][0] for k,(s,res) in allres.items() if res), 'over', len(allres))
