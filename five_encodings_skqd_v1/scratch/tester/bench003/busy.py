import time,sys,datetime
def snap():
    d={}
    for l in open("/proc/stat"):
        if l.startswith("cpu") and l[3].isdigit():
            f=l.split(); c=int(f[0][3:]); v=list(map(int,f[1:9])); d[c]=(sum(v), v[3]+v[4])
    return d
dt=float(sys.argv[1]); out=open(sys.argv[2],"a")
a=snap()
while True:
    time.sleep(dt); b=snap()
    busy={c:1-(b[c][1]-a[c][1])/max(1,(b[c][0]-a[c][0])) for c in a}; a=b
    la=open("/proc/loadavg").read().split()[0]
    out.write("%s busy9-14 %.2f busy15-17 %.2f busy0-8 %.2f busy18-19 %.2f load %s\n"%(datetime.datetime.now().strftime("%H:%M:%S"),sum(busy[c] for c in range(9,15)),sum(busy[c] for c in range(15,18)),sum(busy[c] for c in range(0,9)),sum(busy[c] for c in (18,19)),la)); out.flush()
