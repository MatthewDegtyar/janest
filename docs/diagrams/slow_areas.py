#!/usr/bin/env python3
"""Draws docs/diagrams/slow_areas.png: every transistor of a placed layout, with the gates on the slowest paths lit up.
.ttsetup/precheck-venv/bin/python docs/diagrams/slow_areas.py DEF MAX_RPT   (the placement, and the slowest-condition timing report of it)"""
import klayout.db as d, klayout.lay as lay, re, sys, glob, base64, pathlib, subprocess, tempfile, collections
H = pathlib.Path(__file__).resolve().parent; LIB = H / "../../.ttsetup/pdk/ihp-sg13cmos5l/libs.ref"; T = pathlib.Path(tempfile.mkdtemp())
t = pathlib.Path(sys.argv[1]).read_text(); DX, DY = [int(v) / 1000 for v in re.search(r"DIEAREA \( 0 0 \) \( (\d+) (\d+) \)", t).groups()]
place = {x[1]: (x[2], int(x[3]) / 1000, int(x[4]) / 1000, x[5]) for x in re.finditer(r"\n\s*- (\S+) (\S+)[^;]*?(?:PLACED|FIXED) \( (\d+) (\d+) \) (\S+)", t[t.index("\nCOMPONENTS"):t.index("\nEND COMPONENTS")])}
size = {}
for f in glob.glob(str(LIB / "*/lef/*.lef")):
    for x in re.finditer(r"\nMACRO (\S+)(.*?)\nEND \1", pathlib.Path(f).read_text(), re.S):
        if s := re.search(r"SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", x[2]): size[x[1]] = (float(s[1]), float(s[2]))
# each gate's spare time = that of the slowest path through it; the clock's own buffers are left out
slack = {}; worst = None
for p in re.split(r"(?=Startpoint: )", pathlib.Path(sys.argv[2]).read_text())[1:]:
    s = float(re.search(r"(-?[\d.]+)\s+slack", p)[1]); st = re.search(r"Startpoint: (\S+)", p)[1]
    body = p.split("data arrival time")[0]; k = body.find(f" {st}/"); body = body[k:] if k >= 0 else ""
    g = [c for c in dict.fromkeys(re.findall(r"[v^] (\S+)/\w+ \(", body)) if c in place]
    for c in g: slack[c] = min(slack.get(c, 99), s)
    if worst is None or s < worst[0]: worst = (s, g)
CLS = [(1.0, 0xff3b30, "less than 1 ns to spare"), (1.5, 0xff9f0a, "1 to 1.5 ns"), (2.0, 0xffe14a, "1.5 to 2 ns")]
cls = lambda c: next((i for i, q in enumerate(CLS) if slack.get(c, 99) < q[0]), 3); n = collections.Counter(cls(c) for c in place)
# build the layout: one layer set for each class
src = d.Layout(); [src.read(f) for f in glob.glob(str(LIB / "sg13cmos5l_stdcell/gds/*.gds")) + [str(LIB / f"sg13cmos5l_sram/gds/{m}.gds") for m in {v[0] for v in place.values() if v[0].startswith("RM_")}]]
ly = d.Layout(); ly.dbu = src.dbu; top = ly.create_cell("top"); made = {}; count = {}
def cell(name, k):
    if (name, k) in made: return made[name, k]
    s = src.cell(name); r = lambda l: d.Region(s.begin_shapes_rec(src.layer(l, 0))).merged(); a, p = r(1), r(5); g = (a & p).merged(); c = ly.create_cell(f"{name}_{k}")
    for i, x in enumerate((a - g, p - g, g)): c.shapes(ly.layer(100 + 10 * k + i, 0)).insert(x)
    count[name] = g.count(); made[name, k] = c; return c
RT = dict(N=d.DTrans.R0, S=d.DTrans.R180, FN=d.DTrans.M90, FS=d.DTrans.M0); tr = 0
for c, (m, x, y, o) in place.items():
    q = cell(m, cls(c)); w, h = size[m]; tt = d.DTrans(RT[o]); b = tt * d.DBox(0, 0, w, h); tr += count[m]
    top.insert(d.DCellInstArray(q.cell_index(), d.DTrans(d.DVector(x - b.left, y - b.bottom)) * tt))
ly.write(str(T / "a.gds")); print(f"{len(place)} cells, {tr:,} transistors, slow gates {dict(n)}, slowest path {worst[0]:.2f} ns through {len(worst[1])} gates")
v = lay.LayoutView(options=lay.LayoutView.LV_NoGrid); v.load_layout(str(T / "a.gds"), True); v.max_hier()
for k, x in (("background-color", "#0c0f14"), ("grid-visible", "false"), ("text-visible", "false"), ("cell-box-visible", "false"), ("draw-border-instances", "false"), ("guiding-shape-visible", "false")): v.set_config(k, x)
def mix(c, f): return sum(int((c >> s & 255) * f) << s for s in (0, 8, 16))
def shot(f, b, w, dim):
    v.clear_layers()
    for k in (3, 2, 1, 0):
        cs = dim if k == 3 else [mix(CLS[k][1], .35), mix(CLS[k][1], .6), CLS[k][1]]
        for i in range(3):
            p = lay.LayerProperties(); p.source = f"{100 + 10 * k + i}/0@1"; p.fill_color = p.frame_color = cs[i]; p.dither_pattern = 0; p.transparent = False; p.width = 1; p.visible = True; v.insert_layer(v.end_layers(), p)
    v.save_image_with_options(str(T / f), w, round(w * b.height() / b.width()), 0, 2, 0, b, False)
