"""Bit transducer tables. Each entry: current state (0-15) and 2-bit input -> next state, 2 output
bits, emit (receive: this bit is real data), hold (send: keep the data bit, an extra one was inserted), mark."""
def make(fn, n):
    t = [0] * 64
    for s in range(n):
        for i in range(4):
            nx, out, emit, hold, mark = fn(s, i)
            assert 0 <= nx < 16
            t[s << 2 | i] = nx << 5 | out << 3 | emit << 2 | hold << 1 | mark
    return t
def bmc_tx(s, i):                     # always flip at the start of a bit, flip mid-bit for a 1
    lv, ph = s & 1, s >> 1; b = i & 1
    lv ^= 1 if not ph else b
    return lv | (ph ^ 1) << 1, lv, 0, 1 - ph, 0
def fm0_tx(s, i):                     # always flip at the start of a bit, flip mid-bit for a 0
    lv, ph = s & 1, s >> 1; b = i & 1
    lv ^= 1 if not ph else 1 - b
    return lv | (ph ^ 1) << 1, lv, 0, 1 - ph, 0
def man_tx(one_rises):                # one transition in the middle of every bit
    def f(s, i): b = (i & 1) ^ (not one_rises); return s ^ 1, b if s else 1 - b, 0, 1 - s, 0
    return f
def man_rx(one_rises):
    def f(s, i):
        b = i & 1
        if s == 0 or b == s - 1: return 1 + b, 0, 0, 0, int(s != 0)       # first half, or two equal halves
        return 0, b ^ (not one_rises), 1, 0, 0
    return f
def bmc_rx(one):                      # state: 0 unknown, 1+level at end of bit, 3+2*prev... see below
    def f(s, i):                      # s = phase<<2 | prev level<<1 | first-half level
        b, ph, prev, fh = i & 1, s >> 2, s >> 1 & 1, s & 1
        if not ph: return (4 | prev << 1 | b, 0, 0, 0, 0) if b != prev else (b << 1, 0, 0, 0, 1)
        return b << 1, one ^ (b == fh), 1, 0, 0
    return f
def usb_tx(ls):
    def f(s, i):
        lv, n = s & 1, s >> 1; held = n == 6; b = 0 if held else i & 1
        if not b: lv ^= 1; n = 0
        else: n += 1
        dp = lv ^ ls
        return lv | n << 1, dp | (1 - dp) << 1, 0, int(held), int(n == 6)
    return f
def usb_rx(ls):
    def f(s, i):
        lv, n = s & 1, s >> 1
        if i in (0, 3): return 1, 0, 0, 0, 1                              # both low = end of packet
        now = (i & 1) ^ ls; b = int(now == lv)
        if n == 6: return now, 0, 0, 0, b                                 # drop the stuffed bit
        return now | (n + 1 if b else 0) << 1, b, 1, 0, 0
    return f
def stuff_tx(limit):                  # after `limit` equal bits insert the opposite one (CAN)
    def f(s, i):
        last, run = (1, 0) if s == 15 else (s & 1, s >> 1)
        held = run == limit; b = 1 - last if held else i & 1
        run = run + 1 if b == last and not held else 1
        return b | run << 1, b, 0, int(held), int(run == limit)
    return f
def stuff_rx(limit):
    def f(s, i):
        last, run = (1, 0) if s == 15 else (s & 1, s >> 1); b = i & 1
        if run == limit: return b | 2, 0, 0, 0, int(b == last)
        run = run + 1 if b == last else 1
        return b | run << 1, b, 1, int(run == limit), 0                   # hold = a stuffed bit comes next
    return f
def hdlc_tx(s, i):                    # a 0 after five 1s
    if s == 5: return 0, 0, 0, 1, 0
    b = i & 1; n = s + 1 if b else 0
    return n, b, 0, 0, int(n == 5)
def hdlc_rx(s, i):                    # mark = flag or abort (six 1s)
    b = i & 1
    if s >= 5: return (0, 0, 0, 0, 0) if not b else (6, 0, 0, 0, 1)
    return (s + 1 if b else 0), b, 1, 0, 0
def diff(fn):                         # drive two pins with opposite levels
    def f(s, i): n, o, e, h, m = fn(s, i); return n, (o & 1) | (1 - (o & 1)) << 1, e, h, m
    return f
T = {"bmc_tx": make(bmc_tx, 4), "fm0_tx": make(fm0_tx, 4), "man_tx": make(man_tx(1), 2), "man_tx_n": make(man_tx(0), 2),
     "man_rx": make(man_rx(1), 3), "man_rx_n": make(man_rx(0), 3), "bmc_rx": make(bmc_rx(0), 8), "fm0_rx": make(bmc_rx(1), 8),
     "usbfs_tx": make(usb_tx(0), 14), "usbls_tx": make(usb_tx(1), 14), "usbfs_rx": make(usb_rx(0), 14), "usbls_rx": make(usb_rx(1), 14),
     "hdlc_tx": make(hdlc_tx, 6), "hdlc_rx": make(hdlc_rx, 7),
     "man_tx_d": make(diff(man_tx(1)), 2), "man_tx_n_d": make(diff(man_tx(0)), 2)}
for name, fn in (("can_tx", stuff_tx(5)), ("can_rx", stuff_rx(5))):
    t = make(fn, 12); u = [0] * 64
    for i in range(4): nx, o, e, h, m = fn(15, i); u[60 + i] = nx << 5 | o << 3 | e << 2 | h << 1 | m
    T[name] = [a or b for a, b in zip(t, u)]
