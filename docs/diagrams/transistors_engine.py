#!/usr/bin/env python3
"""Draws every transistor of the one-engine trial layout from its manufacturing file (GDS).
.ttsetup/precheck-venv/bin/python docs/diagrams/transistors_engine.py [GDS]"""
import klayout.db as d, klayout.lay as lay, sys, glob, base64, pathlib, subprocess, tempfile, collections
H = pathlib.Path(__file__).resolve().parent; G = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(str(H / "../../runs/engine1-roomy/runs/r/*/tt_um_engine1.gds")))[-1]
v = lay.LayoutView(options=lay.LayoutView.LV_NoGrid if hasattr(lay.LayoutView, "LV_NoGrid") else 0); v.load_layout(G, True); v.max_hier(); cv = v.active_cellview(); ly = cv.layout(); top = cv.cell
for k, x in (("background-color", "#0c0f14"), ("grid-visible", "false"), ("text-visible", "false"), ("cell-box-visible", "false"), ("draw-border-instances", "false"), ("guiding-shape-visible", "false")): v.set_config(k, x)
reg = lambda l, c=None: d.Region((c or top).begin_shapes_rec(ly.layer(*l))).merged()
gate = (reg((1, 0)) & reg((5, 0))).merged(); gl = ly.layer(900, 0); top.shapes(gl).insert(gate)
cnt = collections.Counter(); sram = next(i for i in top.each_inst() if i.cell.name.startswith("RM_IHP")).dbbox()
for i in top.each_inst():
    n = i.cell.name
    cnt[n] += max(1, i.na) * max(1, i.nb)
per = {n: (reg((1, 0), ly.cell(n)) & reg((5, 0), ly.cell(n))).merged().count() for n in cnt}
isf = lambda n: "decap" in n or "fill" in n
F = sum(cnt[n] * per[n] for n in cnt if isf(n)); M = sum(cnt[n] * per[n] for n in cnt if n.startswith("RM_")); LG = sum(cnt[n] * per[n] for n in cnt if n.startswith("sg13") and not isf(n))
LAY = [((31, 0), 0x182636, 0), ((1, 0), 0x2f8f5b, 0), ((5, 0), 0xd0453a, 0), ((900, 0), 0xffe14a, 0), ((6, 0), 0x0c0f14, 0), ((8, 0), 0x2b6cb0, 1), ((10, 0), 0x6b6b80, 1), ((30, 0), 0x7a4aa0, 1), ((50, 0), 0x4a7a2a, 1)]
def shot(f, box, w, metals=True):
    v.clear_layers()
    for (l, dt), c, tr in LAY:
        if tr and not metals: continue
        p = lay.LayerProperties(); p.source = f"{l}/{dt}@1"; p.fill_color = p.frame_color = c; p.dither_pattern = 0 if not tr else 4; p.transparent = bool(tr); p.width = 0 if tr else 1; p.visible = True; v.insert_layer(v.end_layers(), p)
    h = round(w * box.height() / box.width()); v.save_image_with_options(str(f), w, h, 0, 2 if w < 6000 else 1, 0, box, False); return h
