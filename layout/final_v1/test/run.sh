#!/usr/bin/env bash
# Whole-chip tests, all at the same time. Usage: run.sh [final netlist]. Without one, tests the RTL. Exits non-zero if any fails.
# On a netlist every storage cell starts at a random value and each test runs with SEEDS (default "1 2 3"), because SERV leaves
# registers it does not need unreset, and the simulator's "unknown" spreads through gates even where the value cannot matter.
set -euo pipefail; cd "$(dirname "$0")/../../.."; . scripts/env.sh; export REPO="$PWD"; H="$PWD/layout/final_v1"
P="$PDK_ROOT/$PDK/libs.ref"; M="$P/sg13cmos5l_sram/verilog"; k=rtl; [ $# = 1 ] && k=gl; B="$PWD/runs/final_v1-sim/$k"; mkdir -p "$B"
V=("$M"/RM_IHPSG13_1P_{256x16,512x32}_c2_bm_bist.v "$M/RM_IHPSG13_1P_core_behavioral_bm_bist.v" "$H/test/tb.v")
if [ $k = gl ]; then C="$P/sg13cmos5l_stdcell/verilog/sg13cmos5l_stdcell.v"; python3 "$H/test/random_start.py" "$C" "$M/RM_IHPSG13_1P_core_behavioral_bm_bist.v" "$B"; V=("$M"/RM_IHPSG13_1P_{256x16,512x32}_c2_bm_bist.v "$B/core.v" "$H/test/tb.v" "$1" "$B/cells.v"); for u in "$P"/sg13cmos5l_stdcell/verilog/*udp*.v; do [ -e "$u" ] && V+=("$u"); done; D=(-DGL_TEST ${GL_PWR:+-DGL_PWR})
else V+=("$H/src/top.v" "$H"/src/serv/*.v src/pin_engine.v src/pin_sync.v); D=(); fi
iverilog -g2012 -DFUNCTIONAL -DSIM ${D[@]+"${D[@]}"} -o "$B/tb.vvp" -s tb "${V[@]}"
export GPI_USERS="$(cocotb-config --libpython);$(cocotb-config --pygpi-entry-point)" PYGPI_PYTHON_BIN="$(cocotb-config --python-bin)" PYTHONPATH="$H/test" COCOTB_TEST_MODULES=test COCOTB_TOPLEVEL=tb TOPLEVEL_LANG=verilog
T=($(sed -n 's/^async def \([a-z_]*\)(d):$/\1/p' "$H/test/test.py" | grep -vx begin)); pids=(); bad=0
SEEDS="${SEEDS:-1 2 3}"; [ $k = rtl ] && SEEDS=0
for s in $SEEDS; do for t in "${T[@]}"; do while [ "$(jobs -rp | wc -l)" -ge 6 ]; do sleep 0.2; done
  mkdir -p "$B/$t.$s"; rm -f "$B/$t.$s/sim.log"; (cd "$B/$t.$s"; COCOTB_TEST_FILTER="$t" vvp -M "$(cocotb-config --lib-dir)" -m "$(cocotb-config --lib-name vpi icarus)" ../tb.vvp +seed=$s >sim.log 2>&1) & done; done
wait
for t in "${T[@]}"; do for s in $SEEDS; do L="$B/$t.$s/sim.log"; w=$t; [ $s = 0 ] || w="$t (random start $s)"
  if grep -q "PASS=1 FAIL=0" "$L"; then echo "PASS $w: $(grep -E "identical|answered|perfect" "$L" | sed 's/.*tb  *//')"; else echo "FAIL $w"; grep -E "Error|assert" "$L" | cut -c1-600 | head -5; bad=1; fi; done; done; exit $bad
