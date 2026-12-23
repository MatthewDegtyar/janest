"""Tables and settings for the autonomous codec. Writes tables.h for the test bench. Reuses the v1 tables."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "sw"))
from pe.tables import T, make, usb_tx, hdlc_tx, man_tx, diff
def send(fn, tail):                                   # inputs 0/1 = data, 2 = tail symbol; emit = drive the pins
    def f(s, i):
        if i >= 2: return tail(s)
        n, o, _, h, m = fn(s, i); return n, o, 1, h, m
    return f
eth_tx = make(send(diff(man_tx(1)), lambda s: (0, 1, 1, 0, 0)), 2)          # tail: held high
def usb_tail(s):
    if s < 14 and s >> 1 == 6: lv = (s & 1) ^ 1; return lv, lv | (1 - lv) << 1, 1, 1, 0      # last stuffed bit
    if s < 14: return 14, 0, 1, 0, 0
    return 15, 0 if s == 14 else 1, 1, 0, 0                                 # both low twice, then J
usb = make(send(lambda s, i: usb_tx(0)(s, i) if s < 14 else (0,) * 5, usb_tail), 16)
FLAG = [0, 1, 1, 1, 1, 1, 1, 0]
def hdlc(s, i):
    if s >= 6: k = s - 6; return (0 if k == 7 else s + 1), FLAG[k], 1, int(i < 2), 0          # flag; data bit waits
    if i >= 2: return (0, 0, 1, 1, 0) if s == 5 else (7, 0, 1, 0, 0)
    n, o, _, h, m = hdlc_tx(s, i); return n, o, 1, h, m
HT = make(hdlc, 14)
def c0(rx, a=0, b=0, msb=0, pairs=0, xs=0, quiet=8, em=1, sync=1, smark=0, eb=0):
    return (1 if rx else 2) | a << 2 | b << 6 | msb << 15 | pairs << 16 | xs << 18 | quiet << 22 | em << 26 | sync << 27 | smark << 28 | eb << 29
def c1(half_clocks, pat=0, mask=0xff): return round(half_clocks * 256) | pat << 16 | mask << 24
def c2(crcbits=32, tail=6, inv=1, skip1=0, lock=2): return crcbits - 1 | tail - 1 << 5 | inv << 9 | skip1 << 10 | lock << 11
P = {"eth": (T["man_rx"], eth_tx, c0(1, quiet=6, pairs=1), c0(0), c1(6, 0xD5), c2(32, 6, lock=5), 0xEDB88320, 0xffffffff, 0xDEBB20E3),
     "usbfs": (T["usbfs_rx"], usb, c0(1, 0, 1, xs=1, quiet=9), c0(0, xs=1), c1(10, 0x80), c2(16, 3, 1, 1), 0xA001, 0xffff, 0xB001),
     "hdlc": (T["hdlc_rx"], HT, c0(1, quiet=15, smark=1), c0(0, xs=6), c1(12), c2(16, 8), 0x8408, 0xffff, 0xF0B8)}
if __name__ == "__main__":
    o = ["struct Pr{const char*n;int rt[64],tt[64];unsigned r0,t0,c1,c2,poly,init,res;};static Pr PR[]={"]
    for k, v in P.items(): o.append('{"%s",{%s},{%s},%s},' % (k, ",".join(map(str, v[0])), ",".join(map(str, v[1])), ",".join(f"{x}u" for x in v[2:])))
    pathlib.Path(sys.argv[1]).write_text("\n".join(o) + "};\n")
