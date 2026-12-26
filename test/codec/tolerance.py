"""Receive-tolerance figures for src/codec.v. Usage: tolerance.py BENCH (built by run.sh). Every number is frames lost, 102-byte frames, 200 ppm clock error unless stated."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
C = sys.argv[1]; N = 500; wrong = []
def t(gain, J, err=2e-4, duty=.5, one_edge=0, n=N, L=102, extreme=0, seeds=(1, 2, 3, 4)):
    lost = 0
    for s in seeds:
        p = subprocess.run([C, "tol", *map(str, (gain, J, err, duty, one_edge, n, L, extreme, s))], capture_output=True, text=True); lost += int(p.stdout); wrong.extend(p.stderr.splitlines())
    return lost
jobs = {}; ex = ThreadPoolExecutor(6); go = lambda k, *a, **kw: jobs.__setitem__(k, ex.submit(t, *a, **kw))
JS = (4, 6, 8, 9, 10, 12, 13.5, 15, 16, 17)
W = {"v1: one edge, restart on every edge": (0, 1), "both edges, restart on every edge": (0, 0), "one edge, averaging": (5, 1), "v2: both edges, averaging": (5, 0)}
for k, (g, o) in W.items():
    for x in (0, 1):
        for J in JS: go((k, x, J), g, J, one_edge=o, extreme=x)
ES = (1e-4, 2e-4, 5e-4, 1e-3, 2e-3, 3e-3, 5e-3, 7.5e-3, 1e-2)
for g in (3, 4, 5):
    for J in (0, 5, 13.5):
        for e in ES:
            for sg in (1, -1): go(("err", g, J, e, sg), g, J, sg * e, seeds=(1, 2))
for d in (.3, .4, .6, .7): go(("duty", d), 5, 13.5, duty=d)
for L in (60, 506, 1514): go(("len", L), 5, 13.5, L=L, n=150)
ex.shutdown()
r = {k: f.result() for k, f in jobs.items()}
print(f"Lost of {4*N}, by edge jitter (+-ns)      ", *(f"{J:>6}" for J in JS))
for k in W:
    for x in (0, 1): print(f"{k:38}{'extreme' if x else 'spread '}", *(f"{r[k, x, J]:>6}" for J in JS))
print(f"Lost of {2*N}, by clock error (worse sign)   ", *(f"{e*100:>6.2f}%" for e in ES))
for g in (3, 4, 5):
    for J in (0, 5, 13.5): print(f"follow 1/{1<<g:<3} jitter {J:<5}               ", *(f"{max(r['err', g, J, e, 1], r['err', g, J, e, -1]):>7}" for e in ES))
print("clock duty, jitter 13.5:", {d: r["duty", d] for d in (.3, .4, .6, .7)}, "of", 4 * N); print("frame length, jitter 13.5:", {L: r["len", L] for L in (60, 506, 1514)}, "of 600"); print("wrong frames accepted:", len(wrong), wrong[:2])
