## How it works

A chip that is reprogrammed to speak different serial protocols. Three small pin engines each run their own 256-word program and set or
sample pins at exact clock counts. Each engine has two queues, a CRC unit and parity, and can borrow one of two shared lookup tables that
convert between bit codes. A small RISC-V core ([SERV](https://github.com/olofk/serv)) with 2 KB of memory can manage the engines. No block is
built for one protocol: a protocol is a program.

For fast codes there are two codecs. A codec finds the bit clock in the signal, converts between line code and bytes using a loadable table, and borrows an engine's
CRC unit. Whole packets can move between an engine's queues and the RISC-V core's memory. Together these let the chip answer an Ethernet ping with no host.

A host loads everything through a small serial port: 40 bits per command, a command byte and a 32-bit word. The commands are listed at the top
of `src/project.v`, and the engine instructions in `docs/ISA.md`. The chip forgets its programs when it is powered off or deselected.

## How to test

Use a 60 MHz clock.

1. Hold `ui[6]` (select) high and release reset.
2. For each command, pull `ui[6]` low, send 40 bits on `ui[7]`, highest first, with a clock on `ui[5]`, then raise `ui[6]`. Keep it high for at least
   16 chip clocks before the next command.
3. Load an engine's program and settings, choose which engine owns which pins, then set its run bit.

`test/test.py` does all of this for a UART, 10 Mbit Ethernet and I2C at the same time, and also for answering a ping.

## External hardware

Something to act as the host, such as a microcontroller. Some protocols need a driver or level converter between the chip and the cable, for example CAN,
Ethernet or RS-485.
