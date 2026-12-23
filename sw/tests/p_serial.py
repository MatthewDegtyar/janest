from h import *
from p_tier1 import uart_wave, uart_check, i2c_target, cmd
def uart_pk(s, n, stack=(), **o): return srd.decode(s, "uart", {"rx": n}, stack, **o)
def answer(d, pin, after, data, T, bits=8, par=0, stop=1, inv=0, delay=2, od=False):
    """Reply `delay` bit times after the driver enable drops, or (no enable) once the wire is quiet."""
    if after == "uo1": yield d.fall("uo1")
    else:
        yield d.edge(after)
        while (yield d.edge(after, timeout=T * 40)): pass
    yield d.delay(delay * T)
    for v in data:
        t = d.t; b = [0] + [v >> i & 1 for i in range(bits)]
        if par: b.append((sum(b) + (par & 1)) & 1)
        for x in b + [1] * stop: d.set(pin, None if od and x else x ^ inv); t += T; yield d.until(t)
def hdx(req, rep, baud, bits=8, par=0, stop=1, inv=0, ow=0, n=0, **k):
    T = CLK / baud; s = sim(eng("hdx_uart", BAUD=baud, BITS=bits, PAR=par, STOP=stop, INV=inv, OW=ow, **k), pulls=0xffffff if not inv else 0)
    s.push([len(req) - 1] + req); w = "uio0" if ow else "uo1"
    s.dev(answer, "uio0" if ow else "ui0", w, rep, T * 1.01, bits, par, stop, inv, od=ow)
    s.run(); ok(s); m = bits + (par > 0) + 1; got = [x >> (32 - m) for x in rx(s)]
    eq([g & ((1 << bits) - 1) for g in got], rep, "reply"); assert all(g >> (m - 1) == 1 ^ inv for g in got)
    if par: assert all(bin(g & ((1 << (bits + 1)) - 1)).count("1") % 2 == ((par & 1) ^ (inv and (bits + 1) & 1)) for g in got), "parity"
    return s
@proto("RS-485 / Modbus RTU", "client: send with CRC", "sigrok:modbus")
def _():
    s = sim(eng("modbus_tx")); f = [[0x11, 3, 0, 0x6B, 0, 3], [1, 6, 0, 1, 0, 3]]
    for x in f: s.push([len(x) - 1] + x)
    s.run(); ok(s); an, p = uart_pk(s, "uo0", [("modbus", {"csrchannel": "RX", "scchannel": "TX"} if 0 else {"cschannel": "RX", "scchannel": "TX"})])
    t = " ".join(a[3][0] for a in an); assert t.count("CRC correct") == 2, t
    e = s.edges("uo1"); assert len(e) == 5 and e[1][0] <= s.edges("uo0")[1][0] and e[2][0] >= [x for x in s.edges("uo0") if x[0] < e[2][0]][-1][0]
@proto("MIDI", "send and receive", "sigrok:midi")
def _():
    f = [0x90, 60, 100, 0x80, 60, 0]; s = sim(eng("uart_tx", BAUD=31250), eng("uart_rx", BAUD=31250), pulls=0xffffff)
    def loop(d):
        while True: d.set("ui0", d.get("uo0")); yield d.edge("uo0")
    s.dev(loop); s.push(f); s.run(); ok(s); eq([x >> 23 & 255 for x in rx(s, 1)], f)
    an, p = uart_pk(s, "uo0", [("midi", {})], baudrate=31250); t = " ".join(texts(an)).lower(); assert "note on" in t and "note off" in t, t
@proto("DMX512", "controller", "sigrok:dmx512")
def _():
    d = [0] + rnd(24); s = sim(eng("hdx_uart", BAUD=250000, STOP=2, BRK=25, MAB=4, QUIET=2000))
    for _ in range(2): s.push([len(d) - 1] + d)
    s.run(); ok(s); an, p = uart_pk(s, "uo0", [("dmx512", {})], baudrate=250000, stop_bits=2.0)
    assert not texts(an, ("error", "warning")), texts(an, ("error", "warning")); eq([a[3][0] for a in an if a[2] == "databyte"].__len__(), 48)
    eq([int(x.split()[-1]) for x in texts(an, "databyte")][:24], d[1:])
@proto("RDM (two-way DMX)", "controller", "own")
def _():
    req = [0xCC, 1, 24] + rnd(20); rep = [0xCC, 1, 26] + rnd(10); s = hdx(req, rep, 250000, stop=2, BRK=45, MAB=4); uart_check("uo0", req, s, baudrate=250000, stop_bits=2.0) if 0 else None
    e = s.edges("uo0"); assert us(176) <= e[2][0] - e[1][0] <= us(352) and us(12) <= e[3][0] - e[2][0] <= us(88), "break timing"
