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
