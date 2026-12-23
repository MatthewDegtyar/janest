"""Checks SERV's answers byte by byte against replies built independently here. Usage: test_serv.py BUILD_DIR"""
import struct, subprocess, sys, random, firmware as fw
B = sys.argv[1]; MAC, IP = fw.MAC, fw.IP; HM, HI = bytes([0x3c, 1, 2, 3, 4, 5]), bytes([192, 168, 7, 1]); R = random.Random(3)
def ck(b):
    b += bytes(len(b) & 1); s = sum(struct.unpack(f"!{len(b)//2}H", b))
    while s >> 16: s = (s & 0xffff) + (s >> 16)
    return s ^ 0xffff
def ip(src, dst, pl, proto=1, frag=0, length=None, first=0x45, bad=0, ttl=64):
    h = struct.pack("!BBHHHBBH4s4s", first, 0, length or 20 + len(pl), R.getrandbits(16), frag, ttl, proto, 0, src, dst); c = ck(h) ^ bad
    return h[:10] + struct.pack("!H", c) + h[12:] + pl
def icmp(t, code, ident, seq, data): h = struct.pack("!BBHHH", t, code, 0, ident, seq) + data; return h[:2] + struct.pack("!H", ck(h)) + h[4:]
def eth(dst, src, ty, pl): f = dst + src + ty + pl; return f + bytes(max(0, 60 - len(f)))
def ping(data, **k): i, s = R.getrandbits(16), R.getrandbits(16); return eth(MAC, HM, b"\x08\0", ip(HI, IP, icmp(8, 0, i, s, data), **k)), (i, s, data)
def arp(op, smac, sip, tmac, tip): return struct.pack("!HHBBH", 1, 0x800, 6, 4, op) + smac + sip + tmac + tip
cases = []
for n in [56, 0, 1, 17, 18, 19, 32, 100, 255, 460] + [R.randrange(0, 460) for _ in range(20)]:
    f, (i, s, d) = ping(bytes(R.getrandbits(8) for _ in range(n))); cases.append((f"ping {n}", f, ("ping", i, s, d)))
for d in (b"\xff" * 56, b"\0" * 56): f, (i, s, d) = ping(d); cases.append(("ping pattern", f, ("ping", i, s, d)))
cases.append(("arp", eth(b"\xff" * 6, HM, b"\x08\x06", arp(1, HM, HI, bytes(6), IP)), ("arp",)))
no = [("arp for someone else", eth(b"\xff" * 6, HM, b"\x08\x06", arp(1, HM, HI, bytes(6), bytes([192, 168, 7, 9])))), ("arp reply", eth(MAC, HM, b"\x08\x06", arp(2, HM, HI, MAC, IP))),
      ("other type", eth(MAC, HM, b"\x86\xdd", bytes(60))), ("fragment", ping(b"a" * 30, frag=0x2000)[0]), ("later fragment", ping(b"a" * 30, frag=5)[0]), ("UDP", ping(b"a" * 30, proto=17)[0]),
      ("options", ping(b"a" * 30, first=0x46)[0]), ("bad checksum", ping(b"a" * 30, bad=0x100)[0]), ("length lie", ping(b"a" * 30, length=400)[0]), ("length lie by 4", ping(b"a" * 60, length=92)[0]),
      ("too short", ping(b"", length=27)[0]), ("wrong address", eth(MAC, HM, b"\x08\0", ip(HI, bytes([192, 168, 7, 3]), icmp(8, 0, 1, 1, b"a" * 20)))), ("echo reply", eth(MAC, HM, b"\x08\0", ip(HI, IP, icmp(0, 0, 1, 1, b"a" * 20))))]
cases += [(n, f, None) for n, f in no]; R.shuffle(cases)
# An ARP request that failed its CRC is never handed over but stays in the slot. A stub with a right CRC (8 bytes of FF is one) must
# not make SERV answer it. Twice, because there are two slots.
old = next(c for c in cases if c[0] == "arp"); cases += [("arp, bad CRC", old[1], "rewind"), ("stub over old arp", b"\xff" * 4, None)] * 2
words = lambda b: [int.from_bytes(b[i:i + 4].ljust(4, b"\0"), "little") for i in range(0, len(b), 4)]
import zlib
img, _ = fw.image(); open(f"{B}/fw.hex", "w").write("\n".join(f"{w:08x}" for w in words(img)))
open(f"{B}/frames.txt", "w").write("\n".join(" ".join([str(-len(w) if k == "rewind" else len(w))] + [f"{x:08x}" for x in w]) for w, k in ((words(b"\0\0" + f + zlib.crc32(f).to_bytes(4, "little")), k) for _, f, k in cases)))
cases = [c for c in cases if c[2] != "rewind"]
def run(busy):
    p = subprocess.run([f"{B}/Vserv_mem", f"{B}/fw.hex", f"{B}/frames.txt", str(busy)], capture_output=True, text=True); worst = {}; bad = 0; out = p.stdout.splitlines()
    assert len(out) == len(cases), (len(out), p.stderr)
    open(f"{B}/replies.txt", "w").write("\n".join(l.split(" ", 1)[1] for l in out if " " in l) + "\n")
    for (name, f, want), l in zip(cases, out):
        t, *w = l.split(); b = b"".join(int(x, 16).to_bytes(4, "little") for x in w)
        if want is None: good = not w
        else:
            n = int.from_bytes(b[:2], "little") + 1 if b else 0; r = b[2:2 + n]
            if want[0] == "arp": good = r == eth(HM, MAC, b"\x08\x06", arp(2, MAC, IP, HM, HI))
            else:
                _, i, s, d = want; L = len(d) + 28; q = r[14:14 + L]
                good = r[:14] == HM + MAC + b"\x08\0" and n == max(60, 14 + L) and ck(q[:20]) == 0 and q[12:20] == IP + HI and q[20:] == icmp(0, 0, i, s, d)
            worst[want[0]] = max(worst.get(want[0], 0), int(t))
        if not good: bad += 1; print("WRONG:", name, l[:200])
    print(("busy line" if busy else "quiet line"), f"{len(cases) - bad}/{len(cases)} right; clocks until sending starts, worst:", worst, "|", p.stderr.strip()); return bad
sys.exit(run(0) + run(1) > 0)
