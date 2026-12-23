"""Assembler and disassembler for the pin engine. The instruction set is described in docs/ISA.md."""
import re, sys, pathlib
CLK = 60_000_000
OPS = "jmp jmp2 wait out in set mov ldi adv alu fifo sig".split()
C1 = {"": 0, "x--": 1, "y--": 2, "pin": 3, "npin": 4, "more": 5, "bit": 6, "f": 7}
C2 = {"call": 0, "ret": 1, "nf": 2, "empty": 3, "full": 4, "mark": 5, "nmark": 6, "held": 7}
WMODE = {"low": 0, "high": 1, "rise": 2, "fall": 3}
SYNC = {"": 0, "sync": 1, "half": 2, "whole": 3}
ODST = "pins oe x y xd null rsv f".split()
ISRC = "pins zero x y xd f par now".split()
MSRC = "x y osr isr crc now link pins".split()
MDST = "x y osr isr crc dl p dladd".split()
MOP = {"": 0, "~": 1, "rev": 2, "~rev": 3}
LDST = "x y p pf base cfg osr thr".split()
A2 = "add sub xor and eq lt".split()
TST = "pin crc mark mism expired tx evt par".split()
MISC = {"crc": 1, "par": 2, "mism": 4, "isr": 8, "f0": 16, "f1": 32, "halt": 64, "osr": 128}
SACT = "set clear wait waitclr".split()

def pin(s):
    """Engine pin number: ui0-7 = inputs 0-7, uo0-7 = outputs 0-7, uio0-7 = 8-15 both ways."""
    m = re.fullmatch(r"(uio|ui|uo)([0-7])", s)
    if not m: raise ValueError(f"bad pin {s!r}")
    return int(m[2]) + (8 if m[1] == "uio" else 0)

class Program:
    def __init__(s, name): s.name, s.words, s.cfg, s.lines, s.labels = name, [], {}, [], {}

CFGPINS = {"out", "in", "side", "jmp"}
def assemble(text, name="prog", **equ):
    P = Program(name); env = {"CLK": CLK, "__builtins__": {}, "round": round, "int": int}; over = dict(equ); env.update(over)
    items = []; cond = []; alias = {}
    ev = lambda s: eval(s, env, {})
    for ln, raw in enumerate(text.splitlines(), 1):
        l = raw.split(";")[0].strip()
        if not l: continue
        try:
            if l.startswith(".pin "):
                if all(cond): _, n, v = l.split(); alias[n] = v
                continue
            for n, v in alias.items(): l = re.sub(rf"\b{n}\b", v, l)
            if l.startswith("."):
                k, *a = l.split(None, 1); a = a[0] if a else ""
                if k == ".if": cond.append(all(cond) and bool(ev(a))); continue
                if k == ".else": cond[-1] = not cond[-1] and all(cond[:-1]); continue
                if k == ".endif": cond.pop(); continue
                if not all(cond): continue
                if k == ".equ":
                    n, e = a.split(None, 1)
                    if n not in over: env[n] = ev(e)
                elif k == ".cfg":
                    for kv in a.split():
                        kk, v = kv.split("=")
                        P.cfg[kk] = pin(v) if kk in CFGPINS else v if kk == "xd" else ev(v)
                elif k in (".od", ".idle1", ".oe"): P.cfg[k[1:]] = sum(1 << pin(x) for x in a.split())
                else: raise ValueError("unknown directive " + k)
                continue
            if not all(cond): continue
            m = re.match(r"(\w+):\s*(.*)", l)
            if m:
                if m[1] in P.labels: raise ValueError("duplicate label " + m[1])
                P.labels[m[1]] = len(items); l = m[2]
                if not l: continue
            mn, *a = l.split(None, 1); a = a[0] if a else ""
            if mn.startswith("ldi"):                      # wide constants take two words
                d, v = [x.strip() for x in a.split(",")]; v = int(ev(v)); t = mn.endswith(".t")
                if not 0 <= v < 65536: raise ValueError("constant out of range")
                items.append((ln, l, _ldi(LDST.index(d), 0, v & 255)))
                if v > 255 or d in ("base", "cfg", "thr"): items.append((ln, l, _ldi(LDST.index(d), 1, v >> 8)))
                if t: raise ValueError("ldi cannot be timed")
                continue
            items.append((ln, l, (mn, a)))
        except Exception as e: raise SyntaxError(f"{name}:{ln}: {raw.strip()}: {e}") from None
    env.update(P.labels)
    for ln, l, it in items:
        try: P.words.append(it if isinstance(it, int) else _enc(*it, ev))
        except Exception as e: raise SyntaxError(f"{name}:{ln}: {l}: {e}") from None
        P.lines.append((ln, l))
    if len(P.words) > 256: raise SyntaxError(f"{name}: {len(P.words)} instructions, limit is 256")
    return P

