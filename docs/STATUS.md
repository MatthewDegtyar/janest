# Status

Updated 2026-12-27. **Version 2 is laid out and passes every local check (next section).** It also passes the official GitHub build. Version 1 stays as the fallback.

## Version 2: the whole chip with two codecs and packet memory

Layout `v2final`, built in one run from the committed settings (commit `56fe8f9`). Picture: `diagrams/final_v2.png`.

| Check | Result | Evidence level |
|---|---|---|
| Protocol programs | 91 of 91 pass | Simulated, Python model |
| Same runs replayed in the Verilog engine | 592 of 592 traces match. The 2 DCF77 traces are too long to replay | Simulated, RTL |
| Whole-chip tests: three protocols at once, SERV in charge, Ethernet loop with live reload, answering a ping with no host, sending again after a collision | 5 of 5 pass; 16 of 16 planted bugs caught | Simulated, RTL |
| Shared parts (queues, control and packet memory, commands, pins) | 47 of 47 rules proven; 19 of 19 planted bugs caught | Formal proof |
| Engine with the new features off | Identical to version 1 | Formal proof |
| Codec on its own | 300 of 300 Ethernet, USB and HDLC packets; 0 of 1,000 Ethernet frames lost at ±13.5 ns spread jitter. The limits in `v2/DESIGN.md` still apply | Simulated, RTL |
| Speed at 60 MHz | **3.77 ns to spare at the slow corner**, 4.81 typical, worst hold +0.17 | Layout timing analysis |
| Slew, capacitance, routing, antenna, layout against design | **0 violations** at every corner. 67.6% full. 3 fanout warnings (9 to 11 loads against a guideline of 8); the slew and capacitance limits it stands for are met | Layout |
| Same 5 tests on the finished gates, 3 random starts each | 15 of 15 pass | Gate-level, no delays |
| Same 5 tests with the layout's own delays, slowest and fastest corner | 10 of 10 pass (1 random start). 102,389 wire and 98,470 cell delays, none skipped. The slow chip at 125 MHz fails, as it must | Gate-level with delays |
| Tiny Tapeout precheck | Passes | Local run |
| Power, and our metal over the memories | Reaches all 4 memories and all 94,580 cells; no stray contact. All 3 sabotaged copies are caught | Layout, local |
| Voltage drop | 1.9 mV supply and 3.8 mV ground at worst, of 1.32 V. Short current spikes and the power switch are not covered | Layout, local |
| **Official GitHub build** (`223d211`, run 52079916908) | **Passes: layout, precheck, viewer, and the 5 chip tests on the finished circuit.** The layout is identical to `v2final`, shape for shape, so every local check applies to it. It took 5 h 30 min; GitHub stops a job at 6 h | Official CI |
| Shorter build: antenna repair ends when nothing is left to repair | Same layout and netlist, byte for byte, with 3 passes instead of 10. The 7 dropped passes and the wiring check after the third took 58 min on GitHub. Not yet run there | Layout, local |
| FPGA, real network, real silicon | **Not run** | Not tested |

How the last faults were removed: the router held back 20% of the wiring space, which pushed unimportant wires onto detours of over 1 mm for a 0.2 mm trip.
Four small gates drove such wires, giving 15 slow signals. Holding back 10% removed the detours. A last strengthening pass was tried instead and dropped: it rerouted the chip and left 40 slow signals.

## Milestone 1: UART transmitter from RTL to layout. Passes locally.

| Check | Result | Evidence level |
|---|---|---|
| RTL tests | 5 of 5 pass, 7 of 7 planted bugs caught | Simulated |
| Same tests on the final netlist | 5 of 5 pass (no wire delays) | Gate-level |
| Setup and hold at 60 MHz | Pass, worst slack 10.19 ns and 0.11 ns | Layout timing analysis |
| Magic DRC, LVS, antenna, routing | 0 errors | Layout |
| Tiny Tapeout precheck | 10 of 10 pass | Local run |
| Official GitHub checks on the UART version (private repository, commit 373390e, Dec 24) | Tests, docs, chip build, precheck and gate-level test all pass. The web viewer is skipped while the repository is private | Official build, gate-level |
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

