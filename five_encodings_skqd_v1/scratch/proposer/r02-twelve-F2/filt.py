import pickle, itertools
sols=pickle.load(open("sols3c.pkl","rb"))
def affine_ok(reps):
    # reps: list of (tau, val) ; check each bit of val affine in tau bits
    for bit in range(7):
        ok=False
        for a,b,c,d in itertools.product((0,1),repeat=4):
            if all(((v>>bit)&1)==(a^(b&t[0])^(c&t[1])^(d&t[2])) for t,v in reps): ok=True;break
        if not ok: return False
    return True
good=[s for s in sols if affine_ok(s[7])]
print(len(sols),len(good))
for s in good[:30]: print(s)
