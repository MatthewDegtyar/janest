from h import *
def crc8_1w(b):
    c = 0
    for x in b:
        for i in range(8): c = (c >> 1) ^ (0x8C if (c ^ x >> i) & 1 else 0)
    return c
@proto("1-Wire", "controller, standard speed", "sigrok:onewire_link")
def _():
    """DS18B20-style sensor timed from falling edges, at both ends of the standard's 15-60 us window."""
    for w in (16, 58):
        rom = [0x28] + rnd(6); rom.append(crc8_1w(rom)); s = sim(eng("onewire")); D = "uio0"; seen = []
        def dev(d):
            while True:
                yield d.fall(D); t = d.t; yield d.rise(D)
                if d.t - t < us(400): continue
                assert d.t - t >= us(480); yield d.delay(us(w)); d.set(D, 0); yield d.delay(us(100)); d.set(D, None); c = []
                while len(c) < 8:
                    r = yield d.fall(D); yield d.delay(us(w)); c.append(d.get(D))
                seen.append(num(c))
                if num(c) == 0x33:
                    for b in [x for v in rom for x in bits(v, 8)]:
                        yield d.fall(D)
                        if not b: d.set(D, 0); yield d.delay(us(w)); d.set(D, None)
        s.dev(dev); s.push([1 | 0x33 << 1] + [0x1fe] * 8); s.run(); ok(s); r = [x >> 24 for x in rx(s)]
        eq(seen, [0x33]); eq((rx(s)[0] >> 31, r[1]), (0, 0x33)); eq(r[2:], rom)
        an, p = srd.decode(s, "onewire_link", {"owr": D}); assert not texts(an, "warning"), texts(an, "warning"); b = [x[2][1] for x in p if x[2][0] == "BIT"]; eq([num(b[i:i + 8]) for i in range(0, 72, 8)], [0x33] + rom)
@proto("HDMI-CEC", "initiator", "sigrok:cec")
def _():
    f = [0x04, 0x36]; s = sim(eng("cec")); D = "uio0"
    def tv(d):
        n = -1
        while True:
            yield d.fall(D); t = d.t; yield d.rise(D)
            if d.t - t > ms(3): n = 0; continue
            n += 1
            if n % 10 == 9: yield d.fall(D); d.set(D, 0); yield d.delay(ms(1.5)); d.set(D, None); n += 1
    s.dev(tv); s.push([((i == 0) << 10 | b << 2 | (i == len(f) - 1) << 1 | 1) << 21 for i, b in enumerate(f)] * 2); s.run(); ok(s); eq([x & 1 for x in rx(s)], [0] * 4, "acks")
    an, p = srd.decode(s, "cec", {"cec": D}); assert not texts(an, "warning"), texts(an, "warning"); t = " ".join(x for a in an for x in a[3]); assert "04:36" in t or "Standby" in t, t[:400]; assert "ack" in [a[2] for a in an] and "nack" not in [a[2] for a in an]
def ps2_f(b): return [0] + bits(b, 8) + [1 ^ bin(b).count("1") & 1, 1]
@proto("PS/2 keyboard and mouse", "device", "sigrok:ps2")
def _():
    k = [0x1C, 0xF0, 0x1C]; s = sim(eng("ps2_device")); D, C = "uio0", "uio1"; ack = []
    def pc(d):
        yield d.delay(us(200)); d.set(C, 0); yield d.delay(us(100)); d.set(D, 0); d.set(C, None); yield d.delay(5)
        for b in ps2_f(0xED)[1:]: yield d.fall(C); yield d.delay(us(5)); d.set(D, None if b else 0)
        yield d.fall(C); ack.append(d.get(D))
    s.push(k); s.run(cycles=round(us(3400))); an, p = srd.decode(s, "ps2", {"clk": C, "data": D}); eq([int(x.split()[-1], 16) for x in texts(an, "word")], k); assert not texts(an, "parity-err")
    s.dev(pc); s.run(cycles=round(us(3000))); ok(s); eq([x >> 22 & 255 for x in rx(s)], [0xED]); eq(ack, [0])
