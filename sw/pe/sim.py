"""Cycle-accurate simulator for the pin engines, plus simple outside-world device models.

Nets: 0-7 = ui, 8-15 = uio, 16-23 = uo. An engine sees a pin 2 clocks after it changes (input
synchroniser). A pin changes 2 clocks after the instruction that drives it (engine register, then
pin-routing register). Idle time is skipped, but results are the same as stepping every clock.
"""
from .asm import pin
M16, M32 = 0xffff, 0xffffffff
INLAT, OUTLAT, INF = 2, 2, 1 << 62
UIO = 0xff00
GUESS = (0, 0), (1, 0), (1, 6)                              # jumps fetched as taken: always, call, nmark

def net(n): return 16 + int(n[2:]) if n.startswith("uo") else pin(n)
def rev32(v): return int(f"{v:032b}"[::-1], 2)

class Engine:
    LOG = False                                              # record every instruction for the RTL comparison
    def __init__(s, prog, xd=None, **over):
        c = dict(prog.cfg); c.update(over); s.prog, s.cfg, s.mem = prog, c, prog.words
        g = c.get
        s.outb, s.inb, s.sidep, s.jmpp = g("out", 0), g("in", 0), g("side", 0), g("jmp", 0)
        s.P = round(g("period", 0) * 256) & 0xffffff; s.pre = g("pre", 0)
        s.omsb, s.imsb, s.asyn, s.xw2 = (bool(g(k, 0)) for k in ("omsb", "imsb", "resync", "xw2"))
        s.othr, s.ithr, s.apull, s.apush = g("othr", 32), g("ithr", 32), bool(g("autopull", 0)), bool(g("autopush", 0))
        s.poly, s.cinit, s.cres = g("crcpoly", 0), g("crcinit", 0), g("crcres", 0)
        if xd is None and "xd" in c: from .tables import T; xd = T[c["xd"]]
        s.xt = xd or [0] * 64
        s.x = s.y = s.osr = s.isr = s.ocnt = s.icnt = s.pc = s.link = s.dl = s.par = s.f = 0
        s.mark = s.held = s.mism = s.late = s.under = s.halted = s.xs = 0; s.crc = s.cinit
        s.pout = g("idle1", 0) | g("od", 0); s.poe = g("oe", 0) | g("od", 0) | 0xff
        s.po0, s.pe0, s.log = s.pout, s.poe, [] if Engine.LOG else None
        fl = s.omsb << 5 | s.imsb << 4 | s.asyn << 3 | s.xw2 << 2 | s.apull << 1 | s.apush           # as the chip's registers
        s.init = [fl << 20 | s.pre << 16 | s.jmpp << 12 | s.sidep << 8 | s.inb << 4 | s.outb, s.P, s.poly, s.cinit, s.cres, (s.poe >> 8) << 16 | s.pout, s.othr << 6 | s.ithr, 0]
        s.bub = False; s.txq, s.rx, s.evt = [], [], None; s.retired = 0; s.latelog = []

    def step(s, t, S, prev):
        """One clock. Returns 0 if it did work, else the next clock worth looking at."""
        if s.halted: return INF
        now = s.now = (t >> s.pre) & M16
        if s.asyn and (S ^ prev) >> s.inb & 1: s.dl = ((now << 8) + (s.P >> 1)) & 0xffffff
        if s.bub: s.bub = False; return 0                     # the instruction fetched on a wrong guess is dropped
        ir = s.mem[s.pc] if s.pc < len(s.mem) else 0xf000
        op, a = ir >> 12, ir & 0xfff
        T = a >> 11 and op not in (2, 7, 8)
        npc = (s.pc + 1) & 255
        if T:
            d = ((s.dl >> 8) - now) & M16
            if 0 < d < 0x8000: return ((t >> s.pre) + d) << s.pre
            isl = d != 0
        # stalls that come after the deadline test
        if op == 2:
            p = a >> 8; v = S >> p & 1; q = prev >> p & 1; m = a >> 6 & 3
            hit = (not v) if m == 0 else v if m == 1 else (v and not q) if m == 2 else (q and not v)
            if not hit:
                if not a >> 5 & 1: return INF
                d = ((s.dl >> 8) - now) & M16
                if 0 < d < 0x8000: return ((t >> s.pre) + d) << s.pre
                s.f = 1; s.dl = (s.dl + s.P) & 0xffffff          # a timeout uses up its deadline
            else:
                if a >> 5 & 1: s.f = 0
                y = a >> 3 & 3
                if y: s.dl = ((now << 8) + (0, 0, s.P >> 1, s.P)[y]) & 0xffffff
        elif op == 10 and not a >> 10 & 1 and not a >> 9 & 1 and not s.txq: return INF
        elif op == 11 and a >> 4 & 1 and not s.evt[0] >> (a & 7) & 1: return INF
        if s.log is not None: s.log += (t, s.pc, s.x << 16 | s.y, s.osr, s.isr, s.crc)
        if T:
            if isl: s.late = 1; s.latelog.append((t, s.pc))
            s.dl = (s.dl + s.P) & 0xffffff
        if op in (3, 4, 5, 6) and a >> 9 & 1: s._pin(s.sidep, a >> 8 & 1)
        if op == 0:
            c = a >> 8 & 7
            if c == 0: j = 1
            elif c == 1: j = s.x != 0; s.x = (s.x - 1) & M16 if j else 0
            elif c == 2: j = s.y != 0; s.y = (s.y - 1) & M16 if j else 0
            elif c == 3: j = S >> s.jmpp & 1
            elif c == 4: j = not S >> s.jmpp & 1
            elif c == 5: j = s.ocnt != 0
            elif c == 6: j = s.osr >> (31 if s.omsb else 0) & 1
            else: j = s.f
            if j: npc = a & 255
        elif op == 1:
            c = a >> 8 & 7
            if c == 0: s.link = npc; j = 1
            elif c == 1: j = 0; npc = s.link
            else: j = (0, 0, not s.f, s.ocnt == 0, s.icnt >= s.ithr, s.mark, not s.mark, s.held)[c]
            if j: npc = a & 255
        elif op == 3: s._out(a)
        elif op == 4: s._in(a, S)
        elif op == 5:
            m = a >> 6 & 3
            if m < 2:
                p = a & 15; v = (a >> 4 & 1) ^ (a >> 10 & 1 and s.par)
                if m: s.poe = s.poe & ~(1 << p) | v << p | 0xff
                else: s._pin(p, (s.pout >> p & 1) ^ 1 if a >> 5 & 1 else v)
            else:
                k = (2 << (a >> 4 & 3)) - 1; mk = _rot(k, s.outb); v = _rot(a & k, s.outb)
                if m == 2: s.pout = s.pout & ~mk | v
                else: s.poe = s.poe & ~mk | v | 0xff
        elif op == 6:
            k = a & 7
            v = (s.x, s.y, s.osr, s.isr, s.crc, now, s.link, _rotr(S, s.inb))[k]
            o = a >> 6 & 3
            if o & 2: v = rev32(v)
            if o & 1: v ^= M32
            k = a >> 3 & 7
            if k == 0: s.x = v & M16
            elif k == 1: s.y = v & M16
            elif k == 2: s.osr = v; s.ocnt = 32
            elif k == 3: s.isr = v; s.icnt = 32
            elif k == 4: s.crc = v
            elif k == 5: s.dl = (v & M16) << 8
            elif k == 6: s.P = (v & M16) << 8
            else: s.dl = (s.dl + ((v & M16) << 8)) & 0xffffff
        elif op == 7: s._ldi(a)
        elif op == 8:
            if a >> 11: s.dl = ((now + (a & 0x7ff)) & M16) << 8
            else: s.dl = (s.dl + (((a & 0x7ff) - (0x800 if a & 0x400 else 0)) << 8)) & 0xffffff
        elif op == 9: s._alu(a, S, now)
        elif op == 10:
            if a >> 10 & 1: s._push(t)
            elif s.txq: s.osr = s.txq.pop(0); s.ocnt = a & 31 or 32; s.par = 0; s.f = 0 if a >> 9 & 1 else s.f
            else: s.f = 1
        elif op == 11:
            b = 1 << (a & 7); k = a >> 3 & 3
            if k == 0: s.evt[1] |= b
            elif k != 2: s.evt[2] |= b
        elif op > 11: s.halted = 1
        if s.apush and s.icnt >= s.ithr and not (op == 10 and a >> 10 & 1): s._push(t)   # one push per clock
        if op < 2: s.bub = bool(j) != ((op, c) in GUESS) or (op, c) == (1, 1)   # ret always costs a clock
        s.pc = npc; s.retired += 1
        return 0

    def _pin(s, p, v): s.pout = s.pout & ~(1 << p) | v << p
    def _push(s, t): s.rx.append((t, s.isr)); s.isr = s.icnt = 0
    def _crcbit(s, b): s.crc = (s.crc >> 1) ^ (s.poly if (s.crc ^ b) & 1 else 0)
    def _out(s, a):
        n, d = a & 31 or 32, a >> 5 & 7
        if d == 4:
            b = s.osr >> (31 if s.omsb else 0) & 1; e = s.xt[s.xs << 2 | b]
            s.xs = e >> 5; o = e >> 3 & 3; s.held = e >> 1 & 1; s.mark = e & 1
            s._pin(s.outb, o & 1)
            if s.xw2: s._pin((s.outb + 1) & 15, o >> 1)
            if s.held: return
            n = 1; v = b
        else:
            v = s.osr >> (32 - n) if s.omsb else s.osr & ((1 << n) - 1)
            m = _rot((1 << min(n, 16)) - 1, s.outb)
            if d == 0: s.pout = s.pout & ~m | _rot(v & M16, s.outb) & m
            elif d == 1: s.poe = s.poe & ~m | _rot(v & M16, s.outb) & m | 0xff
            elif d == 2: s.x = v & M16
            elif d == 3: s.y = v & M16
            elif d == 7: s.f = v & 1
        if d in (0, 4, 5): s.par ^= bin(v).count("1") & 1
        if a >> 10 & 1: s._crcbit(v & 1)
        s.osr = (s.osr << n if s.omsb else s.osr >> n) & M32; s.ocnt = max(0, s.ocnt - n)
        if s.apull and not s.ocnt and s.txq: s.osr = s.txq.pop(0); s.ocnt = s.othr
    def _in(s, a, S):
        n, d = a & 31 or 32, a >> 5 & 7; pr = _rotr(S, s.inb)
        if d in (0, 4) and (pr ^ s.pout >> s.outb) & 1: s.mism = 1
        if d == 4:
            e = s.xt[s.xs << 2 | pr & 3]; s.xs = e >> 5; s.mark = e & 1; s.held = e >> 1 & 1
            if not e >> 2 & 1: return
            n = 1; v = e >> 3 & 1
        else: v = (pr, 0, s.x, s.y, 0, s.f, s.par, s.now)[d] & ((1 << n) - 1)
        if d in (0, 4): s.par ^= bin(v).count("1") & 1
        if a >> 10 & 1: s._crcbit(v & 1)
        s.isr = ((s.isr << n) | v if s.imsb else (s.isr >> n) | v << (32 - n)) & M32; s.icnt = min(32, s.icnt + n)
    def _ldi(s, a):
        d, hi, v = a >> 9 & 7, a >> 8 & 1, a & 255
        w = lambda o: (v << 8 | o & 255) if hi else v
        if d == 0: s.x = w(s.x)
        elif d == 1: s.y = w(s.y)
        elif d == 2: s.P = w(s.P >> 8) << 8 | (s.P & 255 if hi else 0)
        elif d == 3: s.P = s.P & 0xffff00 | v
        elif d == 4:
            if hi: s.sidep, s.jmpp = v & 15, v >> 4
            else: s.outb, s.inb = v & 15, v >> 4
        elif d == 5:
            if hi: s.pre = v & 15
            else: s.omsb, s.imsb, s.asyn, s.xw2, s.apull, s.apush = (bool(v >> i & 1) for i in range(6))
        elif d == 6 and not hi: s.osr = v << 24 if s.omsb else v; s.ocnt = 8
        elif d == 7:
            if hi: s.othr = v & 63
            else: s.ithr = v & 63
    def _alu(s, a, S, now):
        k, i = a >> 8 & 7, a & 255; sx = i - 256 if i > 127 else i
        if k == 0: s.x = (s.x + sx) & M16
        elif k == 1: s.y = (s.y + sx) & M16
        elif k == 2: s.f = int(s.x == i)
        elif k == 3: s.f = int(s.y == i)
        elif k == 4:
            i &= 7
            if i < 4: s.x = (s.x + s.y, s.x - s.y, s.x ^ s.y, s.x & s.y)[i] & M16
            elif i < 6: s.f = int(s.x == s.y if i == 4 else s.x < s.y)
        elif k == 5:
            j = i >> 4 & 7; d = ((s.dl >> 8) - now) & M16
            v = (S >> (i & 15) & 1, s.crc == s.cres, s.mark, s.mism, not 0 < d < 0x8000, bool(s.txq), s.evt[0] >> (i & 7) & 1, s.par)[j]
            s.f = int(bool(v)) ^ i >> 7
        elif k == 6:
            if i & 1: s.crc = s.cinit
            if i & 2: s.par = 0
            if i & 4: s.mism = 0
            if i & 8: s.isr = s.icnt = 0
            if i & 16: s.f = 0
            if i & 32: s.f = 1
            if i & 64: s.halted = 1
            if i & 128: s.osr = s.ocnt = 0
        else: s.xs = i & 15

