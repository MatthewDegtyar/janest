## How it works

Milestone 1 of a reprogrammable protocol emulator: an 8N1 UART transmitter with a programmable
bit time. It proves the design flow and will be replaced by the full architecture.

## How to test

Use a 60 MHz clock. The bit time resets to 521 clocks (115200 baud).

1. Put a byte on `ui[7:0]` and raise `uio[0]` for at least 3 clocks. The byte is sent on `uo[0]`,
   and `uo[1]` stays high until it finishes.
2. To change the bit time, put the low byte (in clocks) on `ui` and pulse `uio[1]`, then the high
   byte and pulse `uio[2]`.

Keep `ui` stable for at least 4 clocks after raising a strobe.

## External hardware

A 3.3 V USB-to-serial adapter on `uo[0]`.
