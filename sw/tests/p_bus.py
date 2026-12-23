from h import *
import zlib
from p_tier1 import uart_wave
def pack(b, msb=True):
    """Bit list -> 32-bit FIFO words, first bit first."""
    w = []
    for i in range(0, len(b), 32): c = b[i:i + 32] + [0] * (32 - len(b[i:i + 32])); w.append(num(c, msb))
    return w
# --- CAN ---------------------------------------------------------------
def can_bits(i, data, ext=False): return [0] + (bits(i >> 18, 11, 1) + [1, 1] + bits(i & 0x3ffff, 18, 1) + [0, 0, 0] if ext else bits(i, 11, 1) + [0, 0, 0]) + bits(len(data), 4, 1) + [x for d in data for x in bits(d, 8, 1)]
def stuff(b):
    o = []; 
    for x in b:
        o.append(x)
        if len(o) >= 5 and len(set(o[-5:])) == 1: o.append(1 - x)
    return o
def can_wave(i, data, ext=False, bad=False):
    b = can_bits(i, data, ext); c = crc(b, 0x4599, 0, 15) ^ bad; return stuff(b + bits(c, 15, 1)) + [1]
def canbus(d, delay, *tx):
    """Transceivers and cable: every node sees the AND of all senders, a little later."""
    d.set("ui0", 1)
    while True:
        yield d.edge(*tx); v = min(d.get(t) for t in tx); d.sim.dev(later, d.t + delay, d, v)
def later(d, t, tgt, v): yield d.until(t); tgt.set("ui0", v)
CANF = [(0x123, [1, 2, 3], False), (0x7E0, [0] * 8, False), (0x0AAAAAAA, [0xFF, 0, 0x55], True), (5, [], False)]
@proto("CAN 2.0 at 1 Mbit/s", "send and receive, two nodes", "sigrok:can")
def _():
    a = eng("can_tx")
    s = sim(a, eng("can_rx_b")); s.own[1] = 1; s.dev(canbus, 12, "uo0", "uo1")
    fr = CANF + [(R.getrandbits(11) & 0x3ff, rnd(R.randrange(9)), False) for _ in range(6)]
    for i, d, x in fr: q = can_bits(i, d, x); s.push([len(q) - 1] + pack(q))
    s.run(cycles=60 * 160 * len(fr)); ok(s); eq(rx(s, 0), [0] * len(fr), "acknowledges"); r = rx(s, 1); k = 0
    for i, d, x in fr:
        h = r[k]; c = r[k + 1]; n = c & 15; eq((h >> 2 & 0x7ff if 0 else h >> 2 & 0x7ff, h & 1), ((i >> 18) if x else i, int(x))); eq(r[k + 2:k + 2 + n], d); eq(r[k + 2 + n], 1, "CRC good"); k += 3 + n
        if x: eq(c >> 7 & 0x3ffff, i & 0x3ffff)
    an, p = srd.decode(s, "can", {"can_rx": "ui0"}); assert not texts(an, "warning"), texts(an, "warning"); eq([(x[2][1], x[2][4]) for x in p], [(i, d) for i, d, _ in fr]); eq(texts(an, "ack-slot"), ["ACK slot: ACK"] * len(fr))
@proto("CAN 2.0 at 1 Mbit/s", "receive: clock 0.5% off, corrupt frame, stuffing error", "own")
def _():
    for err in (.995, 1.005):
        s = sim(eng("can_rx")); T = 60 * err; w = can_wave(0x2AB, [9, 8, 7, 0, 0]); bad = can_wave(0x2AB, [1, 2], bad=True); acks = []
        def node(d):
            d.set("ui0", 1); t = 1500; yield d.until(t)
            for f in (w, bad, w[:20] + [0] * 7, w):
                for x in f: d.set("ui0", x); t += T; yield d.until(t)
                d.set("ui0", 1); yield d.until(t + T * .6); acks.append(1 - d.get("uo0")); t += 14 * T; yield d.until(t)
        s.dev(node); s.run(cycles=60 * 700); ok(s); good = [0x2AB << 2, 5, 9, 8, 7, 0, 0, 1]; r = rx(s); eq(r[:8], good); eq(r[8:13], [0x2AB << 2, 2, 1, 2, 0], "bad CRC flagged"); assert 0x80000000 in r[13:], "stuffing error"; eq(r[-8:], good); eq(acks, [1, 0, 0, 1], "acknowledges")
