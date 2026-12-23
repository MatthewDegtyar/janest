; Floppy MFM writer, 250 kbit/s: 2 us cells. First 16 raw cells per sync mark (host sends 0x4489 patterns),
; then data with clock cells added here, then CRC-16. uo0 flips = magnetic flips.
; Host: raw cell count - 1 (16 bits) and data bit count - 1, raw words, data words. Highest bit first.
.cfg omsb=1 period=120 crcpoly=0x8408 crcinit=0x2DB3
next:   pull 32
        out x,16
        out y,16
        misc crc
        pull 32
        from 6
raw:    jmp bit,rf
        nop.t
        jmp rn
rf:     set.t toggle,uo0
rn:     out null,1
        jmp x--,r2
        jmp data
r2:     jmp more,raw
        pull 32
        jmp raw
data:   mov x,y
        ldi y,1                  ; y = previous data bit (sync mark ends in 1)
        pull 32
d:      jmp bit,d1
        jmp y--,d0c
        set.t toggle,uo0         ; clock cell between two 0s
        jmp d0
d0c:    nop.t
d0:     nop.t
        ldi y,0
        jmp dn
d1:     nop.t
        set.t toggle,uo0
        ldi y,1
dn:     out null,1 crc
        jmp x--,d2
        jmp crcs
d2:     jmp more,d
        pull 32
        jmp d
crcs:   mov osr,revcrc
        ldi x,15
c:      jmp bit,c1
        jmp y--,c0c
        set.t toggle,uo0
        jmp c0
c0c:    nop.t
c0:     nop.t
        ldi y,0
        jmp cn
c1:     nop.t
        set.t toggle,uo0
        ldi y,1
cn:     out null,1
        jmp x--,c
        jmp next
