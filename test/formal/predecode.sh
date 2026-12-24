#!/usr/bin/env bash
# Proves the bit counts pin_engine stores at fetch always equal the ones decoded from the running instruction: true after reset, and
# true after a clock if true before it. same.sh can then compare the engine with them decoded on the spot (PREDECODE_COMB) against
# another version. Usage: predecode.sh [ENGINE.v]
set -euo pipefail; cd "$(dirname "$0")/../.."; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT
sed 's/always @(posedge clk or negedge rst_n)/always @(posedge clk)/' "${1:-src/pin_engine.v}" >"$T/e.v"
yosys -p "read_verilog -formal -DPREDECODE_CHECK $T/e.v; hierarchy -top pin_engine; proc; flatten; opt_clean; dffunmap; async2sync; opt; sat -tempinduct -prove-asserts -set-assumes -set-at 1 rst_n 0 -seq 1 -maxsteps 4 -timeout 90" >"$T/log" 2>&1 && grep -q 'SUCCESS' "$T/log" && echo "predecode: proven" || { echo "predecode: NOT proven"; grep -E "^ERROR|fail" "$T/log" | head -3; exit 1; }
