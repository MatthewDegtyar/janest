#!/usr/bin/env python3
"""Draws docs/v2/diagram.svg: the v2 blocks and the path of a ping."""
import pathlib
C = dict(eng="#2f6fb7", mem="#6b4fa0", new="#2c7d5b", ctl="#a8541f", pin="#4a5562"); o = []
def box(x, y, w, h, c, t, *sub):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{C[c]}"/>'); n = [(t, 19, 700)] + [(s, 15, 400) for s in sub]; yy = y + h / 2 - sum(f + 6 for _, f, _ in n) / 2
    for s, f, k in n: yy += f + 6; o.append(f'<text x="{x+w/2}" y="{yy-6}" font-size="{f}" font-weight="{k}" fill="#fff" text-anchor="middle">{s}</text>')
def txt(x, y, s, f=15, w=400, c="#222", a="start"): o.append(f'<text x="{x}" y="{y}" font-size="{f}" font-weight="{w}" fill="{c}" text-anchor="{a}">{s}</text>')
def arr(pts, c="#444", w=2.5, both=False, dash=""):
    o.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{w}" marker-end="url(#{"r" if c != "#444" else "a"})"{" marker-start=%surl(#a)%s" % (chr(34), chr(34)) if both else ""}{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')
P = "#c0392b"
txt(40, 44, "Version 2 design: answering a ping inside the chip", 27, 700); txt(40, 72, "Red = path of a ping. Green = new blocks. Nothing here is in the chip source yet.", 16, 400, "#555")
box(40, 150, 150, 150, "pin", "Input pins", "any of 16"); box(40, 430, 150, 150, "pin", "Output pins", "codec or engine", "drives each one")
box(270, 150, 250, 150, "new", "Codec A (receiving)", "samples on both clock edges", "recovers the bit clock", "table: Manchester to bits", "finds frame start, makes bytes")
box(270, 430, 250, 150, "new", "Codec B (sending)", "bytes to bits", "table: bits to Manchester", "adds the CRC and frame end")
box(640, 150, 250, 150, "eng", "Engine 1", "checks who the frame is for", "at most 15 of 48 ticks a byte", "lends its CRC unit to codec A")
box(640, 430, 250, 150, "eng", "Engine 2", "preamble, gaps, link pulses", "at most 7 of 48 ticks a byte", "lends its CRC unit to codec B")
box(640, 325, 250, 80, "eng", "Engine 3", "free: UART, SPI, I2C ...")
box(1010, 325, 170, 80, "new", "Memory port", "takes turns"); box(1010, 150, 170, 80, "ctl", "Host SPI port", "loads programs")
box(1290, 150, 250, 430, "mem", "2 KB shared memory", "", "SERV program", "", "SERV registers", "", "packet slot 0", "", "packet slot 1")
box(1010, 500, 170, 80, "ctl", "SERV", "writes the reply")
arr([(190, 225), (264, 225)], P, 4); arr([(520, 225), (634, 225)], P, 4); arr([(890, 225), (950, 225), (950, 350), (1004, 350)], P, 4)
arr([(1180, 350), (1284, 350)], P, 4); arr([(1284, 382), (1186, 382)], P, 4); arr([(1010, 382), (950, 382), (950, 505), (896, 505)], P, 4)
arr([(640, 505), (526, 505)], P, 4); arr([(270, 505), (196, 505)], P, 4)
arr([(1095, 494), (1095, 411)], both=True); arr([(1095, 236), (1095, 319)], both=True)
arr([(630, 365), (115, 365), (115, 306)][:2] + [(115, 424)]); arr([(115, 300), (115, 345), (634, 345)])
txt(577, 214, "bytes", 15, 700, P, "middle"); txt(583, 494, "bytes", 15, 700, P, "middle"); txt(945, 140, "4-byte words", 15, 700, P, "middle"); arr([(945, 148), (935, 215)], P, 1.5)
txt(577, 270, "CRC bits", 14, 400, "#555", "middle"); arr([(520, 280), (634, 280)], dash="5 4", w=2); txt(577, 462, "CRC bits", 14, 400, "#555", "middle"); arr([(520, 470), (634, 470)], dash="5 4", w=2)
Y = 650; txt(40, Y, "Memory map (2,048 bytes, to scale)", 20, 700); X, S = 40, 1500 / 2048
for a, b, c, t, s in ((0, 0x1E0, "ctl", "Ping + ARP program", "480 bytes"), (0x1E0, 0x380, "pin", "Free", "416 bytes"), (0x380, 0x400, "ctl", "Regs", "128"), (0x400, 0x600, "mem", "Packet slot 0", "512 bytes"), (0x600, 0x800, "mem", "Packet slot 1", "512 bytes")):
    box(X + a * S + 1, Y + 16, (b - a) * S - 2, 70, c, t, s); txt(X + a * S, Y + 106, f"0x{a:03X}", 14, 400, "#555")
txt(X + 1500, Y + 106, "0x800", 14, 400, "#555", "end")
m = lambda i, c: f'<marker id="{i}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
pathlib.Path(__file__).with_name("diagram.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1580 780" font-family="Helvetica,Arial,sans-serif"><defs>{m("a","#444")}{m("r",P)}</defs><rect width="1580" height="780" fill="#fff"/>{"".join(o)}</svg>')
