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
| 9 | open | Engine count: 3 as it stands, 4 if it can be shrunk | The real engine is 2.2 times the estimate | **Matthew to decide** after the shrink |
