#!/usr/bin/env bash
# Proves the bit counts pin_engine stores at fetch always equal the ones decoded from the running instruction: true after reset, and
# true after a clock if true before it. same.sh can then compare the engine with them decoded on the spot (PREDECODE_COMB) against
# another version. Usage: predecode.sh [ENGINE.v]   (TOP=codec for the codec)
set -euo pipefail; cd "$(dirname "$0")/../.."; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT
sed 's/always @(posedge clk or negedge rst_n)/always @(posedge clk)/' "${1:-src/pin_engine.v}" | python3 -c "
import re,sys; t=sys.stdin.read(); a='always @(negedge clk or negedge rst_n) if (!rst_n) n0 <= 0; else n0 <= raw;'
if 'module codec' in t:       # the solver has one clock, so the falling-edge sample must be a free input or it would always equal the rising-edge one
    assert t.count(a) == 1; t = t.replace(a, 'always @(posedge clk) if (!rst_n) n0 <= 0; else n0 <= f_raw;'); t, n = re.subn(r'(module codec\s*\()', r'\1input wire [1:0] f_raw, ', t); assert n == 1
sys.stdout.write(t)" >"$T/e.v"
yosys -p "read_verilog -formal -DPREDECODE_CHECK $T/e.v; hierarchy -top ${TOP:-pin_engine}; proc; flatten; opt_clean; dffunmap; async2sync; opt; sat -tempinduct -prove-asserts -set-assumes -set-at 1 rst_n 0 -seq 1 -maxsteps 4 -timeout 90" >"$T/log" 2>&1 && grep -q 'SUCCESS' "$T/log" && echo "predecode: proven" || { echo "predecode: NOT proven"; grep -E "^ERROR|fail" "$T/log" | head -3; exit 1; }
