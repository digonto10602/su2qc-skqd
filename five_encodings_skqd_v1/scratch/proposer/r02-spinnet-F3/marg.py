import numpy as np, math
def ry(a):
    c,s=math.cos(a/2),math.sin(a/2); return np.array([[c,-s],[s,c]])
def op1(U,q,n=3):
    M=np.eye(1)
    for w in reversed(range(n)):
        M=np.kron(M, U if w==q else np.eye(2))
    return M
def cx(c,t,n=3):
    M=np.zeros((2**n,2**n))
    for i in range(2**n):
        j=i^(1<<t) if (i>>c)&1 else i
        M[j,i]=1
    return M
a,b,t=0,1,2
seq=[op1(ry(math.pi/4),t),cx(b,t),op1(ry(math.pi/4),t),cx(a,t),op1(ry(-math.pi/4),t),cx(b,t),op1(ry(-math.pi/4),t)]
U=np.eye(8)
for g in seq: U=g@U
np.set_printoptions(precision=3,suppress=True)
print(U)
