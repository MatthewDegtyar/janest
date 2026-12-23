#!/usr/bin/env bash
# RTL -> GDS with the same LibreLane version as the ttihp27a GitHub action.
set -euo pipefail
cd "$(dirname "$0")/.."; . scripts/env.sh
python tt/tt_tool.py --create-user-config --pdk "$PDK"
python tt/tt_tool.py --harden --pdk "$PDK"
python tt/tt_tool.py --print-warnings --pdk "$PDK"
python tt/tt_tool.py --print-stats --pdk "$PDK"
