#!/usr/bin/env bash
# Plants one wiring bug at a time in top.v and checks that the chip tests notice.
set -uo pipefail; cd "$(dirname "$0")/../../.."; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT; O=src/project.v; n=0; miss=0
try() { local d="$T/d$n"; mkdir -p "$d"; cp -R layout src sw docs scripts test "$d/"; ln -s "$PWD/.ttsetup" "$d/.ttsetup"; mkdir -p "$d/runs"; git init -q "$d"; [ -e tt ] && ln -s "$PWD/tt" "$d/tt"
  [ "$1" = control ] || python3 - "$d/$O" "$1" "$2" <<'P' || { echo "pattern not found: $1"; miss=1; return; }
import sys; p,a,b=sys.argv[1:]; t=open(p).read(); assert t.count(a)==1; open(p,"w").write(t.replace(a,b))
P
  if "$d/layout/final_v1/test/run.sh" >"$d/log" 2>&1; then r=pass; else r=fail; fi
  if ! grep -qE "^(PASS|FAIL) " "$d/log"; then echo "DID NOT RUN: $1"; tail -3 "$d/log"; miss=1
  elif [ "$1" = control ]; then [ $r = pass ] && echo "control passes" || { echo "CONTROL FAILS"; cat "$d/log"; exit 1; }
  elif [ $r = pass ]; then echo "MISSED: $1"; miss=1; else echo "caught by $(grep -c ^FAIL "$d/log"): $1"; fi; }
try control "" >"$T/0.out"; cat "$T/0.out"; grep -q "^control passes" "$T/0.out" || exit 1
go() { n=$((n+1)); while [ "$(jobs -rp | wc -l)" -ge 2 ]; do sleep 0.5; done; try "$1" "$2" >"$T/$n.out" & }
go "x[p] = pe4[own[p*2 +: 2]] & ~(od[p] & o[p])" "x[p] = pe4[own[p*2 +: 2]]"
go "town1 == 2'd1 ? te1 : te0, town1 == 2'd0" "te0, town1 == 2'd0"
go "{4'b0111, rf_ra[6:2]}" "{4'b0110, rf_ra[6:2]}"
go "pw[2] ? cd[23:16] : pc[23:16]" "pw[2] ? cd[23:16] : pc[15:8]"
go "po[32 + p], po[16 + p]" "po[16 + p], po[32 + p]"
go "ca <= ca + 9'd1" "ca <= ca"
go "assign full = (w ^ r) == 3'd4" "assign full = (w ^ r) == 3'd3"
go "3'd5 : to == 2'd1" "3'd2 : to == 2'd1"
go "h_go = h_stb & ~h_ack & ~busy &" "h_go = h_stb & ~h_ack &"
go ".flush(flush & from == 2'd1)" ".flush(1'b0)"
go "if (resend) begin sp <= s0; sl <= sn; end" "if (resend) begin sp <= s0; end"
go "rfull | (last & rpush1)" "1'b0"
go "|(lend & cinit)" "1'b0"
go "o2[b] = cout[j*2 + 1]" "o2[b] = cout[j*2]"
go "if (do_r) wp <= 0;" ""
go "slot <= ~slot; wp <= 0;" "wp <= 0;"
wait; for ((i = 1; i <= n; i++)); do cat "$T/$i.out"; done; miss=$(cat "$T"/[1-9]*.out | grep -vc "^caught"); n=$((n+1))
echo "$((n-1)) planted, $([ $miss = 0 ] && echo all caught || echo some missed)"; exit $miss
