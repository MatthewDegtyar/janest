; HDLC sender with clock. Host: bit count - 1, then data bits lowest first. Adds flags, stuffing, CRC-16.
; uo0 data, uo1 clock (receiver samples on the rise).
.equ HALF 30
.cfg out=uo0 side=uo1 xd=hdlc_tx period=HALF crcpoly=0x8408 crcinit=0xffff
.idle1 uo0
next:   pull 32
        out x,32
        misc crc
        xds 0
        ldi osr,0x7e
        from 8
f1:     out.t pins,1 side0
        nop.t side1
        jmp more,f1
        pull 32
bit:    out.t xd,1 crc side0
        nop.t side1
        jmp held,bit
        jmp x--,nx
        jmp crcs
nx:     jmp more,bit
        pull 32
        jmp bit
crcs:   mov osr,~crc
        ldi x,15
cbit:   out.t xd,1 side0
        nop.t side1
        jmp held,cbit
        jmp x--,cbit
        jmp nmark,end
        out.t xd,1 side0
        nop.t side1
end:    ldi osr,0x7e
f2:     out.t pins,1 side0
        nop.t side1
        jmp more,f2
        set.t uo0,1 side0
        jmp next
