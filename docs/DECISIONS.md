# Decisions

Newest last. "Owner" is who decided.

| # | Date | Decision | Why | Owner |
|---|---|---|---|---|
| 1 | 2026-12-23 | Use LibreLane 3.1.0rc1 and PDK `e73adb40` | Same versions as the official build and precheck | Claude, default |
| 2 | 2026-12-23 | Keep the toolchain in `.ttsetup/`, ignored by git | Nothing installed system-wide, easy to delete | Claude, default |
| 3 | 2026-12-23 | Target 60 MHz (`CLOCK_PERIOD` 16.6 ns) from the first layout | Highest clock confirmed for the demo board, and it divides evenly into USB and Ethernet rates | Claude, default |
| 4 | 2026-12-23 | Milestone UART has a programmable bit time | One extra register removes the fixed baud rate | Claude, default |
| 5 | 2026-12-23 | Option A: 5 pin engines, SERV, timing contracts, basic fault flags, fractional deadlines. Build 2 engines first | Fastest protocols fit, strongest for unplanned protocols | **Matthew** |
| 6 | 2026-12-23 | Test every protocol on the paper-check list, not a sample | Only count protocols whose program passes a test | **Matthew** |
| 7 | 2026-12-23 | Use sigrok's protocol decoders as outside judges, fetched separately and not shipped | Written by other people; GPL code stays out of our repo | Claude, default |
| 8 | 2026-12-23 | A timed-out wait uses up its deadline; autopull; CRC on any output; "stuffed bit next" flag | Found necessary while writing IrDA, Ethernet, J1850 and CAN | Claude, default |
| 9 | 2026-12-23 | Start with 3 engines (replaces the 5 in decision 5) | The real engine is over twice the estimate; 3 fit under the 70% target with SERV and its memory | **Matthew** |
| 10 | 2026-12-23 | Rebuild the deadline logic around one shared sum, and share the input synchronisers. No change to what programs can do | Smaller and faster; proven identical to the old version | Claude, default |
| 11 | open | Narrower CRC options, and pin groups starting only at 0, 4, 8 or 12 | Saves area, but takes options away from programs. Not needed for 3 engines | **Matthew to decide**, only if we need the space |
| 12 | 2026-12-26 | Version 2: two autonomous codecs, packet slots in SERV's memory, clock recovery by averaging. See `v2/DESIGN.md` | Answers a ping with no host and leaves 40+ ticks per byte for fast protocols. Costs about 8% of the chip | **Matthew**: build version 2 |
| 13 | 2026-12-23 | Parts outside the chip are fine (line drivers, transformers, clock source), but the chip itself must handle the protocol. No outside protocol chips such as an Ethernet PHY | Keeps the claim honest: the protocol work is ours | **Matthew** |
| 14 | 2026-12-23 | Stay at 60 MHz and add a register after the program memory. Always-jumps, calls and `nmark` are fetched as taken, the rest as not taken; a wrong guess costs one clock | The engine missed 60 MHz at the slow corner and every failing path started at that memory. With no program changes the plain version (every taken jump costs a clock) passed 86 of 91 tests; the raw Ethernet receive loop has no clock to spare for it, which is why the guess is there | **Matthew** (60 MHz, pipeline step); guess rule: Claude, default |
| 15 | 2026-12-24 | Read the bit-recoding table four entries at a time, picked by the state; the pins or data bit choose among the four inside the engine. No change to what programs can do | 94% of the paths that missed 60 MHz went from the pins out to the table and back in one clock. Costs 27 more wires per engine; proven identical to the old version | Claude, default |
| 16 | 2026-12-24 | Build the whole chip for size (`AREA 0`), hold back 20% of the wiring space instead of 30%, and give timing repair measured wire loads | The speed version cannot be wired. Holding back 30% made the router see crowding and send critical wires on detours up to 4 times their length; with 20% the chip meets 60 MHz | Claude, default |
| 17 | 2026-12-24 | Work out the bit count and mask of an IN or OUT as the instruction arrives from memory, and store them next to it. No change to what programs can do | The last paths limiting 60 MHz spent about half the clock on this decoding. Costs 44 registers per engine, about 1% of the chip; proven identical to the old version | Claude, default |
| 18 | 2026-12-25 | Move from LibreLane 3.1.0rc1 to 3.1.0 (replaces the version in decision 1) | The official build moved on 2026-12-23. Same OpenROAD, Magic and KLayout; newer Yosys (0.72) and Netgen. The layout has to be repeated on it | User: stay on the newest version |
| 19 | 2026-12-26 | Strengthen signals with 70% slew headroom (was 40%) and put a buffer on any wire longer than 600 um. Main layout is now `v2slew` | 68 points were too slow at the slow corner, because small gates drove very long wires and the repair step only looks at typical conditions. Repairing at the slow corner instead made both timing and slews worse. The fix also gained 0.75 ns | Claude, default |
