; TM1637 display: I2C-like but lowest bit first and no address. uio0 data, uio1 clock, open-drain.
; Host word, lowest first: START before, STOP after, 8 data bits, 1 (let go for ack). Pushes the ack.
.equ Q 60
.cfg out=uio0 in=uio0 side=uio1 period=Q
.od uio0 uio1
next:   pull 11
        from Q
        out f,1
        out y,1
        jmp nf,bit
        set.t uio0,1
        nop.t side1
        nop.t
        set.t uio0,0
        nop.t
        nop.t side0
bit:    out.t pins,1
        nop.t side1
        nop.t
        in.t pins,1 side0
        jmp more,bit
        push
        cmp y,1
        jmp nf,next
        set.t uio0,0
        nop.t side1
        nop.t
        set.t uio0,1
        nop.t
        jmp next