| Engine after the deadline rebuild | Proven identical to the version before it, for every state and input (`test/formal/same.sh`) | Formal, RTL |

### Size: 3 engines (decision 9)

| | Prototype | First real engine | Now |
|---|---|---|---|
| Area, slow corner | 38,600 µm² | 83,900 µm² | 79,900 µm², plus 2,400 once for shared synchronisers |
| Slowest logic path, no wiring | 4.0 ns | 7.6 ns | 6.4 ns, plus 5.3 ns to read the SRAM, of 16.6 ns |

**3 engines with SERV and its memory: about 59% of the chip, or 66% if clock wiring and timing repair cost as
much as they did in the UART layout.** Both are estimates. Everything outside the engine is still a prototype
(±30%), and the engine has not been through layout, so 60 MHz is not proven.

## Trial layout: one engine with its SRAM (`layout/engine1`)

| Check | Result | Evidence level |
|---|---|---|
| Three programs on the final netlist, pins compared with the simulator | 3 of 3 pass (no wire delays) | Gate-level |
| Routing on a 637 x 711 µm tile, 45% full | 0 violations | Layout |
| Layout matches the netlist (LVS), antennas | Match, 0 antenna violations | Layout |
| **60 MHz, built for size** (`AREA 0`) | **Fails at the slow corner: 3.55 ns too slow; 3.73 ns with a 4 ns repair margin.** Typical +4.0 ns. One hold violation of 0.04-0.05 ns | Layout timing analysis |
| **60 MHz, built for speed** (`DELAY 4`, 3 ns repair margin) | **Fails at the slow corner: 1.56 ns too slow (about 55 MHz), 275 paths.** Typical +5.3 ns, no hold violations, routing clean, LVS matches, 201,496 µm², 52% full | Layout timing analysis |
| Where the slow paths start | All 275 and all 320 (size version, margin run) start at the program memory's output | Layout timing analysis |
| Pipeline step (decision 14), now in the hardware and simulator | 91 of 91 protocol tests pass after reworking `usb_tx`, `eth_rx`, `sd_cmd` and `vga`; `clkgen` now sets its first deadline. 592 traces match the hardware. **The layout rows above are from before this change** | Simulated, RTL |
| **60 MHz with the pipeline step**, 3 ns repair margin | **Still fails at the slow corner: 1.13 ns too slow built for size (180,903 µm², 47% full), 0.99 ns built for speed (199,805 µm², 51% full).** Typical +5.4 ns, no hold violations, routing clean, LVS matches. No failing path starts at the memory any more. Repair met its 3 ns margin on estimated wires; real wires then cost about 4 ns | Layout timing analysis |
| Three programs on both of those final netlists | 3 of 3 pass on each (no wire delays) | Gate-level |
| v2 engine model (`docs/v2/model`) | Still built on the engine without the pipeline step; `prove_same.sh` no longer applies until it is updated | Not tested |
| SRAM power | Connected: all 56 supply labels on the memory trace through the metal to the chip's VPWR or VGND (`layout/engine1/power_check.py`). The OpenROAD warning was a false alarm. Voltage drop is **not measured** | Layout |
| Same design on an 854 x 314 µm tile, 77% full | **Cannot be wired**: stuck near 11,000 violations | Layout |
| **60 MHz, pipeline step, 5.5 ns repair margin** | **Passes at every corner.** Slow corner: +1.34 ns built for speed (200,039 µm², 51% full, no slew violations), +0.05 ns built for size (183,601 µm², 48% full, 11 slew violations). No hold violations, routing clean, LVS matches | Layout timing analysis |
| Three programs on both of those final netlists | 3 of 3 pass on each (no wire delays) | Gate-level |
| Tiny Tapeout precheck with KLayout DRC, both of those layouts | Pass (`layout/engine1/precheck.sh`) | Local run |

## Version 1 of the whole chip (`layout/final_v1`)

