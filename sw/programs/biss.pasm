; BiSS-C encoder: finds the acknowledge (0) and start (1) bits whatever the cable delay, then reads
; N bits (position, error, warning) and 6 inverted CRC bits. Last bit pushed is "CRC good".
.equ N 20
.equ HALF 15
.cfg in=ui0 side=uo0 imsb=1 period=HALF crcpoly=0x30 crcres=16
.idle1 uo0
next:   pull 32
        misc crc
        from 4
ack:    nop.t side0
        nop.t side1
        tst pin,ui0
        jmp f,ack
start:  nop.t side0
        nop.t side1
        tst pin,ui0
        jmp nf,start
        nop.t side0              ; skip the CDS bit
        nop.t side1
        ldi x,N+5
bit:    nop.t side0
        nop.t side1
        in pins,1 crc
        jmp x--,bit
        tst crc
        in f,1
        push
        ldi x,80
gap:    nop.t side1
        jmp x--,gap
        jmp next
