"""Voltage at every cell of the finished layout, with the chip-level power wiring that Tiny Tapeout adds on top. Run it with voltage_drop.sh.
Tiny Tapeout's own design (github.com/TinyTapeout/tt-multiplexer, branch ihp-sg13cmos5l) feeds an 8x4 block from a power switch along one side:
8 supply straps 25 um wide and 9 ground straps 10 um wide, all on TopMetal1 across the whole block, 79.38 um apart. They are added to a copy here
and fed at ONE end only, the worst case. The switch itself and the wiring beyond the block are not included.
Environment: ODB SPEF SDC LIBS SIDE(west|east) STRAPS(all, or a number to keep only that many, to show that the result reacts)."""
import os, odb
from openroad import Tech, Design
e = os.environ; t = Tech(); d = Design(t)
for l in e["LIBS"].split(): d.evalTclString(f"read_liberty {l}")
d.readDb(e["ODB"]); b = d.getBlock(); tech = t.getDB().getTech(); U = b.getDbUnitsPerMicron(); um = lambda v: int(round(v * U))
top = tech.findLayer("TopMetal1"); W = b.getDieArea().xMax(); H = b.getDieArea().yMax(); assert (W, H) == (um(1724.16), um(710.64)), (W, H)
rule = tech.findViaGenerateRule("viaTop1Array"); keep = e.get("STRAPS", "all")
# The memories' outline marks the gap between their own VDDARRAY! and VDD! pins as a keep-out. Our stripes bridge that gap on purpose (memory_overlap.py shows
# that nothing else is there), but the solver refuses to start. In this copy the stripes are cut at each gap and each side is fed separately: slightly pessimistic.
GAPS = []
for i in b.getInsts():
    if i.getMaster().isBlock():
        z = lambda n: [r[1] for r in i.findITerm(n).getGeometries()]
        A, D = z("VDDARRAY!"), z("VDD!"); lo, hi = sorted((max(r.yMax() for r in q), min(r.yMin() for r in q)) for q in (A, [r for r in D if r.xMin() in {s.xMin() for s in A}]))
        GAPS.append((i.getBBox().xMin(), i.getBBox().xMax(), lo[0], hi[1])); print("gap", i.getName(), [v / U for v in GAPS[-1]])
def pieces(x0, x1, y0, y1):
    for gx0, gx1, gy0, gy1 in GAPS:
        if x0 >= gx0 and x1 <= gx1 and y0 < gy1 and y1 > gy0: return [q for q in ((y0, gy0), (gy1, y1)) if q[1] - q[0] >= um(1.7)]
    return [(y0, y1)]
def via(name, cols, rows):
    v = odb.dbVia.create(b, name); v.setViaGenerateRule(rule); p = v.getViaParams(); p.setBottomLayer(tech.findLayer("Metal4")); p.setCutLayer(tech.findLayer("TopVia1")); p.setTopLayer(top)
    p.setNumCutCols(cols); p.setNumCutRows(rows)
    for f, x in (("XCutSize", .42), ("YCutSize", .42), ("XCutSpacing", .42), ("YCutSpacing", .42), ("XBottomEnclosure", .1), ("YBottomEnclosure", .1), ("XTopEnclosure", .42), ("YTopEnclosure", .42)): getattr(p, "set" + f)(um(x))
    v.setViaParams(p); return v
for net, first, count, width in (("VPWR", 77.49, 8, 25.0), ("VGND", 37.8, 9, 10.0)):
    n = b.findNet(net); xs = {}
    for w in n.getSWires():
        for s in w.getWires():
            if not s.isVia() and s.getTechLayer().getName() == "Metal4" and s.getDY() > s.getDX(): xs.setdefault((s.xMin(), s.xMax()), []).append((s.yMin(), s.yMax()))
    if net == "VPWR":
        for bt in n.getBTerms():  # the pins repeat the uncut stripes; the straps feed this net instead
            for bp in list(bt.getBPins()): odb.dbBPin.destroy(bp)
        for w in list(n.getSWires()):
            for s in list(w.getWires()):
                if not s.isVia() and s.getTechLayer().getName() == "Metal4":
                    old = (s.xMin(), s.xMax(), s.yMin(), s.yMax()); new = pieces(*old)
                    if new != [(old[2], old[3])]:
                        odb.dbSBox.destroy(s)
                        for y0, y1 in new: odb.createSBoxes(w, tech.findLayer("Metal4"), [odb.Rect(old[0], y0, old[1], y1)], "STRIPE")
    vias = {}; sw = odb.dbSWire.create(n, "ROUTED"); src = []; made = 0
    for k in range(count if keep == "all" else int(keep)):
        y = um(first + 79.38 * k); h = um(width) // 2; odb.createSBoxes(sw, top, [odb.Rect(0, y - h, W, y + h)], "STRIPE")
        for (x0, x1), ys in xs.items():
            if x1 - x0 >= um(2.0) and any(a <= y - h and y + h <= c for a, c in ys): 
                for y0, y1 in (pieces(x0, x1, y - h, y + h) if net == "VPWR" else [(y - h, y + h)]):
                    rows = int((y1 - y0 - um(.42)) // um(.84)); v = vias.get(rows) or vias.setdefault(rows, via(f"tv_{net}_{rows}", 2, rows)); odb.createSBoxes(sw, v, [odb.Point((x0 + x1) // 2, (y0 + y1) // 2)], "STRIPE"); made += 1
        src.append((1.0 if e.get("SIDE", "west") == "west" else W / U - 1.0, y / U))
    print(net, "stripes", len(xs), "straps", len(src), "crossings joined", made, "cuts each", sorted(2 * r for r in vias))
    V = float(e["VOLT"]) if net == "VPWR" else 0.0
    open(f"/tmp/{net}.loc", "w").write("".join(f"{x:.3f},{y:.3f},1.0,{V}\n" for x, y in src))
d.evalTclString(f"read_sdc {e['SDC']}"); d.evalTclString(f"read_spef {e['SPEF']}"); d.evalTclString("report_power")
for net in ("VPWR", "VGND"):
    d.evalTclString(f"set_pdnsim_net_voltage -net {net} -voltage {e['VOLT'] if net == 'VPWR' else 0}")
    d.evalTclString(f"analyze_power_grid -net {net} -vsrc /tmp/{net}.loc -error_file {e['OUT']}/{net}.err -voltage_file {e['OUT']}/{net}.csv -enable_em -em_outfile {e['OUT']}/{net}.em")
