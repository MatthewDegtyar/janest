#!/usr/bin/env bash
# Runs the pinned LibreLane container on the current folder. Usage: librelane.sh OPTIONS... (LibreLane's own options)
# LibreLane's --dockerized shares the whole home folder; Docker Desktop then relays every file change in it and twice shut down in the
# middle of a long run ("injecting event blocked for 60s"). This shares only the current folder and, read-only, the PDK.
set -euo pipefail; W="$(pwd -P)"; I="ghcr.io/librelane/librelane:$(python -c 'from importlib.metadata import version; print(version("librelane"))')"
k=(); command -v caffeinate >/dev/null && k=(caffeinate -i)
u=(); [ "$(uname)" = Linux ] && u=(--user "$(id -u):$(id -g)")
exec ${k[@]+"${k[@]}"} docker run --rm ${u[@]+"${u[@]}"} -v "$W:$W" -v "$PDK_ROOT:$PDK_ROOT:ro" -e PDK_ROOT="$PDK_ROOT" -w "$W" "$I" python3 -m librelane --pdk-root "$PDK_ROOT" --pdk ihp-sg13cmos5l --manual-pdk "$@"