def lin_sum(b, extra=0):
    t = extra
    for x in b: t += x; t = t - 255 if t > 255 else t
    return 255 - t
def lin_pid(i): b = lambda k: i >> k & 1; return i | (b(0) ^ b(1) ^ b(2) ^ b(4)) << 6 | (1 ^ b(1) ^ b(3) ^ b(4) ^ b(5)) << 7
@proto("LIN", "controller", "sigrok:lin")
def _():
    data = rnd(4); pid = lin_pid(0x2A); f = [0x55, pid] + data + [lin_sum(data, pid)]
    s = sim(eng("hdx_uart", BAUD=19200, BRK=14, MAB=2, QUIET=20000)); s.push(([len(f) - 1] + f) * 2); s.run(); ok(s)          # the decoder reports a frame when the next one starts
    an, p = uart_pk(s, "uo0", [("lin", {})], baudrate=19200); e = [x for x in texts(an, ("error", "inline_error")) if x != "Break condition"]; assert not e, e
    t = " ".join(texts(an)); assert "ID: 2A Parity: 0 (ok)" in t or "ID: 2A" in t and "(ok)" in t, t; eq([int(x[-2:], 16) for x in texts(an) if x.startswith("Data")], data)
@proto("LIN", "responder, measures the sender's speed", "sigrok:uart")
def _():
    for baud in (19200 * .9, 19200 * 1.1, 9600):
        T = CLK / baud; pid = lin_pid(0x15); s = sim(eng("lin_target")); d = rnd(3); body = d + [lin_sum(d, pid)]; s.push(body)
        def ctl(dv):
            dv.set("ui0", 1); yield dv.delay(5000); dv.set("ui0", 0); yield dv.delay(14 * T); dv.set("ui0", 1); yield dv.delay(1.5 * T)
            yield from uart_wave(dv, "ui0", [0x55, pid], baud, start=dv.t)
        s.dev(ctl); s.run(cycles=round(80 * T + 5000)); ok(s); eq([x >> 23 for x in rx(s)][:1], [256 | pid]); uart_check("uo0", body, s, baudrate=round(baud))
@proto("K-Line ISO 9141", "tester: fast wake-up, request, reply", "own")
def _():
    s = hdx([0xC1, 0x33, 0xF1, 0x81, 0x66], [0x83, 0xF1, 0x11, 0xC1, 0xEF], 10400, PRE=2, BRK=256, MAB=256, QUIET=30000); e = s.edges("uo0")
    assert abs(e[2][0] - e[1][0] - ms(25)) < ms(1) and abs(e[3][0] - e[2][0] - ms(25)) < ms(1), "wake-up timing"
@proto("SBUS radio control", "send", "sigrok:sbus_futaba")
def _():
    ch = rnd(16, 11); v = sum(c << 11 * i for i, c in enumerate(ch)); f = [0x0F] + [v >> 8 * i & 255 for i in range(22)] + [0, 0]
    s = sim(eng("uart_tx", BAUD=100000, PAR=2, STOP=2, INV=1), pulls=0); s.push([x ^ 255 for x in f]); s.run(); ok(s)
    an, p = uart_pk(s, "uo0", [("sbus_futaba", {})], baudrate=100000, parity="even", stop_bits=2.0, invert_rx="yes")
    eq([int(x.split()[-1]) for x in texts(an, "proportional")][:16], ch); assert not texts(an, "warning"), an
@proto("SDI-12 sensors", "recorder", "own")
def _():
    s = hdx([x ^ 127 for x in b"0M!"], [x for x in b"00053\r\n"], 1200, bits=7, par=2, inv=1, PRE=2, BRK=15, MAB=11, QUIET=30000) if 0 else None
    s = sim(eng("hdx_uart", BAUD=1200, BITS=7, PAR=2, INV=1, PRE=2, BRK=15, MAB=11, QUIET=30000), pulls=0); s.push([2] + [x ^ 127 for x in b"0M!"])
    s.dev(answer, "ui0", "uo1", list(b"00053\r\n"), CLK / 1200 * 1.01, 7, 2, 1, 1); s.run(); ok(s)
    g = [(x >> 23) ^ 0x1ff for x in rx(s)]; eq(bytes(x & 127 for x in g), b"00053\r\n"); assert all(bin(x & 255).count("1") % 2 == 0 and x >> 8 for x in g)
    an, p = uart_pk(s, "uo0", baudrate=1200, data_bits=7, parity="even", invert_rx="yes"); eq([x[2][2][0] for x in p if x[2][0] == "DATA"][-3:], list(b"0M!"))
    e = s.edges("uo0"); assert e[2][0] - e[1][0] >= ms(12) and e[3][0] - e[2][0] >= ms(8.33)
