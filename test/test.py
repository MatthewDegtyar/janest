"""The whole chip, driven only through its pins. Expected pin edges come from the simulator. Runs on the RTL and on the final netlist."""
import os, random, re, sys, pathlib, cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, Timer
REPO = pathlib.Path(os.environ["REPO"]); sys.path[:0] = [str(REPO / "sw"), str(REPO / "sw/firmware"), str(REPO / "docs/v2/model")]
from pe.asm import assemble
from pe.sim import Engine, Sim
from ping import asm as rv
import ping, tables2, zlib, struct
def eng(n, pins=(), xd=None, **k):
    t = (REPO / f"sw/programs/{n}.pasm").read_text()
    for a, b in pins: t = re.sub(rf"\b{a}\b", b, t)
    return Engine(assemble(t, n, **k), xd)
def bits(sig):
    s = str(sig.value); assert set(s) <= {"0", "1"}, f"unknown value {s}"; return int(s, 2)
class Host:
    """The SPI host. Leaves the other input pins alone."""
    def __init__(s, d): s.d = d; s.ui = 1; s.lv = 0x40; d.ui.value = 0x41
    def put(s): s.d.ui.value = s.ui | s.lv
    async def cmd(s, op, data=0, e=0, i=0):
        w = (op << 5 | e << 3 | i) << 32 | data & 0xffffffff; r = 0; s.lv = 0; s.put(); await ClockCycles(s.d.clk, 6)
        for k in range(40):
            b = (w >> (39 - k) & 1) << 7; s.lv = b; s.put(); await ClockCycles(s.d.clk, 3); await FallingEdge(s.d.clk)
            if k < 32: v = str(s.d.uo.value)[0]; r = r << 1 | (v == "1"); assert v in "01"
            s.lv = b | 0x20; s.put(); await ClockCycles(s.d.clk, 4)
        s.lv = 0; s.put(); await ClockCycles(s.d.clk, 3); s.lv = 0x40; s.put(); await ClockCycles(s.d.clk, 12); return r
    async def reg(s, i, v): await s.cmd(4, v, i=i)
    async def read(s, i): await s.cmd(7, i=i); return await s.cmd(7, i=i)
    async def load(s, n, e, table=None):
        for i, w in enumerate(e.mem): await s.cmd(0, i << 16 | w, n)
        for i, w in enumerate(e.init[:7]): await s.cmd(1, w, n, i)
        if table is not None:
            for i, w in enumerate(e.xt): await s.cmd(2, i << 9 | w, i=table)
async def begin(d):
    cocotb.start_soon(Clock(d.clk, float(os.environ.get("CLK_NS", "16.6")), "ns").start()); h = Host(d); d.uio.value = 0xff; d.loop.value = 0; d.rst_n.value = 0
    await ClockCycles(d.clk, 5); await Timer(3, "ns"); d.rst_n.value = 1; await ClockCycles(d.clk, 5); return h
async def watch(d, pins, n, out, od=0):
    """Edges on the given nets (16-23 = outputs, 8-15 = two-way) for n clocks."""
    last = {p: None for p in pins}
    for t in range(n):
        await FallingEdge(d.clk); v = bits(d.uo) << 16 | bits(d.bus) << 8; assert not bits(d.uio_e) & bits(d.uio_o) & od, "open-drain pin driven high"
        for p in pins:
            b = v >> p & 1
            if b != last[p]:
                if last[p] is not None: out[p].append(t)
                last[p] = b