# the close-up: the window that holds the most gates of the slowest class
ZW, ZH = 90, 40; pts = [(place[c][1] + size[place[c][0]][0] / 2, place[c][2] + 1.9) for c in place if cls(c) == 0]
Z0 = max(((sum(0 <= x - a < ZW and 0 <= y - b < ZH for x, y in pts), a, b) for a in range(0, int(DX - ZW), 10) for b in range(0, int(DY - ZH), 10)))
Z = d.DBox(Z0[1], Z0[2], Z0[1] + ZW, Z0[2] + ZH); nz = sum(count[m] for m, x, y, o in place.values() if Z.contains(d.DPoint(x, y)))
W = 1724; shot("m.png", d.DBox(0, 0, DX, DY), 5172, [0x1b2a40, 0x24344d, 0x2f4566]); shot("z.png", Z, 5172, [0x1f5a3c, 0x7a3a36, 0x8d9ab0])
o = []; L = 60; INK = "#e8ecf2"; DIM = "#aab3c0"
def txt(x, y, s, f=18, w=400, c=INK): o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{f}" font-weight="{w}" fill="{c}">{s}</text>')
def pic(f, y, h): o.append(f'<image x="{L}" y="{y}" width="{W}" height="{h}" href="data:image/png;base64,{base64.b64encode((T / f).read_bytes()).decode()}"/><rect x="{L}" y="{y}" width="{W}" height="{h}" fill="none" stroke="#8b95a5" stroke-width="2"/>')
txt(L, 54, "Version 2: where the slow paths are", 32, 700); txt(L, 86, f"All {tr / 1e3:,.0f} thousand transistors at their real positions. Placed, with planned wire routes; the real wiring is not finished. Slowest conditions, 60 MHz.", 18, 400, DIM)
x = L
for i, (a, c, s) in enumerate(CLS): o.append(f'<rect x="{x}" y="108" width="24" height="20" rx="3" fill="#{c:06x}"/>'); txt(x + 34, 125, f"{s}: {n[i]:,} gates"); x += 340
o.append(f'<rect x="{x}" y="108" width="24" height="20" rx="3" fill="#2f4566"/>'); txt(x + 34, 125, "not on any reported path under 2 ns")
y = 150; k = W / DX; h = DY * k; pic("m.png", y, h)
P = [(L + (place[c][1] + size[place[c][0]][0] / 2) * k, y + (DY - place[c][2] - 1.9) * k) for c in worst[1]]
o.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in P)}" fill="none" stroke="#fff" stroke-width="2" stroke-opacity=".9" stroke-linejoin="round"/>')
o.append(f'<rect x="{L + Z.left * k:.1f}" y="{y + (DY - Z.top) * k:.1f}" width="{ZW * k:.1f}" height="{ZH * k:.1f}" fill="none" stroke="#4fd1ff" stroke-width="3"/>')
for m, a, b, _ in place.values():
    if m.startswith("RM_"): txt(L + a * k + 14, y + (DY - b) * k - 14, "memory", 18, 700, "#c9d4e5")
y += h + 30; txt(L, y, f"White line: the single slowest path, {len(worst[1])} gates in a row ({sum(c.startswith('rebuffer') for c in worst[1])} are boosters the layout tool added), {worst[0]:.2f} ns to spare. Blue box: the close-up below.", 18, 400, DIM)
y += 48; txt(L, y, f"Close-up of the blue box: {ZW} x {ZH} µm, about {nz:,} transistors", 24, 700); y += 16; pic("z.png", y, W * ZH / ZW); q = W / ZW
for c in place:
    m, a, b, _ = place[c]; w, hh = size[m]
    if cls(c) == 0 and a < Z.right and a + w > Z.left and b < Z.top and b + hh > Z.bottom:
        x0, x1 = max(a, Z.left), min(a + w, Z.right); y0, y1 = max(b, Z.bottom), min(b + hh, Z.top); o.append(f'<rect x="{L + (x0 - Z.left) * q:.1f}" y="{y + (Z.top - y1) * q:.1f}" width="{(x1 - x0) * q:.1f}" height="{(y1 - y0) * q:.1f}" fill="none" stroke="#ff3b30" stroke-width="2.5"/>')
y += W * ZH / ZW + 30; txt(L, y, "Bright bars are the transistors. Red outlines: gates with less than 1 ns to spare. Wires are left out so the transistors can be seen.", 18, 400, DIM); y += 34
(T / "a.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W + 2 * L} {y:.0f}" font-family="Helvetica,Arial,sans-serif"><rect width="100%" height="100%" fill="#0c0f14"/>{"".join(o)}</svg>')
subprocess.run(["rsvg-convert", "--unlimited", "-w", "3688", str(T / "a.svg"), "-o", str(H / "slow_areas.png")], check=True)
