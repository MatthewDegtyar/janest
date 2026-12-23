#!/usr/bin/env bash
# Usage: run.sh [final netlist]. Without one, tests the RTL.
set -euo pipefail; cd "$(dirname "$0")/../../.."; . scripts/env.sh; export REPO="$PWD"; H="$PWD/layout/engine1"
P="$PDK_ROOT/$PDK/libs.ref"; M="$P/sg13cmos5l_sram/verilog"; k=rtl; [ $# = 1 ] && k=gl; B="$PWD/runs/engine1-sim/$k"; mkdir -p "$B"
V=("$M/RM_IHPSG13_1P_256x16_c2_bm_bist.v" "$M/RM_IHPSG13_1P_core_behavioral_bm_bist.v" "$H/test/tb.v")
if [ $k = gl ]; then V+=("$1" "$P/sg13cmos5l_stdcell/verilog/sg13cmos5l_stdcell.v"); for u in "$P"/sg13cmos5l_stdcell/verilog/*udp*.v; do [ -e "$u" ] && V+=("$u"); done; D=(-DGL_TEST ${GL_PWR:+-DGL_PWR})
else V+=("$H/src/top.v" src/pin_engine.v src/pin_sync.v); D=(); fi
iverilog -g2012 -DFUNCTIONAL -DSIM ${D[@]+"${D[@]}"} -o "$B/tb.vvp" -s tb "${V[@]}"
cd "$B"; export GPI_USERS="$(cocotb-config --libpython);$(cocotb-config --pygpi-entry-point)" PYGPI_PYTHON_BIN="$(cocotb-config --python-bin)"; PYTHONPATH="$H/test" COCOTB_TEST_MODULES=test COCOTB_TOPLEVEL=tb TOPLEVEL_LANG=verilog vvp -M "$(cocotb-config --lib-dir)" -m "$(cocotb-config --lib-name vpi icarus)" tb.vvp 2>&1 | tee sim.log | grep -E "PASS|FAIL|Error|identical|assert" ; ! grep -q "FAIL=[1-9]" sim.log && grep -q "PASS=3" sim.log
