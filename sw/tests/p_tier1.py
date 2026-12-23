from h import *
def uart_wave(d, pin, data, baud, bits=8, par=0, stop=1, inv=0, gap=0, start=600):
    """Independent transmitter: absolute bit times in floating point, so clock mismatch is real."""
    T = CLK / baud; t = start; d.set(pin, 1 ^ inv); yield d.until(t)
    for v in data:
        b = [0] + [v >> i & 1 for i in range(bits)]
        if par: b.append((sum(b) + (par & 1)) & 1)
        for x in b + [1] * stop: d.set(pin, x ^ inv); t += T; yield d.until(t)
        t += gap; yield d.until(t)
def uart_check(net_, data, sm, **o):
    a, p = srd.decode(sm, "uart", {"rx": net_}, **o)
    eq([x[2][2][0] for x in p if x[2][0] == "DATA"], data)
    assert not [x for x in p if x[2][0] in ("INVALID STARTBIT", "INVALID STOPBIT", "PARITY ERROR", "FRAME ERROR", "INVALID START", "INVALID STOP")], p[-3:]
@proto("UART 115200", "transmit", "sigrok:uart")
def _():
    for baud in (9600, 115200, 1_000_000):
        s = sim(eng("uart_tx", BAUD=baud)); d = rnd(12) + [0, 255]; s.push(d); s.run(); uart_check("uo0", d, s, baudrate=baud); ok(s)
@proto("UART 115200", "receive", "own")
def _():
    for baud, err in ((9600, 0), (115200, 0), (115200, .03), (115200, -.03), (1_000_000, .02)):
        s = sim(eng("uart_rx", BAUD=baud)); d = rnd(20) + [0, 255]; s.dev(uart_wave, "ui0", d, baud * (1 + err)); s.run(); ok(s)
        eq([w >> 23 for w in rx(s)], [256 | x for x in d])
@proto("UART 115200", "receive, bad stop bit and noise", "own")
def _():
    s = sim(eng("uart_rx"))
    def w(d):
        d.set("ui0", 1); yield d.until(500); d.set("ui0", 0); yield d.delay(100); d.set("ui0", 1); yield d.delay(3000)
        yield from uart_wave(d, "ui0", [0x55], 115200, start=d.t)
        d.set("ui0", 0); yield d.delay(CLK / 115200 * 9.9); d.set("ui0", 1); yield d.delay(9000)
        yield from uart_wave(d, "ui0", [0xA7], 115200, start=d.t)
    s.dev(w); s.run(); eq([w >> 23 for w in rx(s)][:2], [0x155, 0]); eq(rx(s)[-1] >> 23, 0x1A7)

def spi_dev(d, miso, sck, mosi, cs, cpol, cpha, reply, n, got, tco=1):
    """Plain SPI target: changes data `tco` clocks after the edge that should change it."""
    for r in reply:
        yield d.fall(cs); v = 0
        if d.get(sck) != cpol: raise AssertionError("clock idles at the wrong level")
        if not cpha: d.set(miso, r >> (n - 1) & 1)
        for i in range(n):
            yield d.edge(sck)
            if cpha: yield d.delay(tco); d.set(miso, r >> (n - 1 - i) & 1)
            else: v = v << 1 | d.get(mosi)
            yield d.edge(sck)
            if cpha: v = v << 1 | d.get(mosi)
            elif i < n - 1: yield d.delay(tco); d.set(miso, r >> (n - 2 - i) & 1)
        got.append(v)
@proto("SPI modes 0-3 at 10 MHz", "controller", "sigrok:spi")
def _():
    for mode in range(4):
        for half, n in ((3, 8), (3, 32), (30, 16)):
            pol, pha = mode >> 1, mode & 1; a, b, got = rnd(5, n), rnd(5, n), []
            s = sim(eng("spi_ctrl", HALF=half, BITS=n, CPOL=pol, CPHA=pha)); s.dev(spi_dev, "ui0", "uo1", "uo0", "uo2", pol, pha, b, n, got)
            s.push([x << (32 - n) for x in a]); s.run(); ok(s); eq(got, a, f"mode {mode} out"); eq([w & ((1 << n) - 1) for w in rx(s)], b, f"mode {mode} in")
            an, p = srd.decode(s, "spi", {"clk": "uo1", "mosi": "uo0", "miso": "ui0", "cs": "uo2"}, cpol=pol, cpha=pha, wordsize=n)
            eq([tuple(x[2][1:]) for x in p if x[2][0] == "DATA"], list(zip(a, b)))
