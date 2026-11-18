X0,X1,Y0,Y1,MP,M,QJ=range(7)
tauf=[(M,X0),(M,X1),(Y0,Y1),(QJ,Y1),(MP,Y0),(QJ,X0),(QJ,Y0),(X0,X1),(X0,Y0)]
rows=[1<<i for i in range(7)]
for c,t in tauf: rows[t]^=rows[c]
names=["x0","x1","y0","y1","mp","m","qj"]
for w in range(7): print(names[w],"=", "+".join(names[i] for i in range(7) if (rows[w]>>i)&1))
