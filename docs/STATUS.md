# Status

Updated 2026-12-23.

## Milestone 1: UART transmitter from RTL to layout. Passes locally.

| Check | Result | Evidence level |
|---|---|---|
| RTL tests | 5 of 5 pass, 7 of 7 planted bugs caught | Simulated |
| Same tests on the final netlist | 5 of 5 pass (no wire delays) | Gate-level |
| Setup and hold at 60 MHz | Pass, worst slack 10.19 ns and 0.11 ns | Layout timing analysis |
| Magic DRC, LVS, antenna, routing | 0 errors | Layout |
| Tiny Tapeout precheck | 10 of 10 pass | Local run |
| Official GitHub build and precheck | **Not run** (needs a repository) | Not tested |
| FPGA or real silicon | **Not run** | Not tested |

The local precheck uses KLayout 0.30.14 and Magic 8.3.706, which differ from the official versions.

## Area and timing over time

| Date | Design | Cells (no fill) | Cell area (µm²) | Share of core | Worst setup slack |
|---|---|---|---|---|---|
| 2026-12-23 | UART TX | 542 | 8,934 | 0.7% | 10.19 ns |

## Next

1. **Architecture decision** (Matthew), from `ARCHITECTURE_OPTIONS.md`.
2. One SRAM macro through layout and precheck, because a failure there changes the architecture.
3. One pin engine running a loaded program.

## Known issues

- A full layout takes 29 minutes at 8x4, about 25 of them in Magic DRC. Gate-level tests and
  precheck can start before that step ends, but the scripts don't do this yet.
- `scripts/setup.sh` has not been tried on a clean machine.
