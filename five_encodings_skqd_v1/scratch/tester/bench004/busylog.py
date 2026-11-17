"""busylog.py OUT: every 4 s, busy logical CPUs in ranges 0-8, 9-14, 15-17, 18-19 from /proc/stat (+ loadavg)."""
import sys, time
R = {"0-8": range(0, 9), "9-14": range(9, 15), "15-17": range(15, 18), "18-19": range(18, 20)}
def read():
    d = {}
    for l in open("/proc/stat"):
        if l.startswith("cpu") and l[3].isdigit():
            f = l.split(); i = int(f[0][3:]); v = list(map(int, f[1:]))
            d[i] = (sum(v) - v[3] - v[4], sum(v))
    return d
p = read(); out = open(sys.argv[1], "w"); out.write("t " + " ".join(R) + " load1\n")
while True:
    time.sleep(4); c = read()
    row = [sum((c[i][0] - p[i][0]) / max(1, c[i][1] - p[i][1]) for i in r) for r in R.values()]
    out.write(f"{time.strftime('%H:%M:%S')} " + " ".join(f"{x:.2f}" for x in row) + f" {open('/proc/loadavg').read().split()[0]}\n"); out.flush(); p = c