def _rot(v, n): v <<= n; return (v | v >> 16) & M16
def _rotr(v, n): return (v >> n | v << (16 - n)) & M16

class Dev:
    """One outside device. Its behaviour is a generator that yields things to wait for."""
    def __init__(s, sim, fn, *a, **k): s.sim, s.drv, s.want, s.dead = sim, {}, None, False; s.gen = fn(s, *a, **k); s._next(None)
    @property
    def t(s): return s.sim.t
    def get(s, n): return s.sim.nets >> net(n) & 1
    def set(s, n, v):
        """Drive a net to 0 or 1, or None to let go."""
        s.drv[net(n)] = v; s.sim.dirty = True
    def edge(s, *n, timeout=None): return ("e", 3, [net(x) for x in n], timeout and s.t + round(timeout))
    def rise(s, n, timeout=None): return ("e", 1, [net(n)], timeout and s.t + round(timeout))
    def fall(s, n, timeout=None): return ("e", 2, [net(n)], timeout and s.t + round(timeout))
    def delay(s, n): return ("t", max(s.t + 1, s.t + round(n)))
    def until(s, t): return ("t", max(s.t, round(t)))
    def _next(s, v):
        try: s.want = s.gen.send(v)
        except StopIteration: s.dead = True; s.want = None
    def wake(s):
        w = s.want
        return INF if w is None else w[1] if w[0] == "t" else w[3] or INF
    def poll(s, chg, nets):
        w = s.want
        if w is None: return False
        if w[0] == "t":
            if s.t >= w[1]: s._next(True); return True
            return False
        for n in w[2]:
            if chg >> n & 1 and w[1] & (1 if nets >> n & 1 else 2): s._next(True); return True
        if w[3] and s.t >= w[3]: s._next(False); return True
        return False