@proto("PS/2 keyboard and mouse", "host", "own")
def _():
    k = rnd(4); s = sim(eng("ps2_host")); D, C = "uio0", "uio1"; got = []
    def kb(d):
        for b in k:
            yield d.delay(us(300))
            for x in ps2_f(b): d.set(D, None if x else 0); yield d.delay(us(12)); d.set(C, 0); yield d.delay(us(38)); d.set(C, None); yield d.delay(us(26))
            d.set(D, None)
        s.push(0xF4); yield d.fall(C); t = d.t; yield d.rise(C); assert d.t - t >= us(100); eq(d.get(D), 0); g = []; yield d.delay(us(50))
        for i in range(10): d.set(C, 0); yield d.delay(us(40)); d.set(C, None); g.append(d.get(D)); yield d.delay(us(40))
        d.set(D, 0); yield d.delay(us(5)); d.set(C, 0); yield d.delay(us(40)); d.set(C, None); d.set(D, None); got.append(g)
    s.dev(kb); s.run(cycles=round(ms(8))); ok(s); eq([x >> 21 for x in rx(s)], [num(ps2_f(b)) for b in k]); eq(got, [ps2_f(0xF4)[1:]])
@proto("Apple Desktop Bus", "host", "own")
def _():
    s = sim(eng("adb")); D = "uio0"; reply = 0x1234
    def kb(d):
        yield d.fall(D); t = d.t; yield d.rise(D); assert us(776) <= d.t - t <= us(824); yield d.fall(D); b = []
        for i in range(9): t = d.t; yield d.rise(D); w = d.t - t; b.append(int(w < us(50))); assert min(abs(w - us(35)), abs(w - us(65))) < us(3); yield d.fall(D) if i < 8 else d.delay(us(200))
        eq(b, bits(0x2C, 8, 1) + [0])
        for x in [1] + bits(reply, 16, 1) + [0]: d.set(D, 0); yield d.delay(us(35 if x else 65)); d.set(D, None); yield d.delay(us(65 if x else 35))
    s.dev(kb); s.push(0x2C << 24); s.run(); ok(s); eq(rx(s)[0] >> 1 & 0xffff, reply)
def pad(n, v):
    def f(d):
        while True:
            yield d.fall("uo1"); d.set("ui0", v & 1)
            for i in range(1, n + 1): yield d.rise("uo0"); yield d.delay(10); d.set("ui0", v >> i & 1 if i < n else 0)
    return f
@proto("NES / SNES controller", "console", "sigrok:nes_gamepad")
def _():
    for n in (8, 16):
        v = R.getrandbits(n); s = sim(eng("snes", N=n)); s.dev(pad(n, v)); s.push([0, 0]); s.run(); ok(s); eq([x >> (32 - n) for x in rx(s)], [v, v])
        if n == 8:
            an, p = srd.decode(s, "spi", {"clk": "uo0", "miso": "ui0", "mosi": "uo1"}, [("nes_gamepad", {})], cpol=1, cpha=0); t = " ".join(texts(an)); B = "A B Select Start North South West East".split()
            assert all((b in t.split()) == (not v >> i & 1) for i, b in enumerate(B)), (t, bin(v))
@proto("N64 / GameCube controller", "console", "own")
def _():
    s = sim(eng("joybus")); D = "uio0"; rep = R.getrandbits(32)
    def pad(d):
        for _ in range(2):
            c = []
            for _ in range(9): yield d.fall(D); yield d.delay(us(2)); c.append(d.get(D))
            eq(c, bits(1, 8, 1) + [1]); yield d.delay(us(3)); t = d.t
            for b in bits(rep, 32, 1): d.set(D, 0); yield d.until(t + us(1.05 if b else 3.1)); d.set(D, None); t += us(4.1); yield d.until(t)
            d.set(D, 0); yield d.delay(us(2)); d.set(D, None)
    s.dev(pad); s.push([1 << 24 | 31 << 16]); s.run(); s.push([1 << 24 | 31 << 16]); s.run(); ok(s); eq(rx(s), [rep] * 2)
