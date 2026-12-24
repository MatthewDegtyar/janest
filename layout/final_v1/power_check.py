"""Follows the metal in the finished layout from the chip's power pins to every power pin of all four SRAMs.
Usage: .ttsetup/precheck-venv/bin/python layout/final_v1/power_check.py GDS [break]
"break" cuts one SRAM's own power stripes out first, to show that the check notices."""
import klayout.db as d, sys, collections
ly = d.Layout(); ly.read(sys.argv[1]); top = ly.top_cell()
if sys.argv[2:] == ["break"]:
    m4 = top.shapes(ly.layer(50, 0)); box = next(i for i in top.each_inst() if i.cell.name.startswith("RM_IHP")).bbox()
    kept = d.Region(m4) - d.Region(box); m4.clear(); m4.insert(kept)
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
sys.exit(bad > 0)
