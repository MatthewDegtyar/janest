"""Runs the two engine programs in the v1 simulator with codec and memory on either side, and finds the longest path per byte."""
import sys, pathlib, zlib, random, subprocess
H = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[2] / "sw"), str(H)]
from pe.asm import assemble, disassemble
from pe.sim import Engine, INF
import firmware as fw
M = dict(zip(("M0", "M1", "M2", "M3", "M4", "M5"), fw.MAC)); MAX = 510
rxp = assemble((H / "eth2_rx.pasm").read_text(), "rx", MAX=MAX, **M); txp = assemble((H / "eth2_tx.pasm").read_text(), "tx")
def longest(p, stop):
    """Most instructions from one queue access to the next, over every path. Timed and waiting instructions are listed, not hidden."""
    dis = [disassemble(w) for w in p.words]; tgt = lambda i: int(dis[i].split(",")[-1].split()[-1])
    def nxt(i):
        d = dis[i]
        if not d.startswith("jmp"): return [i + 1]
        return [tgt(i)] if "," not in d and len(d.split()) == 2 else [tgt(i), i + 1]
    best = {}
    for s in (i for i, d in enumerate(dis) if d.startswith(stop)):
        def go(i, seen):
            if dis[i].startswith(stop): return 0, []
            if i in seen or dis[i].startswith("wait") or ".t" in dis[i]: return -999, []       # not a per-byte path
            r = max(((go(j, seen | {i})) for j in nxt(i)), key=lambda q: q[0]); return r[0] + 1, [i] + r[1]
        r = max((go(j, frozenset()) for j in nxt(s)), key=lambda q: q[0]); best[s] = r[0] + 1
    return best
class E2(Engine):                                          # v2: PUSH waits while the receiving queue is full
    full = lambda s: False
    def step(s, t, S, prev):
        w = s.mem[s.pc]
        if w >> 12 == 10 and w >> 10 & 1 and s.full(): return INF
        return Engine.step(s, t, S, prev)
def rx_run(frames, free=lambda k: 1, gap=960):
    """frames: list of (bytes, crc right). Bytes arrive every 48 clocks. Returns kept slots and the worst delay before a byte is taken."""
    e = E2(rxp); e.evt = [0, 0, 0]; feed = []; t = 500
    for b, good in frames:
        for x in b: feed.append((t, x)); t += 48
        feed.append((t + 6, 0x100 | good << 9)); t += gap + 384
    slots = []; cur = []; at = {}; worst = depth = 0; i = 0; n = 0; T = 0
    while T < t + 200:
        if i < len(feed) and feed[i][0] <= T: e.txq.append(feed[i][1]); at[n + len(e.txq)] = T; i += 1
        depth = max(depth, len(e.txq)); q = len(e.txq); e.evt[0] = e.evt[0] & 0x7f | (0x80 if free(len(slots)) else 0)
        e.step(T, 0, 0)
        if len(e.txq) < q: n += 1; worst = max(worst, T - at[n])
        while e.rx: cur.append(e.rx.pop(0)[1])
        if e.evt[1] >> 5 & 1: cur = []
        if e.evt[1] >> 6 & 1: slots.append(cur); cur = []
        e.evt[0] = e.evt[0] & ~e.evt[2] | e.evt[1] & 0x1f; e.evt[1] = e.evt[2] = 0; T += 1
    return slots, worst, depth
def tx_run(words, hit=None):
    e = E2(txp); e.evt = [0, 0, 0]; e.txq = []; w = list(words); out = []; q = []; e.full = lambda: len(q) >= 4; T = 0; nextb = None; low = 9; seen = 0; sent = 0
    while T < 400000 and not sent:
        if len(e.txq) < 4 and w and T % 7 == 0: e.txq.append(w.pop(0))
        if hit is not None and seen == hit: e.evt[0] |= 16
        e.step(T, 0, 0)
        while e.rx: q.append(e.rx.pop(0)[1])
        if nextb is None and q: nextb = T
        if nextb == T:                                     # the codec takes one byte every 48 clocks
            if q: x = q.pop(0); out.append(x); seen += 1; nextb = T + 48 if x >> 8 & 3 < 2 else None
            else: low = -1; break
            if x < 0x100: low = min(low, len(q))
        if e.evt[1] & 8: sent = T
        if e.evt[1] & 4: return out + q, low, "resend"          # the codec empties its queue by itself
        e.evt[1] = e.evt[2] = 0; T += 1
    return out, low, sent
words = lambda b: [int.from_bytes(b[i:i + 4].ljust(4, b"\0"), "little") for i in range(0, len(b), 4)]
if __name__ == "__main__":
    R = random.Random(2); rb = lambda n: bytes(R.getrandbits(8) for _ in range(n))
    L = longest(rxp, "pull"); f, b = rxp.labels["first"], rxp.labels["body"]
    print(f"receive: {len(rxp.words)} instructions; longest path per byte: first byte {L[f]}, address bytes {max(v for k, v in L.items() if f < k < b)}, body {L[b]}, ignored {L[rxp.labels['drop']]} (of 48)")
    Lt = longest(txp, "push"); bd = txp.labels["body"] + 2; print(f"send: {len(txp.words)} instructions; longest path per byte: {Lt[bd]} (of 48)")
    fr = []; want = []
    for n in list(range(60, 72)) + [98, 300, 506, 507, 600]:
        for kind in ("us", "all", "other", "badcrc", "runt"):
            d = {"us": fw.MAC, "all": b"\xff" * 6, "other": fw.MAC[:5] + b"\x77", "badcrc": fw.MAC, "runt": fw.MAC}[kind]; p = d + rb(n - 6); p += zlib.crc32(p).to_bytes(4, "little")
            if kind == "runt": p = p[:R.randrange(1, 6)]
            fr.append((p, kind not in ("badcrc", "runt")))
            if kind in ("us", "all") and len(p) <= MAX: want.append(words(b"\0\0" + p))
    s, w, dep = rx_run(fr); assert s == want, (len(s), len(want)); print(f"receive: {len(fr)} frames, {len(want)} kept, contents exact; longest wait for any byte {w} clocks, queue never above {dep} of 4")
    s, _, _ = rx_run(fr[:10], free=lambda k: k < 1); assert len(s) == 1; print("receive: frames ignored when no slot is free")
    lows = []
    for l in pathlib.Path(sys.argv[1]).read_text().splitlines():      # SERV's real replies
        w = [int(x, 16) for x in l.split()]; b = b"".join(x.to_bytes(4, "little") for x in w); n = int.from_bytes(b[:2], "little") + 1
        o, low, sent = tx_run(w); assert sent and o == [0x155] * 7 + [0x1D5] + list(b[2:2 + n]) + [0x200]; lows.append(low)
    print(f"send: {len(lows)} replies from SERV sent exactly; codec queue never below {min(lows)}")
    o, _, r = tx_run(w, hit=20); assert r == "resend" and o[-1] == 0x300 and len(o) < 40; print("send: collision jams and asks for the frame again")
    pathlib.Path(sys.argv[2]).write_text("\n".join(" ".join(f"{x:x}" for x in tx_run([int(x, 16) for x in l.split()])[0]) for l in pathlib.Path(sys.argv[1]).read_text().splitlines()))
