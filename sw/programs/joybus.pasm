; N64 / GameCube controller: open-drain, 4 us bits, 1 us low = 1, 3 us low = 0.
; Host word, highest first: 8 command bits then (reply bits - 1) in 8 bits. Pushes the reply 32 bits at a time.
.cfg out=uio0 in=uio0 omsb=1 imsb=1 autopush=1 ithr=32 period=60
.od uio0
next:   pull 16
        ldi x,7
        from 4
bit:    out f,1
        set.t uio0,0
        jmp f,one
        nop.t
        nop.t
        set.t uio0,1
        jmp x--,bit
        jmp stop
one:    set.t uio0,1
        nop.t
        nop.t
        jmp x--,bit
stop:   set.t uio0,0
        set.t uio0,1
        out x,8
rep:    wait fall uio0
        from 118                 ; read 2 us into the bit
        in.t pins,1
        jmp x--,rep
        jmp next
