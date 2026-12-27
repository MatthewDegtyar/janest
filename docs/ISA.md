# Pin engine instruction set

One 16-bit instruction per clock, up to 256 per program. `sw/pe/asm.py` is the assembler,
`sw/pe/sim.py` the reference model, `src/pin_engine.v` the hardware. Examples: `sw/programs/`.

## What a jump costs

An instruction is fetched on one clock and runs on the next, so the engine has to guess where a jump goes.
`jmp` with no condition, `call` and `jmp nmark` are fetched as taken; every other jump as not taken. A right
guess is free. A wrong guess costs one extra clock, and so does every `ret`. In practice: a loop that ends
in `jmp x--,loop` spends 2 clocks on the jump each time round, and 1 when it leaves.

## State

| Name | What it is |
|---|---|
| `x`, `y` | 16-bit registers and loop counters |
| `osr` / `isr` | 32-bit shift registers for data going out / coming in, each with a bit count |
| `dl`, `p` | Next deadline and step size, in clocks with 8 fractional bits |
| `f`, `par`, `mism` | Test flag, running parity, "pin differs from what we drive" |
| `mark`, `held` | Flags from the bit transducer |
| `late` | Sticky: a deadline was missed |

## Deadlines

Add `.t` to an instruction and it waits until the deadline, runs, then moves the deadline on by `p`.
Because `p` has a fraction, a 9.77-clock bit is right on average. If the deadline has already passed,
the instruction runs at once and sets `late`. `from n` sets the deadline to now + n; `adv n` shifts it.

## Instructions

| Instruction | Effect |
|---|---|
| `jmp [cond,] label` | Conditions: `x--` `y--` (jump if not zero, then subtract 1), `pin` `npin`, `more` `empty` (bits left to send), `bit` (next bit to send is 1), `f` `nf`, `full` (enough bits received), `mark` `nmark`, `held` |
| `call label`, `ret` | One level deep |
| `wait low/high/rise/fall pin [timeout] [sync/half/whole]` | Wait for a pin. On success the last word sets the deadline to now, now + p/2 or now + p. With `timeout` it gives up at the deadline, sets `f` and uses the deadline up |
| `out dest,n` | Send n bits to `pins` `oe` `x` `y` `null` `f`, or 1 bit through the transducer (`xd`) |
| `in src,n` | Take n bits from `pins` `zero` `x` `y` `f` `par` `now`, or 1 through `xd` |
| `set pin,v` / `set oe pin,v` / `set toggle,pin` / `set pins,n,v` / `set oes,n,v` | Drive pins directly. `v^par` mixes in the parity |
| `mov dest,[~][rev]src` | Copy, optionally inverted or bit-reversed |
| `ldi reg,value` | Constant into `x` `y` `p` `pf` `osr` `base` `cfg` `thr` |
| `add x/y,n`, `cmp x/y,n`, `xy add/sub/xor/and/eq/lt` | Arithmetic |
| `tst [!]pin/crc/mark/mism/expired/tx/evt/par` | Put a test result in `f` |
| `misc crc,par,mism,isr,osr,f0,f1`, `xds n`, `halt` | Resets, transducer state, stop |
| `pull n [nb]`, `push` | Queues. They connect to the host, or by a setting to a codec or the packet memory. `nb` = don't wait, set `f` if empty. Another setting makes `push` wait when its queue is full |
| `sig set/clear/wait/waitclr n` | Flags shared between engines. In packet mode flags 2 to 7 belong to the packet memory (see `src/project.v`) |

`out`, `in`, `set`, `mov` and `nop` can also set one side pin in the same clock (`side0`, `side1`), which
is how clocks are made. `crc` on `out` or `in` feeds the bit to the CRC unit.

## Bit transducer

A table with 16 states. Each entry gives the next state, two output bits, and three flags: this is a real
bit, an extra bit was inserted, and mark. `sw/pe/tables.py` builds the tables for NRZI, Manchester,
biphase, and USB, CAN and HDLC bit stuffing.

## Pin delays

An input is seen 2 clocks after it changes. An output changes 2 clocks after its instruction. A fast bus
therefore has to sample late, which `spi_ctrl.pasm` shows.
