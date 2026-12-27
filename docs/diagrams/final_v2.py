#!/usr/bin/env python3
"""Draws docs/diagrams/final_v2.png: the whole chip's architecture and its finished layout, read from the layout files.
.ttsetup/precheck-venv/bin/python docs/diagrams/final_v2.py [RUN]     (RUN defaults to v2final)"""
import klayout.db as d, klayout.lay as lay, re, sys, glob, json, base64, pathlib, subprocess, tempfile, collections
H = pathlib.Path(__file__).resolve().parent; RUN = sys.argv[1] if len(sys.argv) > 1 else "v2final"
F = H / f"../../runs/final_v1-{RUN}/runs/r/final"; TOP = "tt_um_matthewdegtyar_protocol_emulator"
T = pathlib.Path(tempfile.mkdtemp()); m = json.loads((F / "metrics.json").read_text())
C = dict(e0="#3b82f6", e1="#0f9f8a", e2="#84cc16", tab="#f59e0b", serv="#ef4444", host="#ec4899", pin="#e5e7eb", mem="#8b5cf6", clk="#5b6472", c0="#c2410c", c1="#fdba9a", pkt="#22d3ee")
NAME = dict(e0="Pin engine 1", e1="Pin engine 2", e2="Pin engine 3", tab="2 shared recoding tables", serv="SERV processor", host="Host port and commands", pin="Pin and queue routing, sync, timer", clk="Clock tree", c0="Codec 1", c1="Codec 2", pkt="Packet memory port")
def block(n):
    """Which block a net belongs to, from the name it has in the design. None if the tools made the name up."""
    n = n.replace("\\", "")
    if x := re.match(r"eng\[(\d)\]", n): 
        if re.search(r"\.(sync[12]|ticks|evt)(\[|$)", n): return "pin"
        return "e" + x[1]
    if x := re.match(r"cod\[(\d)\]", n): return "c" + x[1]
    if re.match(r"cp\.", n): return "pkt"
    if re.match(r"t[01]\.", n): return "tab"
    if re.match(r"serv\.", n): return "serv"
    if re.match(r"(ps\.|(qo|qe|o|x|o2|x2|od|own|evt|ticks|s1|s2|rt|ts0|ts1|esq)(\[|$))", n): return "pin"
    if re.match(r"(sh|so|ck|cs|di|cnt|cd|ca|mbox|pick|er|hsel|hpend|st|src|tstb|eack|run|srun|town[01]|ovf)(\[|$)", n): return "host"
# --- cells and nets from the DEF ---
size = {}
for f in glob.glob(str(H / "../../.ttsetup/pdk/ciel/ihp-sg13/versions/*/ihp-sg13cmos5l/libs.ref/*/lef/*.lef")):
    for x in re.finditer(r"\nMACRO (\S+)(.*?)\nEND \1", pathlib.Path(f).read_text(), re.S):
        if s := re.search(r"SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", x[2]): size[x[1]] = (float(s[1]), float(s[2]))
t = (F / f"def/{TOP}.def").read_text(); DX, DY = [int(v) / 1000 for v in re.search(r"DIEAREA \( 0 0 \) \( (\d+) (\d+) \)", t).groups()]
cells = {}
for x in re.finditer(r"\n\s*- (\S+) (\S+)[^;]*?(?:PLACED|FIXED) \( (\d+) (\d+) \) (\S+)", t[t.index("\nCOMPONENTS"):t.index("\nEND COMPONENTS")]):
    if not re.search(r"fill|decap|antenna|tap", x[2], re.I): 
        w, h = size[x[2]]; cells[x[1]] = (x[2], int(x[3]) / 1000, int(x[4]) / 1000, w, h)
OUT = {"Y", "X", "Q", "Q_N", "L_HI", "L_LO"}; own = {}; nets = []; exact = 0
for x in re.finditer(r"\n\s*- (\S+)((?: \( \S+ \S+ \))+)", re.sub(r"\)\n\s+\(", ") (", t[t.index("\nNETS"):t.index("\nEND NETS")])):
    pins = [p for p in re.findall(r"\( (\S+) (\S+) \)", x[2]) if p[0] in cells and not cells[p[0]][0].startswith("RM_")]
    if len(pins) > 1 and "clk" not in x[1]: nets.append([p[0] for p in pins])
    for c, p in pins:
        if p in OUT:
            if x[1].startswith(("clknet", "clk")): own[c] = "clk"
            elif b := block(x[1]): own[c] = b
