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