def owners(m): return sum(v << 2 * p for p, v in m.items())
UART3 = dict(BAUD=3_000_000)
def trio(): return [eng("uart_tx", **UART3), eng("eth_tx", [("uo0", "uo3"), ("uo1", "uo4")]), eng("i2c_ctrl", RATE=400_000)]
OWN = {**{p: 3 for p in range(16)}, 0: 0, 1: 0, 3: 1, 4: 1, 8: 2, 9: 2}
WORDS = [[0x55, 0xA3, 0x00, 0xF0], [63, 0x55555555, 0xD5555555, 0x12345678, 0x9ABCDEF0], [3 << 30 | 0xA7 << 22 | 1 << 21]]
@cocotb.test()
async def three_protocols_at_once(d):
    """UART, 10 Mbit Ethernet and open-drain I2C on three engines together: every pin edge must be where the simulator puts it."""
    h = await begin(d); es = trio()
    for p, v in OWN.items():
        if v < 3: es[v].cfg["owns"] = es[v].cfg.get("owns", 0) | 1 << p
    s = Sim(*es)
    for e, w in enumerate(WORDS): s.push(w, e)
    n = 4500; s.run(cycles=n); pins = [16, 17, 19, 20, 8, 9]; want = {p: [t for t, _ in s.waves[p]][1:] for p in pins}
    for e, x in enumerate(trio()): await h.load(e, x, 1 if e == 1 else None)
    await h.reg(1, owners(OWN)); await h.reg(2, 1 << 18 | 0 << 16 | 0x0300)
    for e, ws in enumerate(WORDS):
        for w in ws[:4]: await h.cmd(3, w, e)
    assert (await h.read(3)) >> 3 & 7 == 0b011, "queue-full flags"
    got = {p: [] for p in pins}; w = cocotb.start_soon(watch(d, pins, n + 700, got, 3)); await h.reg(0, 7); await h.cmd(3, WORDS[1][4], 1); await w
    # the edges count from an unknown start, the same for all three engines
    off = got[16][0] - want[16][0]
    for p in pins:
        k = len(want[p]) - 1; assert k > 3, p; assert [t - off for t in got[p][:k]] == want[p][:k], (p, got[p][:9], want[p][:9], off)
    st = await h.read(3); assert st >> 6 & 7 == 0 and st >> 12 & 7 == 0, f"late or overflow {st:08x}"
    d._log.info(f"three engines: {sum(len(v) - 1 for v in want.values())} edges on 6 pins identical to the simulator")
@cocotb.test()
async def serv_runs_the_chip(d):
    """SERV starts two engines by itself, then answers each UART byte with that byte + 1. Host only loads."""
    h = await begin(d); await h.load(2, eng("uart_rx", BAUD=1_000_000)); await h.load(0, eng("uart_tx", BAUD=1_000_000))
    # command c is written at 0x40000000 + 4c: run = op 4 index 0 (0x80), send to engine 0 = 0x60, drop from engine 2 = 0xb0, mailbox = 0x84
    code, _ = rv("""
        lui  gp, 0x40000
        addi t0, zero, 13           # SERV + engines 0 and 2
        sw   t0, 0x200(gp)
        addi s0, zero, 0
loop:   lw   t0, 12(gp)             # status
        andi t0, t0, 4              # word waiting from engine 2?
        beq  t0, zero, loop
        lw   t1, 8(gp)
        srli t1, t1, 23
        andi t1, t1, 255            # drop the stop bit
        addi t2, zero, 0x99
        beq  t1, t2, sum
        addi t1, t1, 1
        andi t1, t1, 255
        sw   t1, 0x180(gp)
        sw   zero, 0x2c0(gp)
        addi s0, s0, 1
        slli t2, s0, 8
        or   t2, t2, t1
        sw   t2, 0x210(gp)
        jal  zero, loop
sum:    sw   zero, 0x2c0(gp)        # 0x99: add up the 40 words at 0x400 for the mailbox
        addi t0, zero, 0x400
        addi t2, zero, 0x4a0
        addi t1, zero, 0
more:   lw   t3, 0(t0)
        add  t1, t1, t3
        addi t0, t0, 4
        bne  t0, t2, more
        sw   t1, 0x210(gp)
        jal  zero, loop
""", {"MAC": 0, "MYIP": 0})
    await h.reg(3, 0)
    for w in code: await h.cmd(6, w)
    await h.reg(1, owners({**{p: 3 for p in range(16)}, 0: 0, 1: 0})); await h.reg(0, 8)
    for _ in range(100):
        await ClockCycles(d.clk, 100)
        if str(d.uo.value)[-1] == "1": break                      # the UART's idle level shows once the engine is up
    await ClockCycles(d.clk, 3000)
    async def listen(out, n):
        while len(out) < n:
            while bits(d.uo) & 1: await ClockCycles(d.clk, 1)
            await Timer(1500, "ns"); v = 0
            for i in range(8): v |= (bits(d.uo) & 1) << i; await Timer(1000, "ns")
            assert bits(d.uo) & 1, "stop bit"; out.append(v)
    got = []; sent = [0x41, 0xFF, 0x00, 0x7E]; t = cocotb.start_soon(listen(got, len(sent)))
    for b in sent:
        for v in [0] + [b >> i & 1 for i in range(8)] + [1]: h.ui = h.ui & ~1 | v; h.put(); await Timer(1000, "ns")
        await Timer(60, "us")
    for _ in range(100):
        if t.done(): break
        await Timer(2, "us")
    assert got == [(b + 1) & 255 for b in sent], got; m = await h.read(4); assert m == 4 << 8 | 0x7F, hex(m)
    rnd = random.Random(7); ws = [rnd.getrandbits(32) for _ in range(40)]; await h.reg(3, 0x100)   # host writes while SERV runs
    for w in ws: await h.cmd(6, w)
    for v in [0] + [0x99 >> i & 1 for i in range(8)] + [1]: h.ui = h.ui & ~1 | v; h.put(); await Timer(1000, "ns")
    await Timer(200, "us"); assert await h.read(4) == sum(ws) & 0xffffffff, "words written while SERV was running"
    d._log.info(f"SERV answered {len(got)} bytes: {[hex(x) for x in got]}")
