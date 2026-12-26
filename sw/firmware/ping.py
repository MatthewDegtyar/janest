"""Ping and ARP answering for SERV, with a tiny RV32I assembler (no compiler on this machine). Prints size, writes a hex image."""
import re, sys, pathlib
R = {n: i for i, n in enumerate("zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6".split())}
SRC = """
        lui  gp, 0x40000            # chip registers
        addi s0, zero, 0x400        # current packet slot
        addi s1, zero, 1            # its bit in the status register
main:   lw   t0, 20(gp)             # packet status: bits 0-1 slot full, bit 2 frame sent, bytes 1 and 2 = words in slot 0 and 1
        and  t0, t0, s1
        beq  t0, zero, main
        add  a4, gp, s1
        lbu  a4, 20(a4)             # words received in this slot
        addi a4, a4, -1
        slli a4, a4, 2              # bytes certainly received, without the frame's CRC
        addi t0, zero, 64
        bltu a4, t0, drop           # under 64 bytes: not a frame, and the slot still holds an old one
        lhu  t1, 14(s0)
        lw   a5, MYIP(zero)
        addi t2, zero, 8            # 08 00 = IPv4
        beq  t1, t2, ip
        addi t2, zero, 0x608        # 08 06 = ARP
        bne  t1, t2, drop
        # --- ARP request for us? ---
        lw   t0, 40(s0)
        bne  t0, a5, drop
        lw   t0, 16(s0)
        lui  t1, 0x80
        addi t1, t1, 0x100          # Ethernet, IPv4
        bne  t0, t1, drop
        lhu  t0, 22(s0)
        addi t1, zero, 0x100        # request
        bne  t0, t1, drop
        addi t1, zero, 0x200
        sh   t1, 22(s0)             # reply
        addi t0, s0, 0
        addi t2, zero, MAC
        addi t3, t0, 10
arpl:   lhu  t1, 24(t0)             # target = sender, sender = us (MAC then IP, 10 bytes)
        sh   t1, 34(t0)
        lhu  t1, 0(t2)
        sh   t1, 24(t0)
        addi t0, t0, 2
        addi t2, t2, 2
        bne  t0, t3, arpl
        addi a3, zero, 60
        jal  zero, send
        # --- ping for us? ---
ip:     lw   t0, 32(s0)
        bne  t0, a5, drop
        lbu  t0, 16(s0)
        addi t1, zero, 0x45
        bne  t0, t1, drop           # no IP options
        lbu  t0, 25(s0)
        addi t1, zero, 1
        bne  t0, t1, drop           # ICMP
        lhu  t0, 36(s0)
        addi t1, zero, 8
        bne  t0, t1, drop           # echo request
        lhu  t0, 22(s0)
        slli t0, t0, 16
        lui  t1, 0xff3f0
        and  t0, t0, t1
        bne  t0, zero, drop         # not a fragment
        lbu  t0, 18(s0)
        lbu  a3, 19(s0)
        slli t0, t0, 8
        or   a3, a3, t0             # IP length
        addi t1, zero, 28
        bltu a3, t1, drop
        addi t0, a3, 16
        bltu a4, t0, drop           # claims more than we received: never answer with old memory
        addi t0, s0, 0
        addi t2, s0, 20
        addi t3, zero, 0
sum:    lhu  t1, 16(t0)
        add  t3, t3, t1
        addi t0, t0, 2
        bne  t0, t2, sum
        srli t1, t3, 16
        slli t3, t3, 16
        srli t3, t3, 16
        add  t3, t3, t1
        lui  t1, 0x10
        addi t1, t1, -1
        bne  t3, t1, drop           # header checksum
        lw   t0, 28(s0)
        sw   t0, 32(s0)
        sw   a5, 28(s0)             # swap addresses; the header checksum stays right
        sh   zero, 36(s0)           # echo reply
        lhu  t0, 38(s0)
        addi t0, t0, 8              # adjust the ICMP checksum for the changed type
        srli t1, t0, 16
        add  t0, t0, t1
        sh   t0, 38(s0)
        addi a3, a3, 14
        addi t0, zero, 60
        bgeu a3, t0, send
        addi a3, zero, 60
        # --- fill in the Ethernet addresses and hand the slot to the sending engine ---
send:   addi t0, s0, 0
        addi t2, zero, MAC
        addi t3, t0, 6
ethl:   lhu  t1, 8(t0)
        sh   t1, 2(t0)
        lhu  t1, 0(t2)
        sh   t1, 8(t0)
        addi t0, t0, 2
        addi t2, t2, 2
        bne  t0, t3, ethl
        addi t0, a3, -1
        sh   t0, 0(s0)              # bytes - 1, read by the sending engine
        addi t0, a3, 5
        srli t0, t0, 2              # words including the length
        slli t0, t0, 9
        srli t1, s0, 2
        or   t0, t0, t1
        sw   t0, 0x218(gp)          # start sending
sent:   lw   t0, 20(gp)
        andi t0, t0, 4
        beq  t0, zero, sent
drop:   ori  t0, s1, 4
        sw   t0, 0x21c(gp)          # free the slot, clear "sent"
        xori s0, s0, 0x200
        xori s1, s1, 3
        jal  zero, main
"""
def asm(src, sym):
    L, out, lab = [], [], dict(sym)
    for l in src.splitlines():
        l = l.split("#")[0].strip(); m = re.match(r"(\w+):\s*(.*)", l)
        if m: lab[m[1]] = 4 * len(L); l = m[2]
        if l: L.append(re.split(r"[\s,()]+", l.rstrip(")")))
    if "MAC" not in lab: lab["MAC"] = 4 * len(L); lab["MYIP"] = lab["MAC"] + 12
    v = lambda s: lab[s] if s in lab else int(s, 0)
    OP = dict(addi=0, xori=4, ori=6, andi=7, slli=1, srli=5); LD = dict(lb=0, lh=1, lw=2, lbu=4, lhu=5); ST = dict(sb=0, sh=1, sw=2)
    BR = dict(beq=0, bne=1, bltu=6, bgeu=7); AL = dict(add=0, sll=1, xor=4, srl=5); AL["or"] = 6; AL["and"] = 7
    for pc, (o, *a) in enumerate(L):
        pc *= 4
        if o == "lui": w = v(a[1]) << 12 | R[a[0]] << 7 | 0x37
        elif o in OP: i = v(a[2]); assert -2048 <= i < 2048; w = (i & 0xfff) << 20 | R[a[1]] << 15 | OP[o] << 12 | R[a[0]] << 7 | 0x13
        elif o in LD: w = (v(a[1]) & 0xfff) << 20 | R[a[2]] << 15 | LD[o] << 12 | R[a[0]] << 7 | 3
        elif o in ST: i = v(a[1]); w = i >> 5 << 25 | R[a[0]] << 20 | R[a[2]] << 15 | ST[o] << 12 | (i & 31) << 7 | 0x23
        elif o in AL: w = R[a[2]] << 20 | R[a[1]] << 15 | AL[o] << 12 | R[a[0]] << 7 | 0x33
        elif o in BR: i = v(a[2]) - pc; w = (i >> 12 & 1) << 31 | (i >> 5 & 63) << 25 | R[a[1]] << 20 | R[a[0]] << 15 | BR[o] << 12 | (i >> 1 & 15) << 8 | (i >> 11 & 1) << 7 | 0x63
        elif o == "jal": i = v(a[1]) - pc; w = (i >> 20 & 1) << 31 | (i >> 1 & 0x3ff) << 21 | (i >> 11 & 1) << 20 | (i >> 12 & 255) << 12 | R[a[0]] << 7 | 0x6f
        else: raise ValueError(o)
        out.append(w & 0xffffffff)
    return out, lab
MAC, IP = bytes([2, 0x54, 0x54, 0, 0, 1]), bytes([192, 168, 7, 2])
def image():
    w, lab = asm(SRC, {}); b = b"".join(x.to_bytes(4, "little") for x in w); assert lab["MAC"] == len(b)
    return b + MAC + IP + bytes(2) + IP, len(b)          # the ARP copy reads MAC + IP together; MYIP is the aligned copy
if __name__ == "__main__":
    b, code = image(); print("instructions", code // 4, "code bytes", code, "with constants", len(b))
