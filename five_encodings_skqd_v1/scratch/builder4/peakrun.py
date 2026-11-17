"""peakrun.py CMD...: run CMD, print wall time and peak RSS (max over the process tree) -- /usr/bin/time is not installed."""
import resource, subprocess, sys, time
t = time.time(); r = subprocess.run(sys.argv[1:]); dt = time.time() - t
print(f"[peakrun] exit {r.returncode} wall {dt:.1f}s peak_rss {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1048576:.2f} GiB")