@cocotb.test()
async def ethernet_loop_and_live_reload(d):
    """Engine 1 sends a frame, engine 0 receives it on another pin, using both tables. Meanwhile engine 2 keeps a steady clock going,
    before, during and after engine 0's program is replaced."""
    h = await begin(d); d.loop.value = 1; await h.load(0, eng("eth_rx", [("ui0", "ui1")]), 0)
    await h.load(1, eng("eth_tx", [("uo0", "uo3"), ("uo1", "uo4")]), 1); await h.load(2, eng("clkgen", [("uo2", "uo5")], HALF=9))
    await h.reg(1, owners({**{p: 3 for p in range(16)}, 3: 1, 4: 1, 5: 2})); await h.reg(2, 1 << 18)
    body = [0x12345678]                                      # 128 bits with preamble and CRC: fits the 4-word queue
    for w in (63, 0x55555555, 0xD5555555, body[0]): await h.cmd(3, w, 1)
    stop = []; edges = []
    async def steady():
        last = None; t = 0
        while not stop:
            await FallingEdge(d.clk); t += 1; v = bits(d.uo) >> 5 & 1
            if last is not None and v != last: edges.append(t)
            last = v
    await h.reg(0, 4); await ClockCycles(d.clk, 60); w = cocotb.start_soon(steady())
    await h.reg(0, 7); bs = []
    await h.cmd(7, i=0)
    for _ in range(9):
        st = await h.read(3)
        if st & 1: x = await h.read(0); await h.cmd(5, e=0); bs.append(f"{x:032b}"[::-1])
    f = b"".join(x.to_bytes(4, "little") for x in body); import zlib; f += zlib.crc32(f).to_bytes(4, "little"); want = "".join(str(b >> i & 1) for b in f for i in range(8))
    assert len(bs) == 4, bs; head = "".join(bs[:3]); i = head.find("1010101011"); assert i >= 0, bs
    part = head[i + 10:]; assert part == want[:len(part)] and len(part) > 8, (bs, want)
    assert bs[3].endswith(want[len(part):]), ("the last word holds the leftover bits at its top end", bs[3], want[len(part):])
    await h.reg(0, 6); await h.load(0, eng("uart_tx", **UART3)); await h.reg(1, owners({**{p: 3 for p in range(16)}, 0: 0, 5: 2})); await h.reg(0, 7); await h.cmd(3, 0x5A, 0); await ClockCycles(d.clk, 400)
    stop.append(1); await w; gaps = {b - a for a, b in zip(edges, edges[1:])}; assert gaps == {9} and len(edges) > 1000, gaps
    d._log.info(f"Ethernet frame looped back with its CRC; engine 2's clock kept {len(edges)} perfect edges while engine 0 was reprogrammed")

MB, IP = bytes([0x3c, 1, 2, 3, 4, 5]), bytes([192, 168, 7, 1])
def ck(b):
    b += bytes(len(b) & 1); s = sum(struct.unpack(f"!{len(b)//2}H", b))
    while s >> 16: s = (s & 0xffff) + (s >> 16)
    return s ^ 0xffff
