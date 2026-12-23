#!/usr/bin/env python3
"""Random programs, settings and pin activity, for the RTL comparison. Reaches corners no protocol uses.
Usage: random_lockstep.py OUTDIR COUNT [SEED]"""
import sys, os, random, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); os.environ["TRACE_DIR"] = sys.argv[1]
from pe.sim import Sim, Engine
from pe.asm import Program
import trace_out
Engine.LOG = True
def word(r):
    op = r.choices(range(13), [14, 8, 5, 14, 14, 10, 10, 10, 5, 14, 6, 0, .03])[0]; a = r.getrandbits(12)
    if op == 2 and r.random() < .8: a |= 1 << 5                       # mostly waits that can time out
    if op == 8: a = (a & 0x800) | (r.randrange(60) if a >> 11 else r.randrange(-20, 60) & 0x7ff)
    if op == 9 and a >> 8 & 7 == 6 and r.random() < .97: a &= ~64     # rarely halt
    if op == 7 and a >> 9 & 7 == 2: a = a & ~0xff | r.randrange(30) if not a >> 8 & 1 else a & ~0x1ff | r.randrange(30)
    if op == 7 and a >> 8 & 15 == 11: a &= ~0xc                       # small prescale, so time moves
    if op in (0, 1, 3, 4, 5, 6, 9, 10) and r.random() < .7: a &= ~0x800
    if op == 6 and (a >> 3 & 7) >= 5 and r.random() < .8: a &= ~0x38  # deadlines from random data stall for ages
    return op << 12 | a
def one(i, seed):
    r = random.Random(seed * 100003 + i); p = Program("random"); p.words = [word(r) for _ in range(256)]; b = lambda: r.getrandbits(1); c = p.cfg
    for k in ("out", "in", "side", "jmp"): c[k] = r.getrandbits(4)
    for k in ("omsb", "imsb", "resync", "xw2", "autopull", "autopush"): c[k] = b()
    c.update(period=r.randrange(256 * 25) / 256, pre=r.choice((0, 0, 0, 1, 2)), othr=r.randrange(1, 33), ithr=r.randrange(1, 33), crcpoly=r.getrandbits(32), crcinit=r.getrandbits(32), crcres=r.getrandbits(32), idle1=r.getrandbits(16), oe=r.getrandbits(8) << 8)
    s = Sim(Engine(p, [r.getrandbits(9) for _ in range(64)]))
    def world(d):
        while True:
            n = r.randrange(16); d.set(f"ui{n}" if n < 8 else f"uio{n-8}", r.choice((0, 1, 1, 0, None)))
            if r.random() < .3: s.push(r.getrandbits(32))
            yield d.delay(r.choice((1, 2, 3, 5, 9, 20)))
    s.dev(world); s.run(cycles=4000); trace_out.dump(i, "random", [s]); return s.eng[0].retired
if __name__ == "__main__":
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; n = [one(i, seed) for i in range(int(sys.argv[2]))]; print(f"{len(n)} random programs, {sum(n)} instructions, median {sorted(n)[len(n)//2]}")