seq = [c for c in cells if re.search("dfrb|dlhq", cells[c][0])]
print(f"{len(cells)-4} cells; {len(own)} named, {sum(c in own for c in seq)} of {len(seq)} registers and latches named")
# the rest: the block that most of the cells they are wired to belong to, working outwards
nb = collections.defaultdict(list)
for i, n in enumerate(nets):
    for c in n: nb[c].append(i)
named = len(own)
for r in range(40):
    new = {}
    for c in cells:
        if c in own or cells[c][0].startswith("RM_"): continue
        v = collections.Counter()
        for i in nb[c]:
            if len(nets[i]) <= 12:
                for q in nets[i]:
                    if own.get(q, "clk") != "clk": v[own[q]] += 1 / len(nets[i])
        if v: new[c] = v.most_common(1)[0][0]
    if not new: break
    own.update(new)
area = collections.Counter()
for c, (k, x, y, w, h) in cells.items():
    if not k.startswith("RM_"): area[own.get(c, "clk")] += w * h
print("area by block, um2:", {k: round(v) for k, v in area.items()}, "unplaced in a block:", sum(c not in own for c in cells) - 4)
# --- wiring from the GDS ---
v = lay.LayoutView(options=lay.LayoutView.LV_NoGrid); v.load_layout(str(F / f"gds/{TOP}.gds"), True); v.max_hier(); box = v.active_cellview().cell.dbbox()
for k, x in (("background-color", "#0c0f14"), ("grid-visible", "false"), ("text-visible", "false"), ("cell-box-visible", "false"), ("draw-border-instances", "false"), ("guiding-shape-visible", "false")): v.set_config(k, x)
v.clear_layers(); METAL = [(8, 0x3b6fd6, "Metal 1"), (10, 0xd9534f, "Metal 2"), (30, 0x35b27a, "Metal 3"), (50, 0xe0a83a, "Metal 4"), (126, 0xb58cff, "Top metal")]
ly = v.active_cellview().layout(); METAL = [q for q in METAL if not d.Region(v.active_cellview().cell.begin_shapes_rec(ly.layer(q[0], 0))).is_empty()]; print("metal layers used:", [q[2] for q in METAL])
def shot(f, b, w, dith):
    v.clear_layers()
    for l, c, _ in METAL:
        p = lay.LayerProperties(); p.source = f"{l}/0@1"; p.fill_color = p.frame_color = c; p.dither_pattern = dith; p.transparent = False; p.width = 1; p.visible = True; v.insert_layer(v.end_layers(), p)
    v.save_image_with_options(str(T / f), w, round(w * b.height() / b.width()), 0, 2, 0, b, False)
D = d.DBox(0, 0, DX, DY); shot("m.png", D, 3448, 0)
zc = (DX * .47, DY * .55); Z = d.DBox(zc[0] - 40, zc[1] - 16.5, zc[0] + 40, zc[1] + 16.5); shot("z.png", Z, 3448, 0)
# --- drawing ---
o = []; L = 60; W = 1724; INK = "#e8ecf2"; DIM = "#9aa5b4"
esc = lambda s: s.replace("&", "&amp;")
def txt(x, y, s, f=17, w=400, c=INK, a="start"): o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{f}" font-weight="{w}" fill="{c}" text-anchor="{a}">{esc(s)}</text>')
def bx(x, y, w, h, c, t, sub=(), fs=18):
    k = C[c]; o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{k}" fill-opacity=".17" stroke="{k}" stroke-width="2.5"/>')
    yy = y + h / 2 - (fs + 19 * len(sub)) / 2 + fs - 2; txt(x + w / 2, yy, t, fs, 700, INK, "middle")
    for i, s in enumerate(sub): txt(x + w / 2, yy + 21 + 19 * i, s, 14.5, 400, "#c8d0db", "middle")