def echo(kind, data, src, dst, smac, dmac, ident=0x1234, seq=7):
    c = struct.pack("!BBHHH", kind, 0, 0, ident, seq) + data; c = c[:2] + struct.pack("!H", ck(c)) + c[4:]
    h = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(c), 99, 0, 64, 1, 0, src, dst); f = dmac + smac + b"\x08\0" + h[:10] + struct.pack("!H", ck(h)) + h[12:] + c
    return f + bytes(max(0, 60 - len(f)))
def arp(op, smac, sip, tmac, tip, dst): return dst + smac + b"\x08\x06" + struct.pack("!HHBBH", 1, 0x800, 6, 4, op) + smac + sip + tmac + tip + bytes(18)
async def cable(d, h, frame, rnd, jitter=8.0, ppm=1e-4, cut=None):
    """One frame on ui0 as Manchester edges, each off by a random time. Written from the standard, not from our tables."""
    f = b"\x55" * 7 + b"\xd5" + frame + zlib.crc32(frame).to_bytes(4, "little"); half = 50 * (1 + ppm); hs = []
    for b in f[:cut]:
        for i in range(8): q = b >> i & 1; hs += [1 - q, q]
    hs += [1] * 6; now = 0.0; lv = 0
    for k, v in enumerate(hs + [0]):
        if v != lv:
            t = 100 + k * half + rnd.uniform(-jitter, jitter); await Timer(round((t - now) * 1000), "ps"); now = t; lv = v; h.ui = h.ui & ~1 | v; h.put()
async def pins(d, out, stop):
    while not stop: await FallingEdge(d.clk); out.append(bits(d.uo) & 3)
def frames(w):
    """Frames found on the output pair, decoded without our tables: exactly 3 clocks a half bit, the pins opposite while sending."""
    r = []; i = 0
    while i < len(w):
        if w[i] not in (1, 2): i += 1; continue
        j = i
        while j < len(w) and w[j] in (1, 2): j += 1
        v = [x & 1 for x in w[i:j]]; i = j
        if len(v) < 60: continue                                    # a link pulse
        n = len(v)
        while v[n - 1] == 1 and n > len(v) - 18: n -= 1
        assert (len(v) - 18) % 6 == 0 and v[-18:] == [1] * 18, ("end of frame", len(v)); v = v[:-18]; b = []
        for k in range(0, len(v), 6): x, y = v[k:k + 3], v[k + 3:k + 6]; assert len(set(x)) == len(set(y)) == 1 and x[0] != y[0], ("half bit", k); b.append(y[0])
        by = bytes(sum(b[k + i] << i for i in range(8)) for k in range(0, len(b) - 7, 8)); assert by[:8] == b"\x55" * 7 + b"\xd5", by[:8]; r.append(by[8:])
    return r
async def network(d):
    h = await begin(d); m = dict(zip(("M0", "M1", "M2", "M3", "M4", "M5"), ping.MAC)); rt, tt, r0, t0, c1, c2, poly, init, res = tables2.P["eth"]
    await h.load(0, eng("clkgen", [("uo2", "uo5")], HALF=9)); await h.load(1, eng("eth_pkt_rx", MAX=510, **m)); await h.load(2, eng("eth_pkt_tx"))
    for e in (1, 2):
        for i, v in ((2, poly), (3, init), (4, res)): await h.cmd(1, v, e, i)
    for k, t in enumerate((rt, tt)):
        for i, w in enumerate(t): await h.cmd(2, i << 9 | w, i=k)
    await h.cmd(1, 2 << 2 | 1 << 4 | (1 << 2 | 3 << 4) << 6 | (1 | 2 << 2) << 12 | 4 << 16 | 1 << 28, 3, 3); await h.cmd(1, 1, 3, 7)
    for k, c in ((0, r0), (1, t0)):
        await h.cmd(1, c1, 3, k * 4 + 1); await h.cmd(1, c2, 3, k * 4 + 2); await h.cmd(1, c, 3, k * 4)
    img, _ = ping.image(); await h.reg(3, 0)
    for i in range(0, len(img), 4): await h.cmd(6, int.from_bytes(img[i:i + 4].ljust(4, b"\0"), "little"))
    await h.reg(1, owners({**{p: 3 for p in range(16)}, 0: 2, 1: 2, 5: 0})); await h.reg(0, 15); await Timer(20, "us"); return h
