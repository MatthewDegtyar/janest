# Decisions

Newest last. "Owner" is who decided.

| # | Date | Decision | Why | Owner |
|---|---|---|---|---|
| 1 | 2026-12-23 | Use LibreLane 3.1.0rc1 and PDK `e73adb40` | Same versions as the official build and precheck | Claude, default |
| 2 | 2026-12-23 | Keep the toolchain in `.ttsetup/`, ignored by git | Nothing installed system-wide, easy to delete | Claude, default |
| 3 | 2026-12-23 | Target 60 MHz (`CLOCK_PERIOD` 16.6 ns) from the first layout | Highest clock confirmed for the demo board, and it divides evenly into USB and Ethernet rates | Claude, default |
| 4 | 2026-12-23 | Milestone UART has a programmable bit time | One extra register removes the fixed baud rate | Claude, default |
| 5 | open | Architecture: see `ARCHITECTURE_OPTIONS.md` | | **Matthew to decide** |
