# Trial layout: one engine with its SRAM

Answers three questions before the 3-engine chip is built: does the engine reach 60 MHz with its real memory, how much area do the
clock tree and timing repair add, and does the SRAM get its power correctly. Not a chip to submit.

- `build.sh`: layout with the same LibreLane version as the main chip, into `runs/engine1-NAME`
- `test/run.sh [netlist]`: runs three real programs on the RTL or the final netlist and compares the pins with the simulator

`librelane_plugin_sram_pdn.py`, `odb_stripes.py`, `src/pdn_cfg.tcl` and `src/sram_bb.v` are copied unchanged from
[ttihp-cmos5l-sram-example](https://github.com/TinyTapeout/ttihp-cmos5l-sram-example) (Tiny Tapeout, with parts by Ken Pettit and the
LibreLane contributors, Apache-2.0; see `LICENSE.sram-example`).
- `precheck.sh NAME`: Tiny Tapeout precheck on a finished layout
- `power_check.py GDS`: follows the metal from the chip's supply pins to the SRAM's. Add `break` to see it fail
