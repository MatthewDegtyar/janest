#!/usr/bin/env bash
# Runs every check behind docs/v2/DESIGN.md. Needs a checkout of SERV (ISC licence, commit f200eb2e): SERV=path run_all.sh [work dir]
set -euo pipefail; cd "$(dirname "$0")"; W="${1:-$(mktemp -d)}"; mkdir -p "$W"
S="$SERV/servile"; ./build.sh "$W/codec" & a=$!
verilator --cc --exe --build -O3 -CFLAGS -O2 -Wno-fatal --Mdir "$W/serv" --top-module serv_mem serv_mem.v memport.v tb_serv.cpp "$S/servile.v" "$S/servile_mux.v" "$S/servile_arbiter.v" -y "$SERV/rtl" >"$W/serv.log" 2>&1 || { grep -i error "$W/serv.log"; exit 1; }
wait $a; "$W/codec/Vcodec" loop; python3 test_serv.py "$W/serv"; python3 test_engines.py "$W/serv/replies.txt" "$W/serv/bytes.txt"
python3 test_wave.py "$W/codec/Vcodec" "$W/serv/bytes.txt" "$W/serv/replies.txt"
[ -n "${FAST:-}" ] || python3 tolerance.py "$W/codec/Vcodec"
