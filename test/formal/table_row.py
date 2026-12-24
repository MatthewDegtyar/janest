#!/usr/bin/env python3
"""Gives a pin_engine with the old one-entry table port the new four-entry row port, so same.sh can compare it with today's.
Usage: table_row.py OLD.v OUT.v"""
import sys
t = open(sys.argv[1]).read()
for a, b in (("output wire [5:0]  xd_index,", "output wire [3:0]  xd_state,"), ("input  wire [8:0]  xd_entry,", "input  wire [35:0] xd_row,"),
             ("    // --- state ---\n", "    wire [5:0] xd_index; wire [8:0] xd_entry = xd_row[xd_index[1:0] * 9 +: 9]; assign xd_state = xd_index[5:2];\n    // --- state ---\n")):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
open(sys.argv[2], "w").write(t)
