#!/usr/bin/env bash
# Whole-chip tests, all at the same time. Usage: run.sh [final netlist]. Without one, tests the RTL. Exits non-zero if any fails.
set -euo pipefail; cd "$(dirname "$0")/../../.."; . scripts/env.sh; export REPO="$PWD"; H="$PWD/layout/final_v1"
P="$PDK_ROOT/$PDK/libs.ref"; M="$P/sg13cmos5l_sram/verilog"; k=rtl; [ $# = 1 ] && k=gl; B="$PWD/runs/final_v1-sim/$k"; mkdir -p "$B"
V=("$M"/RM_IHPSG13_1P_{256x16,512x32}_c2_bm_bist.v "$M/RM_IHPSG13_1P_core_behavioral_bm_bist.v" "$H/test/tb.v")
if [ $k = gl ]; then V+=("$1" "$P/sg13cmos5l_stdcell/verilog/sg13cmos5l_stdcell.v"); for u in "$P"/sg13cmos5l_stdcell/verilog/*udp*.v; do [ -e "$u" ] && V+=("$u"); done; D=(-DGL_TEST ${GL_PWR:+-DGL_PWR})
else V+=("$H/src/top.v" "$H"/src/serv/*.v src/pin_engine.v src/pin_sync.v); D=(); fi
iverilog -g2012 -DFUNCTIONAL -DSIM ${D[@]+"${D[@]}"} -o "$B/tb.vvp" -s tb "${V[@]}"
export GPI_USERS="$(cocotb-config --libpython);$(cocotb-config --pygpi-entry-point)" PYGPI_PYTHON_BIN="$(cocotb-config --python-bin)" PYTHONPATH="$H/test" COCOTB_TEST_MODULES=test COCOTB_TOPLEVEL=tb TOPLEVEL_LANG=verilog
T=($(sed -n 's/^async def \([a-z_]*\)(d):$/\1/p' "$H/test/test.py" | grep -vx begin)); pids=(); bad=0
for t in "${T[@]}"; do mkdir -p "$B/$t"; (cd "$B/$t"; COCOTB_TEST_FILTER="$t" vvp -M "$(cocotb-config --lib-dir)" -m "$(cocotb-config --lib-name vpi icarus)" ../tb.vvp >sim.log 2>&1) & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || true; done
for t in "${T[@]}"; do if grep -q "PASS=1 FAIL=0" "$B/$t/sim.log"; then echo "PASS $t: $(grep -E "identical|answered|perfect" "$B/$t/sim.log" | sed 's/.*tb  *//')"; else echo "FAIL $t"; grep -E "Error|assert" "$B/$t/sim.log" | cut -c1-600 | head -5; bad=1; fi; done; exit $bad