@proto("IrDA SIR", "send and receive", "own")
def _():
    d = rnd(8); s = sim(eng("irda_tx"), eng("irda_rx"), pulls=0); s.push([x << 1 | 512 for x in d]); T = CLK / 115200
    def link(v):
        """Optical path: pulses arrive shortened to 1.41 us, the shortest the standard allows."""
        while True: yield v.rise("uo0"); v.set("ui0", 1); yield v.delay(us(1.41)); v.set("ui0", 0)
    s.dev(link); s.run(); ok(s); e = s.edges("uo0")[1:]; p = [(a[0], b[0] - a[0]) for a, b in zip(e[::2], e[1::2])]
    assert all(us(1.41) <= w <= us(2.23) for _, w in p), "pulse width"; got = []; i = 0
    while i < len(p):
        t0 = p[i][0]; z = set()
        while i < len(p) and p[i][0] < t0 + 9.5 * T: z.add(round((p[i][0] - t0) / T)); assert abs((p[i][0] - t0) / T - round((p[i][0] - t0) / T)) < .05; i += 1
        got.append(sum(1 << k for k in range(8) if k + 1 not in z))
    eq(got, d, "light pulses"); eq([x >> 23 & 255 for x in rx(s, 1)], d, "received")
@proto("ISO 7816 smart card", "reader (T=0), with card clock", "own")
def _():
    """The card counts the reader's clock edges to time its bits, as a real card does (372 clocks per bit)."""
    s = sim(eng("hdx_uart", BAUD=CLK / 16 / 372, PAR=2, STOP=2, OW=1, PRE=2, QUIET=32000), eng("clkgen", HALF=8), pulls=0xffffff); req = [0, 0xA4, 4, 0, 2]; got = []
    s.eng[1].cfg["owns"] = 0; s.own[2] = 1
    def card(d):
        E = 16 * 372; atr = [0x3B, 0x90, 0x95]
        for _ in req:
            yield d.fall("uio0"); t = d.t; b = []
            for i in range(9): yield d.until(t + E * (1.5 + i)); b.append(d.get("uio0"))
            assert sum(b) % 2 == 0; got.append(num(b[:8])); yield d.until(t + E * 10.4)
        yield d.delay(E * 12)
        for v in [0xA4, 0x90, 0x00]:
            t = d.t; b = [0] + bits(v, 8); b.append(sum(b) & 1)
            for x in b: d.set("uio0", None if x else 0); t += E; yield d.until(t)
            d.set("uio0", None); yield d.delay(2 * E)
    s.dev(card); s.push([len(req) - 1] + req); s.run(cycles=3_000_000); ok(s); eq(got, req); eq([x >> 22 & 255 for x in rx(s)], [0xA4, 0x90, 0])
    c = [t for t, v in s.edges("uo2")][1:]; assert {b - a for a, b in zip(c, c[1:])} == {8}
@proto("AVR UPDI", "programmer", "sigrok:uart")
def _():
    s = hdx([0x55, 0x80], [0x30], 230400, par=2, stop=2, ow=1, BRK=24, MAB=2); an, p = uart_pk(s, "uio0", baudrate=230400, parity="even", stop_bits=2.0)
    eq([x[2][2][0] for x in p if x[2][0] == "DATA"][-3:], [0x55, 0x80, 0x30])
@proto("LocoNet", "send, stops on collision", "sigrok:uart")
def _():
    f = [0x82, 0x7D]
    s = sim(eng("loconet")); s.push([1] + f); s.run(cycles=200000); ok(s); uart_check("uio0", f, s, baudrate=16666); eq(rx(s), [0])
    s = sim(eng("loconet")); s.push([1] + f)
    def other(d): yield d.fall("uio0"); yield d.delay(3600 * 2); d.set("uio0", 0); yield d.delay(3600); d.set("uio0", None)
    s.dev(other); s.run(cycles=200000); ok(s); eq(rx(s), [1 << 31]); e = [t for t, v in s.edges("uio0") if v]; assert max(b[0] - a[0] for a, b in zip(s.edges("uio0"), s.edges("uio0")[1:]) if a[1] == 0) >= 15 * 3600 - 2000, "break after collision"
