; 8080-style LCD bus. Host word: bit 0 data/command, bits 1-8 data. uo0-7 data, uio0 D/C, uio1 write (low).
.oe uio0 uio1
.idle1 uio1
.cfg out=uo0 side=uio1 period=4
next:   pull 9
        out f,1
        set uio0,0
        jmp nf,w
        set uio0,1
w:      from 2
        out.t pins,8 side0
        nop.t side1              ; the display takes the data on this rising edge
        nop.t
        jmp next
