; EnDat position read: 2 clocks, 6-bit mode command, turn the line round, wait for the start bit,
; read error bit + N position bits (lowest first) + 5 inverted CRC bits. Last bit pushed: CRC good.
.equ N 25
.equ HALF 15
.cfg out=uio0 in=uio0 side=uo0 omsb=1 period=HALF crcpoly=0x1A crcinit=0x1f crcres=2
.idle1 uo0
next:   pull 6
        misc crc
        set oe uio0,1
        set uio0,0
        from 8
        nop.t side0
        nop.t side1
        nop.t side0
        nop.t side1
cmd:    out.t pins,1 side0
        nop.t side1
        jmp more,cmd
        nop.t side0
        set oe uio0,0
        nop.t side1
start:  nop.t side0
        nop.t side1
        tst pin,uio0
        jmp nf,start
        ldi x,N+5
bit:    nop.t side0
        in.t pins,1 crc side1
        jmp x--,bit
        tst crc
        in f,1
        push
        ldi x,80
gap:    nop.t side1
        jmp x--,gap
        jmp next
