#!/usr/bin/env bash
# Runs the protocol tests, then replays each engine's trace in the Verilog and compares them.
# Usage: sw/tests/lockstep.sh [protocol filter...]
set -euo pipefail
cd "$(dirname "$0")/../.."
B="${LOCKSTEP_BUILD:-$PWD/test/sim_build/lockstep}"; mkdir -p "$B"
if [ ! -x "$B/Vlockstep_top" ] || [ -n "$(find src/pin_sync.v src/pin_engine.v test/lockstep -newer "$B/Vlockstep_top")" ]; then
  verilator --cc --exe --build -O3 -CFLAGS -O2 --public-flat-rw -Wall -Wno-DECLFILENAME -Wno-PINCONNECTEMPTY --Mdir "$B" --top-module lockstep_top src/pin_sync.v src/pin_engine.v test/lockstep/lockstep_top.v test/lockstep/main.cpp >"$B/build.log" 2>&1 || { cat "$B/build.log"; exit 1; }
fi
pids=(); export TRACE_DIR="$(mktemp -d)"; trap 'rm -r "$TRACE_DIR"' EXIT
if [ $# = 0 ]; then                                          # a full run also replays 450 random programs
  for k in 1 2 3; do mkdir "$TRACE_DIR/r$k"; python3 sw/tests/random_lockstep.py "$TRACE_DIR/r$k" 150 "$k" & pids+=($!); done
  for p in "${pids[@]}"; do wait "$p"; done
fi
(cd sw/tests && python3 run.py --trace "$@") >"$B/run.log" || { grep -A1 FAIL "$B/run.log"; exit 1; }
tail -1 "$B/run.log"
find "$TRACE_DIR" -name "*.bin" | xargs -n 4 -P 6 "$B/Vlockstep_top" >"$B/lockstep.log" || true
echo "lockstep: $(grep -c '^ok' "$B/lockstep.log" || true) traces match, $(grep -c '^FAIL' "$B/lockstep.log" || true) differ; $(awk '/^ok/{c+=$3;n+=$4}END{printf "%d clocks, %d instructions compared", c, n}' "$B/lockstep.log")"
for f in "$TRACE_DIR"/*.skip; do [ -e "$f" ] && echo "not replayed (too long): $(cat "$f")"; done
grep '^FAIL' "$B/lockstep.log" | head -${SHOW:-12} && exit 1 || exit 0
