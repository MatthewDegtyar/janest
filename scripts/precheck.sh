#!/usr/bin/env bash
# Tiny Tapeout precheck on the last hardened layout. Same script and PDK as CI, but klayout and
# magic come from the LibreLane image, not CI's nix pins. The CI precheck is the one that counts.
set -euo pipefail
cd "$(dirname "$0")/.."; root=$PWD; . scripts/env.sh
rm -rf tt_submission
python tt/tt_tool.py --create-tt-submission --pdk "$PDK"
export PATH="$root/scripts/precheck-bin:$PATH" PDK_ROOT PDK
cd "$(cd tt/precheck && pwd -P)"
"$root/.ttsetup/precheck-venv/bin/python" precheck.py --gds "$root"/tt_submission/*.gds --tech "$PDK"
