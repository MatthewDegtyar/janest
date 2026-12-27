#!/usr/bin/env bash
# Lays out the whole version 1 chip in runs/final_v1-NAME with the pinned LibreLane. Same flow and settings as the main chip, plus the SRAM power step.
# Usage: build.sh [NAME [LibreLane options, such as -c SETTING=VALUE or --to STEP]]
set -euo pipefail; cd "$(dirname "$0")/../.."; . scripts/env.sh; W="$PWD/runs/final_v1-${1:-main}"; [ $# -gt 0 ] && shift
mkdir -p "$W/src" "$W/tt/tech/ihp-sg13cmos5l/def" "$W/runs/r"
python tt/tt_tool.py --create-user-config --pdk ihp-sg13cmos5l; cp -R src/* "$W/src/"; cp librelane_plugin_*.py odb_stripes.py critical_routes.tcl antenna_stop.tcl "$W/"; cp tt/tech/ihp-sg13cmos5l/def/tt_block_*_pgvdd.def "$W/tt/tech/ihp-sg13cmos5l/def/"
R="$PWD/scripts/librelane.sh"; cd "$W"; "$R" --run-tag r --force-run-dir runs/r --hide-progress-bar "$@" src/config_merged.json