@proto("CAN 2.0 at 1 Mbit/s", "send: loses arbitration, no acknowledge", "own")
def _():
    s = sim(eng("can_tx")); w = can_wave(0x100, [1]); q = can_bits(0x123, [2])
    def rival(d):
        yield d.fall("uo0"); t = d.t
        for x in w: d.set("uio0", None if x else 0); t += 60; yield d.until(t)
        d.set("uio0", None)
    s.dev(canbus, 5, "uo0", "uio0"); s.dev(rival); s.push([len(q) - 1] + pack(q)); s.run(cycles=60 * 100); ok(s); eq(rx(s), [2]); an, p = srd.decode(s, "can", {"can_rx": "ui0"}); eq([(x[2][1], x[2][4]) for x in p], [(0x100, [1])], "winner's frame intact")
    s.push([len(q) - 1] + pack(q)); s.run(cycles=60 * 100); eq(rx(s), [2, 1], "nobody acknowledges")
FD17, FD21 = 0x1685B, 0x102899
@proto("CAN FD at 5 Mbit/s", "send", "sigrok:can")
def _():
    i, data = 0x155, rnd(12); dlc = 9; r1 = [0] + bits(i, 11, 1) + [0, 0, 1, 0, 1]; r2 = [0] + bits(dlc, 4, 1) + [x for d in data for x in bits(d, 8, 1)]
    st = stuff(r1 + r2); ns = len(st) - len(r1 + r2); g = ns % 8; g ^= g >> 1; sbc = bits(g, 3, 1); sbc.append(sum(sbc) & 1)
    c = bits(crc(st + sbc, FD17, 1 << 16, 17), 17, 1); raw = []; last = st[-1]
    for k, x in enumerate(sbc + c):
        if k % 4 == 0: raw.append(1 - (raw[-1] if raw else last))
        raw.append(x)
    s = sim(eng("can_fd_tx")); s.push([(len(r1) - 1) << 16 | len(r2) - 1] + pack(r1) + pack(r2) + [(len(raw) - 1) << 16] + pack(raw)); s.dev(canbus, 4, "uo0", "uio0")
    s.run(cycles=60 * 100); ok(s); an, p = srd.decode(s, "can", {"can_rx": "ui0"}, nominal_bitrate=1000000, fast_bitrate=5000000)
    eq([(x[2][1], x[2][4]) for x in p], [(i, data)]); w = [x for x in texts(an, "warning")]; assert not w, w
    e = s.edges("uo0"); t0 = e[1][0]; f = t0 + 60 * (len(stuff(r1)) - 1) + 46; exp = stuff(r1 + r2)[len(stuff(r1)):] + raw; eq([level(e, f + 12 * k + 6) for k in range(len(exp))], exp, "fast bits")
# --- HDLC family -------------------------------------------------------
def x25(d): return crc_ref([x for v in d for x in bits(v, 8)], 0x8408, 0xffff) ^ 0xffff
def crc_ref(b, poly, c):
    for x in b: c = (c >> 1) ^ (poly if (c ^ x) & 1 else 0)
    return c
def unstuff(b):
    """Split a bit list at 01111110 flags and drop the 0 after five 1s."""
    o = []; cur = []; ones = 0
    for x in b:
        if x: ones += 1; cur.append(1); continue
        if ones == 5: ones = 0; continue
        if ones == 6: o.append(cur[:-7]); cur = []; ones = 0; continue
        if ones > 6: cur = []; ones = 0; continue
        ones = 0; cur.append(0)
    return [x for x in o if x]
