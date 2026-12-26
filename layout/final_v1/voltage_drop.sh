#!/usr/bin/env bash
# Usage: voltage_drop.sh FINAL_FOLDER [west|east] [number of straps to keep]. See voltage_drop.py.
set -euo pipefail; cd "$(dirname "$0")/../.."; . scripts/env.sh; F="$(cd "$1" && pwd -P)"; N=tt_um_matthewdegtyar_protocol_emulator; c=nom_fast_1p32V_m40C; L="$PDK_ROOT/$PDK/libs.ref"
O="$PWD/runs/final_v1-drop/${2:-west}-${3:-all}"; mkdir -p "$O"; W="$PWD"
docker run --rm -v "$W:$W" -v "$PDK_ROOT:$PDK_ROOT:ro" -w "$W" -e ODB="$(ls "$F"/odb/*.odb)" -e SPEF="$(ls "$F"/spef/*/*.spef | head -1)" -e SDC="$(ls "$F"/sdc/*.sdc)" -e VOLT=1.32 -e OUT="$O" -e SIDE="${2:-west}" -e STRAPS="${3:-all}" \
  -e LIBS="$(ls "$L"/sg13cmos5l_stdcell/lib/*fast_1p32V_m40C*.lib "$L"/sg13cmos5l_sram/lib/RM_IHPSG13_1P_{256x16,512x32}_c2_bm_bist_fast*1p32V*m55C*.lib 2>/dev/null | tr '\n' ' ')" \
  ghcr.io/librelane/librelane:3.1.0 openroad -python -exit "$W/layout/final_v1/voltage_drop.py"
