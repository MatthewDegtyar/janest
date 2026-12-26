# Version 1 of the whole chip

Three pin engines with their program memories and queues, two shared bit-recoding tables, pin routing, the host SPI port, and SERV with 2 KB.
The engine itself is `src/pin_engine.v`. The host commands are listed at the top of `src/project.v`. `info.yaml` builds this chip.

- `test/run.sh [netlist]` (tests in the main `test` folder): chip tests through the pins only, on the RTL or the final netlist
- `test/mutants.sh`: plants wiring bugs and checks that the tests notice
- `build.sh NAME`: layout, into `runs/final_v1-NAME`
- `precheck.sh NAME`, `power_check.py GDS`: Tiny Tapeout precheck, and supply connections to all four memories
- `voltage_drop.sh FINAL_FOLDER [west|east] [straps]`: voltage at every cell, with the power straps Tiny Tapeout adds on top
- `memory_overlap.py GDS [break]`: our metal over the memories touches only their own pins, which LVS cannot see

Limits: two engines at most can use a recoding table at the same time. Write a program memory only while its engine is stopped.
ui5-7 are the host port; uo7 carries host data while the port is selected and is an ordinary output otherwise.

## Third-party files

- `src/serv/`: [SERV](https://github.com/olofk/serv) by Olof Kindgren, commit `f200eb2`, unchanged. Core: ISC (`LICENSE`). `servile*.v`: Apache-2.0
- `librelane_plugin_sram_pdn.py`, `odb_stripes.py`, `src/pdn_cfg.tcl`: from [ttihp-cmos5l-sram-example](https://github.com/TinyTapeout/ttihp-cmos5l-sram-example),
  unchanged, Apache-2.0 (`LICENSE.sram-example`). `src/sram_bb.v`: same source, with a declaration added for the 512 x 32 memory
