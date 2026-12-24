#!/usr/bin/env bash
# Tiny Tapeout precheck (with the full KLayout DRC) on the finished trial layout runs/engine1-NAME. Usage: precheck.sh NAME
set -euo pipefail; cd "$(dirname "$0")/../.."; . scripts/env.sh; root="$PWD"; F="$PWD/runs/engine1-$1/runs/r/final"; D="$PWD/runs/engine1-$1/precheck"; mkdir -p "$D"
cp "$F/gds/tt_um_engine1.gds" "$F/lef/tt_um_engine1.lef" "$D/"; cp "$F/pnl/tt_um_engine1.pnl.v" "$D/tt_um_engine1.v"
sed -e 's/top_module:.*/top_module: "tt_um_engine1"/' -e 's/tiles:.*/tiles: "3x4"/' info.yaml > "$D/info.yaml"
export PATH="$root/scripts/precheck-bin:$PATH" PDK_ROOT PDK; cd "$(cd tt/precheck && pwd -P)"
"$root/.ttsetup/precheck-venv/bin/python" precheck.py --gds "$D/tt_um_engine1.gds" --tech "$PDK"
