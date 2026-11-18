from solveW import *
tr0,ph0=run_classical(OLD, st)
A,r,_,_=build_system(OLD,[],np.zeros(80,dtype=np.int64),True,(tr0,ph0))
print(A.shape, r)
print(solve_mod8(A,r))