D = top.dbbox(); shot(H / "transistors_engine_full.png", D, 9000, metals=False)
T = pathlib.Path(tempfile.mkdtemp()); W = 1724; o = []
def txt(x, y, s, f=18, w=400, c="#e8ecf2"): o.append(f'<text x="{x}" y="{y}" font-size="{f}" font-weight="{w}" fill="{c}">{s}</text>')
def img(n, x, y, w, h): o.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{base64.b64encode((T/n).read_bytes()).decode()}"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#fff" stroke-width="2"/>')
# windows: a patch of logic centred on a flip-flop, and a corner of the memory's bit array
cx, cy = D.width() * .62, D.height() * .55
ff = min((i.dbbox() for i in top.each_inst() if i.cell.name.endswith("dfrbpq_1")), key=lambda b: abs(b.center().x - cx) + abs(b.center().y - cy)); c = ff.center()
A = d.DBox(c.x - 26, c.y - 13, c.x + 26, c.y + 13); S = d.DBox(sram.left + 30, sram.bottom + 32, sram.left + 38, sram.bottom + 36)
FF = d.DBox(ff.left + .32, c.y - 2.1, ff.right - .32, c.y + 2.1); n32 = (gate & d.Region(FF.to_itype(ly.dbu))).merged().count()
nA = (gate & d.Region(A.to_itype(ly.dbu))).merged().count(); nS = (gate & d.Region(S.to_itype(ly.dbu))).merged().count()
txt(60, 52, "One pin engine with its memory: every transistor", 30, 700); txt(60, 82, "Drawn from the trial layout's manufacturing file. Each yellow mark is a transistor: the place where gate material (red) crosses silicon (green).", 17, 400, "#aab3c0")
hw = 860; h1 = shot(T / "a.png", D, hw * 2, metals=False) // 2; y = 140; txt(60, y - 14, f"1. The whole tile, {D.width():.0f} x {D.height():.0f} µm", 20, 700); img("a.png", 60, y, hw, h1); k = hw / D.width()
def mark(b, t, col, ax=0): o.append(f'<rect x="{60+b.left*k}" y="{y+(D.top-b.top)*k}" width="{b.width()*k}" height="{b.height()*k}" fill="none" stroke="{col}" stroke-width="3"/>'); txt(60 + b.left * k, y + (D.top - b.top) * k - 8, t, 20, 700, col)
mark(A, "2", "#fff"); mark(sram, "program memory", "#ff9de1"); mark(S, "4", "#ff9de1")
lx = 60 + hw + 50; txt(lx, y + 20, "How many transistors", 21, 700)
for j, (a, b) in enumerate(((LG, "in the logic"), (M, "in the program memory"), (F, "in filler that steadies the power"), (LG + M + F, "in total"))): txt(lx, y + 62 + j * 36, f"{a:,}", 21, 700, "#ffe14a"); txt(lx + 120, y + 62 + j * 36, b, 19)
txt(lx, y + 240, "Colours", 21, 700)
for j, (q, s) in enumerate((("#ffe14a", "transistor"), ("#2f8f5b", "silicon that carries current"), ("#d0453a", "gate material"), ("#2b6cb0", "metal wires (picture 2)"))): o.append(f'<rect x="{lx}" y="{y+262+j*36}" width="28" height="20" fill="{q}"/>'); txt(lx + 42, y + 279 + j * 36, s, 18)
h3 = shot(T / "c.png", FF, 1500, metals=False); w3 = 1784 - lx; hh3 = h3 * w3 / 1500; txt(lx, y + 480, f"3. One flip-flop: stores 1 bit with {n32} transistors", 20, 700); img("c.png", lx, y + 496, w3, hh3)
h4 = shot(T / "d.png", S, 1500, metals=False); hh4 = h4 * w3 / 1500; y4 = y + 496 + hh3 + 50; txt(lx, y4, f"4. The memory's bit cells: {nS} transistors in {S.width():.0f} x {S.height():.0f} µm", 20, 700); img("d.png", lx, y4 + 16, w3, hh4); txt(lx, y4 + hh4 + 44, "Six transistors store one bit, against 32 in a flip-flop.", 17, 400, "#aab3c0")
y2 = max(y + h1, y4 + hh4 + 50) + 56; h2 = shot(T / "b.png", A, W * 2) // 2; txt(60, y2, f"2. A patch of logic with its wiring, {A.width():.0f} x {A.height():.0f} µm: {nA:,} transistors, including filler. White box: the flip-flop in picture 3.", 20, 700); img("b.png", 60, y2 + 16, W, h2); q = W / A.width()
o.append(f'<rect x="{60+(ff.left-A.left)*q}" y="{y2+16+(A.top-ff.top)*q}" width="{ff.width()*q}" height="{ff.height()*q}" fill="none" stroke="#fff" stroke-width="6"/>')
Hh = y2 + h2 + 60; (T / "s.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1844 {Hh:.0f}" font-family="Helvetica,Arial,sans-serif"><rect width="1844" height="{Hh:.0f}" fill="#0c0f14"/>{"".join(o)}</svg>')
subprocess.run(["rsvg-convert", "--unlimited", "-w", "2766", str(T / "s.svg"), "-o", str(H / "transistors_engine.png")], check=True); print("logic", LG, "memory", M, "filler", F, "flip-flop", n32)