@proto("SPI modes 0-3 at 10 MHz", "target, 4 MHz", "sigrok:spi")
def _():
    for mode in range(4):
        pol, pha = mode >> 1, mode & 1; a, b, got = rnd(6), rnd(6), []
        s = sim(eng("spi_target", CPOL=pol, CPHA=pha)); s.push([x << 24 for x in b])
        def ctl(d):
            d.set("ui1", pol); d.set("ui2", 1); d.set("ui0", 0); yield d.delay(50)
            for x in a:
                v = 0; d.set("ui2", 0); yield d.delay(12)
                for i in range(8):
                    if pha: d.set("ui1", 1 - pol)
                    d.set("ui0", x >> (7 - i) & 1); yield d.delay(7.5)
                    if not pha: d.set("ui1", 1 - pol)
                    else: d.set("ui1", pol)
                    v = v << 1 | d.get("uio0"); yield d.delay(7.5)
                    if not pha: d.set("ui1", pol)
                got.append(v); yield d.delay(8); d.set("ui2", 1); yield d.delay(40)
        s.dev(ctl); s.run(); ok(s); eq(got, b, f"mode {mode} reply"); eq([w & 255 for w in rx(s)], a, f"mode {mode} received")
        an, p = srd.decode(s, "spi", {"clk": "ui1", "mosi": "ui0", "miso": "uio0", "cs": "ui2"}, cpol=pol, cpha=pha)
        eq([tuple(x[2][1:]) for x in p if x[2][0] == "DATA"], list(zip(a, b)))

def i2c_target(d, sda, scl, addr, mem, stretch=0, tdv=20):
    """Independent I2C memory: first written byte is the pointer. Reacts only to bus edges."""
    st = "idle"; ptr = 0
    while True:
        yield d.fall(sda)
        if not d.get(scl): continue
        while True:                                          # START seen
            first = True; n = 0; v = 0; rd = None; out = None; restart = False; stop = False; cnt = 0
            while True:
                yield d.rise(scl); b = d.get(sda)
                if n < 8: v = v << 1 | b
                elif out is not None and b: out = "nack"
                n += 1
                while True:                                  # clock high: data must not move except START/STOP
                    yield d.edge(sda, scl)
                    if not d.get(scl): break
                    if d.get(sda): stop = True
                    else: restart = True
                    break
                if stop or restart: break
                yield d.delay(tdv)
                if n == 8:
                    if first:
                        if v >> 1 != addr: break
                        rd = v & 1
                    if first or not rd:
                        d.set(sda, 0)
                        if stretch: d.set(scl, 0); yield d.delay(stretch); d.set(scl, None)
                    else: d.set(sda, None)
                elif n == 9:
                    if not first and not rd:
                        if cnt == 0: ptr = v
                        else: mem[ptr & 255] = v; ptr += 1
                        cnt += 1
                    first = False; n = 0; v = 0; d.set(sda, None)
                    if rd:
                        if out == "nack": break
                        out = mem.get(ptr & 255, 0xEE); ptr += 1
                if rd and out not in (None, "nack") and n < 8: d.set(sda, None if out >> (7 - n) & 1 else 0)
            if not restart: break
def cmd(b, start=0, stop=0, ack=1): return start << 31 | stop << 30 | b << 22 | ack << 21
@proto("I2C 100/400 kHz", "controller, with clock stretching", "sigrok:i2c")
def _():
    for rate, st in ((100000, 0), (400000, 0), (400000, 700)):
        s = sim(eng("i2c_ctrl", RATE=rate)); mem = {}; s.dev(i2c_target, "uio0", "uio1", 0x50, mem, st); data = rnd(4)
        s.push([cmd(0xA0, 1), cmd(0x10)] + [cmd(x) for x in data[:-1]] + [cmd(data[-1], 0, 1)])
        s.push([cmd(0xA0, 1), cmd(0x10), cmd(0xA1, 1)] + [cmd(255, 0, 0, 0)] * 3 + [cmd(255, 0, 1, 1)])
        s.push(cmd(0x66, 1, 1)); s.run(); ok(s); r = rx(s)
        eq([mem.get(0x10 + i) for i in range(4)], data, "memory"); eq([x >> 1 & 255 for x in r[9:13]], data, "read back")
        eq([x & 1 for x in r], [0] * 12 + [1, 1], "acks")                                # last: nobody at 0x33
        an, p = srd.decode(s, "i2c", {"scl": "uio1", "sda": "uio0"}, address_format="unshifted")
        k = [x[2][0] for x in p]; eq((k.count("START"), k.count("START REPEAT"), k.count("STOP")), (3, 1, 3)); eq([x[2][1] for x in p if x[2][0] == "DATA READ"], data)
        i2c_timing(s, rate)
