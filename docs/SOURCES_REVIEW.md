# What the official sources say versus start.md (checked 2026-12-23)

## Needs changing

| start.md says | What I found |
|---|---|
| Area is about 1.0 mm² | The official 8x4 outline is 1724.16 x 710.64 µm = **1.225 mm²**. The contest's 1.0 is 32 nominal tiles, ignoring the gaps between them. |
| Any engine can use any pin, with open-drain | Only the **8 `uio` pins** can be open-drain or change direction. This caps how many I2C, 1-Wire or USB ports can run at once. |
| CI on every push | Needs a GitHub repository, which needs your approval. |
| Verify the pad speed limits | Estimated about 66 MHz maximum output and about 10 ns round trip. **Not measured**: no CMOS5L silicon exists yet. Tiny Tapeout's GPIO page covers a different process (SKY130), so its numbers don't apply. |

## Details that were missing

- **Clock accuracy.** The contest measured one demo board 92 ppm fast. 10 Mbit Ethernet allows
  ±100 ppm, so they suggest a dedicated oscillator for it. USB's limits are far looser.
- **SRAM power fix.** Tiny Tapeout publishes an example with an `ExtendPowerStripes` step. The
  contest warns not to edit only the LEF file to get past precheck.
- **Tool versions disagree.** The `ttihp27a` action uses LibreLane 3.1.0rc1. The local guide and
  the template's dev container use 3.1.0.dev8. We follow the action, because it builds the entry.
- **PDK version.** Precheck pins `e73adb40`, and so do we. The public SRAM walkthrough uses a
  different one.
- **Supply is 1.2 V only** on 8x4 tiles.
- **Judging.** Flexibility comes first, and the write-up is weighted heavily. Around four designs
  will be made. Smaller designs are allowed, but they favour ones that use the area well.
- **Submission form** is not posted yet. There is an optional sign-up form for updates.

## Confirmed

Deadline (Jan 18, 2027, 11:59pm AoE), 8x4 maximum, 60 MHz demo clock, 8+8+8 pins, state lost on
deselect, flip-flops not starting at 0, open source, and describing AI use in the write-up.

Sources: the Jane Street post and FAQ, the Tiny Tapeout competition page, and
`ttihp-verilog-template` at commit `3b87b05`.
