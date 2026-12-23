; HX711 load cell: waits for data-ready (low), 24 bits highest first, then one extra clock (gain 128).
.cfg in=ui0 side=uo0 imsb=1 period=60
next:   wait low ui0
        from 30
        ldi x,23
bit:    nop.t side1
        in.t pins,1 side0
        jmp x--,bit
        nop.t side1
        nop.t side0
        push
        nop.t
        nop.t
        jmp next
