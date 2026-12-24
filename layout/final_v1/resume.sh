#!/usr/bin/env bash
# Starts a new layout from the placed, repaired design of a finished run (its state just before global routing), to try routing and later settings.
# With START=cts it starts one step earlier, before timing repair, to try repair settings.
# Usage: [START=cts] resume.sh OLD NEW [LibreLane options]. Only valid while the design sources are unchanged: it stops if they differ.
set -euo pipefail; cd "$(dirname "$0")/../.."; o="$PWD/runs/final_v1-$1"; n="$PWD/runs/final_v1-$2"; a="$1"; b="$2"; shift 2
for f in layout/final_v1/src/*.v layout/final_v1/src/serv/*.v src/pin_engine.v src/pin_sync.v; do g="${f#layout/final_v1/src/}"; g="${g#src/}"; cmp "$f" "$o/src/$g"; done
mkdir -p "$n/start"; d=openroad-resizertimingpostcts; F=OpenROAD.GlobalRouting; [ "${START:-}" = cts ] && { d=openroad-cts; F=OpenROAD.ResizerTimingPostCTS; }; s="$(ls -d "$o"/runs/r/*-$d)"
python3 - "$s/state_out.json" "$n" "$o" <<'P'
import json, sys, pathlib, shutil
s, n, o = map(pathlib.Path, sys.argv[1:])
def move(v):                                   # copy every file the state names, keeping its place inside the old run folder
    if isinstance(v, dict): return {k: move(x) for k, x in v.items()}
    if isinstance(v, list): return [move(x) for x in v]
    if v is None: return None
    f = o / v; d = n / "start" / f.relative_to(o); d.parent.mkdir(parents=True, exist_ok=True); shutil.copy(f, d); return str(d)
j = json.loads(s.read_text()); (n / "start/state.json").write_text(json.dumps({k: v if k == "metrics" else move(v) for k, v in j.items()}))
P
exec layout/final_v1/build.sh "$b" --with-initial-state start/state.json --from "$F" "$@"
