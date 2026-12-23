# Source this: puts the pinned local toolchain on PATH.
_root="$(git rev-parse --show-toplevel)"
export PDK_ROOT="$_root/.ttsetup/pdk" PDK=ihp-sg13cmos5l
. "$_root/.ttsetup/venv/bin/activate"
# cairosvg (used by tt_tool.py) needs Homebrew's cairo on macOS. macOS strips DYLD_* when a
# script starts through /usr/bin/env, so call `python tt/tt_tool.py`, not ./tt/tt_tool.py.
[ "$(uname)" = Darwin ] && export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib"
true