def arr(pts, both=True): o.append(f'<path d="M{" L".join(f"{a} {b}" for a, b in pts)}" fill="none" stroke="#aeb8c6" stroke-width="2.5" marker-end="url(#a)"' + (' marker-start="url(#a)"' if both else "") + "/>")
def img(n, x, y, w, h): o.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{base64.b64encode((T / n).read_bytes()).decode()}"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#6b7686" stroke-width="2"/>')
txt(L, 56, "Protocol emulator: the whole chip, version 2", 32, 700)
txt(L, 86, f"Architecture, and the finished {RUN} layout read from its real layout files. New since version 1: the two codecs, the packet memory port and queue routing.", 16.5, 400, DIM)
txt(L, 134, "1. Architecture", 23, 700)
Y = 156
bx(L, Y, 250, 96, "serv", "SERV processor", ["small RISC-V core","setup and slow decisions"]); arr([(L + 125, Y + 100), (L + 125, Y + 118)])
bx(L, Y + 122, 250, 70, "pkt", "Packet memory port", ["whole packets in and out"]); arr([(L + 125, Y + 196), (L + 125, Y + 214)])
bx(L, Y + 218, 250, 70, "mem", "Control memory", ["512 x 32, half can hold packets"]); bx(L, Y + 314, 250, 80, "host", "Host SPI port", ["loads programs,", "sends and reads data"]); arr([(L + 125, Y + 398), (L + 125, Y + 424)]); txt(L + 125, Y + 444, "outside computer", 16, 700, INK, "middle")
bx(390, Y, 110, 370, "host", "Commands", ["one at a time,", "host first"], 17); arr([(L + 254, Y + 48), (386, Y + 48)]); arr([(L + 254, Y + 342), (386, Y + 342)])
for i in range(3):
    y = Y + i * 126; bx(580, y, 180, 118, "mem", f"Program memory {i+1}", ["256 instructions"], 16.5); bx(810, y, 440, 118, f"e{i}", f"Pin engine {i+1}", ["one instruction per clock, exact deadlines", "own CRC unit, send queue and receive queue"])
    arr([(504, y + 59), (576, y + 59)], False); arr([(764, y + 59), (806, y + 59)], False); arr([(1254, y + 59), (1326, y + 59)])
arr([(L + 254, Y + 157), (350, Y + 157), (350, Y + 392), (830, Y + 392), (830, Y + 374)])
for i in range(2):
    x = 810 + 225 * i; bx(x, Y + 412, 215, 82, f"c{i}", f"Codec {i+1}", ["fast line codes, on its own:", "clock recovery, bits to bytes"]); arr([(x + 107, Y + 374), (x + 107, Y + 408)]); arr([(x + 107, Y + 498), (x + 107, Y + 518)])
arr([(1254, Y + 453), (1326, Y + 453)]); bx(810, Y + 522, 440, 62, "tab", "2 shared recoding tables", ["each used by its codec, or lent to one engine"])
bx(1330, Y, 230, 494, "pin", "Pin routing", ["any engine to any output", "", "input synchronisers", "shared by all engines", "", "shared timer and", "event flags", "", "codecs sample pins on", "both clock edges"])
for y, s, k in ((Y + 60, "8 inputs", 0), (Y + 247, "8 outputs", 1), (Y + 434, "8 two-way", 2)):
    arr([(1636, y), (1564, y)] if k == 0 else [(1564, y), (1636, y)], k == 2); txt(1648, y + 6, s, 17, 700)
