"""Writes one binary trace per engine for the RTL replay (test/lockstep/main.cpp)."""
import struct, pathlib, os
OUT = pathlib.Path(os.environ.get("TRACE_DIR", "/tmp/none"))
MAXCLK = 100_000_000
def dump(i, name, sims):
    k = 0
    for s in sims:
        for j, e in enumerate(s.eng):
            if s.t > MAXCLK: (OUT / f"{i:03}_{k}.skip").write_text(f"{name}: {s.t} clocks"); k += 1; continue
            v = lambda n, d=0: e.init[n]
            sec = [e.mem, e.xt, e.init, [x for p in s.intrace for x in p], [x for p in s.hosttrace[j] for x in p],
                   [e.po0, e.pe0] + [x for p in s.outtrace[j] for x in p], [x for p in e.rx for x in p], e.log, [s.t, e.late]]
            with open(OUT / f"{i:03}_{k}.bin", "wb") as f:
                for q in sec: f.write(struct.pack(f"<I{len(q)}I", len(q), *q))
            k += 1
