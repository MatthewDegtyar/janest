# Mission
Build a complete, competitive entry for the Jane Street / Tiny Tapeout Protocol
Emulator ASIC competition. Deadline: Jan 18, 2027, 11:59pm AoE. Internal target:
submission-ready by Jan 16. Today is Dec 23, 2026.

Read these first; they override anything below that conflicts:
- https://blog.janestreet.com/protocol-emulator-asic-competition/
- https://tinytapeout.com/competitions/jane-street-tt-protocol-emulator/
- https://github.com/TinyTapeout/ttihp-verilog-template (main branch)

# About me
I have no EE or CS degree. I make the design decisions and must be able to
defend every block. Explain each major choice in plain English, with 2-3
options and your recommendation. Check my OS and installed tools yourself.

# Goal
Support as many protocols as possible on one reprogrammable chip, including ones
we didn't plan for. Never hardwire a block for a single protocol. Add general
primitives that many protocols share.

# Hard constraints
- IHP 130nm CMOS5L, 8x4 tiles, ~1.0 mm2, roughly 1K cells per tile
- 8 in, 8 out, 8 bidirectional pins, plus clk and rst_n. No analog pads
- Demo board clock 60 MHz. Verify the pad speed limits
- Host microcontroller loads programs. Assume state is lost on deselect
- Flops don't start at 0. Use rst_n
- Leave area for clock tree and routing. Consider IHP SRAM macros for program
  memory, and check their known power-pin issues
- Everything open source

# Starting architecture (challenge it before building)
- Small RISC-V control core (RV32E or bit-serial) for setup and complex logic
- Several small deterministic pin engines with cycle-exact timing
- Shared configurable helpers: shift/serialize, edge capture, timestamps,
  line coding (NRZI, Manchester, bit stuffing), programmable CRC, FIFOs
- Pin routing so any engine can use any pin, with open-drain support
- Several protocols running at once, in controller and target roles
Compare this with at least two alternatives on area, timing, flexibility and
novelty. Include one idea most entrants won't have. Get my approval first.

# Toolchain
1. Assembler, disassembler and cycle-accurate simulator for the pin engines
2. Upstream LLVM/Clang for the RISC-V core. Expose custom instructions with
   .insn wrappers and C intrinsic-style headers. No LLVM fork at this stage
3. Stretch, only after RTL freeze: an LLVM patch with TableGen definitions so
   custom instructions have real mnemonics and builtins
4. One command to build, load and run any example
Do NOT write a new LLVM backend from scratch.

# Protocols
Tier 1 (required): UART, SPI modes 0-3, I2C at 100/400 kHz
Tier 2: 1-Wire, PS/2, JTAG, SWD, CAN, I2S, WS2812, MIDI, DMX512, LIN, infrared
Tier 3: low-speed USB, 10 Mbit Ethernet, then full-speed USB if timing allows
Tier 4: after RTL freeze, add protocols never considered during design, using
firmware only. This is our main proof of flexibility
Order by how many new primitives each one proves. Keep a matrix: protocol, role,
max speed, evidence level, limitations. Note any that need external transceivers.

# Verification
- cocotb tests against independent protocol models, not just our own code
  talking to itself
- Lockstep comparison of RTL and the simulator
- Constrained random tests, error injection, clock mismatch, and formal checks
  on FIFOs, arbitration and pin control
- Gate-level simulation and Tiny Tapeout precheck on the final layout
- Label every claim: simulated, gate-level, FPGA, or not tested
- Never weaken, skip or delete a failing test to get a pass. Report failures

# Schedule
- Dec 29: UART TX from RTL through simulation, GDS and precheck.
  GO/NO-GO decision with me
- Jan 6: all of Tier 1 running from loaded programs on the full architecture
- Jan 12: RTL FREEZE. Bug fixes only after this
- Jan 16: write-up, docs, final GDS and clean-clone reproduction done
Run synthesis from day one and full place-and-route at least every two days.
Track area and timing over time. If we slip, cut Tier 3, then Tier 2.
Never cut verification or the write-up.

# Working rules
- Small commits, CI on every push, main always passing
- Keep docs/DECISIONS.md, docs/STATUS.md and docs/AI_USAGE.md current.
  The contest requires us to describe AI use
- Keep docs/LEARN.md: explain each block so I can teach it to someone else,
  and quiz me at each milestone
- Don't copy other entrants' code. Check and credit licenses for reused IP
- Ask me before spending money, publishing, or submitting anything

# Do this now
1. Read the sources and list anything here that's wrong or outdated
2. Check my machine and propose the tool setup
3. Create the repo from the template and set it to 8x4 tiles
4. Get a UART transmitter through simulation, synthesis and layout
5. While that runs, write the architecture comparison with area estimates
Then stop, show me the results, and ask for the architecture decision.