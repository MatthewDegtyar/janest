// Replays traces recorded by the simulator into the real RTL and compares every completed instruction,
// every pin change and every word pushed. Usage: lockstep file...
#include "Vlockstep_top.h"
#include "Vlockstep_top___024root.h"
#include "verilated.h"
#include <cstdio>
#include <cstdint>
#include <vector>
#include <string>
typedef std::vector<uint32_t> V;
static V rd(FILE* f) { uint32_t n; if (fread(&n, 4, 1, f) != 1) return {}; V v(n); if (n && fread(v.data(), 4, n, f) != n) v.clear(); return v; }
static int run(const char* path) {
    FILE* f = fopen(path, "rb"); if (!f) { printf("FAIL %s: cannot open\n", path); return 1; }
    V mem = rd(f), xt = rd(f), cfg = rd(f), in = rd(f), tx = rd(f), out = rd(f), rx = rd(f), log = rd(f), fin = rd(f); fclose(f);
    mem.resize(256, 0xf000); Vlockstep_top d; auto r = d.rootp; V q; size_t qh = 0, ii = 0, ti = 0, oi = 0, ri = 0, li = 0;
    uint32_t cycles = fin[0]; uint16_t eo = out[0], ee = out[1]; auto lo = [](uint32_t v) { return v & 0xffff; };
    d.rst_n = 0; d.clk = 0; d.run = 0; d.cfg_we = 0; d.evt = 0; d.pins = in[1]; d.imem_data = 0; d.tx_valid = 0; d.eval(); d.clk = 1; d.eval(); d.clk = 0; d.rst_n = 1; d.eval();
    for (int i = 0; i < 7; i++) { d.cfg_we = 1; d.cfg_addr = i; d.cfg_wdata = cfg[i]; d.eval(); d.clk = 1; d.eval(); d.clk = 0; d.eval(); }
    d.cfg_we = 0; for (int i = 0; i < 4; i++) { d.clk = 1; d.eval(); d.clk = 0; d.eval(); }
    uint16_t next = mem[0]; uint64_t compared = 0; char why[200]; why[0] = 0; uint32_t t;
    d.run = 1; d.ticks = 0x7fffffff; d.imem_data = next; d.eval(); next = mem[d.imem_addr]; d.clk = 1; d.eval(); d.clk = 0; d.eval();   // the first fetch
    for (t = 0; t < cycles; t++) {
        while (ii + 1 < in.size() && in[ii] <= t) { d.pins = in[ii + 1]; ii += 2; }
        while (ti + 1 < tx.size() && tx[ti] <= t) { q.push_back(tx[ti + 1]); ti += 2; }
        d.run = 1; d.ticks = t & 0x7fffffff; d.imem_data = next; d.tx_valid = qh < q.size(); d.tx_data = qh < q.size() ? q[qh] : 0;
        d.eval(); { uint64_t w = 0; for (int k = 3; k >= 0; k--) w = w << 9 | xt[d.xd_state * 4 + k]; d.xd_row = w; } d.eval();
        if (d.retire) {
            uint32_t g[6] = {t, r->lockstep_top__DOT__engine__DOT__pc, uint32_t(r->lockstep_top__DOT__engine__DOT__x) << 16 | r->lockstep_top__DOT__engine__DOT__y, r->lockstep_top__DOT__engine__DOT__osr, r->lockstep_top__DOT__engine__DOT__isr, r->lockstep_top__DOT__engine__DOT__crc};
            if (li + 6 > log.size()) { snprintf(why, 200, "extra instruction at pc %u", g[1]); break; }
            for (int k = 0; k < 6; k++) if (g[k] != log[li + k]) { snprintf(why, 200, "field %d (time pc xy osr isr crc) rtl %08x sim %08x, pc %u", k, g[k], log[li + k], g[1]); break; }
            if (why[0]) break; li += 6; compared++;
        }
        if (d.rx_push) { if (ri + 1 >= rx.size() || rx[ri] != t || rx[ri + 1] != d.rx_data) { snprintf(why, 200, "pushed %08x", d.rx_data); break; } ri += 2; }
        bool pop = d.tx_pop; next = mem[d.imem_addr]; d.clk = 1; d.eval(); if (pop) qh++;
        d.clk = 0; d.eval();
        while (oi + 5 <= out.size() && out[oi + 2] <= t) { eo = out[oi + 3]; ee = out[oi + 4]; oi += 3; }
        if (lo(d.pout) != eo || lo(d.poe) != ee) { snprintf(why, 200, "pins rtl %04x/%04x sim %04x/%04x", d.pout, d.poe, eo, ee); break; }
    }
    if (!why[0] && li != log.size()) snprintf(why, 200, "%zu instructions missing", (log.size() - li) / 6);
    if (!why[0] && ri != rx.size()) snprintf(why, 200, "pushes missing");
    if (!why[0] && d.late != fin[1]) snprintf(why, 200, "late flag rtl %d sim %u", d.late, fin[1]);
    if (why[0]) { printf("FAIL %s at clock %u: %s\n", path, t, why); return 1; }
    printf("ok %s %u %llu\n", path, cycles, (unsigned long long)compared); return 0;
}
int main(int c, char** v) { int bad = 0; for (int i = 1; i < c; i++) bad += run(v[i]); return bad != 0; }
