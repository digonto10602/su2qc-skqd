import itertools, pickle, random
exec(open('taus.py').read().split("F=level")[0])
F=level(I,4)[4]
B=level(T,4)[4]
out=set()
for Mx,ps in F.items():
    if Mx in B:
        for p in ps[:20]:
            for q in B[Mx][:20]:
                s=p+tuple(reversed(q))
                # skip if contains immediate cancellation
                if any(s[i]==s[i+1] for i in range(len(s)-1)): continue
                out.add(s)
print(len(out))
pickle.dump(sorted(out),open('taus8.pkl','wb'))
