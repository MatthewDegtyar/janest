"""Measures what the finished wires really weigh. Usage: wire_load.py runs/final_v1-NAME/runs/r
Compares the extracted capacitance of every net with its routed length per layer, fits pF per um on half the nets and checks the fit on the other half.
The result is LAYERS_RC in src/config.json: the technology LEF's values, which the tool uses by default, are about half the extracted ones."""
import re,sys,glob
import collections
R=sys.argv[1]
d=open(glob.glob(R+'/*detailedrouting/*r.def')[0]).read(); U=1000.
seg=collections.defaultdict(lambda:collections.Counter())
nets=d[d.index('\nNETS'):d.index('END NETS')]
for blk in re.split(r'\n\s*- ',nets)[1:]:
    name=blk.split()[0]; i=blk.find('+ ROUTED')
    if i<0: continue
    for w in re.split(r'\+ ROUTED|\bNEW\b',blk[i:])[1:]:
        lay=w.split()[0]; pts=re.findall(r'\(\s*(\S+)\s+(\S+)(?:\s+\S+)?\s*\)',w)
        if 'RECT' in w: pts=pts[:1]+[]
        if len(pts)<2: continue
        (x0,y0),(x1,y1)=pts[:2]; x1=x0 if x1=='*' else x1; y1=y0 if y1=='*' else y1
        seg[name][lay]+=(abs(int(x1)-int(x0))+abs(int(y1)-int(y0)))/U
sp=open(glob.glob(R+'/final/spef/nom*/*.spef')[0]).read()
nm=dict(re.findall(r'^(\*\d+) (\S+)$',sp[sp.index('*NAME_MAP'):sp.index('*D_NET')],re.M))
X=[];Y=[];RR=[]
for m in re.finditer(r'^\*D_NET (\*\d+) (\S+)(.*?)^\*END',sp,re.M|re.S):
    n=nm[m[1]]; s=seg.get(n)
    if not s: continue
    X.append([s['Metal1'],s['Metal2'],s['Metal3'],s['Metal4']]); Y.append(float(m[2]))
    r=m[3].split('*RES')[1] if '*RES' in m[3] else ''; RR.append(sum(float(l.split()[3]) for l in r.strip().split('\n') if len(l.split())>=4))
def solve(X,Y):
    k=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(k)]+[sum(x[i]*y for x,y in zip(X,Y))] for i in range(k)]
    for i in range(k):
        p=max(range(i,k),key=lambda r:abs(A[r][i])); A[i],A[p]=A[p],A[i]
        for r in range(k):
            if r!=i: f=A[r][i]/A[i][i]; A[r]=[a-f*b for a,b in zip(A[r],A[i])]
    return [A[i][k]/A[i][i] for i in range(k)]
X = [x[1:] for x in X]; n = len(X); a, b = range(1, n, 2), range(0, n, 2)
lef = [.2 * 1.81e-5 + 2 * 4.47e-5, .2 * 1.2e-5 + 2 * 4.48e-5, .2 * 8.94e-6 + 2 * 4.5e-5]
c = solve([X[k] + [1.] for k in a], [Y[k] for k in a])
print(n, "nets; pF per um, Metal2 to Metal4:", [round(v, 6) for v in c[:3]], "ratio to the LEF:", [round(p / q, 2) for p, q in zip(c, lef)])
for lo, hi in ((20, 100), (100, 300), (300, 1000), (1000, 1e9)):
    t = [k for k in b if lo <= sum(X[k]) < hi]; r = sum(Y[k] for k in t)
    if t: print(f"{lo} um and up: {len(t)} other nets, real/LEF {r / sum(sum(p * q for p, q in zip(X[k], lef)) for k in t):.2f}, real/fit {r / sum(sum(p * q for p, q in zip(X[k] + [1.], c)) for k in t):.2f}")
