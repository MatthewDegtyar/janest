#!/usr/bin/env bash
# Whole-chip tests on the finished circuit with the layout's own cell and wire delays, at the slowest and fastest corners, all at the same time.
# Usage: delays.sh FINAL_FOLDER   (such as runs/wokwi/final). SEEDS picks the random starts (default 1).
# The last run is a check on the checks: the slow chip at about twice its clock speed must fail. See test/delay_models.py for what is not covered.
set -euo pipefail; cd "$(dirname "$0")/../../.."; . scripts/env.sh; export REPO="$PWD"; F="$(cd "$1" && pwd)"; N=tt_um_matthewdegtyar_protocol_emulator
P="$PDK_ROOT/$PDK/libs.ref"; M="$P/sg13cmos5l_sram/verilog"; C="$P/sg13cmos5l_stdcell/verilog"; O="$PWD/runs/final_v1-sim/delays"; U=(); for u in "$C"/*udp*.v; do [ -e "$u" ] && U+=("$u"); done
export GPI_USERS="$(cocotb-config --libpython);$(cocotb-config --pygpi-entry-point)" PYGPI_PYTHON_BIN="$(cocotb-config --python-bin)" PYTHONPATH="$PWD/test" COCOTB_TEST_MODULES=test COCOTB_TOPLEVEL=tb TOPLEVEL_LANG=verilog
build() { local B="$O/$1" D="$F/sdf/$2/${N}__$2.sdf"; mkdir -p "$B"; python3 test/random_start.py "$C/sg13cmos5l_stdcell.v" "$M/RM_IHPSG13_1P_core_behavioral_bm_bist.v" "$B"; python3 test/delay_models.py "$M" "$D" "$B"; python3 test/plain_names.py "$F/nl/$N.nl.v" "$B/delays.sdf" "$B"
  iverilog -g2012 -gspecify -ginterconnect -T$3 -DFUNCTIONAL -DSIM -DGL_TEST -DSDF="\"$B/delays.sdf\"" -o "$B/tb.vvp" -s tb "$B/sram_delay.v" "$B/core.v" test/tb.v "$B/netlist.v" "$B/cells_delay.v" ${U[@]+"${U[@]}"}; }
# First a circuit small enough to work out by hand: wire 1 ns, buffer 2 ns (rise) or 3 ns (fall), wire 0.5 ns, and a gate whose model has conditional paths, 4 or 5 ns.
Q="$O/ruler"; mkdir -p "$Q"; python3 test/random_start.py "$C/sg13cmos5l_stdcell.v" "$M/RM_IHPSG13_1P_core_behavioral_bm_bist.v" "$Q" && python3 test/delay_models.py "$M" "$F/sdf/nom_slow_1p08V_125C/${N}__nom_slow_1p08V_125C.sdf" "$Q" >/dev/null
cat >"$Q/ruler.v" <<'V'
`timescale 1ns/1ps
module dut(input a, output y); wire n; sg13cmos5l_buf_1 b (.A(a), .X(n)); sg13cmos5l_a21oi_1 g (.A1(1'b0), .A2(1'b0), .B1(n), .Y(y)); endmodule
module t; reg a = 0; wire y; realtime s; dut d(a, y); initial $sdf_annotate("ruler.sdf", d);
  initial begin #100 s = $realtime; a = 1; @(y) $write("%0.3f ", $realtime - s); #100 s = $realtime; a = 0; @(y) $display("%0.3f", $realtime - s); $finish; end endmodule
V
cat >"$Q/ruler.sdf" <<'V'
(DELAYFILE (SDFVERSION "3.0") (DIVIDER .) (TIMESCALE 1ns)
 (CELL (CELLTYPE "dut") (INSTANCE) (DELAY (ABSOLUTE (INTERCONNECT a b.A (1.000:1.000:1.000) (1.000:1.000:1.000)) (INTERCONNECT b.X g.B1 (0.500:0.500:0.500) (0.500:0.500:0.500)))))
 (CELL (CELLTYPE "sg13cmos5l_buf_1") (INSTANCE b) (DELAY (ABSOLUTE (IOPATH A X (2.000:2.000:2.000) (3.000:3.000:3.000)))))
 (CELL (CELLTYPE "sg13cmos5l_a21oi_1") (INSTANCE g) (DELAY (ABSOLUTE (IOPATH B1 Y (4.000:4.000:4.000) (5.000:5.000:5.000))))))
V
iverilog -g2012 -gspecify -ginterconnect -Tmax -o "$Q/r.vvp" -s t "$Q/ruler.v" "$Q/cells_delay.v" ${U[@]+"${U[@]}"}; r="$(cd "$Q" && vvp -n r.vvp -sdf-warn | grep -v finish)"
[ "$r" = "8.500 8.500" ] && echo "Hand-worked circuit: $r ns, as expected" || { echo "THE SIMULATOR DOES NOT APPLY DELAYS CORRECTLY: got $r, expected 8.500 8.500"; exit 1; }
[ "${ONLY_RULER:-}" ] && exit 0
build slow nom_slow_1p08V_125C max & a=$!; build fast nom_fast_1p32V_m40C min & b=$!; wait $a; wait $b
run() { local d="$O/$1/$2.$3${4:+.$4ns}"; mkdir -p "$d"; rm -f "$d/sim.log"; while [ "$(jobs -rp | wc -l)" -ge 7 ]; do sleep 0.5; done
  (cd "$d"; CLK_NS="${4:-16.6}" COCOTB_TEST_FILTER="$2" vvp -M "$(cocotb-config --lib-dir)" -m "$(cocotb-config --lib-name vpi icarus)" ../tb.vvp +seed=$3 -sdf-warn >sim.log 2>&1) & }
T=($(sed -n '/^@cocotb.test()/{n;s/^async def \([a-z_]*\)(d):$/\1/p;}' test/test.py)); bad=0
run slow three_protocols_at_once 1 8; for s in ${SEEDS:-1}; do for t in "${T[@]}"; do run slow $t $s; run fast $t $s; done; done; wait
for c in slow fast; do for t in "${T[@]}"; do for s in ${SEEDS:-1}; do L="$O/$c/$t.$s/sim.log"
  if grep -q "PASS=1 FAIL=0" "$L"; then echo "PASS $c $t (random start $s)"; else echo "FAIL $c $t (random start $s)"; grep -E "Error|assert" "$L" | cut -c1-400 | head -4; bad=1; fi; done; done; done
L="$O/slow/three_protocols_at_once.1.8ns/sim.log"; if grep -q "PASS=0 FAIL=1" "$L"; then echo "The slow chip at 125 MHz fails, as it must: $(grep -m1 -E "Error" "$L" | cut -c1-160)"; else echo "THE SLOW CHIP AT 125 MHZ DID NOT FAIL"; bad=1; fi
# A skipped delay would make a pass meaningless, so any complaint from the simulator about the delay file is a failure.
if w="$(grep -haE "SDF (WARNING|ERROR)" "$O"/{slow,fast}/*/sim.log)"; then echo "DELAYS NOT FULLY LOADED: $(wc -l <<<"$w") messages, such as"; sed 's/.*\.sdf://' <<<"$w" | sed -E 's/^[0-9]+/line/' | sort | uniq -c | sort -rn | head -5 || true; bad=1; else echo "Every delay loaded without complaint"; fi
exit $bad
