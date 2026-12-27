# Learn the design

## The flow, start to finish

1. **RTL** (`src/*.v`): text describing registers, and the logic between them.
2. **Synthesis**: turns that text into real cells (gates and flip-flops) from IHP's library.
3. **Place and route**: positions the cells, builds the clock tree and draws the wires.
4. **Sign-off**: checks timing, manufacturing rules (DRC), and that the drawing matches the
   circuit (LVS). The result is a **GDS** file, the drawing the factory uses.
5. **Precheck**: Tiny Tapeout's own checks that the drawing fits its slot on the shared chip.

## UART transmitter (`src/uart_tx.v`)

UART sends bytes over one wire with no clock, so both sides agree on the bit length beforehand.
The wire rests high. A byte is a low **start bit**, 8 data bits (lowest first), then a high
**stop bit**.

- `shift` holds the 10 bits of the frame. Its lowest bit drives the wire.
- `cnt` counts clocks within a bit. At zero, the frame shifts along by one.
- `bits_left` counts down from 10. While it isn't zero, `busy` is high.
- `div_m1` is a copy of the bit length taken at the start, so a change can't corrupt a frame.

At 60 MHz, 115200 baud is 520.83 clocks per bit. We use 521, which is 0.03% slow. UART receivers
normally tolerate a few percent.

## Host strobes (`src/project.v`)

The host's signals don't line up with our clock. A flip-flop sampling a signal as it changes can
hover between 0 and 1, called **metastability**. Two flip-flops in a row give it time to settle.
A third remembers the previous value, so we act once per rising edge.

## Quiz: milestone 1

1. Why does the wire rest high rather than low?
2. What breaks if `div` is used directly instead of the `div_m1` copy?
3. Why must `rst_n` set `shift` to all ones, when an FPGA might work without it?
4. Why two flip-flops on the strobes, but none on `ui_in`? What must the host promise?
5. A receiver samples mid-bit. Roughly how far off can our baud rate be before the last bit is
   misread?

## Pin engine (`src/pin_engine.v`)

A tiny processor whose only job is moving pins at exact times. It runs one instruction every clock.

- **Deadlines.** Instead of counting instructions to hit the right moment, a program says "do this at the
  deadline". The engine waits, acts, and sets the next deadline. If it was too late, it says so.
- **Shift registers** turn a 32-bit word into bits one at a time, or bits back into a word.
- **The transducer** is a small lookup table that recodes bits on their way through. Changing the table
  changes the code: the same hardware does USB, CAN and Ethernet line codes.
  The engine knows its state at the start of a clock but the pins arrive later, so the table hands over all four answers for that
  state and the pins just pick one. Before, the pins had to travel to the table and back, which was too slow for 60 MHz.
- **Early decoding.** An instruction like "send 5 bits" needs a mask and shift amounts. The engine works these out while the
  instruction is arriving from memory, one clock before it runs, so the running clock only has to move data.
- **CRC unit.** A checksum fed one bit at a time. The polynomial is a register, so it fits any protocol.

- **Input synchronisers (`src/pin_sync.v`).** Outside signals can change at any moment, even mid-clock. Passing
  each pin through two flip-flops first makes it safe to use. All engines share one set.

## Proving a rewrite changed nothing

Tests only try some cases. `test/formal/same.sh` asks a solver to find any state and any input where the old and
new engines disagree. If it finds none, they are identical. It can't say whether the old one was right.

## How we know the programs work

1. A program runs in the simulator, connected to a model of the device at the other end.
2. Where possible, the recorded pins go to a sigrok decoder. Its authors never saw our code, so it catches
   misreadings we would repeat in our own model. It caught a 1-Wire gap that was too short.
3. The same run is replayed in the Verilog, and every instruction must match.

## Quiz: milestone 2

1. Why does a 9.77-clock bit need a fraction, when a pin can only change on a whole clock?
2. What does the `late` flag tell you that a wrong output alone would not?
3. Why is a decoder written by someone else better evidence than our own model?
4. Why does CAN need to read back the pin it is driving?
5. The Verilog matches the simulator exactly. Why doesn't that prove the protocol is right?

## Proving the chip's shared parts (`test/formal/chip.sh`)

A test tries some cases. A proof covers every case: the tool searches for any sequence of inputs that breaks a rule, and shows
that none exists. We use it where blocks compete for something shared:

- **Queues:** each word comes out once, in order.
- **Control memory:** SERV's registers go first, then its programs, then the host. Nobody is told "done" when it wasn't.
- **Commands:** each one runs exactly once, and the host goes first.
- **Pins:** a pin only follows its owner, an unowned pin is let go, and an open-drain pin is never driven high.

The engines are replaced by blocks that may do anything, so the pin rules hold even for a broken program.

It found a real bug. The bit counter was only cleared after select had been high for two clocks, so a one-clock pulse on select
could run a command twice. The tests missed it because our test host never does that.

1. Why do we also plant bugs and check that the proof fails?
2. What does the host have to promise for these proofs to hold?

## Version 2: why codecs, and what limits a layout

- **Why a codec.** At 10 Mbit/s an engine has 6 clocks per bit, too few to also find the sender's clock in a jittery signal. The codec does that part and hands over whole
  bytes, leaving the engine 48 clocks for each one. It is still not an Ethernet block: its line code is a table that is loaded.
- **Why averaging.** One edge can be early or late. Restarting the bit clock on each edge copies that error; following a small part of it (1/32) averages it out.
- **Wires are slow, not only gates.** After routes were planned, paths lost 3 to 6 ns. A long wire takes charge to switch, and a small gate delivers it slowly.
- **Too much caution can hurt.** Reserving 20% of the wiring space made the router send wires on detours five times too long. Reserving 10% fixed it.

1. Why is a codec with a loadable table within the rule "never hardwire one protocol"?
2. Why do we check speed at 125 °C and low voltage, but hold at -40 °C and high voltage?
3. The gate-level tests pass. What do the same tests with real delays add?
