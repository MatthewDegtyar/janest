#!/usr/bin/env bash
# Runs the protocol tests, then replays each engine's trace in the Verilog and compares them.
# Usage: sw/tests/lockstep.sh [protocol filter...]
set -euo pipefail
cd "$(dirname "$0")/../.."
B="${LOCKSTEP_BUILD:-$PWD/test/sim_build/lockstep}"; mkdir -p "$B"
if [ ! -x "$B/Vpin_engine" ] || [ src/pin_engine.v -nt "$B/Vpin_engine" ] || [ test/lockstep/main.cpp -nt "$B/Vpin_engine" ]; then
  verilator --cc --exe --build -O3 -CFLAGS -O2 --public-flat-rw -Wall -Wno-DECLFILENAME --Mdir "$B" --top-module pin_engine src/pin_engine.v test/lockstep/main.cpp >"$B/build.log" 2>&1 || { cat "$B/build.log"; exit 1; }
fi
export TRACE_DIR="$(mktemp -d)"; trap 'rm -r "$TRACE_DIR"' EXIT
(cd sw/tests && python3 run.py --trace "$@") >"$B/run.log" || { grep -A1 FAIL "$B/run.log"; exit 1; }
tail -1 "$B/run.log"
ls "$TRACE_DIR"/*.bin | xargs -n 4 -P 6 "$B/Vpin_engine" >"$B/lockstep.log" || true
echo "lockstep: $(grep -c '^ok' "$B/lockstep.log" || true) traces match, $(grep -c '^FAIL' "$B/lockstep.log" || true) differ; $(awk '/^ok/{c+=$3;n+=$4}END{printf "%d clocks, %d instructions compared", c, n}' "$B/lockstep.log")"
for f in "$TRACE_DIR"/*.skip; do [ -e "$f" ] && echo "not replayed (too long): $(cat "$f")"; done
grep '^FAIL' "$B/lockstep.log" | head -${SHOW:-12} && exit 1 || exit 0
