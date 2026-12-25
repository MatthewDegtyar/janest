"""Makes copies of the cell and SRAM models whose storage starts at random values (from +seed=N) in place of unknowns, as silicon does.
Combinational cells are untouched. Usage: random_start.py CELLS.v SRAM_CORE.v OUTDIR"""
import re, sys, pathlib
cells, core, out = sys.argv[1:]; out = pathlib.Path(out); t = pathlib.Path(cells).read_text()
H = '''  reg [8*200:1] nm; reg [31:0] h; integer k;
  initial begin if (!$value$plusargs("seed=%d", h)) h = 1; $sformat(nm, "%m"); for (k = 0; k < 200; k = k + 1) h = (h ^ nm[8*k+1 +: 8]) * 32'd16777619; h = (h ^ h >> 15) * 32'h2c1b3c6d; '''
NEW = {"dfrbpq": ("Q, CLK, D, RESET_B", "input CLK, D, RESET_B; output Q; reg q; assign Q = q;\n" + H + "q = ^h[20:13]; end\n  always @(posedge CLK or negedge RESET_B) if (!RESET_B) q <= 0; else q <= D;"),
       "dlhq": ("Q, D, GATE", "input D, GATE; output Q; reg q; assign Q = q;\n" + H + "q = ^h[20:13]; end\n  always @* if (GATE) q = D;")}
n = 0
for m in set(re.findall(r"^module sg13cmos5l_(\w+)", t, re.M)):
    b = re.search(rf"^module sg13cmos5l_{m}\b.*?^endmodule", t, re.M | re.S)
    if not re.search(r"\bihp_(dff|latch|mux_dff|dl)\w*", b[0]): continue
    k = m.rsplit("_", 1)[0]
    if k in NEW: t = t.replace(b[0], f"module sg13cmos5l_{m} ({NEW[k][0]}); {NEW[k][1]}\nendmodule"); n += 1
    else: t = t.replace(b[0], "")                      # any other storage cell: fail to build if the netlist uses one
assert n >= 3, n; (out / "cells.v").write_text(t)
c = pathlib.Path(core).read_text(); a = "reg [P_DATA_WIDTH-1:0]    dr_r;"; assert c.count(a) == 1
(out / "core.v").write_text(c.replace(a, a + "\n" + H + "for (k = 0; k < 2**P_ADDR_WIDTH; k = k + 1) begin h = h * 32'd1664525 + 32'd1013904223; memory[k] = {h[31:16], h[31:16] ^ {h[14:0], 1'b1}, h[31:16]}; end dr_r = h; end\n"))
