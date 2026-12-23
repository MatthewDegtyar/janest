; SAE J1850 PWM sender, 41.6 kbit/s: 24 us bits, 8 us high = 1, 16 us high = 0. Adds the CRC.
.cfg out=uo0 omsb=1 period=480 crcpoly=0xB8 crcinit=0xff
next:   pull 32
        out x,32
        misc crc
        from 10
        set.t uo0,1              ; start of frame: 32 us high, 16 us low
        nop.t
        nop.t
        nop.t
        set.t uo0,0
        nop.t
byte:   pull 8
        call eight
        jmp x--,byte
        mov osr,~revcrc
        call eight
        ldi y,8
gap:    nop.t
        jmp y--,gap
        jmp next
eight:  ldi y,7
b:      out f,1 crc
        set.t uo0,1
        jmp nf,z
        set uo0,1
        jmp o
z:      nop.t
        set.t uo0,0
        jmp n
o:      set.t uo0,0
        nop.t
n:      jmp y--,b
        ret
