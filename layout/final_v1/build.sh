#!/usr/bin/env bash
# Lays out the whole version 1 chip in runs/final_v1-NAME with the pinned LibreLane. Same flow and settings as the main chip, plus the SRAM power step.
# Usage: build.sh [NAME [LibreLane options, such as -c SETTING=VALUE or --to STEP]]
set -euo pipefail; cd "$(dirname "$0")/../.."; . scripts/env.sh; W="$PWD/runs/final_v1-${1:-main}"; [ $# -gt 0 ] && shift
mkdir -p "$W/src" "$W/tt/tech/ihp-sg13cmos5l/def" "$W/runs/r"
cp -R layout/final_v1/src/* src/pin_engine.v src/pin_sync.v "$W/src/"; cp layout/final_v1/*.py "$W/"; cp tt/tech/ihp-sg13cmos5l/def/tt_block_*_pgvdd.def "$W/tt/tech/ihp-sg13cmos5l/def/"
# caffeinate: Docker shut down in the middle of a run when the Mac went to sleep
k=(); command -v caffeinate >/dev/null && k=(caffeinate -i)
cd "$W"; ${k[@]+"${k[@]}"} python -m librelane --pdk-root "$PDK_ROOT" --docker-no-tty --dockerized --pdk-root "$PDK_ROOT" --pdk ihp-sg13cmos5l --manual-pdk --run-tag r --force-run-dir runs/r --hide-progress-bar "$@" src/config.json
