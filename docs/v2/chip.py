#!/usr/bin/env python3
"""Draws docs/v2/chip.svg: the planned version 2 chip to scale, and the real cell positions of the one-engine trial layout.
Usage: chip.py [placed DEF of layout/engine1]"""
import re, sys, pathlib
H = pathlib.Path(__file__).resolve().parent; R = H.parents[1]
DEF = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R / "runs/engine1-tight/runs/r/40-openroad-globalrouting/tt_um_engine1.def"
C = dict(eng="#2f6fb7", mem="#6b4fa0", new="#2c7d5b", ctl="#a8541f", pin="#4a5562"); o = []
def txt(x, y, s, f=16, w=400, c="#222", a="start"): o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{f}" font-weight="{w}" fill="{c}" text-anchor="{a}">{s}</text>')
def box(x, y, w, h, c, t, *sub, fs=18):
    o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="5" fill="{C[c]}" stroke="#fff" stroke-width="2"/>'); n = [(t, fs, 700)] + [(s, fs - 4, 400) for s in sub]; yy = y + h / 2 - sum(f + 5 for _, f, _ in n) / 2
    for s, f, k in n: yy += f + 5; txt(x + w / 2, yy - 6, s, f, k, "#fff", "middle")
L = 60; W, HT = 1724.16, 710.64
txt(L, 48, "Version 2: the chip as designed", 29, 700)
txt(L, 78, "Can answer an Ethernet ping by itself. Green = new since version 1. A proposal, not a layout: sizes are estimates.", 16, 400, "#555")
# sizes in thousand um2 before overhead, from docs/v2/DESIGN.md; 1.15 glue, 1.25 clock tree and timing repair
K = 1.15 * 1.25 * 1000; ENG, FIFO, COD = 81.7, 21.0, 50.16
small = [(16.3, "ctl", "SERV", "small processor"), (8.35, "new", "Memory", "port"), (8.73, "new", "Byte", "routing"), (11.8, "pin", "Pin", "routing"), (7.5, "ctl", "Host", "SPI")]
used = (K * (3 * (ENG + FIFO) + 2 * COD + sum(s[0] for s in small)) + 3 * 236.8 * 118.78 + 416.64 * 191.34) / (W * HT)
Y = 128; txt(L, Y - 16, "The whole chip, to scale: 1.72 x 0.71 mm", 21, 700)
o.append(f'<rect x="{L-4}" y="{Y-4}" width="{W+8}" height="{HT+8}" fill="#e9e9e4" stroke="#222" stroke-width="3"/>')
cw, ew = 332, 324; eh = K * (ENG + FIFO) / ew; use = ("receives Ethernet", "sends Ethernet", "free: UART, SPI, I2C ...")
for i in range(3):
    x = L + 6 + i * cw; box(x + (ew - 236.8) / 2, Y + 6, 236.8, 118.8, "mem", f"Program memory {i+1}", "256 steps"); box(x, Y + 132, ew, eh, "eng", f"Engine {i+1}", "one step per clock, exact timing", "its own CRC unit and 2 queues", "", "With Ethernet running:", use[i])
