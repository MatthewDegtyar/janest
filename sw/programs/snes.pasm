; SNES (16 bits) or NES (8) controller reader. uo1 latch, uo0 clock, ui0 data (0 = pressed).
.equ N 16
.cfg in=ui0 side=uo0 period=360
.idle1 uo0
next:   pull 32
        from 4
        set.t uo1,1
        nop.t
        set.t uo1,0
        ldi x,N-1
bit:    in.t pins,1 side0
        nop.t side1
        jmp x--,bit
        push
        jmp next