@proto("Commodore IEC bus", "talker", "own")
def _():
    s = sim(eng("iec")); D, C = "uio0", "uio1"; got = []; f = [0x28, 0xF0, 0x55]
    def drive(d):
        d.set(D, 0)
        while True:
            yield d.rise(C); yield d.delay(us(40)); d.set(D, None); eoi = False
            if not (yield d.fall(C, timeout=us(200))): eoi = True; d.set(D, 0); yield d.delay(us(60)); d.set(D, None); yield d.fall(C)
            b = []
            for _ in range(8): yield d.rise(C); b.append(d.get(D)); yield d.fall(C)
            yield d.delay(us(20)); d.set(D, 0); got.append((num(b), eoi, d.get("uio2")))
    s.dev(drive); s.push([f[0], f[1], f[2] | 1 << 8 | 1 << 9]); s.run(cycles=round(ms(8))); ok(s); eq(got, [(f[0], False, 0), (f[1], False, 0), (f[2], True, 1)]); eq(len(rx(s)), 3)
@proto("Wiegand card reader", "receive", "sigrok:wiegand")
def _():
    v = rnd(2, 26); s = sim(eng("wiegand_rx"))
    def rd(d):
        d.set("ui0", 1); d.set("ui1", 1); yield d.delay(us(100))
        for w in v:
            for b in bits(w, 26, 1): d.set(f"ui{b}", 0); yield d.delay(us(40)); d.set(f"ui{b}", 1); yield d.delay(us(300))
            yield d.delay(ms(3))
    s.dev(rd); s.run(cycles=round(ms(26))); ok(s); eq([x & 0x3ffffff for x in rx(s)], v); an, p = srd.decode(s, "wiegand", {"d0": "ui0", "d1": "ui1"}); b = "".join(x for x in texts(an, "bit")); eq(b, "".join(f"{w:026b}" for w in v))
@proto("DHT11 / DHT22 sensor", "controller", "sigrok:am230x")
def _():
    s = sim(eng("dht")); D = "uio0"; b = [0x02, 0x8C, 0x01, 0x5F]; b.append(sum(b) & 255)
    def dht(d):
        yield d.fall(D); t = d.t; yield d.rise(D); assert d.t - t >= ms(1); yield d.delay(us(30)); d.set(D, 0); yield d.delay(us(80)); d.set(D, None); yield d.delay(us(80))
        for x in [y for v in b for y in bits(v, 8, 1)]: d.set(D, 0); yield d.delay(us(50)); d.set(D, None); yield d.delay(us(70 if x else 27))
        d.set(D, 0); yield d.delay(us(50)); d.set(D, None)
    s.dev(dht); s.push(0); s.run(); s.t += 60000; ok(s); eq(rx(s), [0x028C015F, b[4]]); an, p = srd.decode(s, "am230x", {"sda": D}); t = " ".join(texts(an)); assert "65.2" in t and "35.1" in t and "OK" in t, t
@proto("HX711 load cell", "controller", "own")
def _():
    v = rnd(3, 24); s = sim(eng("hx711"))
    def adc(d):
        for x in v:
            d.set("ui0", 1); yield d.delay(us(50)); d.set("ui0", 0)
            for b in bits(x, 24, 1): yield d.rise("uo0"); yield d.delay(6); d.set("ui0", b)
            yield d.rise("uo0"); yield d.delay(6); d.set("ui0", 1)
    s.dev(adc); s.run(); ok(s); eq([x & 0xffffff for x in rx(s)], v); e = s.edges("uo0")[1:]; assert max(b[0] - a[0] for a, b in zip(e, e[1:]) if a[1]) < us(50), "clock high too long powers the chip down"
@proto("Ultrasonic HC-SR04", "controller", "own")
def _():
    dist = [2, 57.3, 400]; s = sim(eng("pulse_time"))
    def echo(d):
        d.set("ui0", 0)
        for c in dist: yield d.rise("uo0"); t = d.t; yield d.fall("uo0"); assert d.t - t >= us(10); yield d.delay(us(450)); d.set("ui0", 1); yield d.delay(us(58.3 * c)); d.set("ui0", 0); yield d.delay(ms(2))
    s.dev(echo)
    for i in range(3): s.push(0); s.run()
    ok(s); g = [((x >> 16) - (x & 0xffff) & 0xffff) * 32 / 60 / 58.3 for x in rx(s)]; assert all(abs(a - b) < .05 for a, b in zip(g, dist)), g
