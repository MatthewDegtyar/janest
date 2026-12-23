#!/usr/bin/env bash
# Usage: scripts/test.sh [rtl|gl]. `make` exits 0 even when tests fail, so check results.xml.
set -euo pipefail
cd "$(dirname "$0")/.."; . scripts/env.sh
top=$(python tt/tt_tool.py --print-top-module --pdk "$PDK")
cd test; rm -f results.xml
if [ "${1:-rtl}" = gl ]; then
  cp "../runs/wokwi/final/nl/$top.nl.v" gate_level_netlist.v
  make -B GATES=yes
else
  make -B
fi
python -m cocotb_tools.check_results results.xml
