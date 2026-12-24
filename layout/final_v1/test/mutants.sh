#!/usr/bin/env bash
# Plants one wiring bug at a time in top.v and checks that the chip tests notice.
set -uo pipefail; cd "$(dirname "$0")/../../.."; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT; O=layout/final_v1/src/top.v; n=0; miss=0
try() { n=$((n+1)); local d="$T/$n"; mkdir -p "$d"; cp -R layout src sw docs scripts "$d/"; ln -s "$PWD/.ttsetup" "$d/.ttsetup"; mkdir -p "$d/runs"; git init -q "$d"; [ -e tt ] && ln -s "$PWD/tt" "$d/tt"
  [ "$1" = control ] || python3 - "$d/$O" "$1" "$2" <<'P' || { echo "pattern not found: $1"; miss=1; return; }
import sys; p,a,b=sys.argv[1:]; t=open(p).read(); assert t.count(a)==1; open(p,"w").write(t.replace(a,b))
P
  if "$d/layout/final_v1/test/run.sh" >"$d/log" 2>&1; then r=pass; else r=fail; fi
  if ! grep -qE "^(PASS|FAIL) " "$d/log"; then echo "DID NOT RUN: $1"; tail -3 "$d/log"; miss=1
  elif [ "$1" = control ]; then [ $r = pass ] && echo "control passes" || { echo "CONTROL FAILS"; cat "$d/log"; exit 1; }
  elif [ $r = pass ]; then echo "MISSED: $1"; miss=1; else echo "caught by $(grep -c ^FAIL "$d/log"): $1"; fi; }
try control ""
try "x[p] = pe4[own[p*2 +: 2]] & ~(od[p] & o[p])" "x[p] = pe4[own[p*2 +: 2]]"
try "town1 == 2'd1 ? te1 : te0, town1 == 2'd0" "te0, town1 == 2'd0"
try "{4'b1111, rf_ra[6:2]}" "{4'b1110, rf_ra[6:2]}"
try "pw[2] ? cd[23:16] : pc[23:16]" "pw[2] ? cd[23:16] : pc[15:8]"
try "po[32 + p], po[16 + p]" "po[16 + p], po[32 + p]"
try "ca <= ca + 9'd1" "ca <= ca"
try "assign full = (w ^ r) == 3'd4" "assign full = (w ^ r) == 3'd3"
try "3'd5), .q(head" "3'd2), .q(head"
try "h_go = h_stb & ~h_ack & ~rf &" "h_go = h_stb & ~h_ack &"
echo "$((n-1)) planted, $([ $miss = 0 ] && echo all caught || echo some missed)"; exit $miss
