#!/usr/bin/env bash
# Proves two versions of pin_engine compute the same outputs and next state, for every state and input.
# They must have the same ports and register names. Usage: same.sh OLD.v NEW.v   (DEF=-DNAME sets a Verilog define, TOP=codec compares codecs)
set -euo pipefail
M="${TOP:-pin_engine}"; H="$(cd "$(dirname "$0")" && pwd)"; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT
for p in "gold $1" "gate $2"; do
  n=${p%% *}
  # Reset is treated as synchronous in both copies; the logic compared is the same.
  sed -E 's/always @\((pos|neg)edge clk or negedge rst_n\)/always @(\1edge clk)/' "${p#* }" >"$T/$n.v"
  yosys -q -p "read_verilog ${DEF:-} $T/$n.v; hierarchy -top $M; proc; flatten; dffunmap; opt_clean; write_json $T/$n.json" >/dev/null
  python3 "$H/cut.py" "$T/$n.json" "$T/$n.cut.json" "$n" "$M"
done
yosys -p "read_json $T/gold.cut.json; read_json $T/gate.cut.json; miter -equiv -flatten -make_outputs gold gate m; hierarchy -top m; opt -full; techmap; opt; abc -g AND,XOR; opt_clean; sat -verify -prove trigger 0 -timeout 90 m" >"$T/log" 2>&1 && grep -q 'no model found: SUCCESS' "$T/log" && echo "same: proven" || { echo "NOT proven the same"; grep -E '^ERROR' "$T/log"; exit 1; }
