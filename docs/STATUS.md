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

## Milestone 2: pin engine and protocol programs. Simulated only.

| Check | Result | Evidence level |
|---|---|---|
| Protocol tests (`sw/tests/run.py`) | 91 of 91 pass | Simulated, Python model |
| Same runs replayed in the Verilog engine (`sw/tests/lockstep.sh`) | 142 of 142 traces match, 2.9 million instructions | Simulated, RTL |
| Random programs replayed the same way | 450 of 450 match | Simulated, RTL |
| Planted bugs in the Verilog | 17 of 17 caught by the random programs; the protocol runs alone missed 5 | Simulated, RTL |
| DCF77 (2 more traces) | **Not replayed**, too slow | Python model only |
| Distinct protocols with a passing program | 71 (79 with variants), see `protocols/MATRIX.md` | Simulated |
| Whole chip: several engines, shared units, real queues, host port, SERV | **Not built** | Not tested |

### Problem: the real engine is over twice the size I estimated

| | Prototype | Real engine |
|---|---|---|
| Area, slow corner | 33,400 + 5,200 µm² for a CRC | 84,200 µm² including CRC |
| Logic delay, no wiring | 4.0 ns | 7.7 ns, plus 5.3 ns to read the SRAM, of 16.6 ns |

| Engines | Area used | Density around SRAMs |
|---|---|---|
| 2 | 46% | 40% |
| 3 | 61% | 55% |
| 4 | 76% | 71% (risky) |
| 5 | 90% | 88% (won't route) |

At this size **3 engines fit comfortably, not 5**. Shrinking the engine to 60,000 µm² would allow 4 (57%).
The area is a first draft that nobody has optimised yet.

## Next

1. Shrink the engine: share the shifters, then see which instructions the 85 programs don't need.
2. One SRAM macro through layout and precheck.
3. Two engines with shared transducers and CRC, queues and pin routing. Then SERV and the host port.
4. Decide how fast data (Ethernet, full-speed USB) reaches the engines. SERV is too slow for it.

## Known issues

- A full layout takes 29 minutes at 8x4, about 25 of them in Magic DRC. Gate-level tests and
  precheck can start before that step ends, but the scripts don't do this yet.
- `scripts/setup.sh` has not been tried on a clean machine.
