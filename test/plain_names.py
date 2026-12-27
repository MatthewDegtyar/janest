"""The simulator reads the dots and the slash in an escaped cell name such as ps.copy[2].r/_00_ as a path when it loads delays, and crashes.
This gives those cells plain names in the test's own copies of the netlist and the delay file. Nothing else changes.
Usage: plain_names.py NETLIST SDF OUTDIR   (writes OUTDIR/netlist.v and replaces SDF, which is already a copy)"""
import re, sys, pathlib
nl, sdf, out = map(pathlib.Path, sys.argv[1:]); n = nl.read_text(); s = sdf.read_text()
names = re.findall(r"(?m)^ *\w+ \\(\S*/\S*) +\(", n); new = {x: re.sub(r"\W+", "_", x) for x in names}
assert len(set(new.values())) == len(names) and not any(re.search(rf"\b{re.escape(v)}\b", n) for v in new.values()), "names clash"
for x, v in new.items():
    e = re.sub(r"(\W)", r"\\\1", x)                              # the delay file puts a backslash before each such character
    assert n.count(f"\\{x} ") == 1 and s.count(e) >= 2, x          # its own delays and at least one wire
    n = n.replace(f"\\{x} ", v + " "); s = s.replace(e, v)
assert "\\/" not in s, "a cell name with a slash is left"
(out / "netlist.v").write_text(n); sdf.write_text(s); print(len(new), "cells given plain names")
