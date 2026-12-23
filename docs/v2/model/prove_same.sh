#!/usr/bin/env bash
# Proves the v2 engine equals src/pin_engine.v when nothing borrows its CRC unit and PUSH does not wait.
# Then plants a bug to show the proof can fail.
set -euo pipefail; cd "$(dirname "$0")/../../.."; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT
python3 - "$T" <<'P'
import sys, re
s = open("docs/v2/model/pin_engine_v2.v").read(); n = len(s)
s = re.sub(r"    input  wire        push_wait.*?c_ok, c_lsb,\n", "", s, count=1, flags=re.S); assert len(s) < n
s = s.replace("    // --- state ---", "    wire push_wait = 0, rx_full = 0, c_own = 0, c_init = 0, c_en = 0, c_b = 0, c_ok, c_lsb;\n    // --- state ---", 1).replace(", c_lsb = crc[0]", "")
assert s.count("dl_inc = per;") == 1
open(sys.argv[1] + "/off.v", "w").write(s); open(sys.argv[1] + "/bug.v", "w").write(s.replace("dl_inc = per;", "dl_inc = per ^ 24'd1;"))
P
bash test/formal/same.sh src/pin_engine.v "$T/off.v" | tail -1
if bash test/formal/same.sh src/pin_engine.v "$T/bug.v" >"$T/log" 2>&1; then echo "planted bug NOT caught"; exit 1; else grep -q "proof did fail" "$T/log" && echo "planted bug: caught"; fi
