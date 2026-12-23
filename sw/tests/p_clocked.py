from h import *
from p_tier1 import i2c_target, cmd, spi_dev
@proto("Quad SPI flash at 10 MHz", "controller, read", "own")
def _():
    mem = rnd(24); s = sim(eng("qspi_read")); a = 5; n = 12
    def flash(d):
        yield d.fall("uo1"); v = 0
        for i in range(32): yield d.rise("uo0"); v = v << 1 | d.get("uio0")
        eq(v, 0x6B << 24 | a, "command")
        for i in range(8): yield d.rise("uo0")
        for k in range(a, a + n + 1):
            for h in (mem[k] >> 4, mem[k] & 15):
                yield d.fall("uo0"); yield d.delay(1)
                for j in range(4): d.set(f"uio{j}", h >> j & 1)
    s.dev(flash); s.push([0x6B << 24 | a, (n * 2 - 1) << 16]); s.run(cycles=3000); ok(s)
    eq([w >> 24 - 8 * i & 255 for w in rx(s) for i in range(4)][:n], mem[a:a + n]); c = [t for t, v in s.edges("uo0") if v]; eq(min(y - x for x, y in zip(c, c[1:])), 6, "clocks per cycle")
@proto("AVR ISP programming", "programmer", "sigrok:avr_isp")
def _():
    sig = [0x1E, 0x93, 0x0B]; c = [0xAC530000] + [0x30000000 | i << 8 for i in range(3)]; got = []; s = sim(eng("spi_ctrl", BITS=32, HALF=60))
    s.dev(spi_dev, "ui0", "uo1", "uo0", "uo2", 0, 0, [0x5300] + [0x300000 | sig[i] for i in range(3)], 32, got); s.push(c); s.run(); ok(s); eq(got, c); eq([x & 255 for x in rx(s)][1:], sig)
    an, _ = srd.decode(s, "spi", {"clk": "uo1", "mosi": "uo0", "miso": "ui0"}, [("avr_isp", {})]); t = " | ".join(x for a in an for x in a[3][:1]); assert "ATmega8" in t or "1e 93 0b" in t.lower() or "ATtiny85" in t, t
@proto("APA102 LEDs", "send", "own")
def _():
    px = [(R.getrandbits(5), *rnd(3)) for _ in range(5)]; s = sim(eng("spi_ctrl", BITS=32, HALF=3)); s.push([0] + [0xE0000000 | b << 24 | x << 16 | y << 8 | z for b, x, y, z in px] + [0xffffffff]); s.run(); ok(s)
    v = [level(s.edges("uo0"), t) for t, x in s.edges("uo1") if x]; w = [num(v[i:i + 32], 1) for i in range(0, len(v), 32)]; eq(w[0], 0); eq([(x >> 24 & 31, x >> 16 & 255, x >> 8 & 255, x & 255) for x in w[1:-1]], px)
@proto("Microwire", "controller", "sigrok:microwire")
def _():
    """93C46 EEPROM model: READ = 1 10 + 6 address bits, then a dummy 0 and 16 data bits."""
    mem = rnd(64, 16); s = sim(eng("microwire")); A = [3, 17, 60]
    def rom(d):
        d.set("ui0", None)
        for _ in A:
            yield d.rise("uo2"); v = 0
            for _ in range(9): yield d.rise("uo1"); v = v << 1 | d.get("uo0")
            assert v >> 6 == 6; yield d.delay(5); d.set("ui0", 0)
            for i in range(16): yield d.rise("uo1"); yield d.delay(5); d.set("ui0", mem[v & 63] >> (15 - i) & 1)
            yield d.fall("uo2"); d.set("ui0", None)
    s.dev(rom); s.push([(6 << 6 | a) << 23 for a in A]); s.run(); ok(s); eq([x & 0xffff for x in rx(s)], [mem[a] for a in A])
    an, p = srd.decode(s, "microwire", {"cs": "uo2", "sk": "uo1", "si": "uo0", "so": "ui0"}); assert not texts(an, "warning"), an; eq("".join(texts(an, "si-bit"))[-1:] != "", True)
@proto("SSI encoder", "controller", "own")
def _():
    pos = rnd(3, 25); s = sim(eng("ssi"))
    def enc(d):
        d.set("ui0", 1)
        for p in pos:
            yield d.fall("uo0")
            for i in range(25): yield d.rise("uo0"); yield d.delay(8); d.set("ui0", p >> (24 - i) & 1)
            yield d.rise("uo0") if 0 else d.delay(1); t = d.t
            while (yield d.edge("uo0", timeout=us(18))): t = d.t
            d.set("ui0", 1)
    s.dev(enc); s.push([0] * 3); s.run(); ok(s); eq([x & 0x1ffffff for x in rx(s)], pos)
