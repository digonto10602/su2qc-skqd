import time,sys
def snap():
    d={}
    for l in open("/proc/stat"):
        if l.startswith("cpu") and l[3].isdigit():
            f=l.split(); c=int(f[0][3:]); v=list(map(int,f[1:9])); d[c]=(sum(v), v[3]+v[4])
    return d
a=snap(); time.sleep(float(sys.argv[1]) if len(sys.argv)>1 else 5); b=snap()
busy={c:1-(b[c][1]-a[c][1])/max(1,(b[c][0]-a[c][0])) for c in a}
print("busy cores 9-17: %.2f of 9 | cores 0-8: %.2f of 9 | 18-19: %.2f" % (sum(busy[c] for c in range(9,18)), sum(busy[c] for c in range(0,9)), sum(busy[c] for c in (18,19))))
