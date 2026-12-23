; SAE J1850 VPW sender, 10.4 kbit/s. Bits are times between flips: 64 or 128 us, and which one means 1
; depends on the level. Host: byte count - 1, then bytes left-aligned. Adds the CRC. Stops if the bus differs.
.equ U 3840               ; 64 us
.cfg out=uo0 omsb=1 in=ui0 period=U crcpoly=0xB8 crcinit=0xff
next:   pull 32
        out x,32
        misc crc,mism
        from 10
        set.t uo0,1              ; start of frame: 200 us high
        nop.t
        nop.t
        adv 480
byte:   pull 8
        call eight
        jmp x--,byte
        mov osr,~revcrc
        call eight
        set.t uo0,0
        ldi y,5
gap:    nop.t
        jmp y--,gap
        jmp next
eight:  ldi y,3
pair:   out f,1 crc
        set.t uo0,0              ; low: 64 us = 0, 128 us = 1
        jmp nf,s1
        nop.t
s1:     out f,1 crc
        set.t uo0,1              ; high: 128 us = 0, 64 us = 1
        jmp f,s2
        nop.t
s2:     jmp y--,pair
        ret
