import numpy as np
X0, X1, Y0, Y1, MP, M, QJ = range(7)
f9 = [(M, X0), (M, X1), (Y0, Y1), (QJ, Y1), (MP, Y0), (QJ, X0), (QJ, Y0), (X0, X1), (X0, Y0)]
f7 = [(QJ,X0),(X0,X1),(M,X0),(QJ,Y0),(Y0,Y1),(X0,Y0),(MP,Y0)]
def app(seq,v):
    for c,t in seq: v^=((v>>c)&1)<<t
    return v
diff=[ (v,app(f9,v),app(f7,v)) for v in range(128) if app(f9,v)!=app(f7,v)]
print(len(diff))
for v,a,b in diff[:5]: print(format(v,'07b')[::-1],format(a,'07b')[::-1],format(b,'07b')[::-1])
# which bits differ
print(set(a^b for v,a,b in diff))
