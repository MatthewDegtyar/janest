#!/usr/bin/env bash
# Tests src/codec.v by itself: 300 packets each of 10 Mbit Ethernet, full-speed USB and HDLC, sent by one codec and received by another, then a short
# receive test with clock error and edge jitter. FULL=1 also prints every tolerance figure (many minutes).
set -euo pipefail; cd "$(dirname "$0")/../.."; B="$PWD/test/sim_build/codec"; mkdir -p "$B"; python3 docs/v2/model/tables2.py "$B/tables.h"
verilator --cc --exe --build -O3 -CFLAGS -O2 -CFLAGS "-I$B" -Wno-fatal --Mdir "$B" --top-module codec_bench test/codec/codec_bench.v src/codec.v test/codec/tb_codec.cpp >"$B/log" 2>&1 || { grep -i error "$B/log"; exit 1; }
C="$B/Vcodec_bench"; "$C" loop & a=$!
p=(); for s in 1 2 3 4; do "$C" tol 5 13.5 2e-4 .5 0 250 102 0 $s >"$B/t$s" & p+=($!); done; for q in "${p[@]}"; do wait $q; done; "$C" tol 0 13.5 2e-4 .5 0 100 102 0 1 >"$B/bad"; wait $a
n=$(cat "$B"/t[1-4] | paste -sd+ - | bc); echo "Ethernet at 13.5 ns of jitter and 200 ppm: $n of 1000 frames lost; without clock averaging $(cat "$B/bad") of 100 (must be many)"
[ "$n" = 0 ] && [ "$(cat "$B/bad")" -gt 50 ]; [ -z "${FULL:-}" ] || python3 test/codec/tolerance.py "$C"
