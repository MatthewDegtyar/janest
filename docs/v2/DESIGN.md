# Version 2 design: answer an Ethernet ping with no host

Status: **built, 2026-12-27.** The design is in `src/`, laid out, and passes its checks: see [status](../STATUS.md). It has not been tried on a real network.
This page is the study that came first, kept as written. Three things differ in the chip: it is 67.6% full, not an estimate; the codec's clock-recovery sum uses faster adders; and
packets give up one clock to a waiting SERV or host after each access.

**As built** (top part of `docs/diagrams/final_v2.png`):

![Architecture as built](../diagrams/architecture_v2.png)

**As studied on 2026-12-23:** the numbers come from throwaway models in `model/`,
rerun with `SERV=<serv checkout> model/run_all.sh` and `model/prove_same.sh`. The blocks were tested one at a time, each one's real output
feeding the next. At that point they had not been joined into one chip.

![Blocks and memory map](diagram.png)

## How a ping is answered

1. **Codec A** samples the pin on both clock edges, recovers the bit clock, turns Manchester into bits, finds the
   start of the frame and hands over bytes. It feeds the CRC as it goes and marks the last byte "CRC right" or not.
2. **Engine 1** keeps frames addressed to us or to everyone, and packs bytes into the memory. A frame with a bad CRC is overwritten.
3. **SERV** checks the packet and turns it into the reply in place. It also answers ARP, without which nobody can ping us.
4. **Engine 2** waits for a quiet line, sends the preamble and the bytes, and sends link pulses when idle.
5. **Codec B** turns bytes into Manchester, adds the CRC and the end-of-frame pulse.

The host only loads the programs at power-up.

## Decisions inside the design

- **The CRC unit is borrowed, not added.** Each engine already has a 32-bit one. A codec takes over its engine's while it runs.
- **No new instructions, none removed.** Codec and memory look like the queues `pull` and `push` already use. One new setting lets `push` wait when the queue is full.
- **The clock is recovered by averaging.** Restarting on every edge, as v1 does, cannot meet the Ethernet jitter limit at any sampling rate:
  a short pulse may last 77 ns and a long one 73 ns.
- **A slot cannot overflow.** The memory port drops words past the end, so a bad packet cannot damage SERV's program.
- **Flags 2-7** of the 8 shared flags are used while the packet path is on. Without it, all 8 are free as before.

## Worst-case ticks per byte

One byte at 10 Mbit/s lasts **48 ticks**. The counts below cover every path through the programs.

| | Worst case | Spare |
|---|---|---|
| Receive, first byte of a frame | 15 | 33 |
| Receive, address bytes 2-6 | 7 | 41 |
| Receive, every later byte | 5 | 43 |
| Receive, end-of-frame marker | 12 | next frame is hundreds of ticks away |
| Send, every byte | 7 | 41 |
| Memory port, longest wait seen for a word (one word per 192 ticks each way) | 4 | 188 |

- SERV has no deadline. The slowest ping started its reply 7,473 ticks (125 µs) after the frame was in memory; ARP took 5,601.
- The handoff queue holds 4 bytes, so an engine could stall for about 190 ticks before losing one.

## Receive tolerance

Frames lost out of 2,000 (102 bytes each, 200 ppm clock error). "Spread" = each edge is off by a random amount up to the limit.
"Extreme" = every edge is off by the full limit, one way or the other. Ethernet requires ±13.5 ns.

| Edge jitter, ± ns | 8 | 9 | 10 | 12 | **13.5** | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|
| v1 method, spread | 0 | 343 | 1742 | 2000 | **2000** | 2000 | 2000 | 2000 |
| Averaging, one clock edge, spread | 0 | 0 | 0 | 15 | **244** | 1042 | 1573 | 1891 |
| **v2: averaging, both edges, spread** | 0 | 0 | 0 | 0 | **0** | 0 | 0 | 17 |
| **v2, extreme** | 0 | 0 | 0 | 0 | **389** | 1051 | 1474 | 1999 |

**So v2 passes the limit with spread jitter, but loses about 19% of frames if every edge sits at the limit.** The clean limit in
that extreme case is ±12 ns. Conformance to the standard is therefore not shown.

| Total clock error with no frames lost | No jitter | ±5 ns | ±13.5 ns, spread |
|---|---|---|---|
| Follow 1/32 of each edge's error (Ethernet setting) | 0.5% | 0.3% | 0.1% |
| Follow 1/16 | 1% | 0.5% | never quite clean: 3 lost of 4,000 at 0.1% or less |