def i2c_timing(s, rate):
    lim = dict(low=4700, high=4000, su=250, hs=4000, ss=4700, sp=4000, buf=4700) if rate <= 100000 else dict(low=1300, high=600, su=100, hs=600, ss=600, sp=600, buf=1300)
    lim = {k: ns(v) for k, v in lim.items()}; ev = sorted([(t, "c", v) for t, v in s.edges("uio1")] + [(t, "d", v) for t, v in s.edges("uio0")])[2:]
    c = d = 1; tr = tf = td = -1e9; tstop = -1e9
    for t, k, v in ev:
        if k == "c" and v: assert t - tf >= lim["low"] and t - td >= lim["su"], f"clock low {t-tf} or set-up {t-td} too short at {t}"; tr = t; c = 1
        elif k == "c": assert t - tr >= lim["high"], f"clock high {t-tr} too short"; assert not (td > tr) or t - td >= lim["hs"], "START hold"; tf = t; c = 0
        else:
            if c and not v: assert t - tr >= lim["ss"] or tstop > tr, "START set-up"; assert t - tstop >= lim["buf"], "bus free time"
            if c and v: assert t - tr >= lim["sp"], "STOP set-up"; tstop = t
            td = t
def i2c_ctl(d, sda, scl, rate, script, log):
    """Independent I2C controller. script items: 'S', 'P', ('w', byte), ('r', ack)."""
    lo, hi = CLK / rate * .55, CLK / rate * .45
    def clk():
        d.set(scl, None)
        while not d.get(scl): yield d.rise(scl)
        yield d.delay(hi * .5)
    for it in script:
        if it == "S": d.set(sda, None); yield d.delay(lo); yield from clk(); yield d.delay(hi); d.set(sda, 0); yield d.delay(hi); d.set(scl, 0); yield d.delay(5)
        elif it == "P": d.set(sda, 0); yield d.delay(lo); yield from clk(); yield d.delay(hi); d.set(sda, None); yield d.delay(lo * 1.5)
        else:
            b = bits(it[1], 8, 1) + [1] if it[0] == "w" else [1] * 8 + [1 - it[1]]; v = []
            for x in b:
                d.set(sda, None if x else 0); yield d.delay(lo); d.set(scl, None); yield d.delay(1)
                while not d.get(scl): yield d.rise(scl)
                yield d.delay(hi * .5); v.append(d.get(sda)); yield d.delay(hi * .5); d.set(scl, 0); yield d.delay(6)
            log.append(num(v[:8], 1) << 1 | v[8])
@proto("I2C 100/400 kHz", "target", "sigrok:i2c")
def _():
    for rate in (100000, 400000):
        s = sim(eng("i2c_target")); w, r, log = rnd(4), rnd(3), []
        s.dev(i2c_ctl, "uio0", "uio1", rate, ["S", ("w", 0x30), ("w", 1), "P", "S", ("w", 0x84)] + [("w", x) for x in w] + ["S", ("w", 0x85), ("r", 1), ("r", 1), ("r", 0), "P"], log)
        def host(d):
            for x in r: yield d.delay(20000); s.push(x << 24)
        s.dev(host); s.run(cycles=2_000_000); ok(s)
        eq([x & 1 for x in log], [1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1], "acks"); eq([x >> 1 for x in log[-3:]], r, "read"); eq(rx(s), [0x84] + w + [0x85], "written")
        an, p = srd.decode(s, "i2c", {"scl": "uio1", "sda": "uio0"}); eq([x[2][1] for x in p if x[2][0] == "DATA READ"], r); eq([x[2][1] for x in p if x[2][0] == "DATA WRITE"], [1] + w)