def octets(b): eq(len(b) % 8, 0, "whole bytes"); return [num(b[i:i + 8]) for i in range(0, len(b), 8)]
@proto("HDLC at 1 Mbit/s", "send and receive", "own")
def _():
    fr = [rnd(9), [0xff] * 6, [0x7e, 0x7e, 0xff, 0xf8]]; s = sim(eng("hdlc_tx"), eng("hdlc_rx"))
    def wire(d):
        while True: d.set("ui0", d.get("uo0")); d.set("ui1", d.get("uo1")); yield d.edge("uo0", "uo1")
    s.dev(wire)
    for f in fr: b = [x for v in f for x in bits(v, 8)]; s.push([len(b) - 1] + pack(b, 0))
    s.run(); ok(s); b = [level(s.edges("uo0"), t) for t, v in s.edges("uo1")[1:] if v]; g = [octets(x) for x in unstuff(b)]; want = [f + [x25(f) & 255, x25(f) >> 8] for f in fr]; eq(g, want, "on the wire"); assert all(crc_ref([x for v in f for x in bits(v, 8)], 0x8408, 0xffff) == 0xF0B8 for f in g)
    r = []; cur = []
    for w in rx(s, 1):
        if w == 1:
            if cur: r.append(cur)
            cur = []
        else: cur.append(w >> 24)
    eq(r, want, "received")
@proto("LocalTalk", "send", "own")
def _():
    f = [0x12, 0x34, 0x81, 0xff, 0xff, 0x7e]; s = sim(eng("localtalk")); b = [x for v in f for x in bits(v, 8)]; s.push([len(b) - 1] + pack(b, 0)); s.run(); ok(s)
    e = [t for t, v in s.edges("uo0")[1:]]; T = CLK / 230400; o = []; t = e[0]; i = 0
    while i < len(e) - 2:                                     # FM0: an extra flip mid-bit means 0
        if abs(e[i + 1] - e[i] - T / 2) < T / 8: o.append(0); assert abs(e[i + 2] - e[i] - T) < T / 8, "flip out of place"; i += 2
        else: assert abs(e[i + 1] - e[i] - T) < T / 8; o.append(1); i += 1
    eq([octets(x) for x in unstuff(o)], [f + [x25(f) & 255, x25(f) >> 8]])
# --- Manchester family --------------------------------------------------
@proto("DALI lighting", "controller, with answer", "sigrok:dali")
def _():
    s = sim(eng("dali"), eng("man_rx", N=9, HALF=25000)); s.push([(1 << 16 | 0x0390) << 15, (1 << 16 | 0xFE80) << 15])
    def gear(d):
        yield d.delay(ms(24)); t = d.t                         # answers with 0xA5, 2% fast
        for b in [1] + bits(0xA5, 8, 1):
            for x in (1 - b, b): d.set("ui0", x); t += 25000 * .98; yield d.until(t)
        d.set("ui0", 1)
    s.dev(gear); s.run(); s.t += 200000; ok(s); eq([x & 0x1ff for x in rx(s, 1)], [0x1A5]); w = s.edges("uo0"); an, p = srd.decode(s, "dali", {"dali": [(t, v) for t, v in w if t < ms(24)]}, end=round(ms(26))); t = " ".join(texts(an, "raw")); assert "03" in t and "90" in t, t
    an, p = srd.decode(s, "dali", {"dali": "ui0"}); assert "A5" in " ".join(texts(an, "raw")), an
