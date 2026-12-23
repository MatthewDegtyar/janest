#!/usr/bin/env bash
# Installs the pinned toolchain into .ttsetup/ (about 1.5 GB, plus the LibreLane Docker image).
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p .ttsetup
TOOLS=a329b99ef7e38e8c7953c06e2a02fb94bf67dbdd   # tt-support-tools
PDK_REV=e73adb4045731ddec21634146d536380057f6a26 # pinned by the ttihp27a precheck
[ -d .ttsetup/tt-support-tools ] || git clone -q https://github.com/TinyTapeout/tt-support-tools .ttsetup/tt-support-tools
git -C .ttsetup/tt-support-tools checkout -q "$TOOLS"
ln -sfn .ttsetup/tt-support-tools tt
[ -d .ttsetup/venv ] || uv venv --python 3.11 .ttsetup/venv
uv pip install --python .ttsetup/venv/bin/python -r tt/requirements.txt -r test/requirements.txt librelane==3.1.0rc1
[ -d .ttsetup/precheck-venv ] || uv venv --python 3.11 .ttsetup/precheck-venv
uv pip install --python .ttsetup/precheck-venv/bin/python -r tt/precheck/requirements.txt
. scripts/env.sh
ciel enable --pdk-family ihp-sg13 "$PDK_REV"
