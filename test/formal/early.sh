#!/usr/bin/env bash
# What the engine works out a clock early must always equal working it out on the spot (predecode.sh), and planted bugs
# in that logic must be caught. Usage: early.sh
set -uo pipefail; cd "$(dirname "$0")/../.."; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT; n=0
real() { TOP=$1 bash test/formal/predecode.sh "src/$1.v" >"$T/real.$1" 2>&1 && echo "$1: proven" || { echo "$1: NOT proven"; touch "$T/bad"; }; }
bug() { local f="$T/$3.v"; python3 - "src/$1.v" "$f" "$2" "$4" <<'P' || { echo "bug $3: could not be planted"; touch "$T/bad"; return; }
import sys; t = open(sys.argv[1]).read(); assert t.count(sys.argv[3]) == 1; open(sys.argv[2], 'w').write(t.replace(sys.argv[3], sys.argv[4]))
P
  TOP=$1 bash test/formal/predecode.sh "$f" >"$T/log.$3" 2>&1; grep -q "NOT proven" "$T/log.$3" && ! grep -q "^ERROR: .*syntax" "$T/log.$3" && echo "bug $3: caught" || { echo "bug $3: MISSED"; touch "$T/bad"; }; }
real pin_engine &
bug pin_engine "now <= ~stall & is_ldi & a[11:8] == 4'hb" 1 "now <= ~stall & is_ldi & a[11:8] == 4'ha" & bug pin_engine "now <= ~stall & is_ldi" 2 "now <= is_ldi" &
bug pin_engine "msel <= 8'd1 << imem_data[2:0]" 3 "msel <= 8'd1 << imem_data[3:1]" & bug pin_engine "cfg_we & cfg_addr == 3'd0 ? cfg_wdata[19:16] : pre} +: 16]" 4 "pre} +: 16]" & wait
[ ! -e "$T/bad" ]
