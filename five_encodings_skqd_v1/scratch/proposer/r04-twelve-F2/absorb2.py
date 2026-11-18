from absorb import *
names={0:'X0',1:'X1',2:'Y0',3:'Y1',4:'mp',7:'A1',8:'A2'}
ws=[0,1,2,3,4,7,8]
ok=[]
for n in range(1,8):
    for S in itertools.combinations(ws,n):
        f=bit(fin,QJ)*(sum(bit(fin,w) for w in S)%2)
        r=absorb(f,4)
        if r is not None: ok.append(S)
print([tuple(names[w] for w in S) for S in ok if 1 in S])
