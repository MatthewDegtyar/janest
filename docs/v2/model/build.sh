#!/usr/bin/env bash
# Builds the codec test bench into $1
set -euo pipefail; cd "$(dirname "$0")"; mkdir -p "$1"; python3 tables2.py "$1/tables.h"
verilator --cc --exe --build -O3 -CFLAGS -O2 -CFLAGS "-I$1" -Wno-fatal -Wno-LATCH -Wno-WIDTHEXPAND --Mdir "$1" --top-module codec codec.v tb_codec.cpp > "$1/log" 2>&1 || { grep -i error "$1/log"; exit 1; }
