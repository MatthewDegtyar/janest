#!/usr/bin/env python3
"""Draws docs/diagrams/transistors_v2.png: every working transistor of the finished chip, read from the manufacturing file.
.ttsetup/precheck-venv/bin/python docs/diagrams/transistors_v2.py [RUN]     (RUN defaults to v2final)"""
import klayout.db as d, klayout.lay as lay, re, sys, base64, pathlib, subprocess, tempfile, collections
H = pathlib.Path(__file__).resolve().parent; RUN = sys.argv[1] if len(sys.argv) > 1 else "v2final"; N = "tt_um_matthewdegtyar_protocol_emulator"
T = pathlib.Path(tempfile.mkdtemp()); ly = d.Layout(); ly.read(str(H / f"../../runs/final_v1-{RUN}/runs/r/final/gds/{N}.gds")); top = ly.top_cell()
DX, DY = 1724.16, 710.64; use = collections.Counter(); gates = {}; box = []
# mark the transistors: a gate is where gate material crosses active silicon. Filler and spare capacitor cells are left out.
for i in top.each_inst():
    n = i.cell.name
    if re.search(r"fill|decap", n, re.I): continue
    use[i.cell_index] += i.na * i.nb if i.is_regular_array() else 1; box.append((i.dbbox(), i.cell_index))
for c in use:
    q = ly.cell(c); r = lambda l: d.Region(q.begin_shapes_rec(ly.layer(l, 0))).merged(); a, p = r(1), r(5); g = (a & p).merged(); gates[c] = g.count()
    for k, x in enumerate((a - g, p - g, g)): q.shapes(ly.layer(200 + k, 0)).insert(x)
mem = [(b, c) for b, c in box if ly.cell(c).name.startswith("RM_")]; tr = sum(gates[c] * k for c, k in use.items()); mt = sum(gates[c] for _, c in mem)
print(f"{len(box)} cells, {tr:,} transistors, {mt:,} of them in {len(mem)} memories")
ly.write(str(T / "a.gds")); v = lay.LayoutView(options=lay.LayoutView.LV_NoGrid); v.load_layout(str(T / "a.gds"), True); v.max_hier()
for k, x in (("background-color", "#0c0f14"), ("grid-visible", "false"), ("text-visible", "false"), ("cell-box-visible", "false"), ("draw-border-instances", "false"), ("guiding-shape-visible", "false")): v.set_config(k, x)
TR = [(200, 0x2f8f5b), (201, 0xc0453a), (202, 0xffe14a)]; WI = [(8, 0x3b6fd6), (10, 0xd9d9ec), (30, 0xc77dff), (50, 0x8bd450)]
def shot(f, b, w, layers, see=()):
    v.clear_layers()
    for l, c in layers:
        p = lay.LayerProperties(); p.source = f"{l}/0@1"; p.fill_color = p.frame_color = c; p.dither_pattern = 5 if l in see else 0; p.transparent = l in see; p.width = 1; p.visible = True; v.insert_layer(v.end_layers(), p)
    v.save_image_with_options(str(T / f), w, round(w * b.height() / b.width()), 0, 2, 0, b, False)
Z = d.DBox(800, 380, 890, 415); Q = d.DBox(832, 390, 862, 401.7)
near = lambda w: sum(gates[c] for b, c in box if w.contains(b.center()))
shot("m.png", d.DBox(0, 0, DX, DY), 6896, TR); shot("z.png", Z, 6896, TR); shot("q.png", Q, 6896, TR + WI, {8, 10, 30, 50})
o = []; L = 60; W = 1724; y = 0
def txt(x, y, s, f=18, w=400, c="#e8ecf2"): o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{f}" font-weight="{w}" fill="{c}">{s}</text>')
def pic(f, y, b):
    h = W * b.height() / b.width(); o.append(f'<image x="{L}" y="{y}" width="{W}" height="{h:.2f}" href="data:image/png;base64,{base64.b64encode((T / f).read_bytes()).decode()}"/><rect x="{L}" y="{y}" width="{W}" height="{h:.2f}" fill="none" stroke="#8b95a5" stroke-width="2"/>'); return h
def frame(b, s, y): k = W / s.width(); o.append(f'<rect x="{L + (b.left - s.left) * k:.1f}" y="{y + (s.top - b.top) * k:.1f}" width="{b.width() * k:.1f}" height="{b.height() * k:.1f}" fill="none" stroke="#fff" stroke-width="3.5"/>')
def key(y, items):
    x = L
    for c, s in items: o.append(f'<rect x="{x}" y="{y - 16}" width="22" height="19" rx="3" fill="#{c:06x}"/>'); txt(x + 31, y, s, 17); x += 62 + 8.6 * len(s)
txt(L, 54, f"Version 2, final layout: all {tr:,} working transistors", 32, 700); txt(L, 86, f"Drawn from the manufacturing file. {mt:,} are in the four memories. Filler and spare capacitor cells are left out.", 18, 400, "#aab3c0")
key(124, [(TR[2][1], "transistor (gate over silicon)"), (TR[0][1], "silicon that carries current"), (TR[1][1], "gate material")])
D = d.DBox(0, 0, DX, DY); y = 146; h = pic("m.png", y, D); frame(Z, D, y)
for b, c in mem: txt(L + b.left * W / DX + 12, y + (DY - b.top) * W / DX - 9, "memory", 17, 700)
y += h + 52; txt(L, y, f"White box: {Z.width():.0f} x {Z.height():.0f} µm, about {near(Z):,} transistors", 24, 700); y += 18; h = pic("z.png", y, Z); frame(Q, Z, y)
y += h + 52; txt(L, y, f"White box again: {Q.width():.0f} x {Q.height():.0f} µm, about {near(Q):,} transistors, now with the wires on top", 24, 700); y += 34
key(y, [(WI[0][1], "wire, layer 1"), (WI[1][1], "wire, layer 2"), (WI[2][1], "wire, layer 3"), (WI[3][1], "wire, layer 4 and power")]); y += 20; y += pic("q.png", y, Q) + 50
(T / "a.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W + 2 * L} {y:.0f}" font-family="Helvetica,Arial,sans-serif"><rect width="100%" height="100%" fill="#0c0f14"/>{"".join(o)}</svg>')
subprocess.run(["rsvg-convert", "--unlimited", "-w", str((W + 2 * L) * 4), str(T / "a.svg"), "-o", str(H / "transistors_v2.png")], check=True)