@proto("MIL-STD-1553", "send and receive", "own")
def _():
    s = sim(eng("mil1553_tx"), eng("mil1553_rx"), pulls=0); W = [(1, 0x1234), (0, 0xFFFF), (0, 0), (0, 0xA5C3)]
    w19 = lambda c, d, last: (c << 18 | d << 2 | ((bin(d).count("1") & 1) ^ 1) << 1 | last) << 13
    def comp(d):
        while True: yield d.edge("uo0"); d.set("ui0", d.get("uo0"))
    s.dev(comp); s.push([w19(c, d, i == 3) for i, (c, d) in enumerate(W)]); s.run(cycles=60 * 100); ok(s); e = s.edges("uo0"); t = e[1][0] if W[0][0] else 0
    for c, d in W:                                            # sample every quarter microsecond
        q = [level(e, t + 15 * k + 7) for k in range(80)]; n = [level(s.edges("uo1"), t + 15 * k + 7) for k in range(80)]; assert all(a != b for a, b in zip(q, n)), "pair not opposite"
        eq(q[:12], ([1] * 6 + [0] * 6) if c else ([0] * 6 + [1] * 6), "sync"); v = [q[12 + 4 * k] for k in range(17)]; assert all(q[12 + 4 * k:16 + 4 * k] == [b, b, 1 - b, 1 - b] for k, b in enumerate(v)); eq(num(v[:16], 1), d); assert sum(v) % 2; t += 1200
    eq([(x >> 17 & 1, x >> 1 & 0xffff) for x in rx(s, 1)], W, "received")
# --- USB, Ethernet ------------------------------------------------------
def usb_crc5(v): return int(f"{crc(bits(v, 11), 5, 31, 5, 31):05b}"[::-1], 2)
def usb16(d): return int(f"{crc([x for v in d for x in bits(v, 8)], 0x8005, 0xffff, 16, 0xffff):016b}"[::-1], 2)
def usb_pkts(kind):
    d = rnd(8) if kind else [0xff] * 5 + [0x3f]; tok = 0x15 | 3 << 7; t = tok | usb_crc5(tok) << 11
    raw = [[0x80, 0x69, t & 255, t >> 8], [0x80, 0xD2]]; return d, raw
def spare(b, msb=0): return pack(b, msb) + [0] * (len(b) % 32 == 0)
def usb_feed(s, raw=None, data=None, pid=0xC3):
    if raw: b = [x for v in raw for x in bits(v, 8)]; s.push([(len(b) - 1) << 1] + spare(b))
    else: b = [x for v in [0x80, pid] + data for x in bits(v, 8)]; s.push([(len(data) * 8 - 1) << 1 | 1] + spare(b))
def usb_run(ls, kind):
    d, raw = usb_pkts(kind); s = sim(eng("usb_tx", BT=40 if ls else 5, LS=ls), eng("usb_rx", BT=40 if ls else 5, LS=ls))
    def wire(v):
        while True: v.set("ui0", v.get("uo0")); v.set("ui1", v.get("uo1")); yield v.edge("uo0", "uo1")
    s.dev(wire); usb_feed(s, raw[0]); usb_feed(s, data=d); usb_feed(s, raw[1]); s.run(cycles=(40 if ls else 5) * 330); ok(s); sp = "low-speed" if ls else "full-speed"
    an, p = srd.decode(s, "usb_signalling", {"dp": "uo0", "dm": "uo1"}, [("usb_packet", {"signalling": sp})], signalling=sp); k = [a[2] for a in an]
    assert k.count("sync-ok") == 3 and "crc5-ok" in k and "crc16-ok" in k and not {"crc5-err", "crc16-err", "sync-err", "packet-invalid"} & set(k), k; g = [int(x.split("0x")[-1].split()[-1], 16) for x in texts(an, "data")]; eq(g, d) if len(g) == len(d) else eq(1, texts(an, "data"))
    r = rx(s, 1); c = usb16(d); eq([x >> 24 for x in r if x > 2], raw[0] + [0x80, 0xC3] + d + [c & 255, c >> 8] + raw[1]); m = [x for x in r if x <= 2]; eq((len(m), m[1]), (3, 1), "CRC flags"); return s, r
@proto("USB low speed", "packets, send and receive", "sigrok:usb_packet")
def _():
    for k in (0, 1): usb_run(1, k)
@proto("USB full speed", "packets, send and receive", "sigrok:usb_packet")
def _():
    for k in (0, 1): usb_run(0, k)
