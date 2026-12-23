; Quad SPI flash read: command and address on one wire, then data on four.
; uio0-3 data, uo0 clock, uo1 chip select. Host pushes the 32-bit command+address, then the byte count x2 - 1.
.equ HALF 3
.equ DUMMY 8
.cfg out=uio0 in=uio0 side=uo0 omsb=1 imsb=1 ithr=32 autopush=1 period=HALF
.idle1 uo1
next:   pull 32
        set oes 4,1
        set uo1,0
        from 6
cmd:    out.t pins,1 side0
        nop.t side1
        jmp more,cmd
        pull 16
        set.t oes 4,0 side0
        out x,16
        ldi y,DUMMY-1
dum:    nop.t side1
        nop.t side0
        jmp y--,dum
        nop
        nop.t side1
        nop
nib:    nop.t side0
        in pins,4                ; the pin round trip: this sees data from before the falling edge
        nop.t side1
        jmp x--,nib
        nop.t side0
        set uo1,1
        jmp next
