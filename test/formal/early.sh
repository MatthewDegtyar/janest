#!/usr/bin/env bash
# What the engine and the codec work out a clock early must always equal working it out on the spot (predecode.sh), and planted bugs
# in that logic must be caught. Usage: early.sh
set -uo pipefail; cd "$(dirname "$0")/../.."; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT; n=0
real() { TOP=$1 bash test/formal/predecode.sh "src/$1.v" >"$T/real.$1" 2>&1 && echo "$1: proven" || { echo "$1: NOT proven"; touch "$T/bad"; }; }
bug() { local f="$T/$3.v"; python3 - "src/$1.v" "$f" "$2" "$4" <<'P' || { echo "bug $3: could not be planted"; touch "$T/bad"; return; }
import sys; t = open(sys.argv[1]).read(); assert t.count(sys.argv[3]) == 1; open(sys.argv[2], 'w').write(t.replace(sys.argv[3], sys.argv[4]))
P
  TOP=$1 bash test/formal/predecode.sh "$f" >"$T/log.$3" 2>&1; grep -q "NOT proven" "$T/log.$3" && ! grep -q "^ERROR: .*syntax" "$T/log.$3" && echo "bug $3: caught" || { echo "bug $3: MISSED"; touch "$T/bad"; }; }
real pin_engine & real codec &
bug codec "e1 <= e1n & ~e0n" 1 "e1 <= e1n" & bug codec ", ne_n); end" 2 ", ne); end" & bug codec "e0 <= e0n;" 3 "e0 <= e0n & ~e1n;" &
bug codec "cfg_we & cfg_a == 0 ? cfg_d[29] : edge_b" 4 "edge_b" & wait
bug pin_engine "a[11:8] == 4'h8 ? a[7:4]" 5 "a[11:8] == 4'h8 ? a[3:0]" & bug pin_engine "now <= ldi_now & a[11:8] == 4'hb" 6 "now <= ldi_now & a[11:8] == 4'ha" &
bug pin_engine "msel <= 8'd1 << imem_data[2:0]" 7 "msel <= 8'd1 << imem_data[3:1]" & bug pin_engine "wire ldi_now = run & live & ~halted & is_ldi" 8 "wire ldi_now = is_ldi" & wait
[ ! -e "$T/bad" ]