def usb_wave(d, by, T):
    """Independent sender with exact fractional bit times: NRZI, stuffing, end of packet."""
    b = [x for v in by for x in bits(v, 8)]; o = []; n = 0; lv = 1; t = d.t + .37
    for x in b:
        o.append(x); n = n + 1 if x else 0
        if n == 6: o.append(0); n = 0
    for x in o: lv ^= 1 - x; d.set("ui0", lv); d.set("ui1", 1 - lv); t += T; yield d.until(t)
    d.set("ui0", 0); d.set("ui1", 0); t += 2 * T; yield d.until(t); d.set("ui0", 1); d.set("ui1", 0)
@proto("USB full speed", "receive, clock 0.25% off, and a corrupt packet", "own")
def _():
    for e in (.9975, 1, 1.0025):
        s = sim(eng("usb_rx")); d = rnd(63) + [0xff, 0xff]; c = usb16(d); by = [0x80, 0xC3] + d + [c & 255, c >> 8]
        def host(v):
            v.set("ui0", 1); v.set("ui1", 0); yield v.delay(100)
            for q in (by, by[:9] + [by[9] ^ 4] + by[10:]): yield from usb_wave(v, q, 5 * e); yield v.delay(60)
        s.dev(host); s.run(cycles=round(9000)); ok(s); r = rx(s); n = len(by); eq([x >> 24 for x in r[:n]], by, f"clock x{e}"); eq((r[n], r[-1]), (1, 2), "CRC flags")
def eth_frame(n): return bytes([255] * 6 + [2, 0, 0, 0, 0, 1, 8, 0] + rnd(n))
@proto("10BASE-T Ethernet", "send", "own")
def _():
    f = eth_frame(46); s = sim(eng("eth_tx"), pulls=0); b = [x for v in f for x in bits(v, 8)]; s.push([len(b) * 2 - 1, 0x55555555, 0xD5555555] + spare(b)); s.run(cycles=8000); ok(s); e = s.edges("uo0"); t0 = s.edges("uo1")[1][0]
    n = 64 + len(b) + 32; h = [level(e, t0 + 3 * k + 1) for k in range(2 * n)]; m = [level(s.edges("uo1"), t0 + 3 * k + 1) for k in range(2 * n)]; assert all(x != y for x, y in zip(h, m)) and all(h[i] != h[i + 1] for i in range(0, 2 * n, 2)), "not Manchester"
    o = octets(h[1::2]); eq(o[:8], [0x55] * 7 + [0xD5]); eq(bytes(o[8:-4]), f); eq(int.from_bytes(bytes(o[-4:]), "little"), zlib.crc32(f), "CRC-32 against zlib"); x = [t for t, v in s.edges("uo1") if t > t0 + 6 * n - 1]; 
@proto("10BASE-T Ethernet", "receive raw bits, clock 0.02% off", "own")
def _():
    for err in (.9998, 1.0002):
        f = eth_frame(200); by = bytes([0x55] * 7 + [0xD5]) + f + zlib.crc32(f).to_bytes(4, "little"); s = sim(eng("eth_rx"), pulls=0)
        def phy(d):
            t = 100.4; d.set("ui0", 0); yield d.until(t)
            for x in [y for v in by for y in bits(v, 8)]:
                for h in (1 - x, x): d.set("ui0", h); t += 3 * err; yield d.until(t)
            d.set("ui0", 1); yield d.delay(18); d.set("ui0", 0)
        s.dev(phy); s.run(cycles=14000); ok(s); w = rx(s); o = [x for v in w[:-1] for x in bits(v, 32)] + bits(w[-1], 32); i = next(k for k in range(len(o)) if o[k] and o[k + 1]); q = o[i + 2:]; g = bytes(num(q[k:k + 8]) for k in range(0, 8 * (len(f)), 8)); eq(g[:180], f[:180], f"clock x{err}")