def _ldi(d, hi, v): return 7 << 12 | d << 9 | hi << 8 | v
def _rng(v, lo, hi):
    v = int(v)
    if not lo <= v <= hi: raise ValueError(f"{v} outside {lo}..{hi}")
    return v

def _enc(mn, a, ev):
    t = mn.endswith(".t"); T = t << 11
    if t: mn = mn[:-2]
    toks = [x for x in re.split(r"[,\s]+", a) if x]
    side = 0; crc = 0; rest = []
    for x in toks:
        if x.startswith("side"): side = 1 << 9 | _rng(ev(x[4:]), 0, 1) << 8
        elif x == "crc" and mn in ("out", "in"): crc = 1 << 10
        else: rest.append(x)
    a = rest
    W = lambda op, v: op << 12 | v
    if mn == "nop": return W(6, T | side)                    # mov x,x
    if mn == "jmp":
        c = a[0] if len(a) > 1 else ""; addr = _rng(ev(a[-1]), 0, 255)
        if side: raise ValueError("jmp has no side-set")
        return W(0, T | C1[c] << 8 | addr) if c in C1 else W(1, T | C2[c] << 8 | addr)
    if mn == "call": return W(1, T | _rng(ev(a[0]), 0, 255))
    if mn == "ret": return W(1, T | 1 << 8)
    if side and mn not in ("out", "in", "set", "mov"): raise ValueError("no side-set on " + mn)
    if mn == "wait":                                          # wait low|high|rise|fall pin [timeout] [sync|half|whole]
        if t: raise ValueError("wait cannot be timed")
        v = pin(a[1]) << 8 | WMODE[a[0]] << 6
        for x in a[2:]: v |= 1 << 5 if x == "timeout" else SYNC[x] << 3
        return W(2, v)
    if mn in ("out", "in"): return W(3 if mn == "out" else 4, T | crc | side | (ODST if mn == "out" else ISRC).index(a[0]) << 5 | _rng(ev(a[1]), 1, 32) & 31)
    if mn == "set":                                           # set pin,val[^par] | set oe pin,val | set pins/oes n,val | toggle
        if a[0] == "toggle": return W(5, T | side | 1 << 5 | pin(a[1]))
        if a[0] in ("pins", "oes"): n = _rng(ev(a[1]), 1, 4); return W(5, T | side | (2 + (a[0] == "oes")) << 6 | n - 1 << 4 | _rng(ev(a[2]), 0, 15))
        oe = a[0] == "oe"
        if oe: a = a[1:]
        par = a[1].endswith("^par"); v = _rng(ev(a[1].replace("^par", "")), 0, 1)
        return W(5, T | side | par << 10 | oe << 6 | v << 4 | pin(a[0]))
    if mn == "mov":
        op = next(k for k in ("~rev", "rev", "~", "") if a[1].startswith(k))
        return W(6, T | side | MOP[op] << 6 | MDST.index(a[0]) << 3 | MSRC.index(a[1][len(op):]))
    if t and mn not in ("alu", "misc", "push", "pull", "sig", "add", "cmp", "tst", "xds", "xy"): raise ValueError("cannot be timed")
    if mn == "adv": return W(8, _rng(ev(" ".join(a)), -1024, 1023) & 0x7ff)       # deadline += n
    if mn == "from": return W(8, 0x800 | _rng(ev(" ".join(a)), 0, 2047))          # deadline = now + n
    if mn == "add": return W(9, T | "xy".index(a[0]) << 8 | _rng(ev(a[1]), -128, 127) & 255)
    if mn == "cmp": return W(9, T | 2 + "xy".index(a[0]) << 8 | _rng(ev(a[1]), 0, 255))
    if mn == "xy": return W(9, T | 4 << 8 | A2.index(a[0]))
    if mn == "tst":
        inv = a[0].startswith("!"); k = a[0].lstrip("!"); arg = 0 if len(a) < 2 else pin(a[1]) if k == "pin" else _rng(ev(a[1]), 0, 7)
        return W(9, T | 5 << 8 | inv << 7 | TST.index(k) << 4 | arg)
    if mn == "misc": return W(9, T | 6 << 8 | sum(MISC[x] for x in a))
    if mn == "halt": return W(9, 6 << 8 | 64)
    if mn == "xds": return W(9, T | 7 << 8 | _rng(ev(a[0]), 0, 15))
    if mn in ("pull", "push"):
        nb = "nb" in a; a = [x for x in a if x != "nb"]
        return W(10, T | (mn == "push") << 10 | nb << 9 | (_rng(ev(a[0]), 1, 32) & 31 if mn == "pull" else 0))
    if mn == "sig": return W(11, T | SACT.index(a[0]) << 3 | _rng(ev(a[1]), 0, 7))
    raise ValueError("unknown instruction " + mn)

