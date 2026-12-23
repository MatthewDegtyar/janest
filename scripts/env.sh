# Source this: puts the pinned local toolchain on PATH.
_root="$(git rev-parse --show-toplevel)"
export PDK_ROOT="$_root/.ttsetup/pdk" PDK=ihp-sg13cmos5l
. "$_root/.ttsetup/venv/bin/activate"