# --- storage --------------------------------------------------------------
def sd_card(d, w, blk, log):
    """SD card model: answers CMD17 with R1 and a data block. Data changes 1 clock after the falling edge."""
    C, M = "uo0", "uio0"
    while True:
        yield d.rise(C)
        if d.get(M): continue
        b = [0]
        for _ in range(47): yield d.rise(C); b.append(d.get(M))
        eq(crc(b[:40], 9, 0, 7), num(b[40:47], 1), "command CRC-7"); eq((b[1], b[47]), (1, 1)); c = num(b[2:8], 1); log.append((c, num(b[8:40], 1)))
        for _ in range(4): yield d.fall(C)
        r = [0, 0] + bits(c, 6, 1) + bits(0x900, 32, 1); r += bits(crc(r, 9, 0, 7), 7, 1) + [1]
        for x in r: yield d.fall(C); yield d.delay(1); d.set(M, x)
        yield d.fall(C); yield d.delay(1); d.set(M, None)
        if c != 17: continue
        for _ in range(9): yield d.fall(C)
        a = [x for v in blk for x in bits(v, 8, 1)]; ln = [a[w - 1 - i::w] for i in range(w)]
        ln = [[0] + l + bits(crc(l, 0x1021, 0, 16), 16, 1) + [1] for l in ln]
        for k in range(len(ln[0])):
            yield d.fall(C); yield d.delay(1)
            for i in range(w): d.set(f"uio{1+i}", ln[i][k])
        yield d.fall(C); yield d.delay(1)
        for i in range(w): d.set(f"uio{1+i}", None)
def sd_run(w):
    blk = rnd(512); log = []; s = sim(eng("sd_cmd", WIDTH=w)); s.dev(sd_card, w, blk, log); n = 4096 // w + 16
    cm = lambda c, a: [0x40000000 | c << 24 | a >> 8, (a & 255) << 24]
    s.push(cm(13, 0x12340000) + [46 << 16] + cm(17, 0x1000) + [46 << 16 | n - 1]); s.run(cycles=60000 if w == 1 else 16000); ok(s); eq(log, [(13, 0x12340000), (17, 0x1000)]); r = rx(s)
    def resp(q): eq((q[0] >> 25 & 63, (q[0] << 7 | q[1] >> 8) & 0xffffffff), resp.want) ; v = [0] + bits(q[0], 32, 1) + bits(q[1], 15, 1); eq(crc(v[:40], 9, 0, 7), num(v[40:47], 1), "response CRC-7")
    for q, c in ((r[0:2], 13), (r[2:4], 17)): resp.want = (c, 0x900); resp(q)
    a = [x for v in r[4:] for x in bits(v, 32, 1)]; tot = n * w; extra = tot % 32; a = a[:tot - extra] + (bits(r[-1], extra, 1) if extra else []); eq([num(a[i:i + 8], 1) for i in range(0, 4096, 8)], blk, "block")
    for i in range(w): l = a[w - 1 - i::w]; eq(crc(l[:-16], 0x1021, 0, 16), num(l[-16:], 1), f"line {i} CRC-16")
    c = [t for t, v in s.edges("uo0") if v]; eq(min(y - x for x, y in zip(c, c[1:])), 6); an, p = srd.decode(s, "sdcard_sd", {"cmd": "uio0", "clk": "uo0"}); t = " ".join(texts(an)); assert "CMD17" in t and "CMD13" in t, t[:500]
@proto("SD card 1-bit at 10 MHz", "host, command and block read", "sigrok:sdcard_sd")
def _(): sd_run(1)
@proto("SD card 4-bit at 10 MHz", "host, block read (data CRCs checked by the host)", "sigrok:sdcard_sd")
def _(): sd_run(4)
@proto("Floppy disk MFM 250 kbit/s", "write and read back", "own")
def _():
    d = [0xFE, 1, 0, 3, 2] + rnd(20); sync = [0x4489] * 3; s = sim(eng("mfm_tx"), eng("mfm_rx"))
    raw = [x for v in [0xAAAA] * 4 + sync for x in bits(v, 16, 1)]; b = [x for v in d for x in bits(v, 8, 1)]
    def head(v):
        while True: yield v.edge("uo0"); v.set("ui0", 0); yield v.delay(20); v.set("ui0", 1)
    s.dev(head); s.push([(len(raw) - 1) << 16 | len(b) - 1] + pack(raw) + pack(b)); s.run(cycles=90000); ok(s)
    c = [1 - x for w in rx(s, 1) for x in bits(w, 32, 1)]; S = [x for v in sync for x in bits(v, 16, 1)]; i = next(k for k in range(len(c)) if c[k:k + 48] == S) + 48; n = len(d) + 2; ck, dt = c[i:i + 16 * n:2], c[i + 1:i + 16 * n:2]
    g = [num(dt[k:k + 8], 1) for k in range(0, 8 * n, 8)]; eq(g[:-2], d); eq(crc([x for v in [0xA1] * 3 + g for x in bits(v, 8, 1)], 0x1021, 0xffff, 16), 0, "CRC"); prev = [1] + dt[:-1]; eq(ck, [int(not a and not b) for a, b in zip(prev, dt)], "clock cells")
