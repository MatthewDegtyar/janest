# How AI was used

The contest asks entrants to describe this. Updated as work happens.

| Date | Tool | What it did | How it was checked |
|---|---|---|---|
| 2026-12-23 | Claude Code (Claude Opus 5.6) | Read the rules, set up tools, wrote the UART RTL, tests, scripts and docs, and sized architecture options | Lint, RTL and gate-level simulation, a third-party UART receiver model, layout checks, local precheck |
| 2026-12-23 | Claude Code (Claude Opus 5.6) | Designed the pin engine instruction set; wrote its assembler, simulator, Verilog, 85 programs and their tests | sigrok decoders (written by others) for 40 protocols, own models for the rest, Verilog compared with the simulator instruction by instruction |

Matthew Degtyar set the goals and constraints and makes the architecture decisions.
The same AI wrote the UART and its tests, so a shared misunderstanding is possible. The
third-party receiver (`cocotbext-uart`) is there to reduce that risk.
