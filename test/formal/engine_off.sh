#!/usr/bin/env bash
# Proves that the engine with its version 2 inputs switched off (no codec borrowing its CRC unit, PUSH not waiting) is the version 1 engine, for every
# state and input. What is worked out early and stored is first proven equal to working it out on the spot. Then plants a bug to show that the proof can fail. Usage: engine_off.sh [git commit with the version 1 engine]
set -euo pipefail; cd "$(dirname "$0")/../.."; bash test/formal/predecode.sh; export DEF=-DPREDECODE_COMB; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT; git show "${1:-fa395f9}:src/pin_engine.v" >"$T/v1.v"
python3 - "$T" <<'P'
import sys, re
s = open("src/pin_engine.v").read(); n = len(s)
s = re.sub(r"    input  wire        push_wait.*?c_ok, c_lsb,\n", "", s, count=1, flags=re.S); assert len(s) < n
s = s.replace("ticks, ticks_n, //", "ticks, //", 1).replace("sync0, sync1, sync2,", "sync1, sync2,", 1)
s = s.replace("    // --- state ---", "    wire push_wait = 0, rx_full = 0, c_own = 0, c_init = 0, c_en = 0, c_b = 0, c_ok;\n    // --- state ---", 1).replace(", c_lsb = crc[0]", "")
assert s.count("dl_inc = per;") == 1
open(sys.argv[1] + "/off.v", "w").write(s); open(sys.argv[1] + "/bug.v", "w").write(s.replace("dl_inc = per;", "dl_inc = per ^ 24'd1;"))
P
bash test/formal/same.sh "$T/v1.v" "$T/off.v" >"$T/a" 2>&1 & a=$!; bash test/formal/same.sh "$T/v1.v" "$T/bug.v" >"$T/b" 2>&1 && { echo "planted bug NOT caught"; exit 1; }
wait $a && tail -1 "$T/a" || { cat "$T/a"; exit 1; }; grep -q "proof did fail" "$T/b" && echo "planted bug: caught"
