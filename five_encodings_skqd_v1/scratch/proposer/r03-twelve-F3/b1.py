from sim import *
B=[cx(M,X0),cx(M,X1),cx(MP,Y0),cx(MP,Y1),cx(J,X0),cx(J,Y0)]
for c,nb in chains():
    print(fmt(c),'->',run(B,c), [ (fmt(list(run(B,l))[0]), round(v.real*2*np.sqrt(2))) for l,v in nb])
