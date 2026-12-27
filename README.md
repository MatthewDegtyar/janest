# Protocol emulator ASIC

An entry in progress for the Jane Street / Tiny Tapeout protocol emulator competition. The goal is
one reprogrammable chip that can speak many hardware protocols, including ones not planned for.

**Where it is today:** the full chip is laid out for IHP's 130 nm CMOS5L process in 8x4 tiles. It has three programmable
pin engines, each with its own program memory, two codecs for fast line codes, and a small RISC-V core (SERV) whose memory can also hold
whole packets, so it answers an Ethernet ping with no host. The layout meets 60 MHz at the slowest conditions and passes our local checks, including
Tiny Tapeout's precheck. Everything is simulation and layout analysis: nothing has been tested on an FPGA or in silicon yet.

![Blocks and finished layout](docs/diagrams/final_v2.png)

See [status and evidence](docs/STATUS.md), [chip description](docs/info.md), [instruction set](docs/ISA.md),
[decisions](docs/DECISIONS.md), [how it works](docs/LEARN.md) and [AI use](docs/AI_USAGE.md).

## Commands

| Command | What it does |
|---|---|
| `scripts/test.sh` | Tests the RTL |
| `scripts/harden.sh` | Builds the layout (needs Docker) |
| `scripts/test.sh gl` | Runs the same tests on the gates from the last layout |
| `layout/final_v1/test/run.sh [netlist]` | Tests the whole chip, as RTL or as finished gates |
| `layout/final_v1/test/delays.sh FINAL_FOLDER` | Same tests with the layout's own wire and gate delays |
| `scripts/precheck.sh` | Runs the Tiny Tapeout precheck locally |

The toolchain lives in `.ttsetup/`. `scripts/setup.sh` installs it (needs `uv`, Docker, Icarus
Verilog, and on macOS `brew install cairo`).

Based on [ttihp-verilog-template](https://github.com/TinyTapeout/ttihp-verilog-template).
Licensed under Apache-2.0.