@proto("Quadrature encoder", "receive, 2 MHz edges", "sigrok:graycode")
def _():
    s = sim(eng("quad"), pulls=0); mv = [R.choice((1, 1, 1, 0)) for _ in range(150)]
    def enc(d):
        p = 0; d.set("ui0", 0); d.set("ui1", 0); yield d.delay(50)
        for m in mv: p += 1 if m else -1; a, b = ((0, 0), (1, 0), (1, 1), (0, 1))[p % 4]; d.set("ui0", a); d.set("ui1", b); yield d.delay(30)
        yield d.delay(50)
    s.dev(enc); s.run(cycles=6000); ok(s); eq([x & 1 for x in rx(s)], mv)
    an, p = srd.decode(s, "graycode", {"d0": "ui0", "d1": "ui1"}); c = [int(x) for x in texts(an, "count") if x.lstrip("-").isdigit()]; eq(abs(c[-1]), abs(sum(1 if m else -1 for m in mv[:-1])), "count from decoder, which reports each step at the next one")
@proto("Servo PWM", "send", "sigrok:pwm")
def _():
    s = sim(eng("pwm")); s.push(round(us(1500) / 64)); s.run(cycles=round(ms(30))); s.push(round(us(1000) / 64)); s.run(cycles=round(ms(55))); ok(s); e = s.edges("uo0")[1:]
    r = [t for t, v in e if v]; assert all(abs(b - a - ms(20)) < 70 for a, b in zip(r, r[1:])), "frame time"; w = [(b[0] - a[0]) / 60 for a, b in zip(e[::2], e[1::2])]; assert abs(w[0] - 1500) < 2 and abs(w[-1] - 1000) < 2, w
    an, p = srd.decode(s, "pwm", {"data": "uo0"}); t = texts(an, "duty-cycle"); assert abs(float(t[0][:-1]) - 7.5) < .01 and abs(float(t[-1][:-1]) - 5) < .01, t
@proto("RC PPM", "send and receive", "own")
def _():
    ch = [1000, 1500, 2000, 1234, 1750, 1100, 1900, 1501]; s = sim(eng("ppm_tx"), eng("ppm_rx"), pulls=0); gaps = ch + [6000]; s.push([round(us(g - 300) / 16) for g in gaps * 2])
    def wire(d):
        while True: yield d.edge("uo0"); d.set("ui0", d.get("uo0"))
    s.dev(wire); s.run(); ok(s); e = s.edges("uo0")[1:]; r = [t for t, v in e if v]; g = [(b - a) / 60 for a, b in zip(r, r[1:])]; assert all(abs(x - y) < .5 for x, y in zip(g, gaps * 2)), g
    assert all(abs(b[0] - a[0] - us(300)) < 5 for a, b in zip(e, e[1:]) if a[1]); m = [(x >> 16) * 16 / 60 for x in rx(s, 1)]; assert all(abs(x - y) < .6 for x, y in zip(m, g)), (m, g)
@proto("DShot600 motor control", "send", "own")
def _():
    th = [48, 1047, 2047]; f = []; s = sim(eng("dshot"))
    for t in th: v = t << 1; f.append(v << 4 | (v ^ v >> 4 ^ v >> 8) & 15)
    s.push([x << 16 for x in f]); s.run(); ok(s); e = s.edges("uo0")[1:]; w = [(b[0] - a[0]) for a, b in zip(e[::2], e[1::2])]
    assert all(min(abs(x - us(.625)), abs(x - us(1.25))) <= 1 for x in w), w; b = [int(x > us(.94)) for x in w]; eq([num(b[i:i + 16], 1) for i in range(0, 48, 16)], f); r = [t for t, v in e if v]; assert all(abs(r[i * 16 + 15] - r[i * 16] - 1500) <= 1 for i in range(3)), "600 kbit/s"
@proto("Step / direction motor control", "send", "own")
def _():
    s = sim(eng("step_dir")); s.push([1 | 199 << 1 | 300 << 16, 0 | 49 << 1 | 600 << 16]); pos = 0; s.run(); ok(s)
    for t, v in s.edges("uo0")[1:]: pos += (1 if level(s.edges("uo1"), t) else -1) if v else 0
    eq(pos, 150); e = s.edges("uo0")[1:]; eq({b[0] - a[0] for a, b in zip(e[:300], e[1:300])}, {300})