@proto("BiSS-C encoder", "controller, with line delay", "own")
def _():
    for lag in (2, 40, 95):
        pos = rnd(3, 18); s = sim(eng("biss"))
        def enc(d):
            d.set("ui0", 1); q = []
            for k, p in enumerate(pos):
                b = bits(p, 18, 1) + [1, 1]; c = crc(b, 3, 0, 6, 0x3f); c ^= (k == 2)            # last one has a bad CRC
                out = [1, 0, 0, 0, 1, 0] + b + bits(c, 6, 1) + [0]
                for v in out: yield d.rise("uo0"); s.dev(late, d.t + lag, v)
                yield d.delay(us(14)); d.set("ui0", 1)
        def late(d, t, v): yield d.until(t); wire.set("ui0", v)
        wire = s.dev(lambda d: iter([d.delay(1)]) if 0 else enc(d)); s.push([0] * 3); s.run(); ok(s)
        eq([(x >> 9 & 0x3ffff, x & 1) for x in rx(s)], [(p, k != 2) for k, p in enumerate(pos)], f"lag {lag}")
@proto("EnDat 2.2 at 2 MHz", "controller", "own")
def _():
    pos = rnd(3, 25); s = sim(eng("endat"))
    def enc(d):
        for p in pos:
            for _ in range(2): yield d.fall("uo0")
            yield d.rise("uo0"); v = 0
            for _ in range(6): yield d.rise("uo0"); v = v << 1 | d.get("uio0")
            eq(v, 7, "mode command"); yield d.fall("uo0"); yield d.rise("uo0"); d.set("uio0", 0)
            for _ in range(4): yield d.rise("uo0")
            b = [0] + bits(p, 25); st = [1] * 5
            for x in b:                                      # shift register drawn in the encoder's documentation
                fb = st[4] ^ x; st = [fb, st[0] ^ fb, st[1], st[2] ^ fb, st[3]]
            for x in [1] + b + [1 - st[4 - i] for i in range(5)]: yield d.fall("uo0") if 0 else d.rise("uo0"); d.set("uio0", x)
            yield d.rise("uo0"); d.set("uio0", None)
    s.dev(enc); s.push([7 << 26] * 3); s.run(); ok(s); eq([(x >> 1 & 0x1ffffff, x >> 31) for x in rx(s)], [(p, 1) for p in pos], "position, CRC good")
@proto("I2S 48 kHz stereo", "controller, both directions", "sigrok:i2s")
def _():
    L = rnd(12, 32); s = sim(eng("i2s_ctrl")); mic = rnd(12, 32)
    def adc(d):
        for w in mic:
            for i in range(32): yield d.fall("uo1"); yield d.delay(2); d.set("ui0", w >> (31 - i) & 1)
    s.dev(adc); s.push(L); s.run(cycles=8000); ok(s); an, p = srd.decode(s, "i2s", {"sck": "uo1", "ws": "uo2", "sd": "uo0"})
    r = [t for t, v in s.edges("uo1") if v]; T = (r[-1] - r[0]) / (len(r) - 1); assert abs(CLK / T / 64 - 48000) < 5, f"{CLK/T/64} Hz"
    g = [x[2][1][1] if isinstance(x[2][1], (list, tuple)) else x[2][1] for x in p if x[2][0] == "DATA"]; assert any(L[i:i + 4] == g[1:5] for i in range(4)), (g, L)
    got = rx(s); assert any(got[1:9] == mic[i:i + 8] for i in range(4)), ([hex(x) for x in got[:4]], [hex(x) for x in mic[:4]])
@proto("I2S 48 kHz stereo", "receiver", "own")
def _():
    L = rnd(10, 32); s = sim(eng("i2s_target")); T = CLK / 48000 / 128 * 1.001
    def src(d):
        d.set("ui2", 1); d.set("ui1", 0); t = 100; yield d.until(t); ws = 1; b = [x for w in L for x in bits(w, 32, 1)]
        for k in range(-1, len(b)):
            if (k + 1) % 32 == 0: ws ^= 1; d.set("ui2", ws)
            if k >= 0: d.set("ui0", b[k])
            t += T; yield d.until(t); d.set("ui1", 1); t += T; yield d.until(t); d.set("ui1", 0)
    s.dev(src); s.run(); ok(s); eq(rx(s), L)
