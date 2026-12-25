"""Follows the metal in the finished layout from the chip's power pins to every power pin of all four SRAMs and of every logic cell.
Usage: .ttsetup/precheck-venv/bin/python layout/final_v1/power_check.py GDS [break | breakrail]
"break" cuts one SRAM's own power stripes out first, to show that the check notices. "breakrail" removes the vias that feed one row of logic cells."""
import klayout.db as d, sys, collections
ly = d.Layout(); ly.read(sys.argv[1]); top = ly.top_cell()
if sys.argv[2:] == ["break"]:
    m4 = top.shapes(ly.layer(50, 0)); box = next(i for i in top.each_inst() if i.cell.name.startswith("RM_IHP")).bbox()
    kept = d.Region(m4) - d.Region(box); m4.clear(); m4.insert(kept)
if sys.argv[2:] == ["breakrail"]:
    y = 400.0; pitch = 3.78; y = round(y / pitch) * pitch; band = d.DBox(0, y - 0.3, top.dbbox().right, y + 0.3); gone = [i for i in top.each_inst() if i.cell.name.lower().startswith("via") and i.dbbox().inside(band.enlarged(0.5, 0.5))]
    for i in gone: i.delete()
    print("removed", len(gone), "vias from the rail at", y); assert gone
l2n = d.LayoutToNetlist(d.RecursiveShapeIterator(ly, top, []))
M = [(8, "Metal1"), (10, "Metal2"), (30, "Metal3"), (50, "Metal4"), (126, "TopMetal1")]; V = [19, 29, 49, 125]; R = []
for n, name in M: R.append(l2n.make_layer(ly.layer(n, 0), name))
C = [l2n.make_layer(ly.layer(n, 0), f"via{n}") for n in V]
for r in R + C: l2n.connect(r)
for i, c in enumerate(C): l2n.connect(R[i], c); l2n.connect(c, R[i + 1])
l2n.extract_netlist()
def net(layer, t):
    n = l2n.probe_net(R[layer], d.DPoint(t.x, t.y)); return n and (n.circuit().name, n.cluster_id)
lab = collections.defaultdict(set); bad = 0
for i, (n, name) in enumerate(M):
    it = top.begin_shapes_rec(ly.layer(n, 25)); it.max_depth = 0
    while not it.at_end():
        s = it.shape()
        if s.is_text() and s.text_string in ("VPWR", "VGND"): lab[s.text_string].add(net(i, it.dtrans() * s.dtext))
        it.next()
print("chip power nets", dict(lab)); assert all(len(v) == 1 and None not in v for v in lab.values()) and len(lab) == 2 and lab["VPWR"] != lab["VGND"], "chip power is split or shorted"
srams = [i for i in top.each_inst() if i.cell.name.startswith("RM_IHP")]; assert len(srams) == 4, len(srams)
for sram in srams:
    seen = collections.Counter()
    for i, (n, name) in enumerate(M):
        for s in sram.cell.shapes(ly.layer(n, 25)).each():
            if s.is_text() and s.text_string.startswith(("VDD", "VSS")):
                want = "VGND" if s.text_string.startswith("VSS") else "VPWR"; ok = net(i, sram.dcplx_trans * s.dtext) in lab[want]; seen[s.text_string, name, "ok" if ok else "NOT CONNECTED"] += 1; bad += not ok
    print(sram.cell.name, sram.dbbox(), dict(seen)); assert {k[0] for k in seen} == {"VDD!", "VDDARRAY!", "VSS!"}, "a supply has no label"
# Every logic cell: its own VDD and VSS labels must sit on Metal1 that belongs to the chip's VPWR and VGND.
rail = {}
for name, ids in lab.items():
    n = next(n for n in l2n.netlist().circuit_by_name(top.name).each_net() if n.cluster_id == next(iter(ids))[1]); rail[name] = l2n.shapes_of_net(n, R[0], True).merged()
want = {"VDD": "VPWR", "VSS": "VGND"}; spots = {"VDD": d.Region(), "VSS": d.Region()}; cells = 0; logic = {}
for inst in top.each_inst():
    c = inst.cell
    if not c.name.startswith("sg13cmos5l_"): continue
    if c.name not in logic: logic[c.name] = [(s.text_string, s.text_trans.disp) for s in c.shapes(ly.layer(8, 25)).each() if s.is_text() and s.text_string in want]
    assert {k for k, _ in logic[c.name]} == {"VDD", "VSS"}, f"{c.name} has no power labels"; cells += 1
    for t in inst.cell_inst.each_trans():
        for k, v in logic[c.name]: q = t * d.Point(v.x, v.y); spots[k].insert(d.Box(q.x - 5, q.y - 5, q.x + 5, q.y + 5))
for k, w in want.items():
    spots[k].merge(); lost = spots[k].not_inside(rail[w]); bad += lost.count()
    print(f"{cells} logic cells: {spots[k].count()} separate {k} points, {lost.count()} NOT CONNECTED to {w}", [str(p.bbox().to_dtype(ly.dbu)) for p in lost.each()][:3])
assert cells > 1000
sys.exit(bad > 0)
