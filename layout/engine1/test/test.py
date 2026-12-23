"""The trial chip runs real programs from its SRAM. Its pins must match the simulator edge for edge. Runs on the RTL and on the final netlist."""
import os, sys, pathlib, cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, Timer
sys.path.insert(0, os.environ["REPO"] + "/sw")
from pe.asm import assemble
from pe.sim import Engine, Sim
PROG = pathlib.Path(os.environ["REPO"]) / "sw/programs"; T = 16.666
def eng(n, **k): return Engine(assemble((PROG / f"{n}.pasm").read_text(), n, **k))
def bit(sig, i=0):
    s = str(sig.value); c = s[len(s) - 1 - i]; assert c in "01", f"unknown value {s}"; return int(c)
async def spi(d, cmd, data=0):
    """One 40-bit command. Returns the word shifted out."""
    ui = int(d.ui.value) & 0x1f; w = (cmd << 32 | data); d.ui.value = ui; await ClockCycles(d.clk, 6); r = 0
    for i in range(40):
        b = w >> (39 - i) & 1; d.ui.value = ui | b << 7; await ClockCycles(d.clk, 3); await FallingEdge(d.clk)
        if i < 32: r = r << 1 | bit(d.uo, 7)
        d.ui.value = ui | b << 7 | 0x20; await ClockCycles(d.clk, 4)
    d.ui.value = ui; await ClockCycles(d.clk, 3); d.ui.value = ui | 0x40; await ClockCycles(d.clk, 10); return r
async def start(d, e, idle=1):
    cocotb.start_soon(Clock(d.clk, 16.6, "ns").start()); d.ui.value = 0x40 | idle; d.uio.value = 0; d.rst_n.value = 0; await ClockCycles(d.clk, 5); await Timer(3, "ns"); d.rst_n.value = 1; await ClockCycles(d.clk, 5)
    for i, w in enumerate(e.mem): await spi(d, 0x00, i << 16 | w)
    for i, w in enumerate(e.init[:7]): await spi(d, 0x20 | i, w)
    if any(e.xt):
        for i, w in enumerate(e.xt): await spi(d, 0x40, i << 9 | w)
async def edges(d, pin, n):
    out = []; last = bit(d.uo, pin); t = 0
    for t in range(n):
        await FallingEdge(d.clk); v = bit(d.uo, pin)
        if v != last: out.append(t); last = v
    return out
async def compare(d, name, words, clocks, **k):
    s = Sim(eng(name, **k)); s.push(words); s.run(cycles=clocks); want = [t for t, _ in s.waves[16]][1:]
    e = eng(name, **k); await start(d, e); 
    for w in words: await spi(d, 0x60, w)
    w = cocotb.start_soon(edges(d, 0, clocks)); await spi(d, 0x80, 1); got = await w
    D = lambda x: [b - a for a, b in zip(x, x[1:])]
    n = len(want); assert n > 10 and D(got)[:n - 1] == D(want), (D(got)[:20], D(want)[:20]); assert bit(d.uo, 6) == 0, "deadline missed"; d._log.info(f"{name}: {n} edges identical to the simulator")
@cocotb.test()
async def uart_send(d): await compare(d, "uart_tx", [0x55, 0xA3, 0x00, 0xF0], 2500, BAUD=3_000_000)
@cocotb.test()
async def ethernet_send(d): await compare(d, "eth_tx", [32 + 31 - 0, 0x55555555, 0xD5555555, 0x12345678], 2500)
@cocotb.test()
async def uart_receive(d):
    e = eng("uart_rx", BAUD=1_000_000); await start(d, e); await spi(d, 0x80, 1)
    for b in (0x3C, 0xA5, 0x01):
        for v in [0] + [b >> i & 1 for i in range(8)] + [1, 1]: d.ui.value = 0x40 | v; await Timer(1000, "ns")
    for b in (0x3C, 0xA5, 0x01):
        w = await spi(d, 0xA0); assert w >> 23 == (0x100 | b), hex(w)