class Sim:
    def __init__(s, *engines, pulls=0xffffff):
        s.eng, s.devs, s.t, s.dirty, s.pulls = list(engines), [], 0, True, pulls
        s.ev = [0, 0, 0]
        for e in s.eng: e.evt = s.ev
        s.od = 0
        for e in s.eng: s.od |= e.cfg.get("od", 0)
        s.own = [0] * 16; s.nets = None; s.waves = {n: [] for n in range(24)}
        s.hist = []; s.oreg = []; s.contention = []; s.intrace = []; s.outtrace = [[] for _ in s.eng]; s.hosttrace = [[] for _ in s.eng]
        for i, e in enumerate(s.eng):                      # a pin belongs to the engine whose .owns lists it, or the first
            for p in range(16):
                if e.cfg.get("owns", 0) >> p & 1: s.own[p] = i
        s.pads = s._pads(); s.pend = []; s.nets = s._resolve(s.pads); s.S = [s.nets] * 4
        for n in range(24): s.waves[n].append((0, s.nets >> n & 1))
        s.intrace.append((0, s.nets & M16))
    def dev(s, fn, *a, **k): d = Dev(s, fn, *a, **k); s.devs.append(d); return d
    def push(s, words, e=0):
        words = [words] if isinstance(words, int) else list(words)
        s.eng[e].txq += [w & M32 for w in words]; s.hosttrace[e] += [(s.t, w & M32) for w in words]
    def _pads(s):
        o = e = 0
        for p in range(16):
            en = s.eng[s.own[p]]; o |= (en.pout >> p & 1) << p; e |= (en.poe >> p & 1) << p
        return o, (e & ~(s.od & o)) | 0xff
    def _resolve(s, pads):
        o, e = pads; r = 0
        for n in range(24):
            eng = None
            if n >= 16: eng = o >> (n - 16) & 1
            elif n >= 8 and e >> n & 1: eng = o >> n & 1
            ds = [d.drv[n] for d in s.devs if d.drv.get(n) is not None]
            if eng is not None: ds.append(eng)
            if not ds: v = s.pulls >> n & 1
            else:
                v = min(ds)
                if min(ds) != max(ds): s.contention.append((s.t, n))
            r |= v << n
        return r
    def run(s, until=None, cycles=None, stop=None):
        """Run to a time, for some cycles, or until stop() is true or nothing can ever happen again."""
        end = until if until is not None else s.t + cycles if cycles is not None else INF
        while s.t < end:
            t = s.t
            if s.pend and s.pend[0][0] == t: s.pads = s.pend.pop(0)[1]; s.dirty = True
            old = s.nets
            for _ in range(20):
                if s.dirty: s.dirty = False; n = s._resolve(s.pads)
                else: n = s.nets
                chg = n ^ s.nets; s.nets = n; act = False
                for d in list(s.devs):
                    if not d.dead: act |= d.poll(chg, n)
                if not act and not s.dirty: break
            else: raise RuntimeError("device models never settled")
            chg = s.nets ^ old
            if chg:
                for n in range(24):
                    if chg >> n & 1: s.waves[n].append((t, s.nets >> n & 1))
                if chg & M16: s.intrace.append((t, s.nets & M16))
            s.S = [s.nets] + s.S[:3]                        # S[0] is this clock, S[2] is two clocks old
            wake = INF; busy = False
            for i, e in enumerate(s.eng):
                b = (e.pout, e.poe)
                w = e.step(t, s.S[2] & M16, s.S[3] & M16)
                if w: wake = min(wake, w)
                else: busy = True
                if (e.pout, e.poe) != b: s.outtrace[i].append((t, e.pout, e.poe))
            if s.ev[1] or s.ev[2]: s.ev[0] = s.ev[0] & ~s.ev[2] | s.ev[1]; s.ev[1] = s.ev[2] = 0; busy = True
            pads = s._pads()
            if pads != (s.pend[-1][1] if s.pend else s.pads): s.pend.append((t + OUTLAT, pads))
            s.t += 1
            if stop and stop(): return
            if not busy and s.S[0] == s.S[1] == s.S[2] == s.S[3]:
                for d in s.devs: wake = min(wake, d.wake())
                if s.pend: wake = min(wake, s.pend[0][0])
                if wake >= INF and not until and not cycles: return
                s.t = max(s.t, min(wake, end))
    def edges(s, n): return s.waves[net(n)]