@proto("WS2812 LEDs", "send", "sigrok:rgb_led_ws281x")
def _():
    px = rnd(6, 24); s = sim(eng("ws2812")); s.push([x << 8 for x in px]); s.run(); s.push(px[0] << 8); s.run(); ok(s); an, p = srd.decode(s, "rgb_led_ws281x", {"din": "uo0"}); assert "reset" in [a[2] for a in an]
    eq([int(x[1:], 16) for x in texts(an, "rgb") if x[0] == "#"][:6], [(x >> 8 & 255) << 16 | (x >> 16) << 8 | x & 255 for x in px]); e = s.edges("uo0")[1:]
    for a, b in zip(e, e[1:]):
        if a[1]: w = (b[0] - a[0]) / .06; assert abs(w - 400) <= 150 or abs(w - 800) <= 150
@proto("HUB75 LED panel at 10 MHz", "send", "own")
def _():
    n = 30; s = sim(eng("hub75")); rows = [[R.getrandbits(6) for _ in range(n)] for _ in range(3)]; seen = []
    for a, r in enumerate(rows): s.push([n - 1] + [sum(c << 6 * j for j, c in enumerate(r[i:i + 5])) for i in range(0, n, 5)] + [a | 300 << 4])
    def panel(d):
        sr = []; lat = None
        while True:
            yield d.edge("uo6", "uo7", "uio4")
            if d.get("uo7"): lat = sr[-n:]; assert d.get("uio4"), "latched while lit"
            elif d.get("uio4") == 0 and lat: seen.append((sum(d.get(f"uio{i}") << i for i in range(4)), lat)); lat = None
            if d.get("uo6") and (not sr or d.t != pt): sr.append(sum(d.get(f"uo{i}") << i for i in range(6))); pt = d.t
            while d.get("uo6"): yield d.fall("uo6")
    s.dev(panel); s.run(); ok(s); eq(seen, list(enumerate(rows)))
@proto("HD44780 character LCD", "send", "own")
def _():
    s = sim(eng("lcd_hd44780")); w = [(0, 0x28), (0, 0x0C)] + [(1, c) for c in b"Hello"]; s.push([(a << 8 | b) << 23 for a, b in w]); s.run(); ok(s); n = []; e = s.edges("uo5"); last = -1e9
    for t, v in e[1:]:
        if v: tr = t; assert t - max(x for x, _ in s.edges("uo4") if x <= t) >= ns(40), "RS set-up"
        else: assert t - tr >= ns(230); n.append((level(s.edges("uo4"), t), sum(level(s.edges(f"uo{i}"), t - 5) << i for i in range(4))))
    eq([(a[0], a[1] << 4 | b[1]) for a, b in zip(n[::2], n[1::2])], w)
@proto("8080-style parallel LCD", "send", "own")
def _():
    v = [(R.getrandbits(1), x) for x in rnd(30)]; s = sim(eng("lcd_8080")); s.push([a | b << 1 for a, b in v]); s.run(); ok(s); g = []; e = s.edges("uio1"); eq(e[0][1], 1)
    for (ta, a), (t, b) in zip(e[1:], e[2:]):
        if b: assert t - ta >= ns(66) - .1; g.append((level(s.edges("uio0"), t), sum(level(s.edges(f"uo{i}"), t) << i for i in range(8)))); assert all(not (ta < x <= t + 1) for i in range(8) for x, _ in s.edges(f"uo{i}")), "data moved near the strobe"
    eq(g, v)
@proto("Centronics printer port", "send", "own")
def _():
    msg = b"Hi there\r\n"; s = sim(eng("centronics")); got = bytearray()
    def prn(d):
        d.set("ui0", 0); d.set("ui1", 1)
        while True:
            yield d.fall("uio0"); t = d.t; yield d.delay(5); d.set("ui0", 1); yield d.rise("uio0"); assert d.t - t >= us(.5); got.append(sum(d.get(f"uo{i}") << i for i in range(8)))
            yield d.delay(us(40)); d.set("ui1", 0); yield d.delay(us(5)); d.set("ui0", 0); yield d.delay(us(5)); d.set("ui1", 1)
    s.dev(prn); s.push(list(msg)); s.run(); ok(s); eq(bytes(got), msg)
