# Architecture options (Option A approved 2026-12-23)

Status: proposal. Nothing here is built. Only the UART transmitter exists in RTL.

## How the areas were measured

Each block was written as a throwaway prototype (`docs/sizing/`) and mapped to the real IHP
CMOS5L cells at the slow corner (1.08 V, 125 °C). The prototypes have the right amount of
storage and logic but are not verified designs. Treat every number as ±30%.

Totals add two **assumed** factors: 15% for glue logic, then 25% for clock tree and timing
repair. "Density" is how full the area left over around the SRAMs would be. Below about 60%
is comfortable. Above about 75% is risky to route.

**Check on the 25%:** in the UART layout, clock and timing-repair cells added 44% to the logic.
That design is tiny, so its ratio may not carry over. If it did, 5 engines + SERV would reach
65% density and 6 engines 78%. This is why the plan starts with 2 engines and re-measures.

| Block | Area (µm²) | Logic delay (ns) |
|---|---|---|
| Pin engine | 33,400 | 4.0 |
| Program memory per engine: 256x16 SRAM macro | 28,100 | 5.3 to read |
| FIFO, 4 words x 32 bits (two per engine) | 10,500 | 2.0 |
| Bit transducer, 16 states, table in latches | 28,600 | 1.9 |
| Same transducer, table in flip-flops | 48,900 | 2.6 |
| Programmable CRC, up to 32 bits | 5,200 | 1.0 |
| Pin routing, 16 outputs from 4 engines | 11,800 | 1.1 |
| Host SPI port | 7,500 | 2.2 |
| SERV RISC-V core, registers kept in SRAM | 12,600 | 2.8 |
| TinyQV RV32E core, registers included | 74,100 | 6.2 |
| PicoRV32, RV32E configuration | 97,500 | 7.0 |
| Control memory: 512x32 SRAM macro (2 KB) | 79,700 | 6.7 to read |

The clock period is 16.6 ns (60 MHz). Delays exclude wiring, which only layout can show.
The 8x4 area is 1724 x 711 µm = 1,225,000 µm².

## Option A: control core plus independent engines (recommended)

A small RISC-V core does setup and slow decisions. Each pin engine has its own program
memory, so no engine can ever delay another. Engines share transducers, CRC units and pins.

| Variant | Area used | Density |
|---|---|---|
| 4 engines + SERV | 53% | 46% |
| **5 engines + SERV** | **62%** | **57%** |
| 4 engines + TinyQV | 60% | 55% |
| 6 engines + SERV | 71% | 67% |
| 6 engines + TinyQV | 78% | 77% |

- **For:** one instruction per clock per engine. 60 MHz divides exactly into the hard cases:
  5 clocks per full-speed USB bit, 3 clocks per 10 Mbit Ethernet half-bit.
- **Against:** the most blocks to verify. The RP2040 PIO is an obvious ancestor, so novelty has
  to come from what we add.

## Option B: one engine shared by 8 threads

One datapath, with 8 sets of registers taking turns. Similar to XMOS chips.

- **Area:** 58%, density 51%. The 8 register sets alone cost 111,000 µm², more than three
  engines' worth of logic.
- **For:** one datapath to verify, and 8 slow protocols at once.
- **Against:** each thread runs once every 8 clocks, or 7.5 million instructions per second.
  Full-speed USB has 5 clocks per bit, so it is out of reach. So is 10 Mbit Ethernet.

## Option C: programmable state machines

No instructions. Each unit holds a table of states, and picks its next state from the pins.

- **Area:** 85%, density 87% with 4 units of 24 states, tables in flip-flops. Latches would cut
  this, but I did not measure that version.
- **For:** the fastest reaction, one decision per clock with no fetch.
- **Against:** 24 states run out quickly, the tools are harder to build and explain, and a public
  entry already takes this approach (PRISM, by Ken Pettit).

## Comparison

| | A: engines | B: threads | C: state machines |
|---|---|---|---|
| Area used | 62% (5 engines) | 58% | 85% |
| Timing risk | Medium: SRAM read + decode, about 9.3 ns before wiring | Low | Medium |
| Fastest realistic protocol | Full-speed USB, 10 Mbit Ethernet | About 1 Mbit/s | Full-speed USB, 10 Mbit Ethernet |
| Protocols at once | 5 | 8 slow ones | 4 |
| New protocols later | Strong: 256 instructions each | Strong but slow | Weak: limited states |
| Novelty | Low alone, high with the additions below | Medium | Already taken |

## The idea most entrants won't have: timing contracts

Bit-banged code usually fails by being a few cycles late, silently. Here timing is part of the
program, and it is checked twice:

1. **Before loading.** The programmer writes deadlines ("change this pin exactly 40 clocks after
   the last one"). Engines never wait on each other, so every instruction's cost is known. The
   assembler can therefore check every path and reject a program that could miss a deadline.
2. **On the chip.** Each engine compares its deadline with the clock. If it is ever late, it sets
   a flag and can release its pins. The sizing prototype already includes the comparison.

Waiting for an outside event, such as a clock edge from another chip, has no fixed length. The
contract there is a reaction time: "respond within N clocks of the edge".

This also strengthens verification, because the assembler's claims can be tested against the RTL.
Research processors have used similar ideas (the "PRET" machines), so we should credit them. I
have not searched other entries to confirm that nobody is doing this.

**Second addition: the bit transducer.** One small table-driven unit sits between an engine and
its pin, and rewrites the bit stream. Different tables give NRZI, Manchester, USB bit stuffing or
CAN bit stuffing. This replaces a fixed block for each code, and handles codes we did not plan for.

## Control core: three choices

1. **SERV (recommended).** 12,600 µm², ISC licence. It handles one bit at a time, so it is slow:
   very roughly 1-2 million instructions per second. Fine for setup, not for urgent replies.
2. **TinyQV.** 74,100 µm², Apache-2.0. Several times faster, but the extra area is about three
   quarters of another complete engine, and it is used by the PRISM entry.
3. **No core.** The demo board's microcontroller does the thinking. Smallest, but the chip then
   depends on its host for multi-step protocols such as USB setup.

## Recommendation

Option A with **5 engines, SERV, 2 transducers, 2 CRC units, and timing contracts**. Build with
2 engines first, then raise the count once layout confirms the numbers. The count is one parameter.

## Main risks

- **SRAM power hookup** is the known trap on this process. Prove one macro through layout and
  precheck before building on it.
- **Only 8 pins can be open-drain or change direction**, because `uo` is output-only and `ui` is
  input-only. I2C takes two, and so does USB.
- **Latch-based tables** are smaller but harder to time. Flip-flops are the fallback, at about
  20,000 µm² more per transducer.
- **Full-speed USB and Ethernet are not proven.** The arithmetic fits, but no program exists yet.