| Check | Result | Evidence level |
|---|---|---|
| UART, 10 Mbit Ethernet send and open-drain I2C on three engines at once | All 370 pin edges where the simulator puts them | Simulated, RTL |
| SERV starts two engines, answers UART bytes by itself, and shares its memory with the host while running | Pass | Simulated, RTL |
| Ethernet frame looped from one engine to another with the right CRC; an engine reprogrammed while another keeps exact time | Pass | Simulated, RTL |
| Planted wiring bugs | 9 of 9 caught, unmodified control passes | Simulated, RTL |
| Size after synthesis, before clock tree and timing repair | 533,307 µm² of cells and 164,101 µm² of memories: 57.7% of the core | Synthesis |
| Same three tests on the synthesised netlist, every storage cell starting at a random value, 4 seeds | 12 of 12 pass (no wire delays). With unknowns instead of random values the SERV test reports an unknown mailbox: SERV leaves registers unreset and unknowns spread through gates | Gate-level, before layout |
| First full layout attempt | Failed at placement: synthesis had used 2 pad cells as buffers. The pad library is now left out | Layout |
| Second and third attempts | Both stopped during timing repair when Docker shut down: LibreLane shares the whole home folder with its container, and Docker's file sharing hung relaying changes in it ("injecting event blocked for 60s"). `scripts/librelane.sh` now shares only the run folder and the PDK. Cells were placed both times. In the second, repair was stuck at 3.58 ns to spare on estimated wires at the slow corner, on the path from each engine into its receive queue; received words now wait one clock in a register before the queue | Layout |
| Fourth attempt, 4.5 ns repair margin | **Failed: too crowded to wire.** Placed and timing-repaired (65% full with memories), but the coarse wiring plan needs 102% of Metal3 and 91% of Metal2, with 25,265 overflows; detailed wiring then stopped on `net648`. The placer had also reported that it could not reach a routable density. Typical corner 6.23 ns to spare on planned wires; slow corner not measured after repair | Layout, not finished |
| Speed version, looser placement (60%), wiring plan only | Still too crowded: Metal3 102%, 22,882 overflows | Layout, wiring plan |
| Size version, 72% / 60% placement, wiring plan only | Metal3 73% / 78%, 286 / 332 overflows with 15 cleanup passes in place of 50; 58% full; typical corner 7.8 / 7.5 ns to spare on planned wires, slow corner not measured | Layout, wiring plan |
| **Size version, 72%, full layout (`small1`, 4.5 ns repair margin)** | **Wired, 0 routing violations; LVS matches; no hold violations; 58% full. Misses 60 MHz at the slow corner by 2.08 ns** (195 paths, all inside the engines, most from the input pin registers to the receive word and ISR). Typical +4.72 ns, fast +8.64 ns. 353 slew and 70 capacitance violations at the slow corner | Layout, extracted wires |
| Power check on `small1` | All four memories connected (0 open supply labels); the sabotaged copy fails as it should | Layout |
| Precheck with KLayout DRC on `small1` | Passes (run locally, not Tiny Tapeout's own system) | Layout |
| Chip tests on `small1`'s final netlist, 2 random starting states | 6 of 6 pass, no wire delays | Gate-level |
| `small2`: same placement, plus sizing repair after the coarse wiring plan | Wired, 0 routing violations. **Did not help: misses by 2.09 ns** (147 paths). At that stage the tool saw only 2 paths under its 3 ns margin | Layout, extracted wires |
| Cause | The tool assumes half the real wire load: extracted capacitance is 2.1 times the technology LEF's, for all lengths (`layout/final_v1/wire_load.py`, 34,236 nets). Measured values are now in `LAYERS_RC` | Measured on `small1` |
| `small3`: measured wire loads, 2 ns repair margin, repair again after the coarse wiring plan | **Failed** at the start of detailed wiring (`DRT-0218`): the second repair, which LibreLane calls experimental, left a net without a wiring guide. The first repair met its 2 ns margin on every path, and the wiring plan had 29 overflows | Layout, not finished |
| `small4`: `small3` without the experimental step | Wired, 0 routing violations, no hold violations. **Misses 60 MHz at the slow corner by 4.08 ns** (472 paths), worse than `small1`. The 2 ns margin before wiring became a 4.08 ns miss after it. 348 slew and 42 capacitance violations at the slow corner | Layout, extracted wires |
| Where the time goes | 444 of the 472 failing paths (179 of 195 in `small1`) go from the input pins out to a shared bit-recoding table, through a 64-way lookup and back, in one clock. Most of the rest run from the instruction to the deadline, through small gates driving long wires | Measured on `small1` and `small4` |
| Table read rebuilt: the state fetches a row of four entries, the pins only make the last choice inside the engine | Proven identical to the old engine for every state and input, planted bug caught (`test/formal/table_row.py`, `same.sh`). 91 protocol tests pass, 592 traces match, 3 chip tests pass | Formal and simulated, RTL |
| `small5`: the rebuilt table read, measured wire loads, 4.5 ns repair margin | Wired, 0 routing violations, LVS matches, no hold violations. **Misses 60 MHz at the slow corner by 0.056 ns** (3 paths, instruction to CRC register, none through the table). Typical +6.17 ns, fast +9.73 ns. 298 slew, 46 capacitance and 3 fanout violations at the slow corner | Layout, extracted wires |
| `small5` checks | Precheck with KLayout DRC passes (local, not Tiny Tapeout's own system); all four memories have power and the sabotaged copy fails; planted wiring bugs 9 of 9 caught (RTL) | Layout, and simulated RTL |
| Chip tests on `small5`'s final netlist, 2 random starting states | 6 of 6 pass, no wire delays | Gate-level |
| `small6`: `small5` with 5.5 ns margin and 40% slew and capacitance headroom in repair (was 20%) | Wired, 0 routing violations. **Worse: misses 60 MHz at the slow corner by 1.88 ns** (120 paths) and has 36 hold violations at the fast corner (worst 0.104 ns). 187 slew and 24 capacitance violations at the slow corner | Layout, extracted wires |
| Cause | Wire detours. One net with its ends 470 µm apart was wired with about 1,800 µm and cost 5.2 ns. LibreLane holds back 30% of the wiring space by default (`GRT_ADJUSTMENT`), so the coarse plan sees crowding that it then detours around | Measured |
| Coarse wiring plan with 20% held back, same placements | No crowding (0 overflows). Planned slow corner: `small6` from -1.06 to +0.12 ns, `small5` from -2.29 to -0.16 ns. Planned numbers have not predicted finished wiring closely | Layout, wiring plan |
| **`small7`: `small6`'s placement, wired with 20% held back** | **Meets 60 MHz at all three corners**: slow +0.49 ns, typical +6.52 ns, fast +9.95 ns. No hold violations (worst +0.20 ns). 0 routing violations, LVS matches, no antenna violations, 58% full. 1 disconnected pin, the unused `ena` | Layout, extracted wires |
| Chip tests on `small7`'s final netlist, 3 random starting states | 9 of 9 pass, no wire delays | Gate-level |
| Precheck with KLayout DRC on `small7` | Passes (run locally, not Tiny Tapeout's own system) | Layout |
| Power check on `small7` | All four memories connected; the sabotaged copy fails as it should | Layout |
| Left over on `small7` | At the slow corner 62 slew violations, 1 capacitance violation (22% over) and 11 fanout violations. The worst slews, up to 2.4 times the limit, are memory write-data pins: outside the range of the memory's timing model, but with over 10 ns to spare | Layout, extracted wires |
| `main`: rebuild from scratch with these settings as the defaults | Wired, 0 routing violations, no hold violations. **Misses 60 MHz at the slow corner by 0.045 ns** (8 paths, instruction to ISR). `GRT_ADJUSTMENT` also steers placement: `small7` was placed with 30% and wired with 20%, so the cells landed differently here. The margin is thin enough for placement alone to decide it | Layout, extracted wires |
| Coarse plan on `main`'s placement, 10% held back | Slow corner +1.20 ns, against -0.51 ns with 20% | Layout, wiring plan |
| `adj10`: from scratch with 10% held back, engine before the early decoding | Stopped by hand on Dec 24 during final wiring. **No timing result** | Not tested |
| Bit counts worked out at fetch | Engine proven identical to the version before (`same.sh` with `PREDECODE_COMB`), stored counts proven always right (`test/formal/predecode.sh`), 2 planted bugs caught. 91 protocol tests pass, 592 traces match, 3 chip tests pass | Formal and simulated, RTL |
| Same, after synthesis | Slowest instruction path at the slow corner improves by over 1.2 ns, 7,900 µm² more cells. Not laid out yet | Synthesis |
| Planted wiring bugs with this engine (`test/mutants.sh`) | 9 of 9 caught, control passes | Simulated, RTL |
| Queues, control memory sharing, command bus, pin control (`test/formal/chip.sh`) | 38 rules proven for every input and any length of time, with the real SERV and with engines that may do anything. 12 of 12 planted bugs caught by the rule meant for them (`chip_mutants.sh`). A host command finishes within 12 clocks. Assumes the host keeps select high 16 clocks between commands. Does not cover what is stored in the memories and tables | Formal, RTL |
| Host port bug found by those proofs | Raising select for a single clock could merge or repeat a command, and a 104-bit transfer counted as 40. Fixed in `top.v`; the chip tests still pass. **`small7` and `pre2` were laid out without the fix** | Formal and simulated, RTL |
| `pre2`: from scratch, early decoding, 10% held back (before the host port fix) | **Meets 60 MHz: 1.94 ns to spare at the slow corner**, 7.27 typical, no hold violations, 0 routing violations, layout matches the design, 59% full. **2 antenna violations** (worst 2.6 times the limit), 35 slew, 2 capacitance and 14 fanout violations at the slow corner; the worst slews are memory pins, up to 2.1 times the limit | Layout, extracted wires |
| Checks on `pre2` | Chip tests 9/9 on the finished circuit (3 random starts, no wire delays); Tiny Tapeout precheck passes locally; power check passes and fails on a sabotaged copy, as it should. Wiring was a close call: 21 passes to reach 0 errors, then long reruns after antenna repairs | Gate-level and layout, local |
| `rc1`: with the host port fix, more antenna repair rounds and more slew headroom | **Failed.** Stopped by hand during pass 55 of 64 with 20 wiring errors left. No timing result | Layout, not finished |
| `rc2`: as `rc1`, slew headroom back to 40 | **Failed.** Stopped by hand during pass 52 of 64 with 29 wiring errors left, all in one spot of about 32 x 40 um near engine 1, crossed by about 50% more wires than in `pre2`. The slew setting was not the main cause | Layout, not finished |
| `a15`, `a20`, `d66`: as `rc2` with 15% or 20% of wiring held back, or 66% density | Placed only. All less crowded than `rc2`; `a20` least (302 busy windows against 771), with 0.56 ns less typical slack than `rc2` before wiring | Placement estimate |
| `a20`: on LibreLane 3.1.0rc1. From scratch with the host port fix, 20% held back, up to 10 antenna rounds | **Meets 60 MHz: 1.55 ns to spare at the slow corner**, 7.10 typical, worst hold +0.11. 0 routing and 0 antenna violations, layout matches the design, 59% full. Chip tests 9/9 on the finished circuit (3 random starts, no wire delays). Tiny Tapeout precheck passes locally. Power reaches all 4 memories and all 91,454 cells; both sabotaged copies fail. **Open:** 63 slew, 3 capacitance and 16 fanout violations at the slow corner; 126 overlap warnings, explained below | Layout, extracted wires; gate-level, local |
| 12,746 power-grid warnings in every build | Out of date: raised before the step that completes the power stripes. The finished metal reaches every cell (`power_check.py`). Voltage drop is still not checked | Layout |
| 126 overlap warnings in every build | Harmless. All 126 are inside the four memories, where our power stripes cross the keep-out area in the memories' simplified view. Every Metal4 piece in the real memories is a power pin, and `power_check.py` shows each one on the right supply | Layout |
| `s55`: as `a20` with slew headroom 55 | Stopped by hand early in final wiring, because it was on the older tool version. No result | Not tested |
| `v310`: main layout until `v2slew` As `a20`, from scratch on LibreLane 3.1.0, the official version | **Meets 60 MHz: 1.54 ns to spare at the slow corner**, 7.09 typical, worst hold +0.12. 0 routing and 0 antenna violations, layout matches the design, 59% full. Chip tests 9/9 on the finished circuit (3 random starts, no wire delays). Tiny Tapeout precheck passes locally. Power reaches all 4 memories and all 91,449 cells; both sabotaged copies fail. **Open:** 68 slew, 5 capacitance and 16 fanout violations at the slow corner | Layout, extracted wires; gate-level, local |
| Full chip as the main design (branch `full-chip`, not uploaded), built with the configuration that Tiny Tapeout's own tool generates | Finished layout **identical to `v310`, shape for shape**, and the same netlist, so every `v310` check applies. It also shows that the flow repeats exactly. The official GitHub build of it has **not** been run: that machine has 2 cores and a 6-hour limit, and the final wiring alone needs about 10 hours of processor time | Layout, local |
| `v310` with the layout's own cell and wire delays (`layout/final_v1/test/delays.sh`) | **All 3 chip tests pass at 60 MHz at the slowest and at the fastest corner** (1 random start). 85,272 wire delays and 81,838 cell delays, none skipped. The slow chip at 125 MHz fails, as it must. A first run with part of the delay file skipped was thrown away. Not covered: setup and hold limits inside storage cells (static timing covers them); each memory uses its slowest output for all bits | Gate-level with delays, local |
| Slow signals in `v310` (68 points on 22 wires) | Cause: small gates driving wires up to about 900 um, and the repair step only looks at typical conditions. A slow-corner check before wiring now predicts them (59 of 68; the other 9 are within 2% of the limit). Early counts: `v310` 82; repairing at the slow corner 218 and missing 60 MHz; wire limit 400 um 13; 70% slew headroom 2; **70% and a 600 um limit 0**, with 1.96 ns early slack against 0.98 | Placement estimate |
| **`v2slew`: main layout.** As `v310` with 70% slew headroom and a 600 um wire limit | **Meets 60 MHz: 2.29 ns to spare at the slow corner**, 7.55 typical, worst hold +0.12. **0 slew and 0 capacitance violations at every corner** (`v310` had 68 and 5). 0 routing and 0 antenna violations, layout matches the design, 60% full. 3 fanout warnings: a rule of thumb about how many inputs one gate feeds; the slew and capacitance limits it stands for are met. Chip tests 9/9 on the finished circuit (3 random starts). Tiny Tapeout precheck passes locally. Power reaches all 4 memories and all 91,307 cells. Real-delay tests: all 3 pass at the slowest and at the fastest corner (1 random start), 85,877 wire and 82,542 cell delays, none skipped, and the slow chip at 125 MHz fails, as it must | Layout, extracted wires; gate-level, local |
| Voltage drop on `v2slew` (`layout/final_v1/voltage_drop.sh`) | **Worst cell loses 1.4 mV on the supply and 3.2 mV on ground, out of 1.32 V.** Includes the straps Tiny Tapeout adds over the block, taken from its public design, fed at one end only. Agrees with a hand calculation (1.45 and 3.24 mV). With only one strap pair left the drop rises to 10 and 18 mV, so the check reacts. The highest currents are below every metal limit. **Not covered:** the power switch beside the block and the wiring beyond it, short current spikes at the clock edge, and real activity: it uses the tool's estimate of 21 mW. The drop grows in step with power, so ten times that power would still lose under 50 mV | Layout, estimate of power |
| Our metal over the memories (`layout/final_v1/memory_overlap.py`) | Every piece of our metal in all four memories touches only that memory's own pins, and none joins two different ones. LVS cannot see this, because it treats the memories as sealed boxes. A planted short is caught | Layout, local |
| **Official GitHub build of the full chip** (`8148c6c`, run 51969053429) | **Passes: layout, precheck, and the 3 chip tests on the finished circuit.** The layout took 2 h 41 min on the 4-core machine that public repos get. The finished layout is **identical to `v2slew`, shape for shape**, with the same timing, so every local check applies to it. The layout viewer step was skipped, because the run was first triggered while the repo was still private | Official CI |
| Not done on the whole chip | FPGA; short current spikes and the power switch in the voltage drop | Not tested |

## Next

1. FPGA test. Needs a board.
2. Protocols never planned for, by program only.
3. Competition write-up.

## Known issues

- A full layout takes 29 minutes at 8x4, about 25 of them in Magic DRC. Gate-level tests and
  precheck can start before that step ends, but the scripts don't do this yet.
- `scripts/setup.sh` has not been tried on a clean machine.
- The v1 `eth_rx.pasm` works on clean signals only. The study found its clock recovery fails above ±8 ns of jitter; Ethernet requires ±13.5 ns.