async def steady(d, stop, edges):
    last = None; t = 0
    while not stop:
        await FallingEdge(d.clk); t += 1; v = bits(d.uo) >> 5 & 1
        if last is not None and v != last: edges.append(t)
        last = v
@cocotb.test()
async def ping_with_no_host(d):
    """Ethernet frames arrive on a pin; the chip alone answers ARP and ping, ignores the rest, and the third engine keeps its own protocol going."""
    h = await network(d); rnd = random.Random(int(os.environ.get("PING_SEED", 1))); rb = lambda n: bytes(rnd.getrandbits(8) for _ in range(n)); wave = []; stop = []; edges = []
    a = cocotb.start_soon(pins(d, wave, stop)); b = cocotb.start_soon(steady(d, stop, edges)); me, ip = ping.MAC, ping.IP; want = []
    d1, d2, d3 = rb(56), rb(17), rb(130)
    await cable(d, h, arp(1, MB, IP, bytes(6), ip, b"\xff" * 6), rnd); want.append(arp(2, me, ip, MB, IP, MB)); await Timer(250, "us")
    await cable(d, h, echo(8, d1, IP, ip, MB, me), rnd); want.append(echo(0, d1, ip, IP, me, MB)); await Timer(12, "us")
    await cable(d, h, echo(8, d2, IP, ip, MB, me), rnd); want.append(echo(0, d2, ip, IP, me, MB)); await Timer(600, "us")     # the second lands in the other slot while the first is answered
    x = echo(8, d2, IP, ip, MB, me); bad = bytearray(x); bad[50] ^= 1
    await cable(d, h, echo(8, d2, IP, ip, MB, me[:5] + b"\x77"), rnd); await Timer(15, "us")                                    # for somebody else
    await cable(d, h, x, rnd, cut=40); await Timer(200, "us")                                                                 # cut off: its CRC is wrong
    await cable(d, h, echo(8, d3, IP, ip, MB, me), rnd); want.append(echo(0, d3, ip, IP, me, MB)); await Timer(500, "us")
    stop.append(1); await a; await b; got = frames(wave)
    for g in got: assert zlib.crc32(g[:-4]).to_bytes(4, "little") == g[-4:], "CRC of a reply"
    assert [g[:-4] for g in got] == want, (len(got), len(want), [g.hex() for g in got][:2], want[0].hex())
    gaps = {q - p for p, q in zip(edges, edges[1:])}; assert gaps == {9} and len(edges) > 1000, gaps
    st = await h.read(5); assert st & 0x6f == 0, hex(st)
    d._log.info(f"answered {len(got)} of 6 frames, 2 rightly ignored; engine 0 kept {len(edges)} perfect edges")
@cocotb.test()
async def collision_sends_again(d):
    """Somebody else talks while the chip is sending its reply: it must jam, stop, wait, and then send the whole reply again."""
    h = await network(d); rnd = random.Random(5); wave = []; stop = []; a = cocotb.start_soon(pins(d, wave, stop)); data = bytes(range(100)); me, ip = ping.MAC, ping.IP
    await cable(d, h, echo(8, data, IP, ip, MB, me), rnd); n0 = len(wave)
    for _ in range(4000):
        await ClockCycles(d.clk, 20)
        if sum(x in (1, 2) for x in wave[n0:]) > 1500: break
    else: assert 0, "no reply started"
    await cable(d, h, bytes([7]) * 60, rnd); await Timer(1100, "us"); stop.append(1); await a; got = frames(wave); want = echo(0, data, ip, IP, me, MB)
    assert len(got) == 2, len(got); assert zlib.crc32(got[0][:-4]).to_bytes(4, "little") != got[0][-4:] and len(got[0]) < len(want), "the first try must not look like a good frame"
    assert got[1] == want + zlib.crc32(want).to_bytes(4, "little"), (got[1].hex(), want.hex()); d._log.info("collision: jammed after a part of the frame, then the whole reply sent right")
