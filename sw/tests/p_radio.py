from h import *
def burst(s, n, gap):
    """Undo the infrared carrier: list of (start, length) of each burst."""
    e = [t for t, v in s.edges(n)[1:]]; o = []; a = p = e[0]
    for t in e[1:]:
        if t - p > gap: o.append((a, p - a)); a = t
        p = t
    return o + [(a, p - a)]
def carrier(s, n, lo, hi):
    r = [t for t, v in s.edges(n)[1:] if v]; d = sorted(b - a for a, b in zip(r, r[1:])); f = CLK / d[len(d) // 2]; assert lo < f < hi, f"carrier {f} Hz"
@proto("IR remote NEC", "send and receive", "sigrok:ir_nec")
def _():
    a, c = 0x04, 0x08; w = a | (a ^ 255) << 8 | c << 16 | (c ^ 255) << 24; s = sim(eng("ir_nec_tx"), eng("ir_nec_rx"))
    def tsop(d):
        """Receiver chip: output low while it sees carrier, with 200 us of lag at the end of a burst."""
        while True:
            yield d.rise("uo0"); yield d.delay(us(150)); d.set("ui0", 0)
            while (yield d.edge("uo0", timeout=us(60))): pass
            yield d.delay(us(120)); d.set("ui0", 1)
    s.dev(tsop); s.push([w, w]); s.run(cycles=round(ms(230))); ok(s); eq(rx(s, 1), [w, w]); carrier(s, "uo0", 36000, 40000)
    an, p = srd.decode(s, "ir_nec", {"ir": "uo0"}, polarity="active-high", cd_freq=30000); t = " ".join(texts(an)); assert not texts(an, "warning"), texts(an, "warning"); assert "Address: 0x04" in t and "Command: 0x08" in t, t[:600]
@proto("IR remote RC-5", "send", "sigrok:ir_rc5")
def _():
    v = 3 << 12 | 0 << 11 | 5 << 6 | 0x35; s = sim(eng("ir_rc5_tx"), pulls=0); s.push(v << 18); s.run(); ok(s); carrier(s, "uo0", 35500, 36500); b = burst(s, "uo0", us(100))
    env = [(0, 0)] + [x for t, n in b for x in ((t, 1), (t + n + 800, 0))]; an, p = srd.decode(s, "ir_rc5", {"ir": env}, polarity="active-high"); t = " ".join(texts(an)); assert "Address: 5" in t and "Command: 53" in t, t
@proto("433 MHz OOK remote", "send", "own")
def _():
    v = R.getrandbits(24); s = sim(eng("ook_tx"), pulls=0); s.push(v << 8); s.run(); ok(s); e = s.edges("uo0")[1:]; U = us(350); h = [round((b[0] - a[0]) / U) for a, b in zip(e, e[1:])]; o = []
    for x, y in zip(h[0:48:2], h[1:48:2]): assert (x, y) in ((3, 1), (1, 3)), (x, y); o.append(int(x == 3))
    eq(num(o, 1), v); eq(h[48], 1)
@proto("IRIG-B time code", "send", "own")
def _():
    """17:42:09 on day 357: frame laid out from IRIG standard 200 (B004)."""
    f = [0] * 100
    def bcd(at, v, n): f[at:at + n] = bits(v, n)
    bcd(1, 9, 4); bcd(6, 0, 3); bcd(10, 2, 4); bcd(15, 4, 3); bcd(20, 7, 4); bcd(25, 1, 2); bcd(30, 7, 4); bcd(35, 5, 4); bcd(40, 3, 2)
    for k in [0] + list(range(9, 100, 10)): f[k] = 2
    s = sim(eng("irig_b"), pulls=0); q = f + f[:28]; s.push([sum(x << 2 * i for i, x in enumerate(q[k:k + 16])) for k in range(0, 128, 16)]); s.run(cycles=round(ms(1270))); ok(s); e = s.edges("uo0")[1:]; o = [{2: 0, 5: 1, 8: 2}[round((b[0] - a[0]) / 60000)] for a, b in zip(e[::2], e[1::2])]
    assert all(abs((b[0] - a[0]) / 60000 % 1 - .5) > .499 for a, b in zip(e[::2], e[1::2])); eq(o[:100], f); r = [t for t, v in e if v]; assert all(abs(r[i] - r[0] - i * 600000) < 5 for i in range(100)), "10 ms per symbol"
def dcf(mi, h, d, dow, mo, y):
    B = lambda v, n: bits(v % 10 | v // 10 << 4, n); f = [0] * 17 + [0, 1, 0, 1]; m = B(mi, 7); hh = B(h, 6); dt = B(d, 6) + bits(dow, 3) + B(mo, 5) + B(y, 8); p = lambda x: [sum(x) & 1]; return f + m + p(m) + hh + p(hh) + dt + p(dt)
@proto("DCF77 radio clock", "receive, and send as a test source", "sigrok:dcf77")
def _():
    f = dcf(42, 17, 23, 3, 12, 26); assert len(f) == 59; s = sim(eng("dcf77_tx"), eng("dcf77_rx"), pulls=0); w = [num(f[:32]), num(f[32:])]; s.push(w * 2)
    def radio(d):
        while True: yield d.edge("uo0"); d.set("ui0", d.get("uo0"))
    s.dev(radio); s.run(cycles=round(ms(122000))); ok(s); r = rx(s, 1); eq((r[0], r[1] >> 5, r[2], r[3] >> 5), (w[0], w[1], w[0], w[1])); an, p = srd.decode(s, "dcf77", {"data": "uo0"}); t = " | ".join(texts(an)); assert "Minutes: 42" in t and "Hours: 17" in t and "Year: 26" in t and "Month: 12" in t, t[-600:]
@proto("STM8 SWIM", "programmer, read and write", "sigrok:swim")
def _():
    D = "uio0"; mem = {0x7F80: 0xA5}; s = sim(eng("swim")); C = 7.5; log = []
    def put(d, b): d.set(D, 0); yield d.delay((2 if b else 20) * C); d.set(D, None); yield d.delay((20 if b else 2) * C)
    def bit(d):
        yield d.fall(D); t = d.t; yield d.rise(D); return int(d.t - t < 11 * C)
    def item(d, n):
        eq((yield from bit(d)), 0, "start"); b = []
        for _ in range(n + 1): b.append((yield from bit(d)))
        assert sum(b) % 2 == 0, "parity"; yield d.delay(22 * C); yield from put(d, 1); return num(b[:-1], 1)
    def stm8(d):
        lo = []
        while len(lo) < 10: yield d.fall(D); t = d.t; yield d.rise(D); lo.append((d.t - t) / 60)
        assert lo[0] >= 16 and all(abs(x - 500) < 5 for x in lo[1:5]) and all(abs(x - 250) < 5 for x in lo[5:9]) and lo[9] >= 16, lo; yield d.delay(us(20)); d.set(D, 0); yield d.delay(128 * C); d.set(D, None)
        for _ in range(2):
            c = yield from item(d, 3); n = yield from item(d, 8); a = 0
            for _ in range(3): a = a << 8 | (yield from item(d, 8))
            log.append((c, n, a))
            if c == 2: mem[a] = yield from item(d, 8)
            else:
                v = mem[a]; yield d.delay(30 * C)
                for b in [1] + bits(v, 8, 1) + [bin(v).count("1") & 1]: yield from put(d, b)
                eq((yield from bit(d)), 1, "ack from programmer")
    it = lambda v, n: (n + 2) << 24 | (v << 1 | bin(v).count("1") & 1) << (24 - n - 2)
    s.dev(stm8); s.push([0, it(2, 3), it(1, 8), it(0, 8), it(0x7F, 8), it(0x80, 8), it(0x3C, 8), it(1, 3), it(1, 8), it(0, 8), it(0x7F, 8), it(0x80, 8), 128 << 24]); s.run(cycles=round(ms(9))); ok(s)
    eq(log, [(2, 1, 0x7F80), (1, 1, 0x7F80)]); eq(mem[0x7F80], 0x3C); r = rx(s); eq([x & 1 for x in r[:-1]], [1] * 11, "acks"); eq(r[-1] >> 1 & 255, 0x3C, "read back")
    an, p = srd.decode(s, "swim", {"swim": D}); t = " ".join(texts(an)); assert "enter sequence" in t and "address 0x007f80" in t and "write on-the-fly" in t and "0x3c" in t and "nack" not in t, t
@proto("VGA 320x480 1-bit", "send one frame", "own", "line rate is 0.02% off: periods are stored to 1/256 clock")
def _():
    s = sim(eng("vga")); s.t = 0; rows = {35: rnd(10, 32), 36: rnd(10, 32), 514: rnd(10, 32)}; W = []
    for l in range(526): vis = 35 <= l < 515; W.append(int(l % 525 >= 2) | (l in rows) << 1); W += rows.get(l, [])
    s.push(W); s.run(cycles=round(CLK / 25175000 * 800 * 525.5)); ok(s); h = [t for t, v in s.edges("uo1") if not v]; px = CLK / 25175000; assert len(h) >= 525
    n = len(h) - 1; L = (h[-1] - h[0]) / n; assert abs(L / (800 * px) - 1) < .0005, f"line rate off by {L / (800 * px) - 1:.3%} (VGA allows 0.5%)"
    assert all(abs(t - h[0] - i * L) <= 1.5 for i, t in enumerate(h)), "line jitter"
    lo = [(b[0] - a[0]) / px for a, b in zip(s.edges("uo1")[1::2], s.edges("uo1")[2::2])]; assert all(abs(x - 96) < 1 for x in lo), "hsync width"; v = [t for t, x in s.edges("uo2") if not x]; assert abs(v[0] - h[0]) < 40 and abs(v[1] - v[0] - 525 * L) < 3, "frame time"
    for l, w in rows.items(): e = s.edges("uo0"); t0 = h[l] + 144 * px; eq([level(e, t0 + (2 * k + 1) * px) for k in range(320)], [x for y in w for x in bits(y, 32)], f"line {l}")