txt(390, Y + 420, "Queue routing: each engine's queues can connect to", 14.5, 400, DIM); txt(390, Y + 439, "the host, a codec or the packet memory, so a ping", 14.5, 400, DIM); txt(390, Y + 458, "is answered with no outside computer involved.", 14.5, 400, DIM)
txt(390, Y + 492, "Commands also reach the engines, codecs,", 14.5, 400, DIM); txt(390, Y + 511, "recoding tables and all routing.", 14.5, 400, DIM)
txt(1330, Y + 520, "The host SPI port uses 3 of the inputs, and", 14.5, 400, DIM); txt(1330, Y + 539, "1 of the outputs while it is selected.", 14.5, 400, DIM)
y = Y + 680; h = DY * W / DX; k = W / DX
txt(L, y - 40, f"2. Where each block ended up: {DX:.0f} x {DY:.0f} µm, {len(cells)-4:,} working cells and 4 memories", 23, 700)
txt(L, y - 14, "Dark areas hold filler, which is left out here. The layout tool chooses the positions, so blocks blend into each other.", 16, 400, DIM)
o.append(f'<rect x="{L}" y="{y}" width="{W}" height="{h:.1f}" fill="#0c0f14" stroke="#6b7686" stroke-width="2"/>')
g = collections.defaultdict(list); mem = {"p0": "Program memory 1", "p1": "Program memory 2", "p2": "Program memory 3", "cm": "Control memory"}
for c, (q, cx, cy, w, hh) in cells.items():
    r = (L + cx * k, y + (DY - cy - hh) * k, w * k, hh * k)
    if c in mem: o.append(f'<rect x="{r[0]:.1f}" y="{r[1]:.1f}" width="{r[2]:.1f}" height="{r[3]:.1f}" fill="{C["mem"]}" fill-opacity=".55" stroke="{C["mem"]}" stroke-width="2"/>'); txt(r[0] + r[2] / 2, r[1] + r[3] / 2 + 6, mem[c], 18, 700, "#fff", "middle")
    else: g[own.get(c, "clk")].append("M%.1f %.1fh%.1fv%.1fh-%.1fz" % (r[0], r[1], r[2], r[3], r[2]))
for b, p in g.items(): o.insert(len(o), f'<path d="{"".join(p)}" fill="{C[b]}"/>')
y += h + 34; x = L; S = sum(area.values())
for i, b in enumerate(("e0", "e1", "e2", "tab", "c0", "c1", "pkt", "serv", "host", "pin", "clk")):
    xx = L + (i % 4) * 431; yy = y + (i // 4) * 30; o.append(f'<rect x="{xx}" y="{yy-15}" width="19" height="19" rx="3" fill="{C[b]}"/>'); txt(xx + 28, yy, f"{NAME[b]}: {100*area[b]/S:.0f}%", 16.5)
txt(L, y + 92, "Shares are of the logic area, without the memories. Registers are coloured by their name in the design; the logic between them, by the block most of its wires go to, so those shares are approximate.", 15, 400, DIM)
y += 176; mm = m["route__wirelength"] / 1e6
txt(L, y - 40, f"3. The metal: {mm:.1f} metres of signal wire, {m['route__vias']:,} connections between layers", 23, 700)
x = L
for l, c, n in METAL: o.append(f'<rect x="{x}" y="{y-28}" width="16" height="16" rx="3" fill="#{c:06x}"/>'); txt(x + 24, y - 14, n, 16); x += 130
txt(x + 10, y - 14, "Upper layers hide the ones below. The wide vertical stripes carry power.", 16, 400, DIM)
img("m.png", L, y, W, h); o.append(f'<rect x="{L+Z.left*k:.1f}" y="{y+(DY-Z.top)*k:.1f}" width="{Z.width()*k:.1f}" height="{Z.height()*k:.1f}" fill="none" stroke="#fff" stroke-width="4"/>')
y += h + 62; hz = W * Z.height() / Z.width(); txt(L, y - 16, f"4. Close-up of the white box: {Z.width():.0f} x {Z.height():.0f} µm", 23, 700); img("z.png", L, y, W, hz)
HH = y + hz + 50
(T / "s.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1844 {HH:.0f}" font-family="Helvetica,Arial,sans-serif"><defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#aeb8c6"/></marker></defs><rect width="1844" height="{HH:.0f}" fill="#141922"/>{"".join(o)}</svg>')
subprocess.run(["rsvg-convert", "--unlimited", "-w", "2766", str(T / "s.svg"), "-o", str(H / "final_v2.png")], check=True)
