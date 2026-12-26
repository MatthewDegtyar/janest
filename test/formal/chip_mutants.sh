#!/usr/bin/env bash
# Plants one bug at a time in the whole chip's logic and checks that chip.sh reports a broken rule, not just an unproven one.
set -uo pipefail; cd "$(dirname "$0")/../.."; T="$(mktemp -d)"; trap 'rm -r "$T"' EXIT; O=src/project.v
B=( # the rule that should break, the text to change, what to change it to
  P_OPENDRAIN "& ~(od[p] & o[p])" ""
  P_DRIVE "{1'b0, pe[32 + p], pe[16 + p], pe[p]}" "{pe[p], pe[32 + p], pe[16 + p], pe[p]}"
  F_ "assign full = (w ^ r) == 3'd4" "assign full = (w ^ r) == 3'd3"
  F_ "if (pop & valid) r" "if (pop) r"
  F_ "else if (flush) begin w <= 0; r <= 0; some <= 0; end" "else if (flush) begin w <= 0; some <= 0; end"
  F_ "some <= push |" "some <= (push & some) |"
  M_SLOT "(~wp[7] & ~full[slot])" "~wp[7]"
  M_SLOT "ring ? wp[7] : slot" "wp[7]"
  M_SENT "sending & out_room & ~out_push & ~resend & ~rf & ~gap & ~w_go" "sending & out_room & ~out_push & ~resend & ~rf & ~gap"
  C_BOUND "in_valid & ~rf & ~gap, w_wr" "in_valid & ~rf, w_wr"
  P_LEVEL "o2[b] = cout[j*2 + 1]" "o2[b] = cout[j*2]"
  M_BUSACK "wire b_go = wb_stb & ~wb_ack & ~busy," "wire b_go = wb_stb & ~wb_ack,"
  M_HOSTACK "h_go = h_stb & ~h_ack & ~busy &" "h_go = h_stb & ~busy &"
  C_HOSTFIRST "if (hpend) begin st <= 2'd1; src <= 1'b0; end else if (est & ewe & ~eack) begin st <= 2'd1; src <= 1'b1; end" "if (est & ewe & ~eack) begin st <= 2'd1; src <= 1'b1; end else if (hpend) begin st <= 2'd1; src <= 1'b0; end"
  C_SERVTOLD "eack <= est & ~eack & (~ewe | (st == 2'd3 & src))" "eack <= est & ~eack & (~ewe | st == 2'd1)"
  C_NOOVERRUN "if (cs[1]) cnt <= 0;" "if (cs[1] & cs[2]) cnt <= 0;"
  C_WHOLE "cnt != 6'd41" "1'b1"
  C_HOSTSERVED "else if (st == 2'd3 & ~src) hpend" "else if (st == 2'd3) hpend"
  C_SERVTOLD "if (~hold) st <= 2'd2" "st <= 2'd2" )
one() { python3 - "$O" "$T/$1.v" "$3" "$4" <<'P' || { echo "pattern not found: $3"; return; }
import sys; p,o,a,b=sys.argv[1:]; t=open(p).read(); assert t.count(a)==1,a; open(o,"w").write(t.replace(a,b))
P
  mkdir "$T/$1"; KEEP="$T/$1" ONLY="$2" JOBS=1 LIMIT=150 test/formal/chip.sh "$T/$1.v" >"$T/$1.log" 2>&1
  if grep -q "BROKEN" "$T/$1.log"; then echo "caught by $2: $3"; else echo "MISSED: $3"; tail -2 "$T/$1.log"; fi; }
n=0; for ((i = 0; i < ${#B[@]}; i += 3)); do n=$((n+1)); while [ "$(jobs -rp | wc -l)" -ge 3 ]; do sleep 0.2; done; one $n "${B[i]}" "${B[i+1]}" "${B[i+2]}" >"$T/$n.out" & done; wait
cat $(for ((i = 1; i <= n; i++)); do echo "$T/$i.out"; done); c=$(cat "$T"/*.out | grep -c '^caught'); echo "$n planted, $c caught"; [ "$c" = "$n" ]