def disassemble(w):
    op, T, v = w >> 12, ".t" if w >> 11 & 1 else "", w & 0xfff
    sd = f" side{v>>8&1}" if v >> 9 & 1 else ""; n = v & 31 or 32
    ip = lambda k: f"ui{k}" if k < 8 else f"uio{k-8}"
    op_ = lambda k: f"uo{k}" if k < 8 else f"uio{k-8}"
    if op == 0: c = list(C1)[v >> 8 & 7]; return f"jmp{T} {c+',' if c else ''}{v&255}"
    if op == 1:
        c = list(C2)[v >> 8 & 7]; return f"ret{T}" if c == "ret" else f"call{T} {v&255}" if c == "call" else f"jmp{T} {c},{v&255}"
    if op == 2: return f"wait {list(WMODE)[v>>6&3]} {ip(v>>8)}{' timeout' if v>>5&1 else ''}{' '+list(SYNC)[v>>3&3] if v>>3&3 else ''}"
    if op in (3, 4): return f"{'out' if op==3 else 'in'}{T} {(ODST if op==3 else ISRC)[v>>5&7]},{n}{' crc' if v>>10&1 else ''}{sd}"
    if op == 5:
        m = v >> 6 & 3
        if m >= 2: return f"set{T} {'pins' if m==2 else 'oes'},{(v>>4&3)+1},{v&15}{sd}"
        if v >> 5 & 1: return f"set{T} toggle,{op_(v&15)}{sd}"
        return f"set{T} {'oe ' if m else ''}{op_(v&15)},{v>>4&1}{'^par' if v>>10&1 else ''}{sd}"
    if op == 6: return f"nop{T}{sd}" if not v & 255 else f"mov{T} {MDST[v>>3&7]},{list(MOP)[v>>6&3]}{MSRC[v&7]}{sd}"
    if op == 7: return f"ldi{'.hi' if v>>8&1 else ''} {LDST[v>>9&7]},{v&255}"
    if op == 8: return f"from {v&0x7ff}" if v >> 11 else f"adv {(v&0x7ff)-(2048 if v&0x400 else 0)}"
    if op == 9:
        f, i = v >> 8 & 7, v & 255; s = i - 256 if i > 127 else i
        if f < 2: return f"add{T} {'xy'[f]},{s}"
        if f < 4: return f"cmp{T} {'xy'[f-2]},{i}"
        if f == 4: return f"xy{T} {A2[i&7]}" if i & 7 < 6 else "illegal"
        if f == 5: k = TST[i >> 4 & 7]; return f"tst{T} {'!' if i>>7 else ''}{k},{ip(i&15) if k=='pin' else i&7}"
        if f == 6: return f"misc{T} " + ",".join(k for k, b in MISC.items() if i & b)
        return f"xds{T} {i&15}"
    if op == 10: nb = " nb" if v >> 9 & 1 else ""; return f"push{T}{nb}" if v >> 10 & 1 else f"pull{T} {n}{nb}"
    if op == 11: return f"sig{T} {SACT[v>>3&3]},{v&7}"
    return "illegal"

if __name__ == "__main__":
    p = assemble(pathlib.Path(sys.argv[1]).read_text(), sys.argv[1])
    for i, w in enumerate(p.words): print(f"{i:3} {w:04x}  {disassemble(w)}")