@proto("S/PDIF 48 kHz", "send", "sigrok:spdif")
def _():
    au = rnd(40, 20); s = sim(eng("spdif_tx")); W = []; tail = dict(B=0b0001, W=0b0100, M=0b0010)   # after 1110: 1000, 0010, 0100, first bit lowest
    for i, a in enumerate(au):
        v = a << 4; v |= (bin(v).count("1") & 1) << 27; W.append(v << 4 | (tail["B"] if i == 0 else tail["W"] if i % 2 else tail["M"]))
    s.push(W); s.run(cycles=40 * 64 * 10); ok(s); an, p = srd.decode(s, "spdif", {"data": "uo0"}); g = [int(x.split()[-1], 16) if "0x" in x else x for x in texts(an, "sample")]
    assert len(g) > 20, (len(g), an[:6]); assert not [x for x in texts(an, "parity") if "rror" in x], "parity"
    eq(sorted(set(texts(an, "preamble"))).__len__() >= 2, True); assert any(g[3:20] == [x << 4 if m else x for x in au[i:i + 17]] for i in range(8) for m in (0, 1)), (g[:5], [hex(x) for x in au[:5]])
@proto("PDM microphone capture", "controller", "own")
def _():
    b = rnd(6, 32); s = sim(eng("pdm_mic"))
    def mic(d):
        for x in [y for w in b for y in bits(w, 32)]: yield d.rise("uo0"); yield d.delay(3); d.set("ui0", x); yield d.fall("uo0")
    s.dev(mic); s.run(cycles=6 * 32 * 20 + 60); ok(s); eq(rx(s)[:6], b)
def tap(d, idcode, log, tck="uo2", tms="uo1", tdi="uo0", tdo="ui0"):
    """IEEE 1149.1 test port with IDCODE and BYPASS, from the standard's state diagram."""
    N = dict(R=("I", "R"), I=("I", "SD"), SD=("CD", "SI"), CD=("HD", "E1D"), HD=("HD", "E1D"), E1D=("PD", "UD"), PD=("PD", "E2D"), E2D=("HD", "UD"), UD=("I", "SD"),
             SI=("CI", "R"), CI=("HI", "E1I"), HI=("HI", "E1I"), E1I=("PI", "UI"), PI=("PI", "E2I"), E2I=("HI", "UI"), UI=("I", "SD"))
    st = "R"; ir = 1; sr = 0
    while True:
        yield d.rise(tck); m, i = d.get(tms), d.get(tdi)
        if st == "CD": sr = idcode if ir == 1 else 0
        elif st == "HD": sr = sr >> 1 | i << (31 if ir == 1 else 0)
        elif st == "CI": sr = 1
        elif st == "HI": sr = sr >> 1 | i << 3
        st = N[st][m]
        yield d.fall(tck); yield d.delay(1)
        if st == "UI": ir = sr; log.append(ir)
        if st == "R": ir = 1
        d.set(tdo, sr & 1 if st in ("HD", "HI") else None)
@proto("JTAG at 5 MHz", "controller", "sigrok:jtag")
def _():
    s = sim(eng("jtag")); log = []; idc = 0x4BA00477; s.dev(tap, idc, log)
    tms = [1] * 5 + [0, 1, 0, 0] + [0] * 31 + [1, 1, 0] + [1, 1, 0, 0] + [0] * 3 + [1, 1, 0] + [0] * 5; tdi = [0] * 47 + [1] * 4 + [0] * 7
    tms += [0] * (64 - len(tms)); tdi += [0] * (64 - len(tdi)); s.push([sum((a | b << 1) << 2 * i for i, (a, b) in enumerate(zip(tdi[k:k + 16], tms[k:k + 16]))) for k in range(0, 64, 16)])
    s.run(); ok(s); o = [x for w in rx(s) for x in bits(w >> 16, 16)]; eq(num(o[9:41]), idc, "IDCODE"); eq(log, [15])
    an, p = srd.decode(s, "jtag", {"tdi": "uo0", "tdo": "ui0", "tck": "uo2", "tms": "uo1"}); q = {x[2][0]: x[2][1] for x in p}; eq(int(q["DR TDO"][0], 2), idc, "decoder"); eq(int(q["IR TDI"][0], 2), 15)