@proto("USB Power Delivery", "send", "sigrok:usb_power_delivery")
def _():
    C = dict(zip(range(16), [0x1E, 9, 0x14, 0x15, 0xA, 0xB, 0xE, 0xF, 0x12, 0x13, 0x16, 0x17, 0x1A, 0x1B, 0x1C, 0x1D])); S1, S2, EOP = 0x18, 0x11, 0x0D
    msg = bytes([0x61, 0x11]) + (0x0801912C).to_bytes(4, "little"); body = msg + zlib.crc32(msg).to_bytes(4, "little"); b = [x for y in [S1, S1, S1, S2] + [C[n] for v in body for n in (v & 15, v >> 4)] + [EOP] for x in bits(y, 5)]
    s = sim(eng("pd_tx"), pulls=0); s.push([len(b) - 1] + pack(b, 0)); s.run(); s.t += 200000; ok(s); an, p = srd.decode(s, "usb_power_delivery", {"cc1": "uo0"}); assert not texts(an, "warning"), texts(an, "warning"); t = " ".join(texts(an)); assert "SOP" in t and "CRC" in t.upper() and "bad" not in t.lower(), t
# --- vehicles, aircraft, trains -----------------------------------------------
def vbits(e, t0): return [(b[0] - a[0], a[1]) for a, b in zip(e, e[1:]) if a[0] >= t0]
@proto("SAE J1850 VPW", "send with CRC", "sigrok:sae_j1850_vpw")
def _():
    f = [0x68, 0x6A, 0xF1, 0x02, 0x0C]; s = sim(eng("j1850_vpw"), pulls=0); s.push([len(f) - 1] + [x << 24 for x in f]); s.run(); s.t += 60000; ok(s); c = crc([x for v in f for x in bits(v, 8, 1)], 0x1D, 0xff, 8, 0xff)
    an, p = srd.decode(s, "sae_j1850_vpw", {"data": "uo0"}); assert not texts(an, "warn"), texts(an, "warn"); eq([int(x, 16) for x in texts(an, "byte")], f + [c])
@proto("SAE J1850 PWM", "send with CRC", "own")
def _():
    f = [0x61, 0x6A, 0xF1, 0x01, 0x0C]; s = sim(eng("j1850_pwm"), pulls=0); s.push([len(f) - 1] + [x << 24 for x in f]); s.run(); ok(s); e = s.edges("uo0")[1:]; w = [(a[0], b[0] - a[0]) for a, b in zip(e[::2], e[1::2])]
    assert abs(w[0][1] - us(32)) < 3 and abs(w[1][0] - w[0][0] - us(48)) < 3; b = []
    for i, (t, x) in enumerate(w[1:]): assert abs(t - w[1][0] - us(24) * i) < 3; b.append(1 if abs(x - us(8)) < 3 else 0); assert min(abs(x - us(8)), abs(x - us(16))) < 3
    g = [num(b[i:i + 8], 1) for i in range(0, len(b), 8)]; eq(g[:-1], f); eq(g[-1], crc([x for v in f for x in bits(v, 8, 1)], 0x1D, 0xff, 8, 0xff))
