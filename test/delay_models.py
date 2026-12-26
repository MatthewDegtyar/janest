"""Cell and memory models that carry the finished layout's own delays, for simulation with an SDF file.
Usage: delay_models.py SRAM_DIR SDF OUTDIR   (OUTDIR already holds cells.v and core.v from random_start.py)
Logic cells keep the PDK's timing paths, which the SDF fills in. Storage cells get the same clock-to-output paths. The simulator cannot fill in one path
per memory output bit, so each memory uses its slowest one. Setup and hold limits are NOT checked here: static timing analysis does that. A signal that
is late by more than that is still caught, because the storage cell then takes the wrong value."""
import re, sys, pathlib
sram, sdf, out = map(pathlib.Path, sys.argv[1:]); t = (out / "cells.v").read_text(); s = sdf.read_text(); n = 0
PATH = {"dfrbpq": "(negedge RESET_B => (Q+:1'b0)) = 0; (posedge CLK => (Q+:D)) = 0;", "dlhq": "(D => Q) = 0; (posedge GATE => (Q+:D)) = 0;"}
for k, p in PATH.items():
    def f(m):
        global n; n += 1; b = m[0]; assert b.count("assign Q = q;") == 1
        return b.replace("assign Q = q;", "buf (Q, q);").replace("endmodule", f"  specify {p} endspecify\nendmodule")
    t = re.sub(rf"^module sg13cmos5l_{k}_\d+ .*?^endmodule", f, t, flags=re.M | re.S)
assert n >= 3, n
t = re.sub(r"`timescale.*", "`timescale 1ns/1ps", t); (out / "cells_delay.v").write_text(t if "`timescale" in t else "`timescale 1ns/1ps\n" + t)
o = ""
for size in ("256x16", "512x32"):
    name = f"RM_IHPSG13_1P_{size}_c2_bm_bist"; m = (sram / f"{name}.v").read_text()
    d = [float(x) for b in re.findall(rf'CELLTYPE "{name}"\)(.*?)\n \)', s, re.S) for r in re.findall(r"IOPATH A_CLK A_DOUT\[\d+\] (.*)", b) for x in re.findall(r"[\d.]+", r)]
    assert d, name; bits = int(size.split("x")[1]); print(name, "clock to output", min(d), "to", max(d), "ns; using", max(d))
    assert m.count(".A_DOUT(A_DOUT)") == 2
    m = m.replace(".A_DOUT(A_DOUT)", ".A_DOUT(now)").replace("`ifdef FUNCTIONAL", f"wire [{bits-1}:0] now; reg [{bits-1}:0] late; assign A_DOUT = late; initial late = 0; always @(now) late <= #{max(d)} now;\n`ifdef FUNCTIONAL", 1)
    o += re.sub(r"`timescale.*", "`timescale 1ns/1ps", m)
(out / "sram_delay.v").write_text(o)
# The simulator reads neither conditional delays nor timing checks, and stops at the first memory. So: one delay per input and output of each cell, the
# worst over its conditions (largest for the slow corner, smallest for the fast), and no memories (above) or checks. Every other delay is carried over.
fast = "fast" in sdf.name; pick = min if fast else max; new = []; paths = wires = 0
V = r"\(((?:-?[\d.]*:?){0,3})\)"
for c in re.split(r"(?m)^ \(CELL\n", s)[1:]:
    kind = re.search(r'CELLTYPE "(.*?)"', c)[1]; inst = re.search(r"\(INSTANCE ?(.*?)\)", c)[1]
    if kind.startswith("RM_"): continue
    w = re.findall(r"\(INTERCONNECT .*\)", c); wires += len(w); worst = {}; body = c.split("(TIMINGCHECK")[0]
    q = re.findall(rf"\(IOPATH (\(\w+ \w+\)|\w+) (\w+) {V} {V}\)", body); assert len(q) == body.count("(IOPATH"), c[:600]
    for a, y, r, f in q:
        k = worst.setdefault((a, y), [None, None])
        for i, x in enumerate((r, f)):
            if x: v = pick(float(z) for z in x.split(":")); k[i] = v if k[i] is None else pick(k[i], v)
    paths += len(worst); num = lambda v: "()" if v is None else f"({v:.3f}:{v:.3f}:{v:.3f})"
    d = w + [f"(IOPATH {a} {y} {num(r)} {num(f)})" for (a, y), (r, f) in worst.items()]
    if d: new.append(f' (CELL\n  (CELLTYPE "{kind}")\n  (INSTANCE {inst})\n  (DELAY\n   (ABSOLUTE\n    ' + "\n    ".join(d) + "\n   )\n  )\n )\n")
assert wires == s.count("(INTERCONNECT") and wires > 1000 and paths > 1000
(out / "delays.sdf").write_text(re.split(r"(?m)^ \(CELL\n", s)[0] + "".join(new) + ")\n"); print(sdf.name, wires, "wire delays,", paths, "cell delays")
