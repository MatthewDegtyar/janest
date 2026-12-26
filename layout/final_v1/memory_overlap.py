"""LVS treats the memories as sealed boxes, so it cannot see our own metal touching a memory's internal wires. This looks at the real shapes: every piece of
our metal inside a memory's outline is grouped with whatever memory metal it touches on the same layer or through a via, and each group may hold only one supply.
Usage: .ttsetup/precheck-venv/bin/python layout/final_v1/memory_overlap.py GDS [break]     "break" adds a small piece of our metal that joins two supplies."""
import klayout.db as d, sys
ly = d.Layout(); ly.read(sys.argv[1]); top = ly.top_cell(); L = lambda n, t=0: ly.layer(n, t); bad = 0
M = {8: "Metal1", 10: "Metal2", 30: "Metal3", 50: "Metal4"}
if sys.argv[2:] == ["break"]:
    b = next(i for i in top.each_inst() if i.cell.name.startswith("RM_IHP")).bbox(); u = ly.dbu; top.shapes(L(50)).insert(d.Box(b.left, b.top - int(20 / u), b.left + int(30 / u), b.top - int(19 / u)))
for inst in [i for i in top.each_inst() if i.cell.name.startswith("RM_IHP")]:
    box = d.Region(inst.bbox()); name = f"{inst.cell.name} at {inst.dbbox()}"
    for n, m in M.items():
        mem = d.Region(inst.cell.begin_shapes_rec(L(n))).transformed(inst.cplx_trans).merged()
        ours = d.Region(top.shapes(L(n)))
        for o in top.each_inst():
            if not o.cell.name.startswith("RM_IHP") and o.bbox().overlaps(inst.bbox()): ours += d.Region(o.cell.begin_shapes_rec(L(n))).transformed(o.cplx_trans)
        ours = (ours & box).merged(); txt = []
        it = inst.cell.begin_shapes_rec(ly.layer(n, 25))
        while not it.at_end():
            if it.shape().is_text(): txt.append((it.shape().text_string, (inst.cplx_trans * it.trans()) * d.Point(it.shape().text.x, it.shape().text.y)))
            it.next()
        kinds = {}
        for g in (mem + ours).merged().interacting(ours).each():
            hit = (mem & d.Region(g)).merged()
            if hit.is_empty(): kinds["clear of the memory"] = kinds.get("clear of the memory", 0) + 1; continue
            # Names inside the memory may differ along one wire of its own, so what counts is: how many separate memory wires were joined, and is each one a real pin?
            sets = [{t for t, p in txt if w.inside(p) and t.startswith(("A_", "VDD", "VSS"))} for w in hit.each()]; kind = {"VDD" if x.startswith("VDD") else "VSS" if x.startswith("VSS") else "signal" for s in sets for x in s}
            if not all(sets): bad += 1; print("  TOUCHES MEMORY METAL THAT IS NOT A PIN", m, g.bbox().to_dtype(ly.dbu))
            elif len(kind) > 1 or (kind == {"signal"} and len(sets) > 1): bad += 1; print("  SHORT", m, g.bbox().to_dtype(ly.dbu), sets)
            else: k = kind.pop(); kinds[k] = kinds.get(k, 0) + 1
        if not ours.is_empty(): print(name, m, "our pieces", ours.count(), "-> groups", kinds, "text labels", len(txt))
print("BAD" if bad else "ok", bad); sys.exit(bool(bad))