x = L + 6 + 3 * cw + 4; w = W - 3 * cw - 16
box(x, Y + 6, 416.6, 191.3, "mem", "Shared memory, 2 KB", "SERV's program and registers", "2 packet slots of 512 bytes")
y = Y + 205; ch = K * COD / (w / 2)
box(x, y, w / 2, ch, "new", "Codec A", "pins to bytes", "both clock edges", "table: any code of", "up to 16 states"); box(x + w / 2, y, w / 2, ch, "new", "Codec B", "bytes to pins", "adds the CRC", "same block as A,", "set up to send"); y += ch
rh = K * sum(s[0] for s in small) / w; xx = x
for a, c, n, s in small: ww = K * a / rh; box(xx, y, ww, rh, c, n, s, fs=16 if ww > 80 else 14); xx += ww
txt(L + 500, Y + 648, f"Used: about {100*used:.0f}%. The rest is needed for wiring.", 20, 700, "#444", "middle")
# --- the trial layout, real positions ---
t = DEF.read_text(); U = float(re.search(r"UNITS DISTANCE MICRONS (\d+)", t)[1]); dx, dy = (int(v) / U for v in re.search(r"DIEAREA \( 0 0 \) \( (\d+) (\d+) \)", t).groups())
lef = next((R / ".ttsetup/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef").glob("*stdcell*.lef")).read_text(); size = {m[1]: (float(m[2]), float(m[3])) for m in re.finditer(r"MACRO (\S+).*?SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", lef, re.S)}
KIND = [("clock and timing repair", "#e0a526"), ("registers (1 bit each)", "#4aa3ff"), ("codec table (1 bit each)", "#3fbf7f"), ("logic", "#b9c3d1")]
def kind(inst, cell):
    n = cell.split("_", 1)[1]
    if n.startswith(("fill", "decap", "tap", "antenna")): return None
    if "df" in n: return 1
    if n.startswith("dl") and "gate" not in n: return 2
    if inst.startswith(("clkbuf", "clkload", "hold", "delaybuf", "rebuffer", "clone", "place", "fanout", "wire", "max_", "load_", "input", "output")) or n.startswith("dlygate"): return 0
    return 3
Y2 = Y + HT + 100; k = 1.42; paths = [[], [], [], []]; cnt = [0] * 4
comp = t[t.index("\nCOMPONENTS"):t.index("END COMPONENTS")]
txt(L, Y2 - 46, "One engine, real layout", 24, 700); txt(L, Y2 - 18, f"Every block below is a real cell in its real position, {dx:.0f} x {dy:.0f} µm. Holds one engine, its memory and queues, one codec table and a small loader. Wiring is still being finished.", 16, 400, "#555")
o.append(f'<rect x="{L}" y="{Y2}" width="{dx*k:.1f}" height="{dy*k:.1f}" fill="#141a22"/>')
for m in re.finditer(r"- (\S+) (\S+)[^;]*?(?:PLACED|FIXED) \( (-?\d+) (-?\d+) \) (\w+)", comp):
    inst, cell = m[1], m[2]; px, py = int(m[3]) / U, int(m[4]) / U
    if cell.startswith("RM_IHP"): sram = (px, py); continue
    if cell not in size: continue
    q = kind(inst, cell)
    if q is None: continue
    cwid, chei = size[cell]; cnt[q] += 1; paths[q].append(f"M{L+px*k:.1f} {Y2+(dy-py-chei)*k:.1f}h{cwid*k-.35:.1f}v{chei*k-.6:.1f}h-{cwid*k-.35:.1f}z")
for (n, c), p in zip(KIND, paths): o.append(f'<path d="{"".join(p)}" fill="{c}"/>')
box(L + sram[0] * k, Y2 + (dy - sram[1] - 118.78) * k, 236.8 * k, 118.78 * k, "mem", "Program memory", "256 steps of 16 bits", fs=20)
lx = L + dx * k + 40; txt(lx, Y2 + 24, "What the colours are", 20, 700); yy = Y2 + 62
for (n, c), q in sorted(zip(KIND, cnt), key=lambda z: -z[1]): o.append(f'<rect x="{lx}" y="{yy-17}" width="26" height="20" fill="{c}"/>'); txt(lx + 38, yy, f"{q:,} {n}", 17); yy += 36
o.append(f'<rect x="{lx}" y="{yy-17}" width="26" height="20" fill="{C["mem"]}"/>'); txt(lx + 38, yy, "program memory", 17); T = Y2 + dy * k + 40
print(f"plan uses {used:.1%}", dict(zip([n for n, _ in KIND], cnt)))
(H / "chip.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1844 {T:.0f}" font-family="Helvetica,Arial,sans-serif"><rect width="1844" height="{T:.0f}" fill="#fff"/>{"".join(o)}</svg>')
