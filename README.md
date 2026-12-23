# Protocol emulator ASIC

An entry in progress for the Jane Street / Tiny Tapeout protocol emulator competition. The goal is
one reprogrammable chip that can speak many hardware protocols, including ones not planned for.

**Today it is only a UART transmitter**, used to prove the design flow. See
[status](docs/STATUS.md), [architecture options](docs/ARCHITECTURE_OPTIONS.md),
[decisions](docs/DECISIONS.md), [how it works](docs/LEARN.md) and [AI use](docs/AI_USAGE.md).

## Commands

| Command | What it does |
|---|---|
| `scripts/test.sh` | Tests the RTL |
| `scripts/harden.sh` | Builds the layout (needs Docker) |
| `scripts/test.sh gl` | Runs the same tests on the gates from the last layout |
| `scripts/precheck.sh` | Runs the Tiny Tapeout precheck locally |

The toolchain lives in `.ttsetup/`. `scripts/setup.sh` installs it (needs `uv`, Docker, Icarus
Verilog, and on macOS `brew install cairo`).

Based on [ttihp-verilog-template](https://github.com/TinyTapeout/ttihp-verilog-template).
Licensed under Apache-2.0.