- These are the largest values tried without a loss. Ethernet allows 0.01% at each end, 0.02% in total.
- Clock duty from 40% to 70% lost nothing at ±13.5 ns; 30% lost 1 of 2,000.
- Frames of 60, 506 and 1,514 bytes: 0 of 600 lost each, at ±13.5 ns spread.
- Damaged frames were accepted twice. Both were stubs of all-0 or all-1 bytes for which the CRC really is right.
  Ethernet's 64-byte minimum exists for this, and the firmware now enforces it.

## Memory map

| Address | Size | Use |
|---|---|---|
| 0x000-0x1DF | 480 | Ping and ARP program, with our addresses |
| 0x1E0-0x37F | 416 | Free for more firmware |
| 0x380-0x3FF | 128 | SERV's 32 registers |
| 0x400-0x5FF | 512 | Packet slot 0 |
| 0x600-0x7FF | 512 | Packet slot 1 |

- Two slots let one frame arrive while the last is being answered. If both are full, new frames are ignored.
- **Largest ping: 464 data bytes** (the usual default is 56). Longer frames are ignored.
- The memory does one access per tick. Order: SERV's registers (they cannot wait), packet in, packet out, SERV, host.
- Without Ethernet the slots are ordinary memory, or one 1 KB ring for logic capture.

## Area

Slow corner, before layout, thousand µm².

| | v1 plan | v2 |
|---|---|---|
| 3 engines | 240.3 | 245.0 (+2.0%) |
| 6 engine queues | 63.0 | 63.0 |
| 2 transducers / codecs | 57.3 | 100.3 |
| SERV | 12.6 | 16.3 (v1 left out its register interface) |
| Memory port, queue routing | - | 14.4 |
| Pin routing, host SPI | 19.2 | 22.0 |
| **Chip used, usual allowance** | **59.4%** | **67.5%** |
| Chip used, if clock and timing repair cost as much as in our UART layout | 66.4% | **75.7%, over the 70% target** |

Slowest logic, before wiring, of 16.6 ns: codec 8.7 ns, engine 6.5 ns (plus 5.3 ns to read its SRAM), memory port 2.7 ns (plus 6.7 ns to read the shared SRAM).

## What each block does for other protocols

| Block | Beyond Ethernet |
|---|---|
| Codec table | Any code of up to 16 states, 2 clocks a symbol or slower. **Modelled:** full-speed USB (bit stuffing, end of packet, CRC-16) and HDLC (flags, stuffing, CRC-16), 300 of 300 packets each, sent and received by our own model. **Should fit, not tried:** low-speed USB, LocalTalk, MIL-STD-1553, S/PDIF, DALI |
| Both-edge sampling, clock averaging | Any fast code without a clock wire. Matters most for full-speed USB, 5 clocks a bit |
| Frame finder | A programmable 8-bit pattern, or a table mark such as an HDLC flag |
| Borrowed CRC | Any CRC up to 32 bits. When no codec borrows it, engines use it as today |
| Byte handoff | Full-speed USB leaves an engine 40 ticks per byte instead of 5 per bit |
| Packet memory | Whole packets for USB, SD or CAN FD, long LED strips, logic capture |
| Memory port | Lets SERV and the host reach the same data |

CAN gains nothing: its CRC and acknowledge bits do not line up with bytes, so it stays as it is.

## UART, SPI and I2C

- **Same programs, same timing.** With the new inputs off, the engine is proven identical to today's for every state and input
  (a planted bug is rejected). Pin delays stay 2 ticks in and 2 out.
- **The cost is space and sharing.** Ethernet uses two engines, leaving one for a UART, SPI or I2C at the same time. Without Ethernet all three are free.
- The engine's slowest path grows 0.04 ns, and pin routing by 1.5 ns, within a clock that has room for it before wiring.

## Not solved or not tested

- **Outside parts** (allowed by decision 13, they only change voltages; all protocol work is on the chip): the pins cannot connect to a network cable directly. A transformer and a line receiver are needed, and the board clock
  must be within 0.01%. I found no figure for the board's crystal.
- Half duplex: a collision is noticed when the other side's frame start arrives, then we jam and retry. Only the program was simulated, and it never gives up.

Jitter limit: [UNH-IOL MAU test suite](https://www.iol.unh.edu/sites/default/files/testsuites/ethernet/CL14_MAU/MAU_Test_Suite_v5.2.pdf), receiver tests. SERV is by Olof Kindgren (ISC licence), not copied here.