@proto("SWD at 5 MHz", "host, read and write", "sigrok:swd")
def _():
    s = sim(eng("swd")); regs = {}; idc = 0x2BA01477; D = "uio0"; C = "uo0"
    def dp(d):
        ones = 0
        while True:                                          # wait for a line reset: 50 ones, then a request
            yield d.rise(C); b = d.get(D)
            if not b: ones = 0; continue
            ones += 1
            if ones < 50: continue
            while d.get(D): yield d.rise(C)
            break
        while True:
            yield d.rise(C)
            if not d.get(D): continue
            q = []
            for _ in range(7): yield d.rise(C); q.append(d.get(D))
            ap, rnw, a2, a3, par, stop, park = q; assert (ap ^ rnw ^ a2 ^ a3) == par and not stop and park, q; a = a2 << 2 | a3 << 3
            yield d.rise(C)
            for b in (1, 0, 0): d.set(D, b); yield d.rise(C)
            if rnw:
                v = idc if a == 0 else regs.get(a, 0)
                for b in bits(v, 32) + [bin(v).count("1") & 1]: d.set(D, b); yield d.rise(C)
                d.set(D, None); yield d.rise(C)
            else:
                d.set(D, None); yield d.rise(C); g = []
                for _ in range(33): yield d.rise(C); g.append(d.get(D))
                assert sum(g) % 2 == 0, "parity"; regs[a] = num(g[:32])
    rq = lambda r, a: 0x81 | r << 2 | (a >> 2 & 1) << 3 | (a >> 3 & 1) << 4 | ((r ^ a >> 2 ^ a >> 3) & 1) << 5 | r << 8
    s.dev(dp); s.push([0x2ff] * 7 + [0x200]); s.push([rq(1, 0), rq(0, 4), 0x50000001, rq(1, 4)]); s.run(); ok(s)
    r = rx(s); eq([x >> 29 for x in (r[0], r[3], r[4])], [1, 1, 1], "acks"); eq((r[1], r[5]), (idc, 0x50000001)); eq((r[2] >> 31, r[6] >> 31), (0, 0), "parity errors")
    an, p = srd.decode(s, "swd", {"swclk": C, "swdio": D}); t = " ".join(a[3][0] for a in an).upper(); assert "2BA01477" in t and "50000001" in t and "ERR" not in t and "OK" in t, t
@proto("MDIO Ethernet management", "controller", "sigrok:mdio")
def _():
    regs = {(1, 2): 0x0141, (1, 0): 0}; C, D = "uo0", "uio0"; r, w = sim(eng("sync_hdx", HALF=12, MSB=1, W=46, TURN=1, RD=17)), sim(eng("sync_hdx", HALF=12, MSB=1, W=64))
    def phy(d):
        while True:
            n = 0
            while True:
                yield d.rise(C)
                if d.get(D): n += 1
                elif n >= 32: break
                else: n = 0
            b = []
            for _ in range(13): yield d.rise(C); b.append(d.get(D))
            eq(b[0], 1); op = num(b[1:3], 1); a = (num(b[3:8], 1), num(b[8:13], 1))
            if op == 2:
                yield d.rise(C); yield d.delay(4)
                for x in [0] + bits(regs[a], 16, 1): d.set(D, x); yield d.rise(C); yield d.delay(4)
                d.set(D, None)
            else:
                g = []
                for _ in range(18): yield d.rise(C); g.append(d.get(D))
                eq(g[:2], [1, 0]); regs[a] = num(g[2:], 1)
    r.dev(phy); r.push([0xffffffff, (0b0110 << 10 | 1 << 5 | 2) << 18]); r.run(); ok(r); eq(rx(r)[0] & 0xffff, 0x0141)
    w.dev(phy); w.push([0xffffffff, 0b0101 << 28 | 1 << 23 | 0 << 18 | 2 << 16 | 0x9140]); w.run(); ok(w); eq(regs[(1, 0)], 0x9140)
    for s, v in ((r, "0141"), (w, "9140")): an, p = srd.decode(s, "mdio", {"mdc": C, "mdio": D}); t = " ".join(x for a in an for x in a[3]); assert v in t and "rror" not in t, t
@proto("PIC ICSP", "programmer, 2.5 MHz", "own")
def _():
    C, D = "uo0", "uio0"; s = sim(eng("sync_hdx", HALF=12, W=6, RD=16, PHASE=1)); word = 0x2AAB & 0x3fff
    def pic(d):
        q = []
        for _ in range(6): yield d.fall(C); q.append(d.get(D))        # data is taken on the falling edge
        eq(num(q), 4, "read command")
        for b in bits(word << 1, 16): yield d.rise(C); yield d.delay(4); d.set(D, b)
        yield d.fall(C); yield d.delay(6); d.set(D, None)
    s.dev(pic); s.push(4); s.run(); ok(s); eq(rx(s)[0] >> 16 + 1 & 0x3fff, word) if 0 else eq(rx(s)[0] >> 17 & 0x3fff, word)