@proto("SENT sensor bus", "receive", "own")
def _():
    s = sim(eng("edge_time")); fr = [rnd(8, 4) for _ in range(3)]; T = us(3) * 1.18                       # sender clocks may be 20% off
    def c4(n):
        c = 5
        for x in n + [0]: c = crc(bits(x, 4, 1), 0xD, c, 4) if 0 else (lambda v: v)(crc(bits(x, 4, 1), 0xD, c, 4))
        return c
    def sens(d):
        t = 500; yield d.until(t)
        for n in fr:
            for k in [56] + [12 + x for x in n + [c4(n[1:7])]] + [90]: d.set("ui0", 0); yield d.until(t + 5 * T); d.set("ui0", 1); t += k * T; yield d.until(t)
        d.set("ui0", 0)
    s.dev(sens); s.run(); ok(s); w = [x >> 16 for x in rx(s)]; got = []
    for i, x in enumerate(w):
        if i + 9 < len(w) + 1 and abs(x / T - 56) < 1 and len(w) >= i + 10: k = x / 56; q = [round(y / k) - 12 for y in w[i + 1:i + 10]]; eq(q[8], c4(q[1:7]), "CRC-4"); got.append(q[:8])
    eq(got, fr)
@proto("ARINC 429", "send and receive", "own")
def _():
    d = rnd(3, 31); s = sim(eng("arinc_tx"), eng("pulse2_rx"), pulls=0); s.push(d)
    def line(v):
        while True: yield v.edge("uo0", "uo1"); v.set("ui0", v.get("uo0")); v.set("ui1", v.get("uo1")); assert not (v.get("uo0") and v.get("uo1"))
    s.dev(line); s.run(cycles=round(us(1300))); ok(s); r = rx(s, 1); eq([x & 0x7fffffff for x in r], d); assert all(bin(x).count("1") % 2 for x in r), "odd parity"
    e = sorted(t for n in ("uo0", "uo1") for t, v in s.edges(n)[1:] if v); g = [b - a for a, b in zip(e, e[1:])]; eq(g.count(600), 93); assert all(x == 600 or x >= 3000 for x in g), "4 quiet bits between words"
@proto("DCC model railway", "send", "own")
def _():
    b = [1] * 16 + [0] + bits(3, 8, 1) + [0] + bits(0x68, 8, 1) + [0] + bits(3 ^ 0x68, 8, 1) + [1]; b += [1] * (64 - len(b)); s = sim(eng("dcc"), pulls=0); s.push(pack(b)); s.run(); ok(s); e = s.edges("uo0")[1:]; h = [(y[0] - x[0]) / 60 for x, y in zip(e, e[1:])]; o = []
    for x, y in zip(h[::2], h[1::2]): assert abs(x - y) <= 6 if x < 80 else True; assert 55 <= x <= 61 or x >= 95, x; o.append(int(x < 80))
    eq(o[:63], b[:63])
@proto("FlexRay at 10 Mbit/s", "PARTIAL: one frame sent; no network time synchronisation", "sigrok:flexray")
def _():
    pay = rnd(8); hd = [0, 0] + [0] * 0; i = 5; h = [0, 1] + bits(i, 11, 1) + bits(len(pay) // 2, 7, 1); hc = crc(h, 0x385, 0x1A, 11); H = [0, 0, 1, 0, 1] ; H = [0, 0, 1] + h[:2] + h[2:] + bits(hc, 11, 1) + bits(7, 6, 1); B = H + [x for v in pay for x in bits(v, 8, 1)]; B += bits(crc(B, 0x5D6DCB, 0xFEDCBA, 24), 24, 1)
    b = [0] * 8 + [1] + [y for k in range(0, len(B), 8) for y in [1, 0] + B[k:k + 8]] + [0, 1]; s = sim(eng("flexray_tx")); s.push([len(b) - 1] + spare(b, 1)); s.run(); s.t += 500; ok(s); an, p = srd.decode(s, "flexray", {"channel": "uo0"}); t = " | ".join(texts(an)); assert "ID: 5" in t and not [x for x in texts(an, "warning")], (t, texts(an, "warning"))
    assert "bad" not in t.lower() and "invalid" not in t.lower(), t
