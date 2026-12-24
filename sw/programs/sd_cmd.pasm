; SD card, native mode, 10 MHz. uo0 clock, uio0 CMD, uio1-4 DAT0-3. Host: 40 command bits (32 + 8), CRC-7
; added here; then a word: response bits after the start bit - 1 (top 16), data clocks - 1 (low 16, 0 = none).
; Pushes the response, then the data block with its CRC. WIDTH 1 or 4 data lines.
.equ WIDTH 1
.equ HALF 3
.cfg out=uio0 in=uio0 side=uo0 omsb=1 imsb=1 autopush=1 ithr=32 period=HALF crcpoly=0x48
next:   pull 32
        misc crc,isr
        ldi x,6
        set oe uio0,1
        from 4
a:      out.t pins,1 side0 crc
        nop.t side1
        jmp more,a
        pull 8
b:      out.t pins,1 side0 crc
        nop.t side1
        jmp more,b
        mov osr,revcrc
c:      out.t pins,1 side0
        nop.t side1
        jmp x--,c
        set.t uio0,1 side0
        nop.t side1
        pull 32
        nop.t side0
        set oe uio0,0
        nop.t side1
        out x,16
s:      nop.t side0
        tst !pin,uio0
        nop.t side1
        jmp nf,s
r:      nop.t side0
        in pins,1
        nop.t side1
        jmp x--,r
        push
        nop.t side0
        out y,16
        cmp y,0
        nop.t side1
        jmp f,quiet
        nop.t side0
        ldi base,0x098
        nop.t side1
d:      nop.t side0
        tst !pin,uio1
        nop.t side1
        jmp nf,d
e:      nop.t side0
        in pins,WIDTH
        nop.t side1
        jmp y--,e
        nop.t side0
        push
        nop.t side1
        nop.t side0
        ldi base,0x088
        nop.t side1
quiet:  nop.t side0              ; 8 or more clocks before the next command
        ldi x,8
        nop.t side1
q:      nop.t side0
        nop.t side1
        jmp x--,q
        jmp next