@proto("Silicon Labs C2", "programmer", "own")
def _():
    """C2 address read: START, instruction 10 (lowest first), turnaround, 8 bits, STOP. The target drives after rising edges."""
    C, D = "uo0", "uio0"; s = sim(eng("sync_hdx", HALF=6, W=3, TURN=1, RD=8, REST=1))
    def c8051(d):
        yield d.rise(C); q = []
        for _ in range(2): yield d.rise(C); q.append(d.get(D))
        eq(num(q), 2, "instruction"); yield d.rise(C)
        for b in bits(0x5C, 8): yield d.delay(3) if 0 else d.delay(2); d.set(D, b); yield d.rise(C)
        d.set(D, None)
    s.dev(c8051); s.push(0b100); s.run(); ok(s); eq(rx(s)[0] >> 24, 0x5C)
@proto("MSP430 Spy-Bi-Wire", "controller", "own")
def _():
    s = sim(eng("sbw")); C, D = "uo0", "uio0"; log = []; idc = 0x89ABCDEF; wire = {"tck": 0}
    # The model turns the three slots back into JTAG signals on spare nets, then reuses the JTAG model.
    def slots(d):
        d.set("ui2", 0)
        while True:
            yield d.fall(C); d.set("ui1", d.get(D)); yield d.rise(C); yield d.fall(C); assert d.t; d.set("ui3", d.get(D)); d.set("ui2", 1) ; yield d.rise(C)
            yield d.fall(C); d.set("ui2", 0); yield d.delay(3); d.set(D, d.get("ui4")); yield d.rise(C); yield d.delay(3); d.set(D, None)
    s.dev(slots); s.dev(tap, idc, log, "ui2", "ui1", "ui3", "ui4"); tms = [1] * 5 + [0, 1, 0, 0] + [0] * 31 + [1, 1, 0]; tms += [0] * (48 - len(tms))
    s.push([sum(m << 2 * i for i, m in enumerate(tms[k:k + 16])) for k in range(0, 48, 16)]); s.run(); ok(s); o = [x for w in rx(s) for x in bits(w >> 16, 16)]; eq(num(o[8:40]), idc)
    e = s.edges(C); assert max(b[0] - a[0] for a, b in zip(e, e[1:]) if a[1] == 0) < us(7), "clock low too long: chip would leave this mode"
@proto("SMBus / PMBus", "controller, with packet error code", "sigrok:i2c")
def _():
    s = sim(eng("i2c_ctrl", RATE=100000)); mem = {}; s.dev(i2c_target, "uio0", "uio1", 0x5B, mem, 300); b = [0xB6, 0x07, 0x34, 0x12]; pec = crc([x for v in b for x in bits(v, 8, 1)], 7, 0, 8)
    s.push([cmd(b[0], 1)] + [cmd(x) for x in b[1:]] + [cmd(pec, 0, 1)]); s.run(); ok(s); eq([mem[7 + i] for i in range(3)], [0x34, 0x12, pec]); eq([x & 1 for x in rx(s)], [0] * 5)
    an, p = srd.decode(s, "i2c", {"scl": "uio1", "sda": "uio0"}); d = [x[2][1] for x in p if x[2][0] == "DATA WRITE"]; eq(crc([x for v in [0xB6] + d for x in bits(v, 8, 1)], 7, 0, 8), 0, "PEC over the decoded bytes")
@proto("TM1637 display", "controller", "own")
def _():
    s = sim(eng("tm1637")); seg = [0x3F, 0x06, 0x5B, 0x4F]; D, C = "uio0", "uio1"; log = []
    def disp(d):
        while True:
            yield d.fall(D)
            if not d.get(C): continue
            f = []; stop = False
            while not stop:
                b = []
                while len(b) < 8:
                    yield d.rise(C); b.append(d.get(D)); yield d.edge(C, D)
                    if d.get(C): stop = True; break
                if stop: break
                yield d.delay(10); d.set(D, 0); yield d.rise(C); yield d.fall(C); yield d.delay(5); d.set(D, None); f.append(num(b))
            log.append(f)
    w = lambda b, st=0, sp=0: st | sp << 1 | b << 2 | 1 << 10
    s.dev(disp); s.push([w(0x40, 1, 1), w(0xC0, 1)] + [w(x) for x in seg[:-1]] + [w(seg[-1], 0, 1), w(0x8F, 1, 1)]); s.run(); ok(s); eq(log, [[0x40], [0xC0] + seg, [0x8F]]); eq([x >> 31 for x in rx(s)], [0] * 7, "acks")
