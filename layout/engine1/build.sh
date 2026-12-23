#!/usr/bin/env bash
# Lays out the trial chip in runs/engine1 with the pinned LibreLane. Same flow and settings as the main chip, plus the SRAM power step.
set -euo pipefail; cd "$(dirname "$0")/../.."; . scripts/env.sh; W="$PWD/runs/engine1"; mkdir -p "$W/src" "$W/tt/tech/ihp-sg13cmos5l/def"
cp layout/engine1/src/* src/pin_engine.v src/pin_sync.v "$W/src/"; cp layout/engine1/*.py "$W/"; cp tt/tech/ihp-sg13cmos5l/def/tt_block_4x2_pgvdd.def "$W/tt/tech/ihp-sg13cmos5l/def/"
mkdir -p "$W/runs/r"; cd "$W"; python -m librelane --pdk-root "$PDK_ROOT" --docker-no-tty --dockerized --pdk-root "$PDK_ROOT" --pdk ihp-sg13cmos5l --manual-pdk --run-tag r --force-run-dir runs/r --hide-progress-bar src/config.json
