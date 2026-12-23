"""Test helpers. Each protocol test registers itself with @proto and is run by run.py."""
import pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from pe.asm import assemble, CLK
from pe.sim import Sim, Engine, rev32, net
from pe import srd
PROG = pathlib.Path(__file__).resolve().parents[1] / "programs"
TESTS = []; USED = []
def proto(name, role, judge, note=""):
    """judge: 'sigrok:x' if an independently written decoder checks it, 'own' if only our own model does."""
    def d(f): TESTS.append(dict(name=name, role=role, judge=judge, note=note, fn=f)); return f
    return d
def eng(prog, xd=None, cfg=None, **equ):
    p = assemble((PROG / f"{prog}.pasm").read_text(), prog, **equ)
    e = Engine(p, xd, **(cfg or {})); USED.append(e); return e
SIMS = []
def sim(*e, **k): s = Sim(*e, **k); SIMS.append(s); return s
def rx(s, e=0): return [w for _, w in s.eng[e].rx]
def ok(s, contention=0):
    assert len(s.contention) <= contention, f"pins fought at {s.contention[:3]}"
    for e in s.eng: assert not e.late, f"{e.prog.name} missed deadlines at {e.latelog[:4]}"
def eq(a, b, what="data"):
    if a != b: raise AssertionError(f"{what}: got {str(a)[:300]} want {str(b)[:300]}")
def us(x): return x * 60
def ns(x): return x * 60 / 1000
def ms(x): return x * 60000
def texts(ann, cls=None): return [a[3][0] for a in ann if cls is None or a[2] == cls or a[2] in cls]
def bits(v, n, msb=False): b = [v >> i & 1 for i in range(n)]; return b[::-1] if msb else b
def num(b, msb=False): return sum(x << i for i, x in enumerate(b[::-1] if msb else b))
def level(w, t):
    """Value of a recorded net at time t."""
    v = w[0][1]
    for a, b in w:
        if a > t: break
        v = b
    return v
R = random.Random(1)
def rnd(n, k=8): return [R.getrandbits(k) for _ in range(n)]
def crc(bs, poly, init, n, out=0):
    """Plain textbook CRC over a bit list, highest power first."""
    c = init
    for b in bs: c = ((c << 1) & ((1 << n) - 1)) ^ (poly if (c >> (n - 1) & 1) ^ b else 0)
    return c ^ out
def rpoly(poly, n): return int(f"{poly:0{n}b}"[::-1], 2)
